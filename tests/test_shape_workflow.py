import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from ldraw import Parts

from ldraw_tools.cli import parser, run
from ldraw_tools.shape.workflow import probe

FIX = Path(__file__).parent / 'fixtures/shape'


@pytest.fixture
def fixture_library(monkeypatch):
    # Isolate workflow tests from machine-specific cache/symlink privileges.
    monkeypatch.setattr('ldraw_tools.cli.get_parts', lambda *a, **kw: Parts(FIX/'library/parts.lst'))


def measure_args(out, spec=None, model=None):
    return parser().parse_args(['--library', str(FIX/'library'), '--no-shadow', 'shape', 'measure',
                                str(model or FIX/'example.plan.json'), '--reference', str(spec or FIX/'reference.json'),
                                '--outdir', str(out)])


def test_shape_bundle_and_probe(tmp_path, fixture_library):
    pytest.importorskip('trimesh')
    pytest.importorskip('embreex')
    out = tmp_path/'result'
    report, status = run(measure_args(out))
    assert status == 0
    manifest = json.loads(Path(report['manifest']).read_text())
    view, = manifest['views']
    assert view['counts'] == dict(both=44, reference_only=4, actual_only=4, neither=168, ambiguous=0)
    with Image.open(out/view['preview']) as img:
        img.verify()
    with np.load(out/view['data'], allow_pickle=False) as data:
        x, z = np.meshgrid(np.arange(22)+.5, np.arange(10)+.5)
        band = (z > 3) & (z < 7)
        good, moved, target = (band & (x > start) & (x < start+6) for start in (3, 13, 12))
        np.testing.assert_allclose(data['actual'], np.where(good, 12+(x-3)/2, np.where(moved, 14+(x-13)/2, np.nan)))
        np.testing.assert_allclose(data['reference'], np.where(good, 12+(x-3)/2, np.where(target, 12+(x-12)/2, np.nan)))
        np.testing.assert_array_equal(data['instance'], np.where(good, 1, np.where(moved, 2, -1)))
        np.testing.assert_allclose(data['delta'], np.where(good, 0, np.where(moved & target, 1.5, np.nan)), atol=1e-10)
        for k, mask in dict(both=good | (moved & target), actual_only=moved & ~target,
                            reference_only=target & ~moved, valid_reference=good | target, valid_actual=good | moved).items():
            np.testing.assert_array_equal(data[k], mask)
    checked, status = run(parser().parse_args(['--library', str(tmp_path/'absent'), 'shape', 'probe', str(out),
                                               '--view', 'top', '--row', '4', '--col', '15']))
    assert status == 0 and checked['ownership'] == 'resolved' and checked['placement']['plan_path'] == 'shifted/skin'
    assert checked['delta'] == pytest.approx(1.5)
    np.testing.assert_allclose(checked['actual_point'], [15.5, 5.25, 4.5])
    assert view['extrema']['max']['delta'] == pytest.approx(1.5)
    only = probe(out, 'top', 4, 12)
    assert only['ownership'] == 'miss' and only['reference'] is not None and only['delta'] is None
    with pytest.raises(ValueError, match='outside'):
        probe(out, 'top', -1, 0)
    previous = (out/'manifest.json').read_bytes()
    run(measure_args(out))
    assert (out/'manifest.json').read_bytes() == previous
    assert report['reference_bounds']['size'] == [15, 3, 4]
    assert view['warnings'] == []


def test_report_counts_reference_sliver_after_registration(tmp_path, fixture_library):
    pytest.importorskip('trimesh')
    pytest.importorskip('embreex')
    spec = json.loads((FIX/'reference.json').read_text())
    spec['mesh'] = 'translated.obj'
    (tmp_path/spec['mesh']).write_text('v 0 0 0\nv 10 0 0\nv 0 0 0.0001\nv 0 0 5\nf 1 2 3\nf 1 2 4\n')
    transform = np.eye(4)
    transform[2, 3] = 3000
    spec['source_to_ldu'] = transform.tolist()
    path = tmp_path/'spec.json'
    path.write_text(json.dumps(spec))
    report, _ = run(measure_args(tmp_path/'out', spec=path))
    reference = json.loads(Path(report['manifest']).read_text())['reference']
    assert reference['discarded_degenerate'] == 0
    assert reference['discarded_float32'] == report['reference_discarded_float32'] == 1


def test_ambiguous_depth_survives_probe(tmp_path, fixture_library):
    pytest.importorskip('trimesh')
    pytest.importorskip('embreex')
    source = tmp_path/'twins.plan.json'
    plan = json.loads((FIX/'example.plan.json').read_text())
    _, good, shifted = plan['sections'][0]['steps'][0]
    x, y, z = good['at']
    shifted['at'] = [x, y, z+1]  # overlapping faces, not an invalid duplicate placement
    source.write_text(json.dumps(plan))
    out = tmp_path/'twins'
    run(measure_args(out, model=source))
    pixel = probe(out, 'top', 4, 5)
    assert pixel['actual'] is not None and pixel['delta'] is not None
    assert pixel['ownership'] == 'ambiguous' and pixel['instance'] == -2 and pixel['placement'] is None
    assert {p['plan_path'] for p in pixel['candidates']} == {'good/skin', 'shifted/skin'}


