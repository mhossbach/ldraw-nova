"""Vehicle detail catalogue access."""
from .details import palettes

DETAILS = {}


def vehicle_colours(palette):
    available=palettes()
    if palette not in available or available[palette].get('family')!='vehicle':
        raise ValueError('Choose a vehicle palette: '+', '.join(k for k,v in available.items() if v.get('family')=='vehicle'))
    return available[palette]['roles']


def detail_module(name, palette=None):
    raise ValueError(f'No bundled vehicle detail: {name}')


def detail_plan(name, palette=None):
    return detail_module(name, palette).plan()
