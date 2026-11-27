"""Explicit measurement workflow; never called by build, validate or review."""
import json
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import numpy as np

from ..common import dumps
from .adapter import model_scene
from .backends import prepare
from .core import AMBIGUOUS, MISS, TIE_LDU, compare
from .reference import load_reference, sampler


def sample(sensor, reference, actual):
    arrays, offset = {}, 0
    for rays in sensor.batches():
        batch = compare(reference.cast(rays), actual.cast(rays))
        end = offset + len(rays.origins)
        for key, values in batch.items():
            if key not in arrays:
                arrays[key] = np.empty(sensor.shape, dtype=values.dtype)
            arrays[key].flat[offset:end] = values
        offset = end
    return arrays


def _json(path, data):
    path.write_text(dumps(data) + '\n', encoding='utf-8', newline='\n')


def view_summary(arrays):
    counts = {k: int(arrays[k].sum()) for k in ('both', 'reference_only', 'actual_only')}
    counts.update(neither=int((~arrays['valid_actual'] & ~arrays['valid_reference']).sum()),
                  ambiguous=int((arrays['instance'] == AMBIGUOUS).sum()))
    extrema = {}
    if counts['both']:
        delta = arrays['delta']
        for label, choose in [('min', np.nanargmin), ('max', np.nanargmax)]:
            y, x = np.unravel_index(choose(delta), delta.shape)
            extrema[label] = dict(row=int(y), col=int(x), delta=float(delta[y, x]), instance=int(arrays['instance'][y, x]))
    return counts, extrema


def measure(source, spec, parts, *, outdir):
    from .preview import preview

    dest = Path(outdir).absolute()
    start = perf_counter()
    scene, owners, model = model_scene(source, parts)
    model.update(instances=len(owners), local_meshes=len(scene.meshes), bounds=scene.bounds(),
                 local_triangles=sum(map(len, scene.meshes)),
                 placed_triangles=sum(len(scene.meshes[i.mesh]) for i in scene.instances))
    extracted_ms = 1000*(perf_counter()-start)
    ref_scene, sensors, reference = load_reference(spec, model_bounds=model['bounds'])
    built = perf_counter()
    ref, actual = prepare(ref_scene), prepare(scene)
    timings = dict(model_extraction=round(extracted_ms, 2), backend_build=round(1000*(perf_counter()-built), 2), views={})
    reference['discarded_float32'] = sum(ref.discarded_float32)
    model['discarded_float32_local'] = sum(actual.discarded_float32)
    for row, inst in zip(owners, scene.instances):
        if dropped := actual.discarded_float32[inst.mesh]:
            row['discarded_float32'] = dropped
    manifest = dict(version=2, units='LDU', model=model, reference=reference, backend='embree',
                    tie_ldu=TIE_LDU, owner_codes=dict(miss=MISS, ambiguous=AMBIGUOUS),
                    versions={k: version(k) for k in ('numpy', 'pyldraw3', 'trimesh', 'embreex')}, views=[])

    dest.mkdir(parents=True, exist_ok=True)
    # Only these reserved names are replaced. Invalidate the old manifest first:
    # a failed rerun must not expose new arrays through the previous source map.
    manifest_path = dest / 'manifest.json'
    targets = {manifest_path, dest / 'instances.json'}
    for index in range(len(sensors)):
        targets.update(dest / f'view-{index:03}.{ext}' for ext in ('npz', 'png'))
    inputs = (source, spec, Path(spec).parent / reference['spec']['mesh'])
    if {p.resolve() for p in targets}.intersection(Path(p).resolve() for p in inputs):
        raise ValueError('Measurement output would replace an input; use a dedicated --outdir')
    manifest_path.unlink(missing_ok=True)
    _json(dest / 'instances.json', owners)
    for index, (name, sensor) in enumerate(sensors.items()):
        before = perf_counter()
        arrays = sample(sensor, ref, actual)
        timings['views'][name] = round(1000*(perf_counter()-before), 2)
        data, image = f'view-{index:03}.npz', f'view-{index:03}.png'
        np.savez_compressed(dest / data, **arrays)
        preview(arrays, dest / image)
        counts, extrema = view_summary(arrays)
        warnings = [warning for label, item in [('reference', reference), ('model', model)]
                    for warning in sensor.framing_warnings(item['bounds'], label)]
        manifest['views'].append(dict(name=name, sensor=sensor.spec(name), data=data, preview=image,
                                      counts=counts, extrema=extrema, warnings=warnings))
    _json(manifest_path, manifest)
    return dict(manifest=str(manifest_path), backend='embree', model=model, reference_bounds=reference['bounds'],
                reference_discarded_float32=reference['discarded_float32'],
                views=[{k: v[k] for k in ('name', 'counts', 'extrema', 'warnings', 'preview')} for v in manifest['views']],
                timings_ms=timings)


def probe(bundle, view, row, col):
    """Resolve one saved sample without reloading the model/library or tracing again."""
    root = Path(bundle)
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('version') != 2:
        raise ValueError('Expected a version 2 measurement bundle; rerun shape measure')
    for index, entry in enumerate(manifest['views']):
        if entry['name'] == view:
            break
    else:
        raise ValueError(f'Unknown shape view: {view}')
    sensor = sampler(entry['sensor'])
    h, w = sensor.shape
    if not (0 <= row < h and 0 <= col < w):
        raise ValueError(f'Pixel outside {w} x {h} view')
    result = {}
    with np.load(root / f'view-{index:03}.npz', allow_pickle=False) as arrays:
        for key in ('reference', 'actual', 'delta'):
            value = arrays[key][row, col]
            result[key] = float(value) if np.isfinite(value) else None
        owner = int(arrays['instance'][row, col])
        witnesses = [int(arrays[k][row, col]) for k in ('instance_first', 'instance_alt')] if owner == AMBIGUOUS else []
    records = json.loads((root / 'instances.json').read_text(encoding='utf-8'))
    ray = sensor.rays_at(np.array([row*w+col]))
    for key in ('actual', 'reference'):
        distance = result[key]
        result[key+'_point'] = None if distance is None else (ray.origins[0]+distance*ray.directions[0]).tolist()
    return dict(view=view, row=row, col=col, units='LDU', **result, instance=owner,
                placement=records[owner] if owner >= 0 else None, candidates=[records[i] for i in witnesses],
                ownership='miss' if owner == MISS else 'ambiguous' if owner == AMBIGUOUS else 'resolved')
