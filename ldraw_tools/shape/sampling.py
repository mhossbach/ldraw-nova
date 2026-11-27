"""Version-one sampler. Only the sampler and the visualization know about pixels."""
from itertools import product

import numpy as np

from .core import Rays, finite

MAX_PIXELS = 4_194_304


def box_corners(bounds):
    return np.array(list(product(*zip(bounds['min'], bounds['max']))))


class Orthographic:
    def __init__(self, *, corner, u, v, direction, pitch, width, height):
        self.corner = finite(corner, 'corner')
        basis = finite([u, v, direction], 'sensor axes')
        if (self.corner.shape != (3,) or basis.shape != (3, 3) or
                not np.allclose(basis @ basis.T, np.eye(3), rtol=0, atol=3e-6)):
            raise ValueError('Expected corner and three orthonormal sensor axes (keep at least six decimal places in unit vectors)')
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
    def fitted(cls, name, bounds, model_bounds=None):
        """Reference-fixed image grid; start the rays upstream of both surfaces."""
        # Directions point from camera to subject (opposite the offsets in
        # external.view_camera). Image rows increase opposite camera up.
        direction, down = {
            'top': ([0, 1, 0], [0, 0, -1]), 'front': ([0, 0, 1], [0, 1, 0]),
            'right': ([-1, 0, 0], [0, 1, 0]), 'iso': ([-1, 1, 1], [0, 1, 0]),
        }['right' if name == 'side' else name]
        d = direction / np.linalg.norm(direction)
        u = np.cross(down, d)
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        axes = np.array([u, v, d])
        corners = box_corners(bounds) @ axes.T
        lo, hi = corners.min(0), corners.max(0)
        pitch = max((hi-lo)[:2].max(), 1.) / 256
        # Keep the lateral margin constant across revisions (~5% of long side).
        pad = 13
        width, height = np.ceil((hi-lo)[:2] / pitch).astype(int) + 2*pad
        lo[:2] -= pad * pitch
        if model_bounds is not None:
            lo[2] = min(lo[2], (box_corners(model_bounds) @ d).min())
        lo[2] -= pitch  # clearance from the *nearer* bound, not a limit on protrusions
        return cls(corner=lo @ axes, u=u, v=v, direction=d, pitch=pitch,
                   width=int(width), height=int(height))

    def framing_warnings(self, bounds, label):
        offsets = box_corners(bounds) - self.corner
        depths = offsets @ self.direction
        if depths.max() < 0:
            yield f'Entire {label} bounds behind sensor plane; not measurable'
        elif depths.min() <= 0:
            yield f'Sensor plane intersects {label} bounds'
        h, w = self.shape
        for axis, size, dimension in ((self.u, w, 'column'), (self.v, h, 'row')):
            projected = offsets @ axis / self.pitch
            if projected.min() < -1e-8 or projected.max() > size + 1e-8:
                yield f'{label.capitalize()} bounds extend outside {dimension} range; coverage may be incomplete'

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
