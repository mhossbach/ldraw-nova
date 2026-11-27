"""Offline instruments and fixtures only; never start an agent."""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'bench'))
from reference_cases import mesh_bytes
from shape_score import evaluation_spec, profile_stations, score_reference, view_metrics
from ldraw_tools.shape.backends import prepare
from ldraw_tools.shape.reference import load_reference


def reference(case, root):
    (root/'target.obj').write_bytes(mesh_bytes(case))
    spec = root/'spec.json'
    spec.write_text(json.dumps(evaluation_spec(case)))
    return load_reference(spec)


@pytest.mark.parametrize('case', ['palm-rest', 'cable-cradle'])
def test_curved_reference_and_fixed_evaluation(case, tmp_path):
    pytest.importorskip('trimesh')
    pytest.importorskip('embreex')
    scene, views, info = reference(case, tmp_path)
    assert info['triangles'] > 800 and info['discarded_degenerate'] == 0
    assert scene.bounds()['size'][0] == pytest.approx(320)
    assert set(views) == {'elevation', 'quarter', 'top', 'reverse-quarter', 'wide-end', 'narrow-end', 'base'}
    for camera in views.values():
        assert list(camera.framing_warnings(scene.bounds(), 'reference')) == []
    engine = prepare(scene)
    stations = profile_stations(case, engine, engine)
    assert all(s['within_plate'] for s in stations)
    if case == 'cable-cradle':
        assert stations[2]['target_height'] > stations[1]['target_height'] + 24


def test_profile_and_depth_distinguish_box_with_identical_extents(tmp_path, parts):
    trimesh = pytest.importorskip('trimesh')
    pytest.importorskip('embreex')
    target, _, _ = reference('ramp', tmp_path)
    box = trimesh.creation.box(extents=[200, 80, 120])
    box.apply_translation([100, -40, 0])
    for correct, tri in [(True, target.meshes[0]), (False, box.triangles)]:
        faces = '\n'.join('3 16 ' + ' '.join(map(str, face.flat)) for face in tri)
        path = tmp_path/'ai-test.mpd'
        path.write_text('0 FILE main.ldr\n0 Test\n1 4 0 0 0 1 0 0 0 1 0 0 0 1 solid.dat\n0 NOFILE\n'
                        f'0 FILE solid.dat\n0 Solid\n0 !LDRAW_ORG Unofficial_Part\n{faces}\n0 NOFILE\n')
        result = score_reference(path, 'ramp', parts)
        assert result['status'] == 'measured'
        for v in result['views'].values():
            if correct:
                assert v['iou'] == 1 and v['p90_abs_ldu'] < 1e-10
            else:
                assert v['iou'] < .95 and v['p90_abs_ldu'] > 8
        assert [s['within_plate'] for s in result['stations']] == [correct, correct, True]


def test_pilot_scores_frozen_grids_from_one_model(tmp_path, parts):
    pytest.importorskip('trimesh')
    pytest.importorskip('embreex')
    path = tmp_path/'ai-object.mpd'
    path.write_text('0 FILE main.ldr\n0 Test\n1 4 160 -24 0 1 0 0 0 1 0 0 0 1 3001.dat\n0 NOFILE\n')
    score = score_reference(path, 'cable-cradle', parts)
    assert score['status'] == 'measured' and len(score['views']) == 7
    assert set(score['sensitivity']) == {f'{v}-{s}' for v in ('elevation','quarter','top') for s in ('fine','shift')}
    for kind in ('views', 'sensitivity'):
        for k, m in score[kind].items():
            assert m['missing_ldu2'] == (1 if k.endswith('-fine') else 4)*m['missing']


def test_score_run_uses_named_delivery_not_draft(tmp_path, monkeypatch):
    import score
    import shape_score
    from ldraw_tools import common

    root = tmp_path/'delivered'
    root.mkdir()
    (root/'model.mpd').touch()
    final = root/'ai-ramp.mpd'
    final.touch()
    seen = []
    monkeypatch.setattr(score, 'model_metrics', lambda p: (dict(checks_passed=True), {}))
    monkeypatch.setattr(common, 'get_parts', lambda: None)
    monkeypatch.setattr(shape_score, 'score_reference', lambda p, c, _: seen.append((p, c)) or {'status': 'measured'})
    brief = dict(id='reference-ramp', reference_case='ramp')
    result = score.score_run(tmp_path, brief)
    assert result['shape']['status'] == 'measured' and seen == [(final, 'ramp')]
    final.unlink()
    assert score.score_run(tmp_path, brief)['shape']['status'] == 'missing_or_invalid_delivery'


def test_no_common_hits_is_not_zero_depth_error():
    off = np.array([[False]])
    m = view_metrics(dict(both=off, valid_actual=off, valid_reference=~off, delta=np.array([[np.nan]])), 2)
    assert m['mean_abs_ldu'] is None and m['p95_abs_ldu'] is None and m['missing_ldu2'] == 4
    assert m['iou'] == 0 and m['p90_abs_ldu'] is None and m['median_abs_ldu'] is None


def test_masked_metrics_at_nonunit_pitch():
    a, r = np.array([1, 1, 1, 0, 0], bool), np.array([1, 1, 0, 1, 1], bool)
    m = view_metrics(dict(both=a & r, valid_actual=a, valid_reference=r,
                          delta=np.array([-1, 5, np.nan, np.nan, np.nan])), 3)
    assert (m['shared'], m['iou'], m['mean_abs_ldu'], m['signed_mean_ldu']) == (2, .4, 3, 2)
    assert (m['missing_ldu2'], m['excess_ldu2']) == (18, 9)
    assert m['p90_abs_ldu'] == pytest.approx(4.6) and m['p95_abs_ldu'] == pytest.approx(4.8)
