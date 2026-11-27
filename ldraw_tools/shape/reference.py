"""Read a local reference and explicit registration. Never auto-fit to an assembly."""
import hashlib
import io
import json
from pathlib import Path

import jsonschema
import numpy as np

from ..common import DATA
from .core import Scene, finite, mesh
from .sampling import Orthographic


def registration(matrix):
    tx = finite(matrix, 'source_to_ldu')
    if tx.shape != (4, 4) or not np.array_equal(tx[3], [0, 0, 0, 1]):
        raise ValueError('source_to_ldu must be affine with final row [0,0,0,1]')
    u, scales, vt = np.linalg.svd(tx[:3, :3])
    if scales[-1] <= 0 or not np.allclose(scales, scales.mean(), atol=0, rtol=2e-6):
        raise ValueError('Registration must use a uniform nonzero scale and orthogonal axes (keep at least six decimal places before scaling unit vectors)')
    tx = tx.copy()
    tx[:3, :3] = scales.mean() * (u @ vt)
    return tx


def sampler(view):
    if view['kind'] != 'orthographic':
        raise ValueError(f'Unsupported sampler: {view["kind"]}')
    return Orthographic(**{k: v for k, v in view.items() if k not in ('name', 'kind')})


def load_reference(path, *, model_bounds=None):
    path = Path(path)
    spec_bytes = path.read_bytes()
    spec = json.loads(spec_bytes.decode('utf-8-sig'))
    try:
        jsonschema.validate(spec, json.loads((DATA / 'shape.schema.json').read_text(encoding='utf-8')))
    except jsonschema.ValidationError as exc:
        raise ValueError(f'Reference spec {exc.json_path}: {exc.message}') from exc
    tx = registration(spec['source_to_ldu'])
    requested = spec.get('views', ['top', 'front', 'right', 'iso'])
    names = [v if isinstance(v, str) else v['name'] for v in requested]
    if len(set(names)) != len(names):
        raise ValueError('Duplicate view name')
    file = path.parent / spec['mesh']
    fmt = file.suffix.lower().lstrip('.')
    if fmt not in ('obj', 'ply', 'stl'):
        raise ValueError('Reference must be one local OBJ, STL or PLY triangle mesh')
    try:
        import trimesh
    except ImportError as exc:
        raise ValueError('Reference import needs trimesh; install the shape extra') from exc
    if file.stat().st_size > 256*1024*1024:
        raise ValueError('Reference mesh exceeds 256 MiB; simplify or crop the source first')
    raw = file.read_bytes()
    try:
        model = trimesh.load_mesh(io.BytesIO(raw), file_type=fmt, process=False, skip_materials=True)
    except (ValueError, IndexError, TypeError, KeyError, OSError) as exc:
        raise ValueError(f'Invalid {fmt} mesh {file.name}: {exc}') from exc
    if not isinstance(model, trimesh.Trimesh) or not len(model.faces):
        raise ValueError('Expected a reference with triangle faces')
    if len(model.faces) > 4_000_000 or model.faces.min() < 0 or model.faces.max() >= len(model.vertices):
        raise ValueError('Invalid face indices or reference exceeds four million triangles')
    # Remove collinear source vertices before rotation/translation introduces
    # roundoff into their zero cross product (and before float32 BVH upload).
    triangles = mesh(model.triangles)
    scene = Scene.single(triangles @ tx[:3, :3].T + tx[:3, 3])
    bounds = scene.bounds()
    views = {name: Orthographic.fitted(view, bounds, model_bounds) if isinstance(view, str) else sampler(view)
             for name, view in zip(names, requested)}
    info = dict(spec=spec, bounds=bounds, spec_sha256=hashlib.sha256(spec_bytes).hexdigest(),
                mesh_sha256=hashlib.sha256(raw).hexdigest(), source_to_ldu=tx.tolist(),
                triangles=len(scene.meshes[0]), discarded_degenerate=len(model.faces)-len(scene.meshes[0]))
    return scene, views, info
