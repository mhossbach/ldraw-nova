"""Measured wheel interfaces and vehicle catalogue access."""
from .common import jsonable


WHEEL_PACKS = {
    'classic': dict(holder='4600', rim='4624', tyre='3641', radius=18.0,
                    rim_x=30.0, tyre_x=30.0, holder_stud_y=0.0,
                    tyre_offset=0.0, source='4624c01.dat',
                    description='Wheel-pin holder, rim and tyre.'),
    'touring': dict(holder='6157', rim='6014b', tyre='6015', radius=25.0,
                    rim_x=40.0, tyre_x=46.0, holder_stud_y=8.0,
                    tyre_offset=-6.0, source='6014bc01.dat',
                    description='Extended wheel-pin holder, rim and tyre.'),
}

DESIGNS = {}


def wheel_report(parts, name=None):
    if name is not None and name not in WHEEL_PACKS:
        raise ValueError('Unknown wheel pack; use vehicle wheels')
    result = {}
    for key, pack in WHEEL_PACKS.items():
        if name and key != name:
            continue
        measured = {}
        for role in ('holder', 'rim', 'tyre'):
            code = pack[role]
            geometry = parts.geometry(code)
            if not geometry.complete:
                raise ValueError(f'Incomplete wheel geometry: {code}')
            measured[role] = dict(ref=code+'.dat', description=parts.by_code[code],
                                  bounds=jsonable(geometry.bounds))
        result[key] = dict(**pack, measured=measured,
                           track_ldu=2*pack['tyre_x'],
                           holder_at=[0, -pack['radius']-5, 0],
                           deck_top_y=-pack['radius']-13+pack['holder_stud_y'],
                           note='Rim/tyre transform comes from the named official shortcut. '
                                'Holder pins run along X at local Y=5. Separate BOM leaves; '
                                'inspect connector coverage and rolling clearance after assembly.')
    return result


def vehicle_plan(name, palette=None):
    raise ValueError(f'No bundled vehicle plan: {name}')


def design_brief(name, palette=None):
    raise ValueError(f'No bundled vehicle brief: {name}')
