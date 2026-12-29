"""Plate-local geometry of matched seats. No assumed mounts, loads or strength."""
from collections import Counter
from itertools import product
from math import hypot

import numpy as np

from .collision import oriented_box
from .common import jsonable

RULE = 'design.cantilever'


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def hull(points):
    """Andrew's monotone chain; CCW vertices without a repeated endpoint."""
    def half(points):
        chain = []
        for p in points:
            while len(chain) >= 2 and cross(*chain[-2:], p) <= 0:
                chain.pop()
            chain.append(p)
        return chain[:-1]
    ordered = sorted(set(points))
    return half(ordered) + half(reversed(ordered))


def distance(p, polygon):
    edges = list(zip(polygon, polygon[1:] + polygon[:1]))
    if all(cross(a, b, p) >= 0 for a, b in edges):
        return 0.0

    def segment(a, b):
        dx, dz = b[0]-a[0], b[1]-a[1]
        t = max(0, min(1, ((p[0]-a[0])*dx + (p[1]-a[1])*dz)/(dx*dx + dz*dz)))
        return hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dz)
    return min(segment(a, b) for a, b in edges)


def envelope(half, sites):
    """A nominal pitch cell per occupied position, clipped at the body outline."""
    x, z = half
    polygon = hull((max(-x, min(x, a+i)), max(-z, min(z, b+j)))
                   for a, b in {tuple(s['xz']) for s in sites}
                   for i, j in product((-10, 10), repeat=2))
    area = sum(a*d-b*c for (a, b), (c, d) in zip(polygon, polygon[1:] + polygon[:1]))/2
    arm, corner = max((distance(p, polygon), p) for p in product((-x, x), (-z, z)))
    return dict(hull_xz=polygon, unsupported_ldu2=4*x*z-area, max_overhang_ldu=arm,
                farthest_corner_xz=list(corner))


def snapshot(half, sites):
    metric = envelope(half, sites)
    rows, edges, gaps = {}, [], {}
    for axis, extent, coords in zip('xz', half, zip(*(s['xz'] for s in sites))):
        rows[axis] = values = sorted(set(coords))
        # Largest strip with no pitch cells anywhere across the plate, including interior gaps.
        gaps[axis] = max(0, values[0]-10+extent, extent-values[-1]-10,
                         *(b-a-20 for a, b in zip(values, values[1:])))
        if len(values) == 1 and extent > 10 and abs(values[0]) == extent-10:
            edges.append(('+' if values[0] > 0 else '-') + axis)
    return dict(metric, occupied=len(sites), faces={face: sum(s['face'] == face for s in sites)
                                                  for face in ('top', 'bottom')},
                grades=Counter(s['grade'] for s in sites), rows_ldu=rows,
                confined_to_edges=edges, max_empty_strip_ldu=gaps)


def observe(plate, sites, path, step, profile):
    occ = plate.occurrence
    half = [profile['x_studs']*10, profile['z_studs']*10]
    history, active = [], []
    # All contacts added together are compared with the same previous hull.
    changes = sorted({max(step, s['peer_step']) for s in sites if s['peer_step'] is not None})
    for at in changes:
        added = [i for i, s in enumerate(sites) if s['peer_step'] is not None and max(step, s['peer_step']) == at]
        outside = []
        if history:
            for i in added:
                gap = distance(sites[i]['xz'], history[-1]['hull_xz'])
                if gap:
                    outside.append(dict(site=i, distance_ldu=gap))
        active.extend(sites[i] for i in added)
        history.append(dict(step=at, added_sites=added, outside_previous=outside, **snapshot(half, active)))
    return dict(code=RULE, section=occ.source_model.name, line=occ.source_line, path=path,
                index=plate.index, ref=occ.reference, installed_step=step, body_half_xz=half,
                thickness_ldu=profile['height'], sites=sites, section_stages=history, completed=snapshot(half, sites))


def analyse(plates, scene, contacts, paths, steps, regular, complete, selected=None):
    """Screen installed plain plates against the original per-owner contact map.

    None means contacts were not checked; an empty map means none matched.
    Only peers in the same section instance have comparable local step numbers.
    Nonprojecting observations are counts-only unless selected by occurrence index.
    """
    counts, findings = Counter(), []
    result = dict(rule=RULE, outcomes=counts, findings=findings)
    if contacts is None or not plates:
        if plates:
            counts['contacts_not_checked'] = len(plates)
        return result
    unknown = [p for p in scene.occurrences if not complete(p)]
    lo = np.array([jsonable(p.bounds.min) for p in unknown])
    hi = np.array([jsonable(p.bounds.max) for p in unknown])
    result['incomplete_occurrences'] = len(unknown)
    for plate in plates:
        occ, idx = plate.occurrence, plate.index
        profile = regular[occ.part_code.casefold()]
        if unknown and ((lo <= np.array(jsonable(plate.bounds.max)) + 1).all(axis=1) &
                        (hi >= np.array(jsonable(plate.bounds.min)) - 1).all(axis=1)).any():
            counts['incomplete_connector_neighbourhood'] += 1
            continue
        if oriented_box(plate, profile) is None:
            counts['non_rigid_transform'] += 1
            continue
        rows = contacts.get(idx, ())
        if not rows:
            counts['no_observed_seats'] += 1
            continue
        if any({str(a.kind), str(b.kind)} != {'stud', 'stud_receptacle'} for a, _, b, _ in rows):
            counts['unsupported_contact_kind'] += 1
            continue
        sites = []
        matrix = np.array(occ.matrix.rows)
        origin = np.array(jsonable(occ.position))
        for own, peer, _, grade in rows:
            local = matrix.T @ (np.array(jsonable(own.position)) - origin)
            sites.append(dict(xz=np.round(local[[0, 2]], 4).tolist(), feature=own.feature_id,
                              face='top' if str(own.kind) == 'stud' else 'bottom', grade=grade,
                              peer=paths[peer.index], peer_index=peer.index, peer_step=steps[peer.index] if
                              paths[peer.index][:-1] == paths[idx][:-1] else None))
        observation = observe(plate, sites, paths[idx], steps[idx], profile)
        if any(s['max_overhang_ldu'] > 0 for s in [*observation['section_stages'], observation['completed']]):
            findings.append(observation)
            counts['projection'] += 1
        else:
            counts['no_projection'] += 1
            if idx == selected:
                result['selected'] = observation  # Inspection is not a new finding.
    return result
