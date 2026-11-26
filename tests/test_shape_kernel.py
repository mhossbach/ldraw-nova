import numpy as np
import pytest

from ldraw_tools.shape.backends import prepare
from ldraw_tools.shape.core import Instance, Rays, Scene, compare
from ldraw_tools.shape.sampling import Orthographic


def square():
    vertices = np.array([[-2, 0, -2], [2, 0, -2], [2, 0, 2], [-2, 0, 2]])
    return vertices[[[0, 1, 2], [0, 2, 3]]]


@pytest.fixture(params=['embree', 'rtree'])
def backend(request):
    if request.param == 'rtree':
        pytest.importorskip('trimesh')
    pytest.importorskip({'embree': 'embreex', 'rtree': 'rtree'}[request.param])
    return request.param


def test_nonparallel_bundle_and_opposite_first_hits(backend):
    scene = Scene([square()], [Instance(0, np.diag([1., 2., 1.]), [0, y, 0]) for y in (3, 0)])
    rays = Rays([[0, -4, 0], [0, 8, 0], [3, -2, 0], [3, -4, 3]],
                [[0, 1, 0], [0, -1, 0], [-.6, .8, 0], [0, 1, 0]])
    hit = prepare(scene, backend).cast(rays)
    np.testing.assert_allclose(hit.depth, [4, 5, 2.5, np.nan], atol=1e-10, rtol=0)
    np.testing.assert_array_equal(hit.owner, [1, 0, 1, -1])


@pytest.mark.parametrize('offset,expected', [(0, -2), (5e-9, -2), (5e-5, 0)])
def test_ties_are_between_owners_not_diagonal_facets(backend, offset, expected):
    scene = Scene([square()], [Instance(0, np.eye(3), [0, y, 0]) for y in (0, offset)])
    hit = prepare(scene, backend).cast(Rays([[0, -10, 0]], [0, 1, 0]))
    assert hit.owner.item() == expected
    assert hit.depth.item() == pytest.approx(10)


def test_shared_boundary_of_different_parts_is_ambiguous(backend):
    scene = Scene([square()], [Instance(0, np.eye(3), [x, 0, 0]) for x in (-2, 2)])
    hits = prepare(scene, backend).cast(Rays([[0, -10, 0]], [0, 1, 0]))
    assert hits.owner.item() == -2 and hits.depth.item() == pytest.approx(10.)


def test_float32_collapse_is_not_a_miss():
    pytest.importorskip('embreex')
    scene = Scene.single(square()+[1e12, 0, 0])
    with pytest.raises(ValueError, match='collapses'):
        prepare(scene, 'embree')


def test_sampling_and_differences(backend):
    # Rotate both scene and sensor out of all principal planes.
    c, s = np.cos(.37), np.sin(.37)
    rot = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    scan = Orthographic(corner=rot @ [-3, -4, -1], u=rot[:, 0], v=rot[:, 2], direction=rot[:, 1],
                        width=6, height=2, pitch=1)
    a, b = [prepare(Scene([square()], [Instance(0, rot, rot @ pos)]), backend) for pos in ([0, 0, 0], [1, 2, 0])]
    rows = [compare(a.cast(r), b.cast(r)) for r in scan.batches(3)]
    delta = np.concatenate([r['delta'] for r in rows]).reshape(scan.shape)
    np.testing.assert_allclose(delta, np.tile([np.nan, np.nan, 2, 2, 2, np.nan], (2, 1)), atol=1e-10, rtol=0)
    assert sum(r['reference_only'].sum() for r in rows) == 2
    assert sum(r['actual_only'].sum() for r in rows) == 2


def test_invalid_samples_and_geometry():
    with pytest.raises(ValueError, match='unit direction'):
        Rays([[1, 2, 3]], [0, 0, 2])
    with pytest.raises(ValueError, match='Degenerate'):
        Scene.single(np.zeros((1, 3, 3)))
    with pytest.raises(ValueError, match='orthonormal'):
        Orthographic(corner=[0]*3, u=[1, 0, 0], v=[1, 0, 0], direction=[0, 1, 0], pitch=1, width=1, height=1)
