"""Intersection backends. cast(Rays) -> Hits; neither knows the sensor topology."""
from itertools import product

import numpy as np

from .core import AMBIGUOUS, MISS, TIE_LDU, Hits


def prepare(scene, backend):
    try:
        if backend == 'embree':
            return LocalEmbree(scene)
        if backend == 'rtree':
            return TriangleOracle(scene)
    except (ImportError, OSError) as exc:
        extra = 'shape' if backend == 'embree' else 'shape-oracle'
        raise ValueError(f'Cannot initialize {backend}; install the {extra} extra: {exc}') from exc
    raise ValueError(f'Unknown shape backend: {backend}')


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
                raise ValueError('A triangle collapses at Embree precision; rebase coordinates or use rtree')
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
        for owner, ix in _candidates(self.tree, rays, np.arange(first.size)):
            inst, inv = self.scene.instances[owner], self.inverse[owner]
            orig = (rays.origins[ix]-inst.position) @ inv.T
            dirs = rays.directions[ix] @ inv.T  # do not renormalize: t remains world distance
            hit = self.accel[inst.mesh][0].run(_float32(orig), _float32(dirs), output=1)
            ok = hit['geomID'] >= 0
            face, ix = hit['primID'][ok], ix[ok]
            normals = self.normals[inst.mesh][face]
            den = np.einsum('ij,ij->i', normals, dirs[ok])
            if (den == 0).any():
                raise ValueError('Cannot refine parallel Embree hit')
            t = np.einsum('ij,ij->i', self.scene.meshes[inst.mesh][face, 0]-orig[ok], normals)/den
            if not np.isfinite(t).all():
                raise ValueError('Nonfinite refined hit')
            t, ix = t[t >= 0], ix[t >= 0]
            old = first[ix]
            second[ix] = np.minimum(second[ix], np.maximum(old, t))
            ids[ix[t < old]] = owner
            first[ix] = np.minimum(old, t)
        valid = np.isfinite(first)
        ids[valid & (second <= first+TIE_LDU)] = AMBIGUOUS
        first[~valid] = np.nan
        return Hits(first, ids)


class TriangleOracle:
    """Independent float64 all-hit implementation; slow on oblique dense views."""
    def __init__(self, scene):
        from trimesh.triangles import bounds_tree, normals
        if sum(len(scene.meshes[i.mesh]) for i in scene.instances) > 2_000_000:
            raise ValueError('Oracle exceeds two million placed faces; use embree or measure a smaller assembly')
        meshes = [scene.meshes[i.mesh] @ i.matrix.T+i.position for i in scene.instances]
        self.tri = np.concatenate(meshes)
        self.owner = np.repeat(np.arange(len(meshes), dtype=np.int32), [len(m) for m in meshes])
        self.normals, valid = normals(self.tri)
        if not valid.all():
            raise ValueError('Oracle rejects degenerate world triangle')
        self.tree = bounds_tree(self.tri)

    def cast(self, rays):
        from trimesh.ray.ray_triangle import ray_triangle_id
        depth = np.full(len(rays.origins), np.inf)
        ids = np.full(depth.size, MISS, dtype=np.int32)
        for start in range(0, depth.size, 64):
            o, d = rays.origins[start:start+64], rays.directions[start:start+64]
            face, ray, pts = ray_triangle_id(self.tri, o, d, self.normals, self.tree)
            if not len(face):
                continue
            t = np.einsum('ij,ij->i', pts-o[ray], d[ray])
            ok = t >= 0
            t, ray, face = t[ok], ray[ok]+start, face[ok]
            np.minimum.at(depth, ray, t)
            tied = t <= depth[ray]+TIE_LDU
            ray, owners = ray[tied], self.owner[face[tied]]
            ids[ray] = owners
            ids[ray[ids[ray] != owners]] = AMBIGUOUS
        depth[~np.isfinite(depth)] = np.nan
        return Hits(depth, ids)
