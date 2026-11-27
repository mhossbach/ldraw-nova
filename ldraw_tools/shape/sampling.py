"""Version-one sampler. Only the sampler and the visualization know about pixels."""
from itertools import product

import numpy as np

from .core import Rays, finite

MAX_PIXELS = 4_194_304


class Orthographic:
    def __init__(self, *, corner, u, v, direction, pitch, width, height):
        self.corner = finite(corner, 'corner')
        basis = finite([u, v, direction], 'sensor axes')
        if (self.corner.shape != (3,) or basis.shape != (3, 3) or
                not np.allclose(basis @ basis.T, np.eye(3), rtol=0, atol=3e-6)):
            raise ValueError('Expected corner and three orthonormal sensor axes')
        # Polar factor preserves the handedness of rounded sensor frames.
        if not np.allclose(basis @ basis.T, np.eye(3), rtol=0, atol=1e-14):
            left, _, right = np.linalg.svd(basis)
            basis = left @ right
        self.u, self.v, self.direction = basis
        if type(width) is not int or type(height) is not int or min(width, height) < 1 or width*height > MAX_PIXELS:
            raise ValueError(f'Expected positive integer sensor dimensions, at most {MAX_PIXELS} pixels')
        if isinstance(pitch, bool) or not isinstance(pitch, (int, float, np.floating)) or not np.isfinite(pitch) or pitch <= 0:
            raise ValueError('Pixel pitch must be positive and finite in LDU')
        self.pitch, self.shape = pitch, (height, width)

    @classmethod
    def fitted(cls, name, bounds):
        """Frame only the registered target, so changing the model cannot move a ray."""
        direction, down = {
            'top': ([0, 1, 0], [0, 0, 1]), 'front': ([0, 0, -1], [0, 1, 0]),
            'side': ([-1, 0, 0], [0, 1, 0]), 'iso': ([-1, 1, -1], [0, 1, 0]),
        }[name]
        d = direction / np.linalg.norm(direction)
        u = np.cross(d, down)
        u /= np.linalg.norm(u)
        v = np.cross(u, d)
        axes = np.array([u, v, d])
        corners = np.array(list(product(*zip(bounds['min'], bounds['max'])))) @ axes.T
        lo, hi = corners.min(0), corners.max(0)
        # Cover a flat or edge-on target too. Two pixels of margin on each side.
        pitch = max((hi-lo)[:2].max(), 1.) / 256
        width, height = np.ceil((hi-lo)[:2] / pitch).astype(int) + 4
        return cls(corner=(lo - 2*pitch) @ axes, u=u, v=v, direction=d, pitch=pitch,
                   width=int(width), height=int(height))

    def cuts_bounds(self, bounds):
        corners = np.array(list(product(*zip(bounds['min'], bounds['max']))))
        distances = (corners-self.corner) @ self.direction
        return distances.min() <= 0 <= distances.max()

    def spec(self, name):
        height, width = self.shape
        return dict(kind='orthographic', name=name, corner=self.corner.tolist(), u=self.u.tolist(),
                    v=self.v.tolist(), direction=self.direction.tolist(), pitch=self.pitch, width=width, height=height)

    def rays_at(self, indices):
        y, x = np.divmod(indices, self.shape[1])
        origins = self.corner + self.pitch*((x[:, None]+.5)*self.u + (y[:, None]+.5)*self.v)
        return Rays(origins, self.direction)

    def batches(self, size=8192):
        h, w = self.shape
        for start in range(0, h*w, size):
            yield self.rays_at(np.arange(start, min(start+size, h*w)))
