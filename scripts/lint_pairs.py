"""Build the advisory pair catalogue offline: python -m scripts.lint_pairs OUTPUT."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
import json
from importlib.metadata import version
from pathlib import Path
import re
import sys
import time

import numpy as np
from ldraw import Piece
from ldraw.lines import Quadrilateral, Triangle

from ldraw_tools.common import get_parts
from ldraw_tools.lint_catalogue import TURNS, fingerprint
from ldraw_tools.lint_runs import FAMILY

# Names constrain the survey, not the equivalence checks. The horizontal
# search uses measured outlines; plain stacks also require a reviewed source.
SCOPE = {'Brick', 'Plate', 'Tile', 'Slope', 'Wedge', 'Wing', 'Bracket', 'Panel', 'Arch', 'Window'}
LIMITS = (480, 80, 480)
HALF_PITCH = 10  # LDU between centred origins of odd/even stud counts
GRID = 0.05  # LDU: snap near-integral catalogue extrema, not installed poses
DEPTH = 0.25  # LDU: maximum sampled surface deviation
EDGE = 2  # LDU: corner breaks at the disappearing seam, checked separately


def in_scope(code, description):
    return bool(re.fullmatch(r'\d+[a-z]?', code) and
                (description.partition(' ')[0] in SCOPE or description.startswith('Technic Brick ')))


def xyz(v):
    return v.x, v.y, v.z


def mesh_reader(parts):
    """Expand parsed LDraw faces, not edges or optional-line control points."""
    @lru_cache(maxsize=512)
    def triangles(code):
        part = parts.find_part(code=code)
        if part is None:
            return None
        faces, chunks = [], []
        for obj in part.objects:
            if isinstance(obj, Piece):
                sub = triangles(obj.part)
                if sub is None or (len(sub) and obj.colour.code != 16):
                    return None
                if len(sub):
                    chunks.append(sub @ np.asarray(obj.matrix.rows).T + xyz(obj.position))
            elif isinstance(obj, (Triangle, Quadrilateral)):
                if obj.colour.code != 16:
                    return None
                pts = list(map(xyz, obj.points))
                faces.append(pts[:3])
                if len(pts) == 4:
                    faces.append([pts[0], pts[2], pts[3]])
        chunks.append(np.asarray(faces, float).reshape(-1, 3, 3))
        return np.concatenate(chunks)
    return triangles


def depths(triangles, size, axes):
    """First hits from both sides at 1 LDU pixel centres, using barycentric coordinates."""
    w, h, length = size[list(axes)]
    near = np.full((w, h), np.inf)
    far = near.copy()
    for start in range(0, len(triangles), 256):
        t = triangles[start:start+256][:, :, axes]
        lo = np.maximum(np.ceil(t[:, :, :2].min(1) - 0.500001).astype(int), 0)
        hi = np.minimum(np.floor(t[:, :, :2].max(1) + 0.500001).astype(int), [w, h])
        a, b, c = t.transpose(1, 0, 2)
        b, c = b-a, c-a
        det = b[:, 0]*c[:, 1] - b[:, 1]*c[:, 0]
        ext = np.maximum(hi-lo, 0)
        counts = np.where(abs(det) > 1e-9, ext.prod(1), 0)
        i = np.repeat(np.arange(len(t)), counts)
        offset = np.arange(len(i)) - (np.cumsum(counts)-counts)[i]
        x, y = lo[i, 0] + offset // ext[i, 1], lo[i, 1] + offset % ext[i, 1]
        dx, dy = x+0.5-a[i, 0], y+0.5-a[i, 1]
        u = (dx*c[i, 1]-dy*c[i, 0])/det[i]
        v = (dy*b[i, 0]-dx*b[i, 1])/det[i]
        hit = (u >= -1e-7) & (v >= -1e-7) & (u+v <= 1.0000001)
        depth = a[i, 2] + u*b[i, 2] + v*c[i, 2]
        np.minimum.at(near, (x[hit], y[hit]), depth[hit])
        np.minimum.at(far, (x[hit], y[hit]), length-depth[hit])
    return near, far


@dataclass
class View:
    code: str
    turn: int
    origin: np.ndarray
    top: np.ndarray
    bottom: np.ndarray
    left: np.ndarray
    right: np.ndarray
    front: np.ndarray
    back: np.ndarray

    @property
    def width(self):
        return len(self.top)

    def rotated(self):
        x, y, z = self.origin
        return View(self.code, self.turn+1, np.array([z, y, self.width-x]),
                    np.rot90(self.top, -1), np.rot90(self.bottom, -1), self.front[::-1],
                    self.back[::-1], self.right, self.left)

    def pose(self, shift=0):
        return [self.code, self.turn, (self.origin + [shift, 0, 0]).tolist()]

    def key(self, sl):
        # Hash the three silhouettes that concatenate along the join axis.
        return (self.left.shape, len(self.top[sl]), *(np.packbits(np.isfinite(m[sl][EDGE:-EDGE])).tobytes()
                                                     for m in (self.top, self.front, self.back)))


def view(code, triangles, excluded=None):
    def skip(reason):
        if excluded is not None:
            excluded[reason] += 1

    if triangles is None or not len(triangles):
        return skip('unavailable_or_coloured_mesh')
    # The image is an enclosing canvas, not the nominal stud footprint. Pad
    # fractional edges outward, without rounding the actual mesh coordinates.
    lo = np.floor(triangles.min((0, 1)) + GRID).astype(int)
    hi = np.ceil(triangles.max((0, 1)) - GRID).astype(int)
    size = hi-lo
    if (size <= 0).any() or min(size[0], size[2]) < 20:
        return skip('narrow_or_empty')
    if (size > LIMITS).any():
        return skip('size_limit')
    t = triangles-lo
    return View(code, 0, -lo, *depths(t, size, (0, 2, 1)),
                *depths(t, size, (2, 1, 0)), *depths(t, size, (0, 1, 2)))


def matches(a, b):
    return np.allclose(a, b, rtol=0, atol=DEPTH)


def fits(part, target, sl):
    interior = slice(EDGE, -EDGE)
    return (matches(part.front[interior], target.front[sl][interior])
            and matches(part.back[interior], target.back[sl][interior])
            and (matches(part.top[interior], target.top[sl][interior])
                 or matches(part.bottom[interior], target.bottom[sl][interior])))


def close_seam(surface, expected, x):
    """Allow filling small edge breaks only where the target continues BOTH shoulders."""
    band = slice(x-EDGE, x+EDGE)
    count = 0
    for edge in (slice(EDGE), slice(-EDGE, None)):
        old, new = surface[band, edge], expected[band, edge]
        fill = ((old > new+DEPTH) & (np.isinf(old) | (old <= new+1))
                & np.isclose(new, surface[x-EDGE-1, edge], atol=DEPTH, rtol=0)
                & np.isclose(new, surface[x+EDGE, edge], atol=DEPTH, rtol=0))
        count += int(fill.sum())
        old[fill] = new[fill]
    return count


def seam_points(join):
    """Four boundary witnesses (z, y) at the abutting face, in canonical LDU."""
    points = []
    for mask in (join, join.T):
        for end in (False, True):
            rows = np.flatnonzero(mask.any(axis=1))
            row = rows[-1 if end else 0]
            cols = np.flatnonzero(mask[row])
            point = [int(row)+int(end), float(cols[len(cols)//2])+0.5]
            points.append(point if mask is join else point[::-1])
    return points


def verify(a, b, target):
    """Compose the axial maps too: a recess can expose the other member."""
    if not matches(np.minimum(a.left, a.width+b.left), target.left):
        return None
    if not matches(np.minimum(b.right, b.width+a.right), target.right):
        return None
    join = (a.right <= GRID) & (b.left <= GRID)
    if not join.any():
        return None
    top = np.vstack((a.top, b.top))
    bottom = np.vstack((a.bottom, b.bottom))
    seam_changes = close_seam(top, target.top, a.width)
    for side in ('front', 'back'):
        surface = np.vstack((getattr(a, side), getattr(b, side)))
        expected = getattr(target, side)
        seam_changes += close_seam(surface, expected, a.width)
        if not matches(surface, expected):
            return None
    # Permit a cavity on only one face. Require its outer rim, and never
    # excuse changed raised detail (e.g. studs) as an upper recess.
    upper = ~np.isclose(top, target.top, rtol=0, atol=DEPTH)
    lower = ~np.isclose(bottom, target.bottom, rtol=0, atol=DEPTH)
    if upper.any() and lower.any():
        return None
    diff = upper | lower
    if diff[[0, -1]].any() or diff[:, [0, -1]].any():
        return None
    rim = np.maximum(target.top[0], target.top[-1])
    if (upper & (np.minimum(top, target.top) < rim-DEPTH)).any():
        return None
    return dict(left=a.pose(), right=b.pose(a.width), target=target.pose(), seam_x=a.width,
                samples=seam_points(join), contact_samples=int(join.sum()),
                top_changed=int(upper.sum()), bottom_changed=int(lower.sum()), seam_changes=seam_changes)


def search(views, counts):
    index = defaultdict(list)
    widths = defaultdict(set)
    for v in views:
        index[v.key(slice(None))].append(v)
        widths[v.left.shape].add(v.width)
    for t in views:
        if t.turn >= 2:
            continue
        # A clip, wheel pin or tapered wing can move either outer edge off
        # pitch. Index feasible cuts, then test the reference lattice instead.
        spans = widths[t.left.shape]
        for x in sorted(w for w in spans if t.width-w in spans):
            left, right = slice(None, x), slice(x, None)
            aa, bb = index.get(t.key(left), ()), index.get(t.key(right), ())
            if not aa or not bb:
                continue
            counts['silhouette_pairs'] += len(aa)*len(bb)
            aa = [a for a in aa if fits(a, t, left)]
            bb = [b for b in bb if fits(b, t, right)]
            for a in aa:
                if np.any((a.origin-t.origin) % HALF_PITCH):
                    continue
                for b in bb:
                    if np.any((b.origin+[x, 0, 0]-t.origin) % HALF_PITCH):
                        continue
                    counts['depth_pairs'] += 1
                    rule = verify(a, b, t)
                    if rule:
                        yield rule


def interfaces(features, pose):
    _, turn, at = pose
    rotation = TURNS[turn]
    return Counter((str(f.kind), str(f.role), tuple(np.round(rotation @ xyz(f.position)+at, 3)),
                    tuple(np.round(rotation @ xyz(f.axis), 3)), repr(f.profile)) for f in features)


def period(view, ports):
    """Only collapse yaw symmetries that preserve all six maps and raw interfaces."""
    other = view
    for turn in (1, 2):
        other = other.rotated()
        if not np.array_equal(view.origin, other.origin) or view.top.shape != other.top.shape:
            continue
        if not all(np.allclose(getattr(view, side), getattr(other, side), rtol=0, atol=1e-6)
                   for side in ('top', 'bottom', 'front', 'back', 'left', 'right')):
            continue
        if interfaces(ports, (view.code, turn, 0)) == interfaces(ports, (view.code, 0, 0)):
            return turn
    return 4


def relative_key(a, b, target, symmetry):
    """Express the other member and the target in a's frame, independent of the chosen cut."""
    code, turn, at = a
    def local(pose, period):
        name, yaw, pos = pose
        return name, (yaw-turn) % period, tuple(TURNS[turn].T @ (np.asarray(pos)-at))
    return code, local(b, 4), local(target, symmetry)


