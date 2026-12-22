"""Shared identity and pose convention for the generated consolidation catalogue."""
from collections import defaultdict
from functools import cache
import hashlib
from importlib.metadata import version
from itertools import product
import json

import numpy as np

from .common import DATA, jsonable
from .lint_runs import EPS, QUARTER, SUPPORTED, Run, discover
from .placement import clean, proper

TURNS = tuple(np.linalg.matrix_power(QUARTER, i) for i in range(4))


def fingerprint(local):
    """Bind offline evidence to the expanded local geometry and connector revision."""
    points = np.fromiter((v for p in local.points for v in (p.x, p.y, p.z)), dtype='<f8')
    digest = hashlib.sha256(points.tobytes())
    digest.update(str(local.connection_metadata.coverage if local.connection_metadata else None).encode())
    for f in local.connections:
        digest.update(repr((f.kind, f.role, f.position, f.axis, f.profile, f.confidence, f.source)).encode())
    return digest.hexdigest()


@cache
def catalogue():
    data = json.loads((DATA/'lint-pairs.json').read_bytes())
    if data['schema'] != 1:
        raise ValueError('Unsupported lint pair catalogue')
    rules = defaultdict(list)
    for rule in data['pairs']:
        a, b = rule['left'][0], rule['right'][0]
        rules[a].append(rule)
        rules.setdefault(b, [])
    return rules, data['fingerprints'], data['reader']


def current(item, checks):
    code = item.occurrence.part_code.casefold()
    key = ('catalogue', code)
    if key not in checks:
        _, hashes, reader = catalogue()
        checks[key] = version('pyldraw3') == reader and fingerprint(item.local) == hashes[code]
    return checks[key]


def runs(members, regular, skipped):
    """Prefer reviewed runs. Match remaining pairs by relative pose, not source order."""
    reviewed = {i: o for i, o in members.items() if o.occurrence.part_code.casefold() in SUPPORTED}
    covered = set()
    for run in discover(reviewed, regular, skipped):
        if len(run.members) == 2:
            covered.add(run.members)
        yield run

    rules, _, _ = catalogue()
    positions = defaultdict(list)
    poses = {}
    for i, item in members.items():
        occ = item.occurrence
        code = occ.part_code.casefold()
        matrix = np.asarray(occ.piece.matrix.rows)
        if code not in rules or not proper(matrix):
            continue
        at = np.asarray(jsonable(occ.piece.position))
        poses[i] = code, matrix, at
        positions[code, tuple(np.floor(at))].append(i)

    present = {code for code, _, _ in poses.values()}
    seen = set()
    for i, (code, matrix, at) in poses.items():
        for rule in rules[code]:
            other, turn, offset = rule['right']
            if other not in present:
                continue
            _, left_turn, origin = rule['left']
            rotation = matrix @ TURNS[left_turn].T
            expected = at + rotation @ (np.asarray(offset)-origin)
            # Check adjacent buckets too when transforms round across an integer.
            cells = [range(int(np.floor(v-EPS)), int(np.floor(v+EPS))+1) for v in expected]
            for cell in product(*cells):
                for j in positions.get((other, cell), ()):
                    ids = tuple(sorted((i, j)))
                    if i == j or ids in covered:
                        continue
                    _, actual, point = poses[j]
                    if (np.max(abs(point-expected)) > EPS or
                            np.max(abs(actual-rotation @ TURNS[turn])) > 1e-6):
                        continue
                    target, yaw, pivot = rule['target']
                    centre = at + rotation @ (np.asarray(pivot)-origin)
                    orientation = rotation @ TURNS[yaw]
                    key = ids, target, tuple(centre.round(6)), tuple(orientation.round(6).flat)
                    if key in seen:
                        continue
                    seen.add(key)
                    proposal = dict(ref=target+'.dat', at=clean(centre), matrix=clean(orientation))
                    axis = TURNS[left_turn][0]
                    yield Run('catalogue', ids, proposal, -len(seen), 0,
                              ((i, j, int(abs(axis).argmax()), int(axis.sum())),), rule)


def witnesses(rule):
    """Convert canonical join boundary samples to the left member's local frame."""
    _, turn, at = rule['left']
    normals = ((0, 0, -1), (0, 0, 1), (0, -1, 0), (0, 1, 0))
    for (z, y), normal in zip(rule['samples'], normals, strict=True):
        delta = np.array([rule['seam_x'], y, z])-at
        yield TURNS[turn].T @ delta, TURNS[turn].T @ normal
