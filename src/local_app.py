"""Connect the checked command-line builders to a local browser workflow."""

import base64
import binascii
from datetime import date, datetime, timezone
import tempfile
import uuid
from pathlib import Path
from urllib.parse import quote

from build_evidence_packet import build_packet
from build_notes_editor import build_editor
from conveyances import watch_rows
from download_properties import DEFAULT_SNAPSHOTS, download, load_snapshot
from evidence_packet import read_report, require
from history_sources import DEFAULT_HISTORY, download_archive
from hmda import DEFAULT_CSV
from import_retr import load_import, select_records
from local_mortgage_rates import DEFAULT_LOCAL_RATES, build_local_rates, load_local_rates
from mortgage_rates import DEFAULT_RATES, download_pmms, load_pmms
from prepare_comparison_locations import prepare_locations
from property_lookup import DEFAULT_REPORTS, build_report, search_properties
from property_lookup import find_property
from neighborhood_history import build_history
from history_sources import download_parcel
from property_finder import PropertyLabelCache, parcel_keys
from property_map import map_context
from parcel_cache import ParcelViewCache
from hmda import DEFAULT_OUTPUT_DIR
from property_sources import SOURCES, SUPPORTED_SALES_YEARS, normalize_taxkey, site_address
from retr_history import load_history, history_records
from snapshot_changes import compare_snapshots, save_changes


