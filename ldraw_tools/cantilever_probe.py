"""Opt-in reduced-order load experiment. Run in setup's ldraw-mujoco environment."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from .cantilever_fixture import active_links, fixture_stages, observation, reachable
from .cantilever_review import PROTOCOL, classify, digest, fingerprint, read_record

LDU = 0.0004


def vector(values):
    return ' '.join(map(str, values))


def compile_fixture(bodies, links, mounts, settings):
    """SI, world-aligned body frames. Four soft point constraints per seat."""
    root = ET.Element('mujoco')
    ET.SubElement(root, 'option', gravity='0 0 0', timestep=str(settings['dt_s']))
    world = ET.SubElement(root, 'worldbody')
    equality = ET.SubElement(root, 'equality')
    centres = {}
    for i, body in bodies.items():
        centre, axes, half = body['box']
        centres[i] = np.array(centre)*LDU
        item = ET.SubElement(world, 'body', name=str(i), pos=vector(centres[i]))
        if i not in mounts:
            ET.SubElement(item, 'freejoint')
        quat = np.zeros(4)
        axes = np.array(axes, dtype=float)
        if np.linalg.det(axes) < 0:
            axes[:, 0] *= -1
        mj.mju_mat2Quat(quat, axes.flatten())
        ET.SubElement(item, 'geom', type='box', size=vector(np.array(half)*LDU), quat=vector(quat),
                      density=str(settings['density_kg_m3']), contype='0', conaffinity='0')
    anchors = []
    for link in links:
        a, b = link['stud'], link['socket']
        axis = np.array(link['axis'])
        basis = np.array(bodies[a]['matrix']).T
        u = np.cross(axis, basis[np.argmin(abs(basis @ axis))])
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        patch = np.array(link['point'])*LDU + settings['radius_mm']*0.001*np.array([u, -u, v, -v])
        anchors.append([patch-centres[a], patch-centres[b]])
        for anchor in patch-centres[a]:
            ET.SubElement(equality, 'connect', body1=str(a), body2=str(b), anchor=vector(anchor),
                          solref=f"{settings['time_constant_s']} 1")
    model = mj.MjModel.from_xml_string(ET.tostring(root, encoding='unicode'))
    return model, np.array(anchors)


def trial(model, anchors, links, mounts, target, point, force, settings, *, reaction=None):
    """Measure against ground, or apply a balanced squeeze and measure relative to its free backing."""
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    body = model.body(str(target)).id
    ids = np.array([[model.body(str(link[k])).id for k in ('stud', 'socket')] for link in links])
    axes = np.array([link['axis'] for link in links])
    local = point-data.xpos[body]
    if reaction is not None:
        backing = model.body(str(reaction)).id
        datum = point-data.xpos[backing]
    peak = np.zeros(len(links))
    openings = np.zeros(len(links))
    released = np.zeros(len(links), dtype=bool)
    displacement = angle = 0.
    duration = settings['duration_s']
    for _ in range(round(duration/model.opt.timestep)):
        data.qfrc_applied[:] = 0
        pos = data.xpos[body] + data.xmat[body].reshape(3, 3) @ local
        load = force*min(1, data.time/(duration/4))
        mj.mj_applyFT(model, data, load, np.zeros(3), pos, body, data.qfrc_applied)
        if reaction is not None:
            # Same line of action: zero net force and moment on the free assembly.
            mj.mj_applyFT(model, data, -load, np.zeros(3), pos, backing, data.qfrc_applied)
        mj.mj_step(model, data)
        if any(w.number for w in data.warning) or not np.isfinite(data.qpos).all():
            raise ValueError('MuJoCo numerical instability')
        mj.mj_forward(model, data)
        rot = data.xmat[body].reshape(3, 3)
        reference = point
        current = data.xpos[body] + rot @ local
        if reaction is not None:
            frame = data.xmat[backing].reshape(3, 3)
            reference = data.xpos[backing] + frame @ datum
            rot = frame.T @ rot
        displacement = max(displacement, np.linalg.norm(current - reference))
        angle = max(angle, np.arccos(np.clip((np.trace(rot)-1)/2, -1, 1)))
        rotations = data.xmat[ids].reshape(-1, 2, 3, 3)
        patch = data.xpos[ids][:, :, None, :] + anchors @ rotations.swapaxes(-1, -2)
        delta = patch[:, 1] - patch[:, 0]
        normal = np.einsum('ijk,ik->ij', rotations[:, 0], axes)
        peak = np.maximum(peak, np.linalg.norm(delta, axis=2).max(axis=1))
        openings = np.maximum(openings, np.einsum('ijk,ik->ij', delta, normal).max(axis=1))
        # A compressive displacement alone cannot pull a stud out of its socket.
        failed = (openings*1000 >= settings['release_mm']) & ~released
        if failed.any():
            released |= failed
            data.eq_active.reshape(-1, 4)[released] = False
            attached = reachable(mounts, [link for link, lost in zip(links, released) if not lost])
            if target not in attached:
                break
    return dict(target=target, elapsed_s=data.time, max_displacement_mm=float(displacement*1000),
                max_rotation_deg=float(np.degrees(angle)), max_separation_mm=float(peak.max()*1000),
                opening_mm=(openings*1000).tolist(), released_sites=np.flatnonzero(released).tolist(),
                lost_attachment=target not in reachable(mounts, [l for l, lost in zip(links, released) if not lost]))


def scenarios(finding, case='both'):
    index = finding['index']
    for state in [*finding['section_stages'], finding['completed']]:
        step = state.get('step')
        if case in ('press', 'both'):
            for p in state.get('press_outside_previous', []):
                yield step-1, 'press', index, p['point_ldu'], p['direction']
        if case == 'press':
            continue
        targets = [(index, state['plate_point_ldu'])]
        if 'branch_load' in state:
            branch = state['branch_load']
            targets.append((branch['node'], branch['point_ldu']))
        for node, point in targets:
            for axis in np.eye(3):
                for sign in (-1, 1):
                    yield step, 'handling', node, point, (axis*sign).tolist()


def experiment(scene, finding, settings):
    bodies = {b['index']: b for b in scene['bodies']}
    index = finding['index']
    plate = bodies[index]
    matrix = np.array(plate['matrix'])
    mounts = set(settings['mounts'])
    if not mounts or index in mounts:
        raise ValueError('Select independent mounts, not the loaded plate')
    # Archived v2 reports already contained their fixture-specific load points.
    if 'body_half_xz' in finding:
        finding = fixture_stages(scene, finding, mounts, final_only=settings['case'] == 'final')
    stages = {}
    for step, kind, target, point, direction in scenarios(finding, settings.get('case', 'both')):
        if step not in stages:
            links = active_links(scene, plate, step)
            nodes = reachable([index], links)
            if not mounts <= nodes or target not in nodes or len(nodes) > 100:
                raise ValueError('Disconnected fixture or component exceeds 100 bodies')
            if not all(bodies[i]['complete'] and bodies[i]['box'] for i in nodes):
                raise ValueError('Incomplete body or connector metadata')
            links = [l for l in links if l['stud'] in nodes and not {l['stud'], l['socket']} <= mounts]
            model, anchors = compile_fixture({i: bodies[i] for i in sorted(nodes)}, links, mounts, settings)
            zero = trial(model, anchors, links, mounts, index, np.array(plate['origin'])*LDU, np.zeros(3), settings)
            if zero['max_displacement_mm'] > 1e-5 or zero['max_separation_mm'] > 1e-5:
                raise ValueError('Unloaded control moved')
            stages[step] = (model, anchors, links, [], zero)
        model, anchors, links, trials, _ = stages[step]
        if target in mounts:
            raise ValueError('Loaded body is clamped')
        position = (plate['origin'] + matrix @ point)*LDU
        force = matrix @ direction * settings['force_n']
        sample = trial(model, anchors, links, mounts, target, position, force, settings)
        trials.append(dict(sample, case=kind, point_ldu=point, direction=direction))
    return [dict(through_step=k, links=v[2], trials=v[3], control=v[4]) for k, v in stages.items()]


def positive(value):
    value = float(value)
    if not np.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError('expected a finite positive number')
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('--index', type=int, required=True, help='Occurrence index in a cantilever finding')
    parser.add_argument('--records', type=Path, required=True)
    parser.add_argument('--mounts', type=int, nargs='+', required=True, help='Explicit clamped occurrence indices')
    parser.add_argument('--case', required=True, choices=('press', 'handling', 'both', 'final'),
                        help='Off-hull presses, handling across stages, both, or completed handling only')
    parser.add_argument('--force-n', type=positive, required=True)
    parser.add_argument('--release-mm', type=positive, required=True)
    parser.add_argument('--time-constant-s', type=positive, default=0.002)
    parser.add_argument('--max-mm', type=positive, required=True)
    parser.add_argument('--max-deg', type=positive, required=True)
    parser.add_argument('--max-gap-mm', type=positive, required=True)
    parser.add_argument('--accept-reason', help='Accept only if every specified limit is respected')
    args = parser.parse_args()
    report = json.loads(args.report.read_text(encoding='utf-8'))
    screen = report.get('lint', report).get('cantilever')
    if not screen:
        parser.error('Expected a complete lint or build report with cantilever analysis')
    finding = observation(screen, args.index)
    if not finding or 'body_half_xz' not in finding:
        parser.error('Run current lint with --cantilever-index for an assessed plate occurrence')
    if args.time_constant_s < 0.0004:
        parser.error('Time constant must be at least twice the timestep')
    scene = screen['probe_scene']
    settings = dict(mounts=sorted(set(args.mounts)), case=args.case, force_n=args.force_n,
                    release_mm=args.release_mm, time_constant_s=args.time_constant_s, dt_s=0.0002,
                    duration_s=0.04, density_kg_m3=400, radius_mm=1.6, gravity=False, collisions=False,
                    max_mm=args.max_mm, max_deg=args.max_deg, max_gap_mm=args.max_gap_mm, mujoco=mj.__version__)
    signature = fingerprint(scene, finding)
    reason = (args.accept_reason or '').strip()
    path = args.records / (digest([signature, settings, reason]) + '.json')
    if path.exists():
        try:
            cached = read_record(path)
        except ValueError as error:
            parser.error(f'{path}: {error}')
        if (cached.get('protocol') != PROTOCOL or cached.get('fingerprint') != signature or cached.get('conditions') != settings or
                cached.get('index') != args.index or
                (cached.get('status') == 'reviewed_and_accepted' and cached.get('reason') != reason)):
            parser.error(f'{path}: cached record does not match the requested experiment')
        print(path)
        return
    record = dict(protocol=PROTOCOL, index=args.index, fingerprint=signature, conditions=settings,
                  conditions_hash=digest(settings), status='inconclusive',
                  scope='Uncalibrated MuJoCo fixture; not verified physical strength.')
    try:
        record['stages'] = experiment(scene, finding, settings)
        record['status'], record['reason'] = classify(record['stages'], settings, reason)
    except (ValueError, mj.FatalError) as error:
        record['reason'] = str(error)
    record['record_hash'] = digest(record)
    args.records.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as output:
        json.dump(record, output, indent=2, allow_nan=False)
    print(path)


if __name__ == '__main__':
    main()
