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
    if data['schema'] != 2:
        raise ValueError('Unsupported lint pair catalogue')
    rules = defaultdict(list)
    symmetric = set(data['half_turn_targets'])
    for rule in data['pairs']:
        a, b = rule['left'][0], rule['right'][0]
        rule['half_turn'] = rule['target'][0] in symmetric
        rules[a].append(rule)
        rules.setdefault(b, [])
    stacks = defaultdict(list)
    for rule in data['stacks']:
        stacks[rule['source']].append(rule)
        rules.setdefault(rule['source'], [])
    return rules, data['fingerprints'], data['reader'], stacks


def current(item, checks):
    code = item.occurrence.part_code.casefold()
    key = ('catalogue', code)
    if key not in checks:
        _, hashes, reader, _ = catalogue()
        checks[key] = version('pyldraw3') == reader and fingerprint(item.local) == hashes.get(code)
    return checks[key]


def neighbours(positions, poses, code, expected):
    # Check adjacent buckets too when transforms round across an integer.
    cells = [range(int(np.floor(v-EPS)), int(np.floor(v+EPS))+1) for v in expected]
    for cell in product(*cells):
        for j in positions.get((code, cell), ()):
            if np.max(abs(poses[j][2]-expected)) <= EPS:
                yield j, poses[j][1]


def stack_members(i, rule, positions, poses):
    """Follow the local down axis. Only verified whole-mould yaw symmetries may differ."""
    code, matrix, at = poses[i]
    rotations = [matrix @ TURNS[t] for t in range(0, 4, rule['period'])]
    ordered = []
    for level in range(rule['count']):
        expected = at + matrix[:, 1]*(level*rule['lift'])
        matches = list(neighbours(positions, poses, code, expected))
        if len(matches) != 1:
            return None
        j, actual = matches[0]
        if not any(np.max(abs(actual-r)) <= 1e-6 for r in rotations):
            return None
        ordered.append(j)
    return ordered


def runs(members, regular, skipped, *, lateral, stacks):
    """Prefer reviewed runs. Match remaining pairs by relative pose, not source order."""
    reviewed = {i: o for i, o in members.items() if o.occurrence.part_code.casefold() in SUPPORTED}
    covered = set()
    for run in discover(reviewed, regular, skipped):
        if len(run.members) == 2:
            covered.add(run.members)
        yield run

    rules, _, _, stack_rules = catalogue()
    eligible = rules if lateral else stack_rules
    positions = defaultdict(list)
    poses = {}
    for i, item in members.items():
        occ = item.occurrence
        code = occ.part_code.casefold()
        matrix = np.asarray(occ.piece.matrix.rows)
        if code not in eligible or not proper(matrix):
            continue
        at = np.asarray(jsonable(occ.piece.position))
        poses[i] = code, matrix, at
        positions[code, tuple(np.floor(at))].append(i)

    present = {code for code, _, _ in poses.values()}
    seen = set()
    for i, (code, matrix, at) in poses.items():
        for rule in (rules[code] if lateral else ()):
            other, turn, offset = rule['right']
            if other not in present:
                continue
            _, left_turn, origin = rule['left']
            rotation = matrix @ TURNS[left_turn].T
            expected = at + rotation @ (np.asarray(offset)-origin)
            for j, actual in neighbours(positions, poses, other, expected):
                ids = tuple(sorted((i, j)))
                if i == j or ids in covered or np.max(abs(actual-rotation @ TURNS[turn])) > 1e-6:
                    continue
                target, yaw, pivot = rule['target']
                centre = at + rotation @ (np.asarray(pivot)-origin)
                orientation = rotation @ TURNS[yaw]
                # Outward-facing identical members can match from both ends.
                # Collapse a reversed pose only with verified target symmetry.
                pose = tuple(orientation.round(6).flat)
                if rule['half_turn'] and code == other:
                    pose = min(pose, tuple((orientation @ TURNS[2]).round(6).flat))
                key = ids, target, tuple(centre.round(6)), pose
                if key in seen:
                    continue
                seen.add(key)
                proposal = dict(ref=target+'.dat', at=clean(centre), matrix=clean(orientation))
                axis = TURNS[left_turn][0]
                yield Run('catalogue', ids, proposal, -len(seen), 0,
                          ((i, j, int(abs(axis).argmax()), int(axis.sum())),), rule)

    if not stacks:
        return
    row = -len(seen)
    for i, (code, matrix, at) in poses.items():
        for rule in stack_rules.get(code, ()):
            ordered = stack_members(i, rule, positions, poses)
            if ordered:
                row -= 1
                # Retain the first authored ID, but anchor the target at the physical top.
                proposal = dict(ref=rule['target']+'.dat', at=clean(at), matrix=clean(matrix))
                seams = tuple((a, b, 1, 1) for a, b in zip(ordered, ordered[1:]))
                yield Run('stack', tuple(sorted(ordered)), proposal, row, 0, seams, rule)


def witnesses(rule):
    """Convert canonical join boundary samples to the left member's local frame."""
    if 'lift' in rule:
        x, z = rule['span']
        for sign in (-1, 1):
            for offset in range(10, x, 20):
                yield np.array([offset-x/2, rule['lift'], sign*z/2]), np.array([0, 0, sign])
            for offset in range(10, z, 20):
                yield np.array([sign*x/2, rule['lift'], offset-z/2]), np.array([sign, 0, 0])
        return
    _, turn, at = rule['left']
    normals = ((0, 0, -1), (0, 0, 1), (0, -1, 0), (0, 1, 0))
    for (z, y), normal in zip(rule['samples'], normals, strict=True):
        delta = np.array([rule['seam_x'], y, z])-at
        yield TURNS[turn].T @ delta, TURNS[turn].T @ normal
