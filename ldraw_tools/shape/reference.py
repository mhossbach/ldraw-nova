"""Read a local reference and explicit registration. Never auto-fit to an assembly."""
import hashlib
import io
import json
from pathlib import Path

import jsonschema
import numpy as np

from ..common import DATA
from .core import Scene, finite
from .sampling import Orthographic


def registration(matrix):
    tx = finite(matrix, 'source_to_ldu')
    if tx.shape != (4, 4) or not np.array_equal(tx[3], [0, 0, 0, 1]):
        raise ValueError('source_to_ldu must be affine with final row [0,0,0,1]')
    scales = np.linalg.svd(tx[:3, :3], compute_uv=False)
    if scales[-1] <= 0 or not np.allclose(scales, scales[0], atol=0, rtol=1e-9):
        raise ValueError('Registration must use a uniform nonzero scale and orthogonal axes')
    return tx


def sampler(view):
    if view['kind'] != 'orthographic':
        raise ValueError(f'Unsupported sampler: {view["kind"]}')
    return Orthographic(**{k: v for k, v in view.items() if k not in ('name', 'kind')})


def load_reference(path):
    path = Path(path)
    spec_bytes = path.read_bytes()
    spec = json.loads(spec_bytes.decode('utf-8-sig'))
    try:
        jsonschema.validate(spec, json.loads((DATA / 'shape.schema.json').read_text(encoding='utf-8')))
    except jsonschema.ValidationError as exc:
        raise ValueError(f'Reference spec {exc.json_path}: {exc.message}') from exc
    tx = registration(spec['source_to_ldu'])
    views = {}
    for view in spec['views']:
        if view['name'] in views:
            raise ValueError(f'Duplicate view name: {view["name"]}')
        views[view['name']] = sampler(view)
    file = path.parent / spec['mesh']
    fmt = file.suffix.lower().lstrip('.')
    if fmt not in ('obj', 'ply', 'stl'):
        raise ValueError('Reference must be one local OBJ, STL or PLY triangle mesh')
    try:
        import trimesh
    except ImportError as exc:
        raise ValueError('Reference import needs trimesh; install the shape or shape-oracle extra') from exc
    if file.stat().st_size > 256*1024*1024:
        raise ValueError('Reference mesh exceeds 256 MiB; simplify or crop the source first')
    raw = file.read_bytes()
    try:
        model = trimesh.load(io.BytesIO(raw), file_type=fmt, process=False, skip_materials=True)
    except (ValueError, IndexError, TypeError, KeyError, OSError) as exc:
        raise ValueError(f'Invalid {fmt} mesh {file.name}: {exc}') from exc
    if not isinstance(model, trimesh.Trimesh) or not len(model.faces):
        raise ValueError('Expected a single nonempty mesh, not a scene or point cloud')
    if len(model.faces) > 4_000_000 or model.faces.min() < 0 or model.faces.max() >= len(model.vertices):
        raise ValueError('Invalid face indices or reference exceeds four million triangles')
    scene = Scene.single(model.triangles @ tx[:3, :3].T + tx[:3, 3])
    info = dict(spec=spec, spec_sha256=hashlib.sha256(spec_bytes).hexdigest(),
                mesh_sha256=hashlib.sha256(raw).hexdigest(), triangles=len(model.faces))
    return scene, views, info
