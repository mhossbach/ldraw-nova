"""Nova side of the measurement boundary: produce geometry and its source map together."""
import hashlib
from pathlib import Path

import numpy as np
from ldraw import Piece
from ldraw.part import parse_ldraw_line
from ldraw.lines import Triangle, Quadrilateral

from ..builder import build_plan, load_plan
from ..common import jsonable, normalized
from ..connectivity import placement_path
from ..document import parse_source, physical_context
from .core import Instance, Scene, nondegenerate

MAX_INSTANCES = 100_000
MAX_CACHED_FACES = 4_000_000


def geometry_lines(lines):
    """Select TEXMAP primary geometry, retaining line numbers for MPD provenance.

    A wrapped record inside START/NEXT is geometry; the same prefix in an
    embedded !DATA block is image data. Never emit both primary and fallback.
    """
    mode = None
    for line in lines:
        fields = line.split(None, 2)
        if fields[:2] == ['0', '!TEXMAP']:
            mode = fields[2].split()[0] if len(fields) == 3 else None
            yield '0'
            continue
        if fields[:2] in (['0', 'FILE'], ['0', 'NOFILE'], ['0', '!DATA']):
            mode = None
        if mode == 'FALLBACK':
            yield '0'
            continue
        if mode in ('START', 'NEXT'):
            if fields[:2] == ['0', '!:'] and len(fields) == 3:
                line = fields[2]
            if mode == 'NEXT' and line.lstrip()[:1] in ('1', '2', '3', '4', '5'):
                mode = None
        yield line.rstrip('\r\n')


class Facets:
    """Cache scoped to one document overlay; child primitives have no independent owner."""
    def __init__(self, parts):
        self.parts, self.cache, self.faces = parts, {}, 0

    def local(self, ref, stack=()):
        key = normalized(ref).removesuffix('.dat')
        if key in self.cache:
            return self.cache[key]
        if key in stack or len(stack) >= 128:
            raise ValueError(f'Cycle or excessive depth in part geometry: {stack} -> {key}')
        part = self.parts.part(code=key)
        chunks = []
        for obj in map(parse_ldraw_line, geometry_lines(part.lines)):
            if isinstance(obj, (Triangle, Quadrilateral)):
                pts = np.array([jsonable(p) for p in obj.points], dtype=float)
                chunk = pts[None] if len(pts) == 3 else pts[[[0, 1, 2], [0, 2, 3]]]
            elif isinstance(obj, Piece):
                child = self.local(obj.part, (*stack, key))
                chunk = child
            else:
                continue  # lines, conditional line control points, headers
            self.faces += len(chunk)
            if self.faces > MAX_CACHED_FACES:
                raise ValueError('Part facet expansion budget exceeded')
            if isinstance(obj, Piece):
                chunk = chunk @ np.asarray(obj.matrix.rows).T + jsonable(obj.position)
            chunks.append(chunk)
        self.cache[key] = nondegenerate(np.concatenate(chunks)) if chunks else np.empty((0, 3, 3))
        return self.cache[key]


def extract(model, parts, source_map=None):
    physical, overlay = physical_context(model, parts)
    for section in [physical, *physical.submodels.values()]:
        if any(isinstance(obj, (Triangle, Quadrilateral)) for obj in section.objects):
            raise ValueError(f'{section.name}: raw assembly faces have no physical owner')
    facets = Facets(overlay)
    meshes, instances, records, keys, paths, digests = [], [], [], {}, {}, []
    for i, occ in enumerate(physical.iter_occurrences(include_steps=True)):
        if i >= MAX_INSTANCES:
            raise ValueError('Shape instance budget exceeded')
        key = normalized(occ.reference)
        if not key.endswith('.dat'):
            raise ValueError(f'Unresolved physical reference: {key}')
        if key not in keys:
            tri = facets.local(key)
            if not len(tri):
                raise ValueError(f'No facets in physical part {key}')
            keys[key] = len(meshes)
            meshes.append(tri)
            digests.append(hashlib.sha256(tri.astype('<f8', copy=False).tobytes()).hexdigest())
        position, matrix = jsonable(occ.position), jsonable(occ.matrix)
        instances.append(Instance(keys[key], matrix, position))
        row = dict(index=i, part=occ.reference, section=occ.source_model.name, line_number=occ.source_line,
                   placement_path=placement_path(occ, paths), position=position, matrix=matrix,
                   local_mesh_sha256=digests[keys[key]])
        if source_map is not None:
            src = source_map[i]
            if not (src['index'] == i and src['part'] == occ.reference and np.array_equal(src['matrix'], matrix)
                    and np.array_equal(src['position'], position)):
                raise ValueError('Physical occurrence and plan source map disagree')
            row.update(plan_path=src['path'], authored=src['authored'], sources=src['sources'])
        records.append(row)
    return Scene(meshes, instances), records


def model_scene(source, parts):
    path = Path(source)
    raw = path.read_bytes()
    source_hash = hashlib.sha256(raw).hexdigest()
    source_map = None
    if path.suffix.lower() == '.json':
        context = {}
        text, model, diagnostics = build_plan(load_plan(path), parts, context=context, instance_limit=MAX_INSTANCES)
        errors = [d['message'] for d in diagnostics if d['severity'] == 'error']
        if model is None or errors:
            raise ValueError('Cannot measure plan: ' + '; '.join(errors[:3]))
        source_map = context['identity'].map(model, parts, instance_limit=MAX_INSTANCES)
        raw = text.encode('utf-8')
    elif path.suffix.lower() in ('.ldr', '.mpd'):
        geometry = raw
        if b'!TEXMAP' in raw:
            geometry = '\n'.join(geometry_lines(raw.decode('utf-8-sig').splitlines())).encode()
        model = parse_source(path, raw=geometry)
    else:
        raise ValueError('Expected an MPD/LDR assembly or JSON construction plan')
    scene, records = extract(model, parts, source_map)
    return scene, records, dict(source=path.name, source_sha256=source_hash, model_sha256=hashlib.sha256(raw).hexdigest())
