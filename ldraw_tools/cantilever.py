"""Screen rectangular plates using occupied seats, not the world's up direction."""
from collections import Counter, defaultdict
from functools import cache
from itertools import product
from math import hypot, isfinite

import numpy as np

from .collision import oriented_box
from .common import jsonable

RULE = 'design.cantilever'
DEFAULT_SCORE = 2.0
SIGNS = np.array(list(product((-1, 1), repeat=3)))


def review_threshold(value):
    value = float(value)
    if not isfinite(value) or value < 0:
        raise ValueError('cantilever score threshold must be finite and nonnegative')
    return value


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


def envelope(profile, sites):
    x, z = profile['x_studs']*10, profile['z_studs']*10
    thickness = profile['height']
    polygon = hull((max(-x, min(x, a+i)), max(-z, min(z, b+j)))
                   for a, b in {tuple(s['xz']) for s in sites}
                   for i, j in product((-10, 10), repeat=2))
    area = sum(a*d-b*c for (a, b), (c, d) in zip(polygon, polygon[1:] + polygon[:1]))/2
    outside = 4*x*z-area
    arm, corner = max((distance(p, polygon), p) for p in product((-x, x), (-z, z)))
    ratio = arm/thickness
    return dict(hull_xz=polygon, body_half_xz=[x, z], unsupported_ldu2=outside,
                outside_fraction=outside/(4*x*z), max_overhang_ldu=arm, thickness_ldu=thickness,
                overhang_to_thickness=ratio, score=outside/(4*x*z)*ratio,
                plate_point_ldu=[corner[0], 0, corner[1]])


def dependent_component(start, excluded, roots, graph, active):
    """None means a stud path to an existing mount bypasses the plate."""
    seen, stack = {start}, [start]
    while stack:
        node = stack.pop()
        if node in roots:
            return None
        for peer in graph[node] - seen - {excluded}:
            if active(peer):
                stack.append(peer)
                seen.add(peer)
    return seen


def snapshot(profile, sites, roots, idx, graph, active, corners):
    branches = set()
    if roots:
        for peer in {s['peer_index'] for s in sites} - roots:
            if peer not in branches:
                branch = dependent_component(peer, idx, roots, graph, active)
                if branch:
                    branches.update(branch)
    supports = [s for s in sites if s['peer_index'] not in branches]
    metric = envelope(profile, supports)
    polygon = metric['hull_xz']
    width = min(max(v)-min(v) for v in zip(*polygon))
    planes = [0 if s['face'] == 'top' else profile['height'] for s in supports]
    normal = planar = 0.
    load = None
    for node in sorted(branches):
        for x, y, z in corners(node):
            reach = max(0, min(planes)-y, y-max(planes))
            arm = distance((x, z), polygon)
            normal, planar = max(normal, reach), max(planar, arm)
            candidate = (max(reach/width, arm/profile['height']), node, [x, y, z])
            if load is None or candidate > load:
                load = candidate
    if load is not None:
        _, node, point = load
        metric['branch_load'] = dict(node=node, point_ldu=point)
    return dict(metric, support_peers=sorted({s['peer_index'] for s in supports}),
                basis='path_to_prior_mount' if roots else 'contact_envelope_only',
                dependent_branch=sorted(branches), branch_planar_arm_ldu=round(planar, 4),
                branch_normal_arm_ldu=round(normal, 4), attachment_width_ldu=width,
                review_score=max(metric['score'], round(normal/width, 5), round(planar/profile['height'], 5)))


def investigate(plate, sites, paths, steps, profile, graph, boxes, section_steps):
    occ, idx = plate.occurrence, plate.index
    matrix = np.array(occ.matrix.rows)
    origin = np.array(jsonable(occ.position))
    scope = paths[idx][:-1]
    roots = {s['peer_index'] for s in sites if s['peer_step'] is not None and s['peer_step'] < steps[idx]}

    @cache
    def corners(node):
        if boxes[node] is None:
            return []
        centre, axes, radii = boxes[node]
        return np.round((centre-origin + (SIGNS*radii) @ axes.T) @ matrix, 4).tolist()

    final = snapshot(profile, sites, roots, idx, graph, lambda _: True, corners)
    history = []
    for step in sorted(section_steps[scope]):
        if step < steps[idx]:
            continue
        active = [s for s in sites if s['peer_step'] is not None and s['peer_step'] <= step]
        if not active:
            continue
        state = snapshot(profile, active, roots, idx, graph,
                         lambda n: paths[n][:-1] == scope and steps[n] <= step, corners)
        presses = []
        if history:
            for s in active:
                if s['peer_step'] == step:
                    arm = distance(s['xz'], history[-1]['hull_xz'])
                    if arm:
                        x, z = s['xz']
                        top = s['face'] == 'top'
                        presses.append(dict(peer=s['peer'], arm_ldu=arm, point_ldu=[x, 0 if top else profile['height'], z],
                                            direction=[0, 1 if top else -1, 0]))
        if not history or presses or any(history[-1].get(k) != v for k, v in state.items()):
            history.append(dict(step=step, press_outside_previous=presses, **state))
    peak = max([final['review_score']] + [s['review_score'] for s in history] +
               [p['arm_ldu']/profile['height'] for s in history for p in s['press_outside_previous']])
    return dict(code=RULE, severity='warning', review_status='unreviewed_geometric_warning', section=occ.source_model.name, line=occ.source_line,
                path=paths[idx], index=idx, ref=occ.reference, installed_step=steps[idx], mounts=sorted(roots),
                message='A projection or dependent branch offers a lever arm. Consider hand support during assembly.',
                sites=sites, section_stages=history, completed=final, peak_score=peak)


