"""Offline, reference-round-only scoring. Never use the agent's spec or measurement bundle."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from reference_cases import mesh_bytes
from ldraw_tools.shape.adapter import model_scene
from ldraw_tools.shape.backends import prepare
from ldraw_tools.shape.core import Rays
from ldraw_tools.shape.reference import load_reference, sampler
from ldraw_tools.shape.workflow import sample


def evaluation_spec(case):
    # Fixed off-axis elevation and three-quarter view, aimed at (160,-45,0).
    # No AABB fit, alignment search, or dependence on the candidate model.
    views = []
    axes = [('elevation', [1, 0, 0], [0, .96, -.28], [0, .28, .96]),
            ('quarter', [.8, 0, .6], [.48, .6, -.64], [-.36, .8, .48])]
    if case != 'ramp':
        axes += [('top', [1, 0, 0], [0, 0, -1], [0, 1, 0]),
                 ('reverse-quarter', [-.8, 0, -.6], [-.48, .6, .64], [.36, .8, -.48]),
                 ('narrow-end', [0, 0, -1], [0, 1, 0], [1, 0, 0]),
                 ('wide-end', [0, 0, 1], [0, 1, 0], [-1, 0, 0]),
                 ('base', [1, 0, 0], [0, 0, 1], [0, -1, 0])]
    for name, u, v, d in axes:
        corner = [160, -45, 0] - 256*np.array(u) - 224*np.array(v) - 400*np.array(d)
        views.append(dict(name=name, kind='orthographic', pitch=2, width=256, height=224,
                          corner=corner.tolist(), u=u, v=v, direction=d))
    tx = np.diag([2.5, 2.5, 2.5, 1]) if case == 'ramp' else [
        [200, 0, 0, 0], [0, 0, -200, 0], [0, 200, 0, 0], [0, 0, 0, 1]]
    return dict(version=1, mesh='target.obj', source_to_ldu=np.asarray(tx).tolist(), views=views)


def view_metrics(arrays, pitch):
    both = arrays['both']
    union = np.count_nonzero(arrays['valid_actual'] | arrays['valid_reference'])
    errors = np.abs(arrays['delta'][both])
    missing = int(np.count_nonzero(arrays['valid_reference'] & ~both))
    excess = int(np.count_nonzero(arrays['valid_actual'] & ~both))
    return dict(status='measured' if errors.size else 'no_shared_hits',
                shared=int(errors.size), union=int(union), iou=float(errors.size/union) if union else None,
                missing=missing, excess=excess, missing_ldu2=missing*pitch**2, excess_ldu2=excess*pitch**2,
                mean_abs_ldu=float(errors.mean()) if errors.size else None,
                signed_mean_ldu=float(arrays['delta'][both].mean()) if errors.size else None,
                p95_abs_ldu=float(np.percentile(errors, 95, method='linear')) if errors.size else None,
                median_abs_ldu=float(np.median(errors)) if errors.size else None,
                p90_abs_ldu=float(np.percentile(errors, 90, method='linear')) if errors.size else None)


def profile_stations(case, ref, actual):
    # Nine vertical rays per fixed patch. A partial patch is a failed check,
    # not the median of whichever favourable samples happened to hit.
    stations = {'ramp': [(20, 0), (100, 0), (170, 0)],
                'palm-rest': [(32, 0), (160, 24), (272, 0)],
                'cable-cradle': [(48, 0), (160, 0), (160, 48)]}[case]
    result = []
    for x, z in stations:
        rays = Rays([[x+i, -512, z+j] for i in (-2, 0, 2) for j in (-2, 0, 2)], [0, 1, 0])
        heights = [512 - engine.cast(rays).depth for engine in (ref, actual)]
        target, observed = [float(np.median(h)) if np.isfinite(h).all() else None for h in heights]
        if target is None:
            raise ValueError('Frozen reference does not cover its profile station')
        result.append(dict(x=x, z=z, target_height=target, actual_height=observed,
                           within_plate=observed is not None and abs(target-observed) <= 8))
    return result


def score_reference(model, case, parts):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/'target.obj').write_bytes(mesh_bytes(case))
        spec = root/'spec.json'
        spec.write_bytes(json.dumps(evaluation_spec(case)).encode('ascii'))
        target, views, info = load_reference(spec)
    scene, _, provenance = model_scene(model, parts)
    bounds = scene.bounds()
    result = dict(target_sha256=info['mesh_sha256'], spec_sha256=info['spec_sha256'],
                  model_sha256=provenance['model_sha256'])
    warnings = [f'{name}: {w}' for name, view in views.items() for w in view.framing_warnings(bounds, 'model')]
    if warnings or bounds['min'][1] <= -512:
        return dict(**result, status='out_of_frame', warnings=warnings or ['Model behind profile station plane'])
    ref, actual = prepare(target), prepare(scene)
    metrics = {name: view_metrics(sample(sensor, ref, actual), sensor.pitch) for name, sensor in views.items()}
    checks = {}
    if case != 'ramp':
        for name in ('elevation', 'quarter', 'top'):
            base = views[name].spec(name)
            for label, change in [('fine', dict(width=512, height=448, pitch=1)),
                                  ('shift', dict(corner=(np.array(base['corner']) + .5*(
                                      np.array(base['u'])+base['v'])).tolist()))]:
                sensor = sampler(dict(base, **change))
                warnings = list(sensor.framing_warnings(bounds, 'model'))
                checks[f'{name}-{label}'] = (dict(status='out_of_frame', warnings=warnings) if warnings else
                                              view_metrics(sample(sensor, ref, actual), sensor.pitch))
    return dict(**result, status='measured', views=metrics, sensitivity=checks,
                stations=profile_stations(case, ref, actual))
