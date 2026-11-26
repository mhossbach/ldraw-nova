"""Nova side of the measurement boundary: produce geometry and its source map together."""
import hashlib
from pathlib import Path

import numpy as np
from ldraw import Parts, Piece
from ldraw.lines import Triangle, Quadrilateral

from ..builder import build_plan, load_plan
from ..common import get_parts, jsonable, normalized, shadow_paths
from ..connectivity import placement_path
from ..document import parse_source, physical_context
from .core import Instance, Scene

MAX_INSTANCES = 100_000
MAX_CACHED_FACES = 4_000_000


def library_parts(root, shadows):
    # An indexed library is already usable read-only, including on Windows without symlink rights.
    index = root / 'parts.lst'
    if not index.is_file():
        try:
            return get_parts(root, shadows=shadows)
        except OSError as exc:
            if getattr(exc, 'winerror', None) == 1314:
                raise ValueError('Windows denied library-cache symlinks. Use an indexed library '
                                 '(parts.lst alongside parts/ and p/) or enable symlinks.') from exc
            raise
    parts = Parts(index)
    for source in shadow_paths(shadows):
        parts.add_connection_shadow(source)
    return parts


def _check_records(lines, label):
    for line in lines:
        if line.split(maxsplit=2)[:2] in (['0', '!TEXMAP'], ['0', '!DATA'], ['0', '!:']):
            raise ValueError(f'{label}: conditional/texture geometry is not supported by shape')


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
        _check_records(part.lines, ref)
        chunks = []
        for obj in part.objects:
            if isinstance(obj, (Triangle, Quadrilateral)):
                pts = np.array([jsonable(p) for p in obj.points], dtype=float)
                chunk = pts[None] if len(pts) == 3 else pts[[[0, 1, 2], [0, 2, 3]]]
            elif isinstance(obj, Piece):
                child = self.local(obj.part, (*stack, key))
                if self.faces + len(child) > MAX_CACHED_FACES:
                    raise ValueError('Part facet expansion budget exceeded')
                chunk = child @ np.asarray(obj.matrix.rows).T + jsonable(obj.position)
            else:
                continue  # lines, conditional line control points, headers
            self.faces += len(chunk)
            if self.faces > MAX_CACHED_FACES:
                raise ValueError('Part facet expansion budget exceeded')
            chunks.append(chunk)
        self.cache[key] = np.concatenate(chunks) if chunks else np.empty((0, 3, 3))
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
        model = parse_source(path, raw=raw)
    else:
        raise ValueError('Expected an MPD/LDR assembly or JSON construction plan')
    _check_records(raw.decode('utf-8-sig').splitlines(), path.name)
    scene, records = extract(model, parts, source_map)
    return scene, records, dict(source=path.name, source_sha256=source_hash, model_sha256=hashlib.sha256(raw).hexdigest())
