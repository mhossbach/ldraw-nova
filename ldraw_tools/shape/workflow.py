"""Explicit measurement workflow; never called by build, validate or review."""
import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from ..common import dumps
from .adapter import model_scene
from .backends import prepare
from .core import AMBIGUOUS, MISS, TIE_LDU, compare
from .preview import preview
from .reference import load_reference, sampler


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def sample(sensor, reference, actual):
    arrays, offset = {}, 0
    for rays in sensor.batches():
        batch = compare(reference.cast(rays), actual.cast(rays))
        end = offset+len(rays.origins)
        for k, v in batch.items():
            if k not in arrays:
                arrays[k] = np.empty(sensor.shape, dtype=v.dtype)
            arrays[k].flat[offset:end] = v
        offset = end
    return arrays


def _json(path, data):
    path.write_text(dumps(data)+'\n', encoding='utf-8', newline='\n')


def measure(source, spec, parts, *, backend, outdir):
    dest = Path(outdir).absolute()
    if dest.exists() or dest.is_symlink():
        raise ValueError(f'Refusing to overwrite {dest}; choose a new bundle directory')
    ref_scene, sensors, reference = load_reference(spec)
    start = perf_counter()
    scene, owners, model = model_scene(source, parts)
    built = perf_counter()
    ref, actual = prepare(ref_scene, backend), prepare(scene, backend)
    ready = perf_counter()
    timings = dict(model_extraction=round(1000*(built-start), 2), backend_build=round(1000*(ready-built), 2), views={})
    packages = ['numpy', 'pyldraw3', 'trimesh', 'embreex' if backend == 'embree' else 'rtree']
    model.update(instances=len(owners), local_meshes=len(scene.meshes), local_triangles=sum(map(len, scene.meshes)),
                 placed_triangles=sum(len(scene.meshes[i.mesh]) for i in scene.instances))
    manifest = dict(version=1, units='LDU', model=model, reference=reference, backend=backend,
                    tie_ldu=TIE_LDU, owner_codes=dict(miss=MISS, ambiguous=AMBIGUOUS),
                    versions={k: version(k) for k in packages}, python=platform.python_version(),
                    implementation_sha256={p.name: digest(p) for p in sorted(Path(__file__).parent.glob('*.py'))},
                    views=[])
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Stage a complete immutable bundle on the same volume. Never publish a partial view set.
    with TemporaryDirectory(prefix='.shape-', dir=dest.parent) as temp:
        stage = Path(temp)/'bundle'
        stage.mkdir()
        _json(stage/'instances.json', owners)
        manifest['instances_sha256'] = digest(stage/'instances.json')
        for index, (name, sensor) in enumerate(sensors.items()):
            before = perf_counter()
            arrays = sample(sensor, ref, actual)
            timings['views'][name] = round(1000*(perf_counter()-before), 2)
            data, image = f'view-{index:03}.npz', f'view-{index:03}.png'
            np.savez_compressed(stage/data, **arrays)
            preview(arrays, stage/image)
            counts = {k: int(arrays[k].sum()) for k in ('both', 'reference_only', 'actual_only')}
            counts.update(neither=int((~arrays['valid_actual'] & ~arrays['valid_reference']).sum()),
                          ambiguous=int((arrays['instance'] == AMBIGUOUS).sum()))
            extrema = {}
            if counts['both']:
                d = arrays['delta']
                for label, choose in [('min', np.nanargmin), ('max', np.nanargmax)]:
                    y, x = np.unravel_index(choose(d), d.shape)
                    extrema[label] = dict(row=int(y), col=int(x), delta=float(d[y, x]), instance=int(arrays['instance'][y, x]))
            manifest['views'].append(dict(name=name, shape=list(sensor.shape), data=data, preview=image, counts=counts, extrema=extrema,
                                          data_sha256=digest(stage/data), preview_sha256=digest(stage/image)))
        _json(stage/'manifest.json', manifest)
        if dest.exists() or dest.is_symlink():
            raise ValueError(f'Destination appeared during measurement: {dest}')
        stage.rename(dest)
    return dict(manifest=str(dest/'manifest.json'), backend=backend, model=model,
                views=[{k: v[k] for k in ('name', 'counts', 'extrema', 'preview')} for v in manifest['views']], timings_ms=timings)


def probe(bundle, view, row, col):
    """Resolve one saved sample, without reloading model/library or intersecting again."""
    root = Path(bundle)
    manifest = json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('version') != 1:
        raise ValueError('Expected a version 1 shape bundle')
    for index, entry in enumerate(manifest['views']):
        if entry['name'] == view:
            break
    else:
        raise ValueError(f'Unknown shape view: {view}')
    h, w = entry['shape']
    if not (0 <= row < h and 0 <= col < w):
        raise ValueError(f'Pixel outside {w} x {h} view')
    data, table = root/f'view-{index:03}.npz', root/'instances.json'
    if digest(data) != entry['data_sha256'] or digest(table) != manifest['instances_sha256']:
        raise ValueError('Shape bundle data or instance table changed')
    result = {}
    with np.load(data, allow_pickle=False) as arrays:
        for key in ('reference', 'actual', 'delta'):
            value = arrays[key][row, col]
            result[key] = float(value) if np.isfinite(value) else None
        owner = int(arrays['instance'][row, col])
    record = json.loads(table.read_text(encoding='utf-8'))[owner] if owner >= 0 else None
    ray = sampler(manifest['reference']['spec']['views'][index]).rays_at(np.array([row*w+col]))
    for key in ('actual', 'reference'):
        distance = result[key]
        result[key+'_point'] = None if distance is None else (ray.origins[0]+distance*ray.directions[0]).tolist()
    return dict(view=view, row=row, col=col, units='LDU', **result, instance=owner, placement=record,
                ownership='miss' if owner == MISS else 'ambiguous' if owner == AMBIGUOUS else 'checked')