def test_preset_sees_raised_body_and_off_centre_stud(tmp_path, fixture_library):
    trimesh = pytest.importorskip('trimesh')
    pytest.importorskip('embreex')
    body = trimesh.creation.box(extents=[40, 24, 40])
    body.apply_translation([0, 12, 0])
    body.export(tmp_path/'body.obj')
    spec = tmp_path/'spec.json'
    spec.write_text(json.dumps(dict(version=1, mesh='body.obj', source_to_ldu=np.eye(4).tolist())))
    # One octagonal, 4-LDU-high stud in the front-right quadrant. Seeing the
    # underside or the body where its cap belongs would give a plausible wrong ID.
    stud = trimesh.creation.cylinder(radius=6, height=4, sections=8).triangles[:, :, [0, 2, 1]] + [10, -2, -10]
    faces = '\n'.join('3 16 ' + ' '.join(map(str, t.flat)) for t in np.concatenate([body.triangles, stud]))
    model, out = tmp_path/'block.mpd', tmp_path/'out'
    grids = []
    for rise in (0, 8, 80):  # also beyond any one-reference-diagonal stand-off
        model.write_text(f'0 FILE main.ldr\n0 Block\n1 4 0 {-rise} 0 1 0 0 0 1 0 0 0 1 block.dat\n'
                         f'0 NOFILE\n0 FILE block.dat\n0 Block\n0 !LDRAW_ORG Unofficial_Part\n{faces}\n0 NOFILE\n')
        report, _ = run(measure_args(out, model=model, spec=spec))
        manifest = json.loads(Path(report['manifest']).read_text())
        top, front, right, iso = manifest['views']
        sensor = top['sensor']
        grids.append((sensor['width'], sensor['height'], sensor['pitch'], sensor['corner'][::2]))
        assert top['warnings'] == []
        with np.load(out/top['data']) as data:
            delta = data['delta']
            assert np.nanmin(delta) == pytest.approx(-rise-4) and np.nanmax(delta) == pytest.approx(-rise)
            rows, cols = np.where(np.isclose(delta, -rise-4))
            assert rows.min() > len(delta)/2 and cols.min() > delta.shape[1]/2
        cap = probe(out, 'top', int(rows[0]), int(cols[0]))
        assert cap['actual_point'][1] == pytest.approx(-rise-4) and cap['placement']['part'] == 'block.dat'
        if rise == 0:
            for view, coord, surface in [(front, 2, -20), (right, 0, 20)]:
                s = view['sensor']
                point = probe(out, view['name'], s['height']//2, s['width']//2)['actual_point']
                assert point[coord] == pytest.approx(surface)
        else:
            assert any('row range' in msg for msg in front['warnings'])
    assert grids[0] == grids[1] == grids[2]


def test_sensor_plane_inside_bounds(tmp_path, fixture_library):
    pytest.importorskip('trimesh')
    pytest.importorskip('embreex')
    spec = json.loads((FIX/'reference.json').read_text())
    spec['mesh'] = str((FIX/spec['mesh']).resolve())
    spec['views'][0]['corner'][1] = 3
    path = tmp_path/'spec.json'
    path.write_text(json.dumps(spec))
    report, _ = run(measure_args(tmp_path/'inside', spec=path))
    assert set(report['views'][0]['warnings']) == {'Sensor plane intersects reference bounds', 'Sensor plane intersects model bounds'}


def test_probe_without_library_or_shape_extra(tmp_path, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail('probe must not look up the parts library')

    monkeypatch.setattr('ldraw_tools.cli.get_parts', unexpected)
    for package in ('trimesh', 'embreex'):
        monkeypatch.setitem(sys.modules, package, None)
    sensor = json.loads((FIX/'reference.json').read_text())['views'][0]
    sensor.update(width=1, height=1)
    (tmp_path/'manifest.json').write_text(json.dumps(dict(version=2, views=[dict(name='top', sensor=sensor)])))
    (tmp_path/'instances.json').write_text('[]')
    missing = np.array([[np.nan]])
    np.savez(tmp_path/'view-000.npz', reference=missing, actual=missing, delta=missing, instance=[[-1]])
    pixel, status = run(parser().parse_args(['shape', 'probe', str(tmp_path), '--view', 'top', '--row', '0', '--col', '0']))
    assert status == 0 and pixel['ownership'] == 'miss' and pixel['actual_point'] is None


def test_measure_uses_normal_library_cache(tmp_path, monkeypatch):
    pytest.importorskip('trimesh')
    pytest.importorskip('embreex')
    from ldraw_tools import common
    monkeypatch.setattr(common, 'CACHE', tmp_path/'cache')
    try:
        _, status = run(measure_args(tmp_path/'ordinary'))
    except OSError as exc:
        if getattr(exc, 'winerror', None) == 1314:
            pytest.skip('Nova library cache requires symlink privileges')
        raise
    assert status == 0 and list((tmp_path/'cache').glob('library-*/signature'))


def test_optional_backend_absent_is_actionable(tmp_path, monkeypatch, fixture_library):
    # Simulate a base install even when CI exercises every extra.
    monkeypatch.setitem(sys.modules, 'trimesh', None)
    with pytest.raises(ValueError, match='install the shape'):
        run(measure_args(tmp_path/'missing'))
    assert not (tmp_path/'missing').exists()
    result, status = run(parser().parse_args(['matrix', 'y', '90']))
    assert status == 0 and result