def stacks(views, read, parts):
    """Only homogeneous full-footprint lifts: two/three bricks or three plates."""
    targets = defaultdict(list)
    for v in views:
        if v.turn == 0 and (FAMILY.get(v.code) == 'brick' or re.fullmatch(
                r'Brick +\d+ x +\d+ x +[23](?: without Understud)?', parts.by_code[v.code])):
            targets[v.top.shape, v.left.shape[1]].append(v)
    for v in views:
        family = FAMILY.get(v.code)
        if v.turn or family not in ('brick', 'plate'):
            continue
        lift = 24 if family == 'brick' else 8
        for count in ((2, 3) if family == 'brick' else (3,)):
            possible = targets.get((v.top.shape, lift*count+4))
            if not possible:
                continue
            # Internal studs overlap the next body's bounding box. Project
            # the actual union, rather than concatenating boxes or slices.
            union = view(v.code, np.concatenate([read(v.code)+[0, i*lift, 0] for i in range(count)]))
            for t in possible:
                if not np.array_equal(v.origin, t.origin) or not all(
                        matches(getattr(union, side), getattr(t, side))
                        for side in ('top', 'left', 'right', 'front', 'back')):
                    continue
                lower = ~np.isclose(union.bottom, t.bottom, rtol=0, atol=DEPTH)
                if lower[[0, -1]].any() or lower[:, [0, -1]].any():
                    continue
                yield dict(source=v.code, target=t.code, count=count, lift=lift,
                           span=list(map(int, v.top.shape)), bottom_changed=int(lower.sum()))