class LocalApp:
    """Keep all browser-generated files under one local, ignored output tree."""

    def __init__(self, reports_dir=DEFAULT_REPORTS, snapshot_dir=DEFAULT_SNAPSHOTS, history_dir=DEFAULT_HISTORY,
                 rates_dir=DEFAULT_RATES, hmda_file=DEFAULT_CSV, local_rates_dir=DEFAULT_LOCAL_RATES, retr_dir=None):
        self.reports = Path(reports_dir).resolve()
        self.snapshots = Path(snapshot_dir)
        self.history = Path(history_dir)
        self.rates = Path(rates_dir)
        self.hmda_file = Path(hmda_file)
        self.local_rates = Path(local_rates_dir)
        self.output = self.reports / 'app'
        self.retr = Path(retr_dir) if retr_dir is not None else self.output/'state_sales'
        self.parcel_views = ParcelViewCache(self.output/'parcel_views')
        self.property_labels = PropertyLabelCache()

    def url(self, path):
        """Return an encoded browser link without exposing a filesystem path."""
        return '/files/' + quote(Path(path).resolve().relative_to(self.reports).as_posix(), safe='/')

    def file_path(self, relative):
        """Resolve only regular generated app files; reject traversal and symlink escapes."""
        require(isinstance(relative, str) and relative and '\\' not in relative, 'Invalid generated-file path')
        parts = relative.split('/')
        require(all(part and not part.startswith('.') for part in parts), 'Invalid generated-file path')
        path = (self.reports / relative).resolve()
        require(path.is_relative_to(self.output) and path.is_file(), 'Generated app file not found')
        return path

    def data_status(self):
        """Report verified local coverage without downloading or silently refreshing it."""
        datasets = []
        for name in SOURCES:
            try:
                _, metadata = load_snapshot(name, self.snapshots)
                datasets.append({'dataset': name, 'state': 'ready', 'row_count': metadata['row_count'],
                                 'snapshot_id': metadata['snapshot_id'],
                                 'source_modified': metadata['resource_last_modified'],
                                 'retrieved_at_utc': metadata['retrieved_at_utc'],
                                 'coverage': metadata.get('sales_period_profile'),
                                 'conveyance_profile': metadata.get('conveyance_profile')})
            except FileNotFoundError:
                datasets.append({'dataset': name, 'state': 'missing'})
            except (OSError, ValueError, KeyError) as error:
                datasets.append({'dataset': name, 'state': 'invalid', 'error': str(error)})
        return {'datasets': datasets, 'sales_years': list(SUPPORTED_SALES_YEARS), 'national_rates':self.rates_status(),
                'historical_rates':self.local_rates_status(),
                'coverage': 'City of Milwaukee property records; the lending map covers Milwaukee County.'}

    def transfer_watch(self, query=''):
        """Read a bounded transfer view from one verified frozen acquisition, without network work."""
        require(isinstance(query, str) and len(query) <= 100, 'Use a transfer search of up to 100 characters')
        try:
            path, metadata = load_snapshot('conveyances', self.snapshots)
            cutoff = date.fromisoformat(metadata['retrieved_at_utc'][:10])
            rows, count = watch_rows(path, cutoff, query)
            age = (datetime.now(timezone.utc).date() - cutoff).days
            return {'state':'ready', 'rows':rows, 'matching_count':count, 'limit':20,
                    'snapshot_id':metadata['snapshot_id'], 'csv_sha256':metadata['csv_sha256'],
                    'source_modified':metadata['resource_last_modified'],
                    'retrieved_at_utc':metadata['retrieved_at_utc'], 'saved_age_days':age,
                    'older_than_two_days':age > 2, 'catalog_url':metadata['catalog_url'],
                    'profile':metadata['conveyance_profile']}
        except FileNotFoundError:
            return {'state':'missing'}
        except (OSError, ValueError, KeyError) as error:
            return {'state':'invalid', 'error':str(error)}

    def state_prices(self, query=''):
        """Prefer verified observation history, falling back to a manual selection before intake is used."""
        require(isinstance(query,str) and len(query) <= 100, 'Use a state-price filter of up to 100 characters')
        try:
            directory = self.retr/'automatic'
            if (directory/'latest.json').exists() or any(directory.glob('[0-9]*Z')):
                try:
                    path,history = load_history(self.retr)
                except FileNotFoundError as error:
                    raise ValueError('Automatic state-price history is incomplete; previous versions were retained') from error
                rows,count = select_records({'records':history_records(history)},query)
                return {'state':'ready','view_mode':'accumulated_observations',
                        'summary':{key:value for key,value in history.items() if key not in {'groups','sources'}},
                        'rows':rows,'matching_count':count,'limit':20,
                        'audit_url':self.url(path) if path.resolve().is_relative_to(self.output) else None}
            path, snapshot = load_import(self.retr)
            rows, count = select_records(snapshot,query)
            summary = {key:value for key,value in snapshot.items() if key != 'records'}
            return {'state':'ready','view_mode':'manual_selection','summary':summary,'rows':rows,'matching_count':count,'limit':20,
                    'audit_url':self.url(path) if path.resolve().is_relative_to(self.output) else None}
        except FileNotFoundError:
            return {'state':'missing'}
        except (OSError,ValueError,KeyError) as error:
            return {'state':'invalid','error':str(error)}

    def search(self, query):
        """Keep ambiguous address matches visible and bounded; never pick a home automatically."""
        require(isinstance(query, str) and len(query) <= 200, 'Use an address search of 3–200 characters')
        properties, metadata = load_snapshot('mprop', self.snapshots)
        matches, count = search_properties(properties, query, limit=20)
        return {'matches': matches, 'total': count, 'retrieved_at_utc': metadata['retrieved_at_utc']}

    def map_labels(self, values):
        """Return bounded address labels with their own checked city-snapshot dates."""
        keys = parcel_keys(values)
        path, metadata = load_snapshot('mprop',self.snapshots)
        return {'properties':self.property_labels.labels(path,metadata,keys),
                'snapshot_id':metadata['snapshot_id'],'source_modified':metadata['resource_last_modified'],
                'retrieved_at_utc':metadata['retrieved_at_utc']}

    def map_layers(self):
        """Offer prepared context layers with explicit missing/invalid states."""
        return map_context(self.history, DEFAULT_OUTPUT_DIR)

    def map_view(self, bounds, refresh=False):
        """Return checked outlines or background progress; never block on the city."""
        return self.parcel_views.view(bounds, refresh=refresh)

    def map_property(self, payload):
        """Resolve one exact property and its checked geometry, without replacing reports."""
        require(set(payload) == {'taxkey'}, 'Select one property parcel')
        key = normalize_taxkey(payload['taxkey'])
        path, metadata = load_snapshot('mprop', self.snapshots)
        row = find_property(path, key)
        geometry, geometry_source, geometry_error = None, None, None
        try:
            geometry, geometry_source = download_parcel(key, self.history)
            geometry = {'type':'FeatureCollection','features':[
                {'type':'Feature','geometry':f['geometry'],'properties':{'taxkey':key}} for f in geometry['features']]}
        except (OSError, ValueError, KeyError) as error: geometry_error = str(error)
        return {'taxkey':key,'address':site_address(row),'property':row,'snapshot_id':metadata['snapshot_id'],
                'retrieved_at_utc':metadata['retrieved_at_utc'],'source_modified':metadata['resource_last_modified'],
                'geometry':geometry,'geometry_source':geometry_source,'geometry_error':geometry_error,
                'history':build_history(key,self.history)}

    def map_report(self, relative):
        """Read the selected frozen comparison data for the adjacent evidence panel."""
        report, _ = read_report(self.checked_report(relative))
        return {key:report[key] for key in ('taxkey','property','sales_period','comparison_homes','comparison_review','neighborhood_history','sources')}

    def create_report(self, payload):
        """Publish a new complete report pair while retaining every earlier app report."""
        require(set(payload) == {'taxkey', 'sales_year'}, 'Select a parcel and sales year')
        require(isinstance(payload['taxkey'], str), 'Select a parcel taxkey')
        require(type(payload['sales_year']) is int and payload['sales_year'] in SUPPORTED_SALES_YEARS,
                'Select a supported sales year')
        key, year = normalize_taxkey(payload['taxkey']), payload['sales_year']
        parent = self.output / 'reports'
        parent.mkdir(parents=True, exist_ok=True)
        destination = parent / uuid.uuid4().hex
        with tempfile.TemporaryDirectory(prefix='.report-', dir=parent) as directory:
            staged = Path(directory) / 'complete'
            _, audit = build_report(key, self.snapshots, staged, self.history, sales_year=year)
            report, _ = read_report(audit)
            staged.rename(destination)
        audit = destination / audit.name
        return self.describe_report(audit, report)

    def checked_report(self, relative):
        """Accept only frozen original report pairs generated through this app."""
        path = self.file_path(relative)
        require(path.is_relative_to(self.output / 'reports') and path.suffix == '.json',
                'Select an app-generated report audit')
        read_report(path)
        return path

    def requested(self, payload):
        """Validate the optional subset's shape before the shared selection rules run."""
        requested = payload.get('comparison_taxkeys')
        require(requested is None or (isinstance(requested, list) and len(requested) <= 6
                and all(isinstance(key, str) for key in requested)), 'Select displayed comparison taxkeys')
        return requested

    def create_editor(self, payload):
        """Build the existing offline notes editor with matching frozen report context."""
        require(set(payload) <= {'report', 'comparison_taxkeys'} and 'report' in payload, 'Select a report')
        path = self.checked_report(payload['report'])
        editor = build_editor(path, self.output / 'editors', requested=self.requested(payload))
        return {'editor_url': self.url(editor)}

    def create_packet(self, payload):
        """Validate optional notes and preserve their uploaded bytes in the existing packet."""
        require(set(payload) <= {'report', 'comparison_taxkeys', 'notes_base64'} and 'report' in payload,
                'Select a report and optional notes')
        path = self.checked_report(payload['report'])
        requested = self.requested(payload)
        encoded = payload.get('notes_base64')
        raw = None
        if encoded is not None:
            require(isinstance(encoded, str) and len(encoded) <= 2796204, 'Notes must be at most 2 MiB')
            try:
                raw = base64.b64decode(encoded, validate=True)
            except (ValueError, binascii.Error) as error:
                raise ValueError('Notes file could not be decoded') from error
            require(len(raw) <= 2 * 1024 * 1024, 'Notes must be at most 2 MiB')
        self.output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.incoming-', dir=self.output) as directory:
            notes = None
            if raw is not None:
                notes = Path(directory) / 'notes.json'
                notes.write_bytes(raw)
            summary, archive = build_packet(path, self.output / 'packets', requested=requested, notes_path=notes)
        return {'packet_url': self.url(summary), 'zip_url': self.url(archive), 'notes_included': raw is not None}

    def refresh(self, payload):
        """Explicitly acquire one source, retain previous versions, and reconcile its changes."""
        require(set(payload) == {'dataset'} and isinstance(payload['dataset'], str)
                and payload['dataset'] in SOURCES, 'Choose one supported source to refresh')
        name = payload['dataset']
        try:
            _, before = load_snapshot(name, self.snapshots)
        except FileNotFoundError:
            before = None
        _, after = download(name, self.snapshots, refresh=True)
        if before is None:
            result = {'format_version':1, 'dataset':name, 'created_at_utc':datetime.now(timezone.utc).isoformat(),
                      'state':'first_snapshot', 'after':after, 'counts':None,
                      'timing_note':'First local acquisition; rows are not identified as sales that occurred today.'}
        else:
            result = compare_snapshots(name, before['snapshot_id'], after['snapshot_id'], self.snapshots)
        if name == 'conveyances':
            result['conveyance_profile'] = after['conveyance_profile']
        audit = save_changes(result, self.output/'updates')
        return {'dataset':name, 'snapshot_id':after['snapshot_id'], 'counts':result['counts'],
                'audit_url':self.url(audit), 'timing_note':result['timing_note']}

    def rates_status(self):
        """Keep a dated national benchmark distinct from missing current local quotes."""
        try:
            benchmark = load_pmms(self.rates)
            age = (datetime.now(timezone.utc).date() - datetime.fromisoformat(benchmark['as_of_date']).date()).days
            require(age >= 0, 'The national benchmark date is in the future')
            return {'state':'ready', 'benchmark':benchmark, 'days_since_publication':age, 'older_than_two_weeks':age > 14,
                    'local_quotes':'No verified current neighborhood quote feed is connected.'}
        except FileNotFoundError:
            return {'state':'missing'}
        except (OSError, ValueError, KeyError) as error:
            return {'state':'invalid', 'error':str(error)}

    def refresh_rates(self, payload):
        """Explicitly retrieve and verify the official national series, without estimating local rates."""
        require(not payload, 'The national benchmark needs no address or borrower details')
        download_pmms(self.rates, refresh=True)
        return self.rates_status()

    def prepare_context(self, payload):
        """Prepare exact archival/parcel geography, then publish a separate rebuilt report."""
        require(set(payload) == {'report'}, 'Choose the report whose map context should be prepared')
        report, _ = read_report(self.checked_report(payload['report']))
        year = report['sales_period']['reporting_year']
        expected = report['comparison_homes']['inputs']
        for name, field in (('mprop','mprop_csv_sha256'), (f'sales_{year}','sales_csv_sha256')):
            _, metadata = load_snapshot(name, self.snapshots)
            require(metadata['csv_sha256'] == expected[field], 'Source data changed; build a new report before preparing its map context')
        download_archive(self.history)
        prepare_locations(report['comparison_homes'], self.history)
        for name, field in (('mprop','mprop_csv_sha256'), (f'sales_{year}','sales_csv_sha256')):
            _, metadata = load_snapshot(name, self.snapshots)
            require(metadata['csv_sha256'] == expected[field], 'Source data changed during preparation; build a new report')
        return self.create_report({'taxkey':report['taxkey'], 'sales_year':year})

    def describe_report(self, path, report):
        """Return the same frozen context for a newly built or reopened report."""
        return {'report':path.relative_to(self.reports).as_posix(), 'report_url':self.url(path.with_suffix('.html')),
                'audit_url':self.url(path), 'subject_taxkey':report['taxkey'],
                'sales_year':report['sales_period']['reporting_year'], 'address':site_address(report['property']),
                'generated_at_utc':report['generated_at_utc']}

    def library(self):
        """Offer the ten most recent checked app reports without changing their sources."""
        parent = self.output/'reports'
        candidates = []
        if parent.is_dir():
            for folder in parent.iterdir():
                if folder.is_dir() and not folder.is_symlink() and not folder.name.startswith('.'):
                    candidates.extend(path for path in folder.glob('property_*.json') if not path.is_symlink())
        candidates.sort(key=lambda path:path.stat().st_mtime_ns, reverse=True)
        reports, unavailable = [], 0
        for path in candidates[:10]:
            try:
                report, _ = read_report(self.checked_report(path.relative_to(self.reports).as_posix()))
                reports.append(self.describe_report(path, report))
            except (OSError, ValueError):
                unavailable += 1
        return {'reports':reports, 'unavailable':unavailable}

    def local_rates_status(self):
        """Expose only verified historical aggregates with their fixed year/product context."""
        try:
            summary=load_local_rates(self.hmda_file,self.local_rates)
            result={'state':'ready','summary':summary}
            audit=self.output/'historical_rates'/summary['snapshot_id']/'summary.json'
            if (audit.is_file() and not audit.is_symlink() and audit.resolve().is_relative_to(self.output)
                    and audit.read_bytes() == (self.local_rates/summary['snapshot_id']/'summary.json').read_bytes()):
                result['audit_url']=self.url(audit)
            return result
        except FileNotFoundError:
            return {'state':'missing','input_available':self.hmda_file.is_file()}
        except (OSError,ValueError,KeyError) as error:
            return {'state':'invalid','error':str(error)}

    def build_historical_rates(self, payload):
        """Prepare the fixed 2024 local summary from existing raw data, without a publisher request."""
        require(not payload, 'The historical summary uses its fixed 2024 product definition')
        require(self.hmda_file.is_file(), 'Save the 2024 Milwaukee HMDA CSV as data/raw/hmda_2024_milwaukee.csv first; see the data setup guide')
        summary=build_local_rates(self.hmda_file,self.local_rates)
        raw=(self.local_rates/summary['snapshot_id']/'summary.json').read_bytes()
        parent=self.output/'historical_rates';parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.local-rate-export-',dir=parent) as directory:
            staged=Path(directory)/summary['snapshot_id'];staged.mkdir()
            (staged/'summary.json').write_bytes(raw)
            require((staged/'summary.json').read_bytes()==raw,'Historical summary copy did not reconcile')
            staged.rename(parent/summary['snapshot_id'])
        return self.local_rates_status()
