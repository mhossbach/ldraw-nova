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


def measure_args(out, backend='embree', spec=None, model=None):
    return parser().parse_args(['--library', str(FIX/'library'), '--no-shadow', 'shape', 'measure',
                                str(model or FIX/'example.plan.json'), '--reference', str(spec or FIX/'reference.json'),
                                '--outdir', str(out), '--backend', backend])


@pytest.mark.parametrize('backend', ['embree', 'rtree'])
def test_shape_bundle_and_probe(tmp_path, backend, fixture_library):
    pytest.importorskip('trimesh')
    pytest.importorskip('embreex' if backend == 'embree' else 'rtree')
    out = tmp_path/'result'
    report, status = run(measure_args(out, backend))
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
    checked = probe(out, 'top', 4, 15)
    assert checked['ownership'] == 'checked' and checked['placement']['plan_path'] == 'shifted/skin'
    assert checked['delta'] == pytest.approx(1.5)
    np.testing.assert_allclose(checked['actual_point'], [15.5, 5.25, 4.5])
    assert view['extrema']['max']['delta'] == pytest.approx(1.5)
    only = probe(out, 'top', 4, 12)
    assert only['ownership'] == 'miss' and only['reference'] is not None and only['delta'] is None
    with pytest.raises(ValueError, match='outside'):
        probe(out, 'top', -1, 0)
    other, _ = run(measure_args(tmp_path/'second', backend))
    assert Path(other['manifest']).read_bytes() == (out/'manifest.json').read_bytes()
    with pytest.raises(ValueError, match='overwrite'):
        run(measure_args(out, backend))
    (out/'instances.json').write_text('[]')
    with pytest.raises(ValueError, match='changed'):
        probe(out, 'top', 4, 15)


def test_ambiguous_depth_survives_probe(tmp_path, fixture_library):
    pytest.importorskip('trimesh')
    pytest.importorskip('embreex')
    source = tmp_path/'twins.ldr'
    line = '1 4 2 2 8 0 0 1 0 1 0 -1 0 0 labwedge.dat\n'
    source.write_text('0 Two physical owners\n'+line+line)
    out = tmp_path/'twins'
    run(measure_args(out, model=source))
    pixel = probe(out, 'top', 4, 5)
    assert pixel['actual'] is not None and pixel['delta'] is not None
    assert pixel['ownership'] == 'ambiguous' and pixel['instance'] == -2 and pixel['placement'] is None


def test_optional_backend_absent_is_actionable(tmp_path, monkeypatch, fixture_library):
    # Simulate a base install even when CI exercises every extra.
    monkeypatch.setitem(sys.modules, 'trimesh', None)
    with pytest.raises(ValueError, match='install the shape'):
        run(measure_args(tmp_path/'missing'))
    assert not (tmp_path/'missing').exists()
    result, status = run(parser().parse_args(['matrix', 'y', '90']))
    assert status == 0 and result
