"""Design catalogue access and named colour resolution."""
import json

from .common import DATA, jsonable
from .catalog import resolve_colour

RECIPES = {}


def palettes():
    return json.loads((DATA/'design-palettes.json').read_text())


def palette_report(parts, name=None):
    values=palettes()
    if name and name not in values:raise ValueError(f'Unknown palette {name}; use design palettes')
    return {key:{**value,'resolved':{role:jsonable(parts.colours_by_code[resolve_colour(symbol,parts)]) for role,symbol in value['roles'].items()}}
            for key,value in values.items() if not name or key==name}


def detail_section(name, palette=None):
    raise ValueError(f'No bundled design detail: {name}')


def detail_plan(name, palette=None):
    return dict(version=1, author='ldraw-nova', sections=[detail_section(name, palette)])
