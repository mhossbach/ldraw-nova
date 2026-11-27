"""Measurement primitives; no LDraw, projection or acceleration-library dependencies."""
from dataclasses import dataclass

import numpy as np

MISS = -1
AMBIGUOUS = -2
# Six-place placement matrices introduce order 1e-5 LDU drift on ordinary parts.
TIE_LDU = 1e-4


def finite(value, name):
    a = np.asarray(value, dtype=np.float64)
    if not np.isfinite(a).all():
        raise ValueError(f'{name} must be finite')
    return a


def nondegenerate(tri):
    """Drop zero-area faces in their native frame, before transforming vertices."""
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    if not np.isfinite(normals).all():
        raise ValueError('Nonfinite triangle normal')
    valid = normals.any(axis=1)
    return tri if valid.all() else tri[valid]


def mesh(value):
    tri = finite(value, 'triangles')
    if tri.ndim != 3 or tri.shape[1:] != (3, 3) or not len(tri):
        raise ValueError('Expected nonempty triangle array (N, 3, 3)')
    tri = nondegenerate(tri)
    if not len(tri):
        raise ValueError('Degenerate geometry: no measurable faces')
    return tri


@dataclass
class Instance:
    """Physical owner = index in scene.instances, never an index of a subprimitive."""
    mesh: int
    matrix: np.ndarray
    position: np.ndarray


@dataclass
class Scene:
    meshes: list
    instances: list[Instance]

    def __post_init__(self):
        self.meshes = [mesh(m) for m in self.meshes]
        if not self.instances:
            raise ValueError('No physical geometry to measure')
        for inst in self.instances:
            if not 0 <= inst.mesh < len(self.meshes):
                raise ValueError('Unknown local mesh')
            inst.matrix = finite(inst.matrix, 'matrix')
            inst.position = finite(inst.position, 'position')
            if (inst.position.shape != (3,) or inst.matrix.shape != (3, 3) or
                    np.linalg.cond(inst.matrix) > 1e10):
                raise ValueError('Invalid or ill-conditioned placement')

    def bounds(self):
        """Tight world AABB, sharing extents for repeated orientations."""
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
        oriented = {}
        for inst in self.instances:
            key = inst.mesh, inst.matrix.tobytes()
            if key not in oriented:
                points = self.meshes[inst.mesh].reshape(-1, 3)
                if not np.array_equal(inst.matrix, np.eye(3)):
                    points = points @ inst.matrix.T
                oriented[key] = points.min(0), points.max(0)
            a, b = oriented[key]
            lo = np.minimum(lo, a + inst.position)
            hi = np.maximum(hi, b + inst.position)
        return dict(min=lo.tolist(), max=hi.tolist(), size=(hi-lo).tolist())

    @classmethod
    def single(cls, triangles):
        return cls([triangles], [Instance(0, np.eye(3), np.zeros(3))])


@dataclass
class Rays:
    """Unordered samples. Every origin has its own unit direction; distance is in LDU."""
    origins: np.ndarray
    directions: np.ndarray

    def __post_init__(self):
        self.origins = finite(self.origins, 'ray origins')
        if self.origins.ndim != 2 or self.origins.shape[1] != 3:
            raise ValueError('Expected ray origins (N, 3)')
        dirs = finite(self.directions, 'ray directions')
        if dirs.shape not in ((3,), self.origins.shape) or not np.allclose(
                np.linalg.norm(dirs, axis=-1), 1, rtol=0, atol=1e-10):
            raise ValueError('Expected unit direction per ray')
        self.directions = np.broadcast_to(dirs, self.origins.shape)


@dataclass
class Hits:
    depth: np.ndarray   # NaN = miss; finite even when ownership is ambiguous
    first: np.ndarray   # physical owner of the nearest resolved hit, or MISS
    alternate: np.ndarray   # second distinct owner within TIE_LDU, otherwise MISS

    @property
    def owner(self):
        return np.where(self.alternate != MISS, AMBIGUOUS, self.first)


def compare(reference, actual):
    """Sample-wise comparison, independent of arrangement on any sensor/grid."""
    ref, act = np.isfinite(reference.depth), np.isfinite(actual.depth)
    return dict(reference=reference.depth, actual=actual.depth, delta=actual.depth-reference.depth,
                valid_reference=ref, valid_actual=act, both=ref & act, reference_only=ref & ~act,
                actual_only=act & ~ref, instance=actual.owner,
                instance_first=actual.first, instance_alt=actual.alternate)