def layout(rule, members, target, ports, coverage):
    old = Counter()
    for pose in members:
        old.update(interfaces(ports[pose[0]], pose))
    new = interfaces(ports[target[0]], target)
    status = ('incomplete' if any(coverage[p[0]] != 'complete' for p in (*members, target)) else
              'matching' if old == new else 'different')
    rule.update(layout=status, removed=(old-new).total(), added=(new-old).total())


def build(parts, codes):
    codes = sorted(set(codes))
    counts = Counter(library=len(parts.by_code), scoped=len(codes))
    read = mesh_reader(parts)
    views = []
    excluded = Counter()
    for code in codes:
        v = view(code, read(code), excluded)
        if v is not None:
            for _ in range(4):
                views.append(v)
                v = v.rotated()
            counts['rasterized'] += 1
    vertical = list(stacks(views, read, parts))
    read.cache_clear()
    counts['orientations'] = len(views)
    rules = list(search(views, counts))
    hashes, coverage, ports = {}, {}, {}
    stack_codes = {r[k] for r in vertical for k in ('source', 'target')}
    for code in sorted({r[k][0] for r in rules for k in ('left', 'right', 'target')} | stack_codes):
        g = parts.geometry(code)
        hashes[code] = fingerprint(g)
        coverage[code] = str(g.connection_metadata.coverage)
        ports[code] = g.connections
    targets = {r['target'][0] for r in rules}
    needs_period = targets | {r['source'] for r in vertical}
    symmetry = {v.code: period(v, ports[v.code]) for v in views if v.turn == 0
                and v.code in needs_period and coverage[v.code] == 'complete'}
    for r in vertical:
        r['period'] = symmetry.get(r['source'], 4)
        members = [(r['source'], 0, [0, i*r['lift'], 0]) for i in range(r['count'])]
        layout(r, members, (r['target'], 0, 0), ports, coverage)
    counts['stacks'] = len(vertical)
    unique = {}
    counts['verified_poses'] = len(rules)
    for r in rules:
        a, b, t = (r[k] for k in ('left', 'right', 'target'))
        turns = symmetry.get(t[0], 4)
        key = min(relative_key(a, b, t, turns), relative_key(b, a, t, turns))
        if key in unique:
            continue
        unique[key] = r
        layout(r, (a, b), t, ports, coverage)
        counts[r['layout']] += 1
    return dict(schema=2, reader=version('pyldraw3'), pitch_ldu=1, depth_tolerance_ldu=DEPTH,
                counts=dict(counts), excluded=dict(excluded), fingerprints=hashes,
                half_turn_targets=sorted(k for k in targets if symmetry.get(k, 4) <= 2),
                stacks=vertical, pairs=list(unique.values()))


def encode(catalogue):
    """One sorted pose per line; timings, checkout paths and timestamps are not inputs."""
    header = {k: v for k, v in catalogue.items() if k != 'pairs'}
    rows = ',\n'.join('    '+json.dumps(r, sort_keys=True, separators=(',', ':')) for r in catalogue['pairs'])
    return (json.dumps(header, sort_keys=True, indent=2)[:-2]+',\n  "pairs": [\n'+rows+'\n  ]\n}\n').encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    start = time.perf_counter()
    parts = get_parts()
    codes = [k for k, desc in parts.by_code.items() if in_scope(k, desc)]
    result = build(parts, codes)
    args.output.write_bytes(encode(result))
    print(result['counts'], len(result['pairs']), 'horizontal rules;', round(time.perf_counter()-start, 2), 's')
    if sys.platform == 'linux':
        import resource
        print(round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024), 'MiB peak RSS')


if __name__ == '__main__':
    main()
