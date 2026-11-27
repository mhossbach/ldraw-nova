"""Intersection backends. cast(Rays) -> Hits; neither knows the sensor topology."""
from itertools import product

import numpy as np

from .core import MISS, TIE_LDU, Hits


def prepare(scene):
    try:
        return LocalEmbree(scene)
    except (ImportError, OSError) as exc:
        raise ValueError(f'Cannot initialize Embree; install the shape extra: {exc}') from exc


def _boxes(meshes, instances):
    corners = [np.array(list(product(*zip(m.min((0, 1)), m.max((0, 1)))))) for m in meshes]
    boxes = []
    for inst in instances:
        world = corners[inst.mesh] @ inst.matrix.T + inst.position
        boxes.append([world.min(0)-TIE_LDU, world.max(0)+TIE_LDU])
    return np.array(boxes)


def _tree(boxes, ids):
    lo, hi = boxes[ids, 0].min(0), boxes[ids, 1].max(0)
    if len(ids) == 1:
        return lo, hi, ids[0], ()
    axis = (hi-lo).argmax()
    order = ids[np.argsort(boxes[ids, :, axis].mean(1), kind='stable')]
    mid = len(order)//2
    return lo, hi, None, (_tree(boxes, order[:mid]), _tree(boxes, order[mid:]))


def _candidates(node, rays, ix):
    """Conservative ray/box slab test; parallel rays need no small fake direction."""
    lo, hi, owner, children = node
    orig, dirs = rays.origins[ix], rays.directions[ix]
    parallel = dirs == 0
    safe = np.where(parallel, 1, dirs)
    with np.errstate(over='ignore'):
        a, b = (lo-orig)/safe, (hi-orig)/safe
    near = np.where(parallel, -np.inf, np.minimum(a, b)).max(1)
    far = np.where(parallel, np.inf, np.maximum(a, b)).min(1)
    ix = ix[(far >= np.maximum(near, 0)) & ~np.any(parallel & ((orig < lo) | (orig > hi)), axis=1)]
    if len(ix):
        if owner is not None:
            yield owner, ix
        for child in children:
            yield from _candidates(child, rays, ix)


def _float32(data):
    a = np.ascontiguousarray(data, dtype=np.float32)
    if not np.isfinite(a).all():
        raise ValueError('Measurement outside Embree float32 range')
    return a


class LocalEmbree:
    def __init__(self, scene):
        from embreex.mesh_construction import TriangleMesh
        from embreex.rtcore_scene import EmbreeScene
        self.scene, self.accel, self.normals = scene, [], []
        for tri in scene.meshes:
            bvh = EmbreeScene(robust=True)
            vertices = _float32(tri)
            rounded = vertices.astype(np.float64)
            if not np.cross(rounded[:, 1]-rounded[:, 0], rounded[:, 2]-rounded[:, 0]).any(axis=1).all():
                raise ValueError('A triangle collapses at Embree precision; rebase coordinates')
            geometry = TriangleMesh(bvh, vertices)
            bvh.run(np.zeros((1, 3), 'f4'), np.array([[1, 0, 0]], 'f4'))  # commit lazy BVH
            self.accel.append((bvh, geometry))
            self.normals.append(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]))
        self.inverse = [np.linalg.inv(inst.matrix) for inst in scene.instances]
        self.tree = _tree(_boxes(scene.meshes, scene.instances), np.arange(len(scene.instances)))

    def cast(self, rays):
        first = np.full(len(rays.origins), np.inf)
        second = first.copy()
        ids = np.full(first.size, MISS, dtype=np.int32)
        alternate = ids.copy()
        for owner, ix in _candidates(self.tree, rays, np.arange(first.size)):
            inst, inv = self.scene.instances[owner], self.inverse[owner]
            orig = (rays.origins[ix]-inst.position) @ inv.T
            dirs = rays.directions[ix] @ inv.T  # do not renormalize: t remains world distance
            hit = self.accel[inst.mesh][0].run(_float32(orig), _float32(dirs), output=1)
            ok = hit['geomID'] >= 0
            face, ix = hit['primID'][ok], ix[ok]
            normals = self.normals[inst.mesh][face]
            den = np.einsum('ij,ij->i', normals, dirs[ok])
            # A float32 facet choice parallel to the original ray has no plane hit.
            usable = den != 0
            numerator = np.einsum('ij,ij->i', self.scene.meshes[inst.mesh][face, 0]-orig[ok], normals)
            t, ix = numerator[usable] / den[usable], ix[usable]
            if not np.isfinite(t).all():
                raise ValueError('Nonfinite refined hit')
            t, ix = t[t >= 0], ix[t >= 0]
            old = first[ix]
            # Each owner contributes at most once per ray. Keep the nearest two
            # distinct placements, not the nearest two facets of the same part.
            nearer = t < old
            runner_up = ~nearer & (t < second[ix])
            second[ix[runner_up]] = t[runner_up]
            alternate[ix[runner_up]] = owner
            promoted = ix[nearer]
            second[promoted], alternate[promoted] = old[nearer], ids[promoted]
            first[promoted], ids[promoted] = t[nearer], owner
        alternate[second > first + TIE_LDU] = MISS
        first[ids == MISS] = np.nan
        return Hits(first, ids, alternate)
