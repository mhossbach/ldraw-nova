"""Export registered spacecraft studies without a bundled design catalogue."""
from copy import deepcopy
from pathlib import Path

from .common import ROOT
from .knowledge import resolve, require_exportable
from .manuals import export_manual


ARCHETYPES = {}


def default_reference():
    return None


def design_brief(archetype):
    if archetype not in ARCHETYPES:
        raise ValueError(f'No bundled spacecraft brief: {archetype}')
    return deepcopy(ARCHETYPES[archetype])


def export_spaceship(key, outdir, *, force=False):
    row = require_exportable(resolve(key, family='spaceship', root=ROOT))
    report = export_manual(Path(row['guide']).parent, outdir, force=force)
    return dict(report, title=row['title'])
