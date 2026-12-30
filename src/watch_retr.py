"""Automatically validate completed local public XML exports; never automate state agreement acceptance."""

import hashlib
import os
import re
import stat
from datetime import datetime,timezone
from threading import Event

from import_retr import MAX_BYTES, load_import, parse_export
from retr_history import load_history, merge_observations, save_history


REPORT_NAME = re.compile(r'[0-9]{6}RETRReport(?: \([0-9]+\))?\.xml',re.IGNORECASE)


def fingerprint(path):
    """Inspect the actual directory entry, rejecting links and nonregular files before reading."""
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError('Only regular XML files are accepted; links are not followed')
    return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns


def stable_bytes(path, expected):
    """Read bounded bytes only when the same regular file remains unchanged throughout the read."""
    if fingerprint(path) != expected or not 0 < expected[2] <= MAX_BYTES:
        raise ValueError('XML is changing, empty or exceeds 20 MiB; keep the previous checked prices')
    with path.open('rb') as file:
        opened = os.fstat(file.fileno())
        actual = opened.st_dev,opened.st_ino,opened.st_size,opened.st_mtime_ns
        if actual != expected or not stat.S_ISREG(opened.st_mode):
            raise ValueError('XML changed before it could be read')
        raw = file.read(MAX_BYTES+1)
        closed = os.fstat(file.fileno())
    final = closed.st_dev,closed.st_ino,closed.st_size,closed.st_mtime_ns
    if final != expected or fingerprint(path) != expected or len(raw) != expected[2]:
        raise ValueError('XML changed while being read; retry after the download finishes')
    return raw


class StatePriceWorker:
    """Watch one explicitly configured inbox and publish observation history under the shared app lock."""

    def __init__(self, root, inbox, lock, seconds=15):
        if type(seconds) is not int or not 5 <= seconds <= 300:
            raise ValueError('State-price inbox checks must be 5–300 seconds apart')
        self.root,self.inbox,self.lock,self.seconds = root,inbox,lock,seconds
        self.stop = Event()
        self.pending,self.checked = {},{}
        self.status = {'enabled':True,'interval_seconds':seconds,'state':'waiting','checked_at_utc':None,
                       'remote_downloads':False,'results':[],
                       'note':'Local XML intake only. Public state reports still need to be acquired; no website polling or agreement acceptance is automated.'}

    def run_once(self, now=None):
        """Seed a checked manual import, scan completed reports, and publish all valid observations together."""
        now = now or datetime.now(timezone.utc)
        try:
            with self.lock:
                return self.scan(now)
        except (OSError,ValueError,KeyError) as error:
            self.status = {**self.status,'state':'error','checked_at_utc':now.isoformat(),
                           'published_history':False,'changes':None,'error_count':1,'pending_files':0,'result_count':1,
                           'results':[{'state':'error','error':str(error)}]}
            return self.status

    def scan(self, now):
        """Keep failure/partial states visible and avoid rereading unchanged validated files."""
        history = None
        directory = self.root/'automatic'
        if (directory/'latest.json').exists():
            _,history = load_history(self.root)
        elif directory.exists() and any(p.is_dir() and re.fullmatch(r'[0-9]{8}T[0-9]{12}Z',p.name) for p in directory.iterdir()):
            raise ValueError('State-price history pointer is missing; previous versions were retained for recovery')
        known = {s['source_xml_sha256'] for s in history['sources']} if history else set()
        batches,results = [],[]
        if (self.root/'latest.json').exists():
            try:
                _,manual = load_import(self.root)
                if manual['source_xml_sha256'] not in known:
                    batches.append(({'source_xml_sha256':manual['source_xml_sha256'],
                        'source_size_bytes':manual['source_size_bytes'],'acquisition':'checked manual import',
                        'declared_selection':manual['declared_selection']},manual['records']))
            except (OSError,ValueError,KeyError) as error:
                results.append({'state':'error','file':'manual import','error':str(error)})
        if not self.inbox.is_dir():
            results.append({'state':'error','error':'Configured state-price inbox is missing or is not a folder'})
            candidates = []
        else:
            candidates = sorted((p for p in self.inbox.iterdir() if REPORT_NAME.fullmatch(p.name)),key=lambda p:p.name)
            if len(candidates) > 1000:
                raise ValueError('Use a dedicated state-price inbox with at most 1,000 matching reports')
        reads = 0
        for path in candidates:
            if self.stop.is_set():break
            entry = {'file':path.name}
            current = None
            try:
                current = fingerprint(path)
                if self.pending.get(path) != current:
                    self.pending[path] = current
                    results.append({**entry,'state':'waiting_for_stable_file'});continue
                cached = self.checked.get(path)
                if cached and cached['fingerprint'] == current:
                    if cached.get('error'):
                        results.append({**entry,'state':'error','error':cached['error']});continue
                    if cached['digest'] in known:
                        results.append({**entry,'state':'already_observed'});continue
                if reads >= 25:
                    results.append({**entry,'state':'deferred_to_next_check'});continue
                reads += 1
                raw = stable_bytes(path,current)
                digest = hashlib.sha256(raw).hexdigest()
                if digest in known:
                    results.append({**entry,'state':'already_observed'})
                else:
                    rows = parse_export(raw,now.date())
                    batches.append(({'source_xml_sha256':digest,'source_size_bytes':len(raw),
                        'acquisition':'automatically detected local public XML export',
                        'declared_selection':'Selection/date coverage is not certified by the downloaded report.'},rows))
                    results.append({**entry,'state':'validated','return_count':len(rows)})
                self.checked[path] = {'fingerprint':current,'digest':digest}
            except (OSError,ValueError,KeyError) as error:
                message = str(error)
                if current is not None:self.checked[path] = {'fingerprint':current,'error':message}
                results.append({**entry,'state':'error','error':message})
        # Forget only file-status caches. Removed source files never delete saved observations.
        active = set(candidates)
        self.pending = {p:v for p,v in self.pending.items() if p in active}
        self.checked = {p:v for p,v in self.checked.items() if p in active}
        changed = False
        if history or batches:
            merged,changed = merge_observations(history,batches,now)
            if changed:
                save_history(merged,self.root)
                history = merged
        errors = sum(r['state'] == 'error' for r in results)
        pending = sum(r['state'] in {'waiting_for_stable_file','deferred_to_next_check'} for r in results)
        self.status = {**self.status,'state':'partial' if errors else 'waiting_for_files' if pending else 'checked',
            'checked_at_utc':now.isoformat(),'error_count':errors,'pending_files':pending,
            'result_count':len(results),'results':sorted(results,key=lambda r:r['state'] != 'error')[:30],
            'published_history':changed,'snapshot_id':history['snapshot_id'] if history else None,
            'source_count':history['source_count'] if history else 0,
            'return_group_count':history['return_group_count'] if history else 0,
            'observation_count':history['observation_count'] if history else 0,
            'unresolved_groups':history['unresolved_groups'] if history else 0,
            'changes':history['change_counts'] if history and changed else None}
        return self.status

    def run(self):
        """Run intake independently of the slower publisher checks and stop interruptibly."""
        while not self.stop.is_set():
            self.run_once()
            if self.stop.wait(self.seconds):return
