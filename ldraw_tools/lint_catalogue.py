"""Shared identity and pose convention for the generated consolidation catalogue."""
import hashlib

import numpy as np

from .lint_runs import QUARTER

TURNS = tuple(np.linalg.matrix_power(QUARTER, i) for i in range(4))


def fingerprint(local):
    """Bind offline evidence to the expanded local geometry and connector revision."""
    points = np.fromiter((v for p in local.points for v in (p.x, p.y, p.z)), dtype='<f8')
    digest = hashlib.sha256(points.tobytes())
    digest.update(str(local.connection_metadata.coverage if local.connection_metadata else None).encode())
    for f in local.connections:
        digest.update(repr((f.kind, f.role, f.position, f.axis, f.profile, f.confidence, f.source)).encode())
    return digest.hexdigest()