def analyse(plates, scene, contacts, paths, steps, regular, complete, threshold):
    threshold = review_threshold(threshold)
    counts, findings = Counter(), []
    result = dict(rule=RULE, minimum_score=threshold, outcomes=counts, findings=findings)
    if contacts is None or not plates:
        if plates:
            counts['contacts_not_checked'] = len(plates)
        return result
    unknown = [p for p in scene.occurrences if not complete(p)]
    lo = np.array([jsonable(p.bounds.min) for p in unknown])
    hi = np.array([jsonable(p.bounds.max) for p in unknown])
    graph, boxes, links = defaultdict(set), {}, []
    section_steps = defaultdict(set)
    for item in scene.occurrences:
        node = item.index
        section_steps[paths[node][:-1]].add(steps[node])
        boxes[node] = oriented_box(item, regular.get(item.occurrence.part_code.casefold()))
        for own, peer, other, grade in contacts[node]:
            if {str(own.kind), str(other.kind)} == {'stud', 'stud_receptacle'}:
                graph[node].add(peer.index)
                if str(own.kind) == 'stud':
                    links.append(dict(stud=node, socket=peer.index, grade=grade, point=jsonable(own.position),
                                      axis=jsonable(own.axis), features=[own.feature_id, other.feature_id]))
    result['incomplete_occurrences'] = len(unknown)
    for plate in plates:
        occ, idx = plate.occurrence, plate.index
        matrix = np.array(occ.matrix.rows)
        origin = np.array(jsonable(occ.position))
        if unknown and ((lo <= np.array(jsonable(plate.bounds.max)) + 1).all(axis=1) &
                        (hi >= np.array(jsonable(plate.bounds.min)) - 1).all(axis=1)).any():
            counts['incomplete_connector_neighbourhood'] += 1
            continue
        if boxes[idx] is None:
            counts['non_rigid_transform'] += 1
            continue
        if not contacts[idx]:
            counts['no_observed_seats'] += 1
            continue
        if any({str(a.kind), str(b.kind)} != {'stud', 'stud_receptacle'} for a, _, b, _ in contacts[idx]):
            counts['unsupported_contact_kind'] += 1
            continue
        sites = []
        for own, peer, _, grade in contacts[idx]:
            local = matrix.T @ (np.array(jsonable(own.position)) - origin)
            sites.append(dict(xz=np.round(local[[0, 2]], 4).tolist(), feature=own.feature_id,
                              face='top' if str(own.kind) == 'stud' else 'bottom', grade=grade,
                              peer=paths[peer.index], peer_index=peer.index, peer_step=steps[peer.index] if
                              paths[peer.index][:-1] == paths[idx][:-1] else None))
        finding = investigate(plate, sites, paths, steps, regular[occ.part_code.casefold()], graph, boxes, section_steps)
        if finding['peak_score'] > 0 and finding['peak_score'] >= threshold:
            findings.append(finding)
            counts['warning'] += 1
        else:
            counts['below_review_level'] += 1
    if findings:
        # Shared occurrence table: the probe can select a prefix without re-parsing or renumbering copies.
        result['probe_scene'] = dict(frame='world_ldu', handling_axes='plate-local ±X ±Y ±Z', links=links,
                                     bodies=[dict(index=p.index, path=paths[p.index], step=steps[p.index],
                                                  ref=p.occurrence.reference, box=jsonable(boxes[p.index]),
                                                  origin=jsonable(p.occurrence.position), matrix=p.occurrence.matrix.rows,
                                                  complete=complete(p)) for p in scene.occurrences])
    return result
