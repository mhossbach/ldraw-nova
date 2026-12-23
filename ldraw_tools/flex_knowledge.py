"""LSynth method families and technical properties from installed definitions."""
from __future__ import annotations

from dataclasses import asdict

from .flex import LINK_TYPES, availability, engine

FAMILIES = {}


def family(name):
    n = name.upper()
    if n == 'BRICK_ARC': return 'brick_arc'
    if n.startswith('MINIFIG_CHAIN'): return 'minifig_chain'
    if n.startswith('STRING'): return 'string'
    if n.startswith('ELECTRIC'): return 'electrical'
    if n.startswith('FIBER'): return 'optical'
    if 'PNEUMATIC' in n: return 'pneumatic'
    if n in {'FLEXIBLE_AXLE', 'FLEX_CABLE', 'FLEX_SYSTEM_HOSE'} or n.startswith(('TECHNIC_AXLE', 'TECHNIC_FLEX-')):
        return 'flex_system'
    if n.startswith('HOSE_') or n in {'RIGID_HOSE', 'RUBBER_HOSE', 'RIBBED_HOSE', 'TECHNIC_RIBBED_HOSE'}:
        return 'segmented_hose'
    if n in LINK_TYPES: return 'linked_track'
    if n in {'RUBBER_BAND', 'RUBBER_BELT', 'TECHNIC_TREAD', 'RUBBER_TREAD', 'TECHNIC_TREAD_CRAWLER'}: return 'belt'
    raise ValueError(f'Unknown synthesis method family: {name}')


def resolve(token, cfg=None):
    cfg = cfg if cfg is not None else engine()[0]
    product = next((p for p in cfg.products if token.casefold() in {p.name.casefold(), p.nickname.casefold()}), None)
    method = product.method if product else token
    h, b = cfg.hose_type(method), cfg.band_type(method)
    if h is None and b is None:
        raise ValueError(f'Unknown exact synthesis type or product {token!r}; run flex types')
    return cfg, h if h is not None else b, 'hose' if h is not None else 'band'


def guide(token=None):
    cfg, _, _ = engine()
    if token is None:
        return dict(engine=availability(), families=FAMILIES,
                    methods=[dict(name=t.type, family=family(t.type), kind=k) for k, ts in
                             [('hose', cfg.hose_types), ('band', cfg.band_types)] for t in ts],
                    workflow=['flex guide TYPE', 'author visible constraints',
                              'declare the source in plan assets, or flex build SOURCE',
                              'review the asset in its assembly and open the images'])
    cfg, t, kind = resolve(token)
    data = dict(engine=availability(), requested=token, method=t.type, kind=kind,
                family=family(t.type), definition=asdict(t), purpose=None, design=[], inspect=[], example=None,
                fill=('stretch' if t.fill == -1 else 'fixed_segments' if t.fill == 0 else
                      'fixed3' if t.fill == -2 else f'fixed_count:{t.fill}'),
                representation='links' if t.type in LINK_TYPES else 'posed_part',
                physical_validity='not_proven',
                limits=['Definition numbers control geometry, not material physics.',
                        'No general route planning, collision avoidance or motion simulation is supplied.'])
    data['constraints'] = ([c.type for c in cfg.hose_constraints] if kind == 'hose'
                           else [asdict(c) for c in cfg.band_constraints])
    if t.type == 'BRICK_ARC':
        data['limits'].append('Installed 3.1.0 emitted reflected brick placements in the straight fixture; the adapter correctly rejects them. These placements are not supported.')
    return data
