"""Stream a completed public DOR monthly XML file into an owner-free Milwaukee selection."""

import argparse
import codecs
import hashlib
import os
import re
import stat
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

from defusedxml.ElementTree import iterparse
from defusedxml.common import DefusedXmlException

from hmda import check_output_paths
from import_retr import DEFAULT_RETR, NAMESPACE, parse_export, save_import


SOURCE_URL = 'https://tap.revenue.wi.gov/RETRHistoric'
MAX_MONTH_BYTES = 128*1024*1024
MAX_RETURN_BYTES = 2*1024*1024
MAX_RETURNS = 200000
MAX_ELEMENTS = 5000000
MAX_SELECTED = 10000
SCOPE_NOTE = ('Milwaukee City selection from an observed statewide monthly public XML file. '
              'Recording month is checked; source completeness and amendment order are not certified. '
              'Prices remain whole-return amounts with all parcels, not verified market values or a live feed.')


def recording_month(value, cutoff):
    """Accept one explicit completed YYYYMM month, keeping it distinct from conveyance dates."""
    if not isinstance(value,str) or not re.fullmatch(r'[1-9][0-9]{3}(?:0[1-9]|1[0-2])',value):
        raise ValueError('Use one recording month as YYYYMM, for example 202611')
    month = date(int(value[:4]),int(value[4:]),1)
    if month >= cutoff.replace(day=1):
        raise ValueError('Choose a completed recording month, not the current or a future month')
    return month.strftime('%Y-%m')


class BoundedReader:
    """Hash the exact stream, check UTF-8 and bound both file and in-progress return reads."""

    def __init__(self, file):
        self.file,self.size,self.return_start,self.complete = file,0,None,False
        self.digest = hashlib.sha256()
        self.decoder = codecs.getincrementaldecoder('utf-8-sig')()

    def read(self, size=-1):
        data = self.file.read(min(size,16384) if size >= 0 else 16384)
        self.size += len(data)
        if self.size > MAX_MONTH_BYTES:
            raise ValueError('Monthly XML exceeds the 128 MiB file limit')
        if self.return_start is not None and self.size-self.return_start > MAX_RETURN_BYTES:
            raise ValueError('A monthly return exceeds the 2 MiB streaming limit')
        try:
            self.decoder.decode(data,final=not data)
        except UnicodeError as error:
            raise ValueError('Monthly XML must use valid UTF-8') from error
        if b'\x00' in data:
            raise ValueError('Monthly XML must use UTF-8 without null bytes')
        self.digest.update(data)
        if not data:self.complete=True
        return data


