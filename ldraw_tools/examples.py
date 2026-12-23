"""Compatibility projection of explicitly registered knowledge examples."""
from .common import ROOT
from .knowledge import examples, search


def families():
    return sorted({family for row in examples(ROOT) for family in row['families']})


def search_examples(query='', *, limit=5, scale=None, details=False, family=None, scope='default', diversify=None):
    # These two specialist list commands remain valid when they have no records.
    if family is not None and family not in {'spaceship', 'mechanism'} and family not in families():
        raise ValueError(f'Unknown example family: {family}')
    result = search(query, limit=limit, scope=scope, family=family, scale=scale,
                    only_examples=True, details=True if details else (False if family and family != 'spaceship' else None),
                    root=ROOT, diversify=diversify)
    for row in result['results']:
        candidates = [a for a in row['aliases'] if not family or a.startswith(family + ':')]
        row['key'] = candidates[0].split(':', 1)[1] if candidates else row['id']
        row['lesson'] = row['excerpt']
        row['use'] = 'inspiration' if row['scope'] == 'inspiration' else 'scoped-study'
    return result
