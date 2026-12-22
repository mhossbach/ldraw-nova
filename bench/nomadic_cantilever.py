"""Reproduce the Nomadic local-fixture experiments from standalone lint JSON.

Run with setup's MuJoCo Python as `-m bench.nomadic_cantilever original.json rev2a.json`.
This benchmark never writes a review record or modifies a model.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from ldraw_tools.cantilever_review import reachable

SETTINGS = dict(time_constant_s=0.002, dt_s=0.0002, duration_s=0.04, density_kg_m3=400,
                radius_mm=1.6, release_mm=0.5)


def endpoints(link):
    return {link['stud'], link['socket']}


def local_branch(links, target, deck):
    """Keep every return route on the target side. Never turn cut neighbours into anchors."""
    component = reachable([target], links)
    if deck not in component or deck == target:
        raise ValueError('Backing is not a distinct member of this component')
    mobile = reachable([target], [link for link in links if deck not in endpoints(link)])
    retained = mobile | {deck}
    if len(retained) > 100:
        raise ValueError('No small branch at this backing: check for a bypass')
    return retained, len(component)


def measure(bodies, links, target, deck, z, fixed):
    from ldraw_tools.cantilever_probe import LDU, compile_fixture, trial

    if not all(b['complete'] and b['box'] for b in bodies.values()):
        raise ValueError('Local metadata or bounds unavailable')
    model, anchors = compile_fixture(bodies, links, {deck} if fixed else set(), SETTINGS)
    # The free experiment balances the press at the deck, not at the post tops.
    def run(x, force):
        point = np.array([x, -56, z])*LDU
        return trial(model, anchors, links, {deck}, target, point, np.array([0., force, 0.]), SETTINGS,
                     reaction=None if fixed else deck)
    control = run(10, 0.)
    if control['max_displacement_mm'] > 1e-5 or control['max_separation_mm'] > 1e-5:
        raise ValueError('Unloaded drift')
    return dict(control=control, trials=[dict(run(x, 0.01), x=x) for x in (-10, 10)])


def investigate(path, before):
    report = json.loads(path.read_text(encoding='utf-8'))
    if not report['validation']['checks_passed']:
        raise ValueError('Expected a passing baseline')
    screen = report['cantilever']
    scene = screen['probe_scene']
    bodies = {b['index']: b for b in scene['bodies']}
    results = []
    retained = set()
    for centre, base, stations in [(210, 230, [240]), (370, 390, [340, 400])]:
        target, = [i for i, b in bodies.items() if b['origin'] == [0, -56, centre] and b['ref'] == '3020.dat']
        deck, = [i for i, b in bodies.items() if b['origin'] == [0, -32, base] and b['ref'] == '3035.dat']
        if bodies[target]['step'] >= before or not any(
                link['stud'] == target and bodies[link['socket']]['step'] == before + 1
                for link in scene['links']):
            raise ValueError(f'Unexpected press sequence for {path}; check the revision')
        for step in (before, None):
            links = [l for l in scene['links'] if step is None or all(bodies[i]['step'] <= step for i in endpoints(l))]
            nodes, size = local_branch(links, target, deck)
            retained.update(nodes)
            local = [l for l in links if endpoints(l) <= nodes]
            subset = {n: bodies[n] for n in sorted(nodes)}
            cut = [l for l in links if endpoints(l) & nodes and not endpoints(l) <= nodes]
            if any(deck not in endpoints(l) for l in cut):
                raise ValueError('Unexpected cut through a moving part')
            cases = []
            for z in stations:
                for fixed in (False, True):
                    cases.append(dict(z=z, fixed_deck=fixed, **measure(subset, local, target, deck, z, fixed)))
            results.append(dict(target=target, deck=deck, through_step=step, component_size=size,
                                retained=sorted(nodes), cut_sites=len(cut), links=local,
                                grades=Counter(l['grade'] for l in local), cases=cases))
    # Store only the retained box fixtures, not the ship. A reviewer can replay the trials without MPDs.
    return dict(outcomes=screen['outcomes'], findings=screen['findings'], experiments=results,
                bodies=[bodies[i] for i in sorted(retained)])


if __name__ == '__main__':
    import mujoco

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('rev2a', type=Path)
    parser.add_argument('--revision1', type=Path, help='Actual Revision 1, not the file supplied in models/rev1/')
    args = parser.parse_args()
    study = dict(settings=SETTINGS, force_n=0.01, mujoco=mujoco.__version__,
                 scope='Sensitivity experiment only; no physical acceptance.',
                 original=investigate(args.original, 18), rev2a=investigate(args.rev2a, 35))
    if args.revision1:
        study['revision1'] = investigate(args.revision1, 15)
    print(json.dumps(study, allow_nan=False))
