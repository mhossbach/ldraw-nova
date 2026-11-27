import numpy as np
import pytest

from ldraw_tools.shape.backends import prepare
from ldraw_tools.shape.core import Instance, Rays, Scene, compare
from ldraw_tools.shape.sampling import Orthographic


def square():
    vertices = np.array([[-2, 0, -2], [2, 0, -2], [2, 0, 2], [-2, 0, 2]])
    return vertices[[[0, 1, 2], [0, 2, 3]]]


def test_nonparallel_bundle_and_opposite_first_hits():
    pytest.importorskip('embreex')
    scene = Scene([square()], [Instance(0, np.diag([1., 2., 1.]), [0, y, 0]) for y in (3, 0)])
    rays = Rays([[0, -4, 0], [0, 8, 0], [3, -2, 0], [3, -4, 3]],
                [[0, 1, 0], [0, -1, 0], [-.6, .8, 0], [0, 1, 0]])
    hit = prepare(scene).cast(rays)
    np.testing.assert_allclose(hit.depth, [4, 5, 2.5, np.nan], atol=1e-10, rtol=0)
    np.testing.assert_array_equal(hit.owner, [1, 0, 1, -1])


@pytest.mark.parametrize('offset,expected', [(0, -2), (5e-5, -2), (2e-4, 0)])
def test_ties_are_between_owners_not_diagonal_facets(offset, expected):
    pytest.importorskip('embreex')
    scene = Scene([square()], [Instance(0, np.eye(3), [0, y, 0]) for y in (0, offset)])
    hit = prepare(scene).cast(Rays([[0, -10, 0]], [0, 1, 0]))
    assert hit.owner.item() == expected
    assert hit.depth.item() == pytest.approx(10)


def test_rounded_coincident_placements():
    pytest.importorskip('embreex')
    c = 2**-.5
    rotation = np.array([[c, -c, 0], [c, c, 0], [0, 0, 1]])
    scene = Scene([square()+[0, 10, 0]], [Instance(0, m, [0, 0, 0]) for m in (rotation, rotation.round(6))])
    hits = prepare(scene).cast(Rays([[0, 0, 0]], [-c, c, 0]))
    assert hits.owner.item() == -2 and {hits.first.item(), hits.alternate.item()} == {0, 1}


def test_shared_boundary_of_different_parts_is_ambiguous():
    pytest.importorskip('embreex')
    scene = Scene([square()], [Instance(0, np.eye(3), [x, 0, 0]) for x in (-2, 2)])
    hits = prepare(scene).cast(Rays([[0, -10, 0]], [0, 1, 0]))
    assert hits.owner.item() == -2 and hits.depth.item() == pytest.approx(10.)


def test_float32_collapse_is_not_a_miss():
    pytest.importorskip('embreex')
    scene = Scene.single(square()+[1e12, 0, 0])
    with pytest.raises(ValueError, match='2 local faces discarded'):
        prepare(scene)


def test_float32_slivers_do_not_change_surviving_plane_or_owner():
    pytest.importorskip('embreex')
    thin = np.array([[[-1, 25, 3000], [1, 25, 3000], [-1, 25, 3000.0001]]])
    mixed = np.concatenate([thin, square()+[0, 10, 3000]])
    scene = Scene([thin, mixed], [Instance(k, np.eye(3), np.zeros(3)) for k in (0, 1)])
    backend = prepare(scene)
    assert backend.discarded_float32 == [1, 1]
    hits = backend.cast(Rays([[.5, 0, 3000]], [0, 1, 0]))
    assert hits.owner.item() == 1 and hits.depth.item() == pytest.approx(10.)


def test_sampling_and_differences():
    pytest.importorskip('embreex')
    c, s = np.cos(.37), np.sin(.37)
    rot = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    scan = Orthographic(corner=rot @ [-3, -4, -1], u=rot[:, 0], v=rot[:, 2], direction=rot[:, 1],
                        width=6, height=2, pitch=1)
    a, b = [prepare(Scene([square()], [Instance(0, rot, rot @ pos)])) for pos in ([0, 0, 0], [1, 2, 0])]
    rows = [compare(a.cast(r), b.cast(r)) for r in scan.batches(3)]
    delta = np.concatenate([r['delta'] for r in rows]).reshape(scan.shape)
    np.testing.assert_allclose(delta, np.tile([np.nan, np.nan, 2, 2, 2, np.nan], (2, 1)), atol=1e-10, rtol=0)
    assert sum(r['reference_only'].sum() for r in rows) == 2
    assert sum(r['actual_only'].sum() for r in rows) == 2


def test_seeded_differential():
    # Independent brute force on small, non-grazing fixtures. Solve the world
    # ray/triangle barycentric equations, with no acceleration or local BVH.
    pytest.importorskip('embreex')
    rng = np.random.default_rng(417)
    scene = Scene([square()], [Instance(0, np.linalg.qr(rng.normal(size=(3, 3)))[0], rng.normal(size=3)*2)
                               for _ in range(20)])
    origins = rng.uniform(-6, 6, (512, 3)) - [4, 8, 0]
    direction = np.array([.6, .8, 0])
    depth = np.full(len(origins), np.inf)
    owners = np.full(len(origins), -1)
    for i, inst in enumerate(scene.instances):
        for a, b, c in square() @ inst.matrix.T + inst.position:
            u, v, t = np.linalg.solve(np.column_stack((b-a, c-a, -direction)), (origins-a).T)
            nearer = (u >= 0) & (v >= 0) & (u+v <= 1) & (t >= 0) & (t < depth)
            depth[nearer], owners[nearer] = t[nearer], i
    depth[owners < 0] = np.nan
    hits = prepare(scene).cast(Rays(origins, direction))
    assert np.isfinite(depth).any() and np.isnan(depth).any()
    np.testing.assert_array_equal(hits.owner, owners)
    np.testing.assert_allclose(hits.depth, depth, atol=1e-10, rtol=0)


def test_grazing_hit_against_known_plane():
    pytest.importorskip('embreex')
    hit = prepare(Scene.single(square())).cast(Rays([[-1, -1e-9, .2]], [1, 1e-9, 0]))
    assert hit.owner.item() == 0 and hit.depth.item() == pytest.approx(1.)


def test_invalid_samples_and_geometry():
    with pytest.raises(ValueError, match='unit direction'):
        Rays([[1, 2, 3]], [0, 0, 2])
    with pytest.raises(ValueError, match='Degenerate'):
        Scene.single(np.zeros((1, 3, 3)))
    with pytest.raises(ValueError, match='orthonormal'):
        Orthographic(corner=[0]*3, u=[1, 0, 0], v=[1, 0, 0], direction=[0, 1, 0], pitch=1, width=1, height=1)
