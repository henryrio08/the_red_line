"""Owner-free labels and conservative text matching for property discovery."""
import copy
import csv
import re
from collections import OrderedDict
from threading import Lock

from hmda import file_sha256
from property_sources import normalize_taxkey, site_address

ADDRESS_WORDS = {
    'NORTH':'N', 'SOUTH':'S', 'EAST':'E', 'WEST':'W',
    'NORTHEAST':'NE', 'NORTHWEST':'NW', 'SOUTHEAST':'SE', 'SOUTHWEST':'SW',
    'AVENUE':'AV', 'AVE':'AV', 'STREET':'ST', 'ROAD':'RD', 'DRIVE':'DR',
    'BOULEVARD':'BL', 'BLVD':'BL', 'COURT':'CT', 'PLACE':'PL',
    'LANE':'LA', 'LN':'LA', 'PARKWAY':'PK', 'PKWY':'PK',
}


def address_tokens(value):
    """Normalize common written forms for matching; retain original displayed records."""
    return [ADDRESS_WORDS.get(word,word) for word in re.findall(r'[^\W_]+',value.upper())]


def address_matches(tokens, address):
    """Match ordered word prefixes, allowing omitted direction/suffix words."""
    words = iter(address_tokens(address))
    return all(any(word.startswith(token) for word in words) for token in tokens)


def parcel_keys(values):
    """Bound one unique batch of canonical identifiers, preserving leading zeroes."""
    if not isinstance(values,(list,tuple)) or len(values)>500:
        raise ValueError('Request at most 500 parcel identifiers')
    keys = [normalize_taxkey(value) for value in values]
    if len(set(keys)) != len(keys): raise ValueError('Request each parcel identifier once')
    return keys


def read_labels(path, keys):
    """Read selected public address fields only; keep missing/duplicate records explicit."""
    labels = {key:{'taxkey':key,'address':'','assessment_year':None,'record_state':'missing','record_count':0} for key in keys}
    with path.open(encoding='utf-8',newline='') as stream:
        for row in csv.DictReader(stream):
            key = row['TAXKEY']
            if key not in labels: continue
            previous = labels[key]
            count = previous['record_count']+1
            labels[key] = {'taxkey':key,'address':site_address(row) or '' if count==1 else '',
                           'assessment_year':row['YR_ASSMT'] or None if count==1 else None,
                           'record_state':'found' if count==1 else 'ambiguous','record_count':count}
    return labels


class PropertyLabelCache:
    """Keep at most 2,000 labels from one verified immutable source, never owner fields."""
    def __init__(self):
        self.lock = Lock()
        self.source = None
        self.cache = OrderedDict()

    def labels(self, path, metadata, values):
        keys = parcel_keys(values)
        source = (str(path.resolve()),metadata['csv_sha256'])
        with self.lock:
            working = OrderedDict(self.cache) if self.source==source else OrderedDict()
            missing = [key for key in keys if key not in working]
            if missing:
                additions = read_labels(path,missing)
                if file_sha256(path) != metadata['csv_sha256']:
                    raise ValueError('Property source changed while labels were read; try again')
                working.update(additions)
            result = []
            for key in keys:
                result.append(copy.deepcopy(working[key])); working.move_to_end(key)
            while len(working)>2000: working.popitem(last=False)
            self.source, self.cache = source, working
            return result