def read_monthly(source, month, cutoff):
    """Validate the complete bounded file and retain whole returns containing a city parcel."""
    expected_month = recording_month(month,cutoff)
    info = source.lstat()
    if source.suffix.lower() != '.xml' or not stat.S_ISREG(info.st_mode):
        raise ValueError('Use a completed regular .xml file; partial downloads and links are not inputs')
    identity = lambda value:(value.st_dev,value.st_ino,value.st_size,value.st_mtime_ns)
    before = identity(info)
    if not 0 < info.st_size <= MAX_MONTH_BYTES:
        raise ValueError('Use a nonempty monthly XML file of at most 128 MiB')
    root,depth,elements = None,0,0
    counts,seen,records = Counter(),set(),[]
    with source.open('rb') as file:
        if identity(os.fstat(file.fileno())) != before:
            raise ValueError('Monthly XML changed before reading')
        reader = BoundedReader(file)
        try:
            for event,item in iterparse(reader,events=('start','end'),forbid_dtd=True,
                                       forbid_entities=True,forbid_external=True):
                if event == 'start':
                    depth += 1; elements += 1
                    if depth > 64 or elements > MAX_ELEMENTS:
                        raise ValueError('Monthly XML exceeds the depth or element limit')
                    if depth == 1:
                        root = item
                        if item.tag != '{'+NAMESPACE+'}Returns':
                            raise ValueError('Unsupported monthly XML root or namespace')
                    elif depth == 2:
                        if item.tag != '{'+NAMESPACE+'}Return':
                            raise ValueError('Unsupported monthly XML row')
                        reader.return_start = reader.size
                    continue
                if depth == 2:
                    counts['statewide_returns'] += 1
                    if counts['statewide_returns'] > MAX_RETURNS:
                        raise ValueError('Monthly XML exceeds the 200,000-return limit')
                    wrapper = ET.Element('{'+NAMESPACE+'}Returns');wrapper.append(item)
                    row = parse_export(ET.tostring(wrapper,encoding='utf-8'),cutoff)[0]
                    reference = row['county_code'],row['document_number']
                    if reference in seen:
                        raise ValueError('Repeated county/document reference in monthly file; review source versions')
                    seen.add(reference)
                    recorded = row['recorded_date']
                    if recorded['state'] != 'accepted' or recorded['value'][:7] != expected_month:
                        raise ValueError('A recording date does not match the requested completed month')
                    if row['county_code'] == '40':counts['county_40_returns'] += 1
                    if any(p['in_city_scope'] for p in row['parcels']):
                        records.append(row)
                        if len(records) > MAX_SELECTED:
                            raise ValueError('Monthly city selection exceeds 10,000 returns')
                    else:counts['excluded_without_city_parcel'] += 1
                    root.remove(item);item.clear();reader.return_start=None
                depth -= 1
        except (ET.ParseError,DefusedXmlException) as error:
            raise ValueError('Use valid public monthly XML without DTDs, entities or external references') from error
        if not reader.complete or not counts['statewide_returns'] or depth != 0:
            raise ValueError('Monthly XML is incomplete or contains no returns')
        if (identity(os.fstat(file.fileno())) != before or identity(source.lstat()) != before
                or reader.size != before[2]):
            raise ValueError('Monthly XML changed while reading; no selection was published')
    audit = {name:counts[name] for name in ('statewide_returns','county_40_returns','excluded_without_city_parcel')}
    audit.update({'recording_month':expected_month,'city_returns':len(records),
                  'recording_month_checked_for_every_return':True,
                  'coverage_note':'Counts describe this observed file, not independently certified source completeness.'})
    return records,reader.digest.hexdigest(),reader.size,audit


def import_monthly(source, month, root=DEFAULT_RETR, now=None):
    """Publish selected JSON only after a complete read, stable identity and all source checks."""
    now = now or datetime.now(timezone.utc)
    if now.utcoffset() is None:raise ValueError('Use a timezone-aware import time')
    now = now.astimezone(timezone.utc)
    check_output_paths([source],[root/'latest.json'])
    records,digest,size,audit = read_monthly(source,month,now.date())
    key = now.strftime('%Y%m%dT%H%M%S%fZ')
    prices = Counter(row['sale_price']['state'] for row in records)
    snapshot = {'format_version':1,'dataset':'wi_public_retr_xml_v1','snapshot_id':key,
        'imported_at_utc':now.isoformat(),'cutoff_date':now.date().isoformat(),
        'source_url':SOURCE_URL,'source_xml_sha256':digest,'source_size_bytes':size,
        'declared_selection':f'Statewide public monthly file; checked recording month {audit["recording_month"]}; retain whole returns with a Milwaukee City parcel.',
        'return_count':len(records),'parcel_count':sum(len(row['parcels']) for row in records),
        'price_states':{state:prices[state] for state in ('positive','zero','missing','invalid')},
        'date_states':{name:dict(Counter(row[name]['state'] for row in records))
                       for name in ('recorded_date','conveyance_date')},
        'scope_note':SCOPE_NOTE,'monthly_source_audit':audit,
        'provenance_note':'Original statewide XML is not copied. Selected JSON omits party, mailing, agent and financing fields. Import time is not download or source publication time.',
        'identity_note':'County/document references group observations, not authenticated amendment versions. An absent group does not establish a removal.',
        'records':records}
    return save_import(snapshot,root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True,help='Completed public historical XML, not CSV or a partial download')
    parser.add_argument('--month',required=True,help='Expected recording month in YYYYMM form')
    parser.add_argument('--output-dir',type=Path,default=DEFAULT_RETR)
    args = parser.parse_args()
    try:
        path,snapshot = import_monthly(args.input,args.month,args.output_dir)
        print(f'Imported {snapshot["return_count"]} city returns from {snapshot["monthly_source_audit"]["statewide_returns"]} observed statewide returns: {path}')
    except (OSError,ValueError) as error:
        parser.exit(1,f'Could not import monthly state prices: {error}\n')


if __name__ == '__main__':main()
