"""Framework evidence export and optional load-point selection for a specified fixture."""
from itertools import product

import numpy as np

from .cantilever import distance, envelope


def reachable(start, links):
    graph = {}
    for link in links:
        a, b = link['stud'], link['socket']
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    found, stack = set(start), list(start)
    while stack:
        for node in graph.get(stack.pop(), set()) - found:
            found.add(node)
            stack.append(node)
    return found


def export_scene(scene, contacts, paths, steps, regular, complete):
    from .collision import oriented_box
    from .common import jsonable

    links, bodies = [], []
    for p in scene.occurrences:
        occ = p.occurrence
        box = oriented_box(p, regular.get(occ.part_code.casefold()))
        bodies.append(dict(index=p.index, path=paths[p.index], step=steps[p.index], ref=occ.reference,
                           box=jsonable(box), origin=jsonable(occ.position), matrix=occ.matrix.rows,
                           complete=complete(p)))
        for own, peer, other, grade in contacts[p.index]:
            if str(own.kind) == 'stud' and str(other.kind) == 'stud_receptacle':
                links.append(dict(stud=p.index, socket=peer.index, grade=grade, point=jsonable(own.position),
                                  axis=jsonable(own.axis), features=[own.feature_id, other.feature_id]))
    return dict(frame='world_ldu', bodies=bodies, links=links)


def local_branch(links, target, deck):
    """Cut only at the specified backing, keeping every path around it intact."""
    component = reachable([target], links)
    if deck not in component or deck == target:
        raise ValueError('Backing is not a distinct member of this component')
    mobile = reachable([target], [l for l in links if deck not in (l['stud'], l['socket'])])
    retained = mobile | {deck}
    if len(retained) > 100:
        raise ValueError('No small branch at this backing: check for a bypass')
    return retained, len(component)


def observation(screen, index):
    selected = screen.get('selected')
    if selected and selected['index'] == index:
        return selected
    return next((f for f in screen['findings'] if f['index'] == index), None)


def active_links(scene, plate, step):
    if step is None:
        return scene['links']
    active = {b['index'] for b in scene['bodies'] if b['path'][:-1] == plate['path'][:-1] and b['step'] <= step}
    return [l for l in scene['links'] if l['stud'] in active and l['socket'] in active]


def fixture_stages(scene, finding, mounts, *, legacy=False, final_only=False):
    """Use paths around the target to the *declared* fixture. Never run during screening."""
    bodies = {b['index']: b for b in scene['bodies']}
    index, half, height = finding['index'], finding['body_half_xz'], finding['thickness_ldu']
    plate = bodies[index]
    signs = np.array(list(product((-1, 1), repeat=3)))

    def state(step, sites):
        # A remote brace can change the load point without changing a direct seat.
        links = [l for l in active_links(scene, plate, step) if index not in (l['stud'], l['socket'])]
        peers = {s['peer_index'] for s in sites}
        rooted = reachable(mounts, links) if mounts else peers
        branches = reachable(peers - rooted, links)
        supports = [s for s in sites if s['peer_index'] in rooted]
        if not supports:
            raise ValueError('No path from this plate to the selected mounts at this stage')
        metric = envelope(half, supports)
        polygon = metric['hull_xz']
        width = min(max(v)-min(v) for v in zip(*polygon))
        planes = [0 if s['face'] == 'top' else height for s in supports]
        x, z = metric.pop('farthest_corner_xz')
        metric['plate_point_ldu'] = [x, 0, z]
        normal = planar = 0.
        load = None
        for node in sorted(branches):
            if bodies[node]['box'] is None:
                continue
            centre, axes, radii = bodies[node]['box']
            corners = (np.array(centre)-plate['origin'] + (signs*radii) @ np.array(axes).T) @ plate['matrix']
            for x, y, z in np.round(corners, 4).tolist():
                reach = max(0, min(planes)-y, y-max(planes))
                arm = distance((x, z), polygon)
                normal, planar = max(normal, reach), max(planar, arm)
                candidate = (max(reach/width, arm/height), node, [x, y, z])
                if load is None or candidate > load:
                    load = candidate
        if load is not None:
            _, node, point = load
            metric['branch_load'] = dict(node=node, point_ldu=point)
        metric.update(support_peers=sorted(peers & rooted), dependent_branch=sorted(branches),
                      branch_planar_arm_ldu=round(planar, 4), branch_normal_arm_ldu=round(normal, 4))
        if legacy:
            # v2 hashed presentation fields too. Reconstruct them ONLY to verify old records.
            fraction = metric['unsupported_ldu2']/(4*half[0]*half[1])
            ratio = metric['max_overhang_ldu']/height
            metric.update(body_half_xz=half, outside_fraction=fraction, thickness_ldu=height,
                          overhang_to_thickness=ratio, score=fraction*ratio, attachment_width_ldu=width,
                          basis='path_to_prior_mount' if mounts else 'contact_envelope_only',
                          review_score=max(fraction*ratio, round(normal/width, 5), round(planar/height, 5)))
        return metric

    history = []
    steps = set() if final_only else {b['step'] for b in bodies.values() if b['path'][:-1] == plate['path'][:-1]}
    for step in sorted(steps):
        if step < finding['installed_step']:
            continue
        sites = [s for s in finding['sites'] if s['peer_step'] is not None and s['peer_step'] <= step]
        if not sites:
            continue
        current = state(step, sites)
        presses = []
        if history:
            for s in sites:
                if s['peer_step'] == step:
                    arm = distance(s['xz'], history[-1]['hull_xz'])
                    if arm:
                        x, z = s['xz']
                        top = s['face'] == 'top'
                        presses.append(dict(peer=s['peer'], arm_ldu=arm, point_ldu=[x, 0 if top else height, z],
                                            direction=[0, 1 if top else -1, 0]))
        if not history or presses or any(history[-1].get(k) != v for k, v in current.items()):
            history.append(dict(step=step, press_outside_previous=presses, **current))
    return dict(index=index, section_stages=history, completed=state(None, finding['sites']))


def legacy_finding(scene, finding):
    """Rebuild the exact v2 fingerprint input, never expose it as a new observation."""
    mounts = sorted({s['peer_index'] for s in finding['sites'] if s['peer_step'] is not None
                     and s['peer_step'] < finding['installed_step']})
    evidence = fixture_stages(scene, finding, mounts, legacy=True)
    history = evidence['section_stages']
    peak = max([evidence['completed']['review_score']] + [s['review_score'] for s in history] +
               [p['arm_ldu']/finding['thickness_ldu'] for s in history for p in s['press_outside_previous']])
    evidence.update({k: finding[k] for k in ('code', 'section', 'path', 'ref', 'installed_step', 'sites')})
    return dict(evidence, severity='warning', mounts=mounts, peak_score=peak,
                message='A projection or dependent branch offers a lever arm. Consider hand support during assembly.')
