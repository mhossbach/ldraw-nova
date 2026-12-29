"""Library-only discovery controls and the normal installed-run evaluation path."""
from itertools import combinations_with_replacement, product
import json

import pytest

from ldraw_tools import lint_catalogue
from ldraw_tools.common import DATA
from ldraw_tools.design_lint import lint
from ldraw_tools.geometry import profiles
from ldraw_tools.lint_catalogue import TURNS
from ldraw_tools.lint_runs import CATALOGUE, FAMILY, SLOPE, SLOPES
from scripts.lint_pairs import build, encode, in_scope, mesh_reader, verify, view
from test_design_lint import plan_file, row, section
from test_lint_runs import strip


def triple(rule):
    return tuple(sorted((rule['left'][0], rule['right'][0]))), rule['target'][0]


def test_library_discovery_controls(official):
    # Names, the reviewed run tables and the ship assembly are not discovery inputs.
    codes = ['24201', '32803', '54200', '85984', '3070b', '3069b', '3005', '3004', '98283',
             '11477', '15068', '7891', '18671', '50956', '3298', '42060', '3795', '2445']
    result = build(official, codes)
    assert encode(result) == encode(build(official, reversed(codes)))
    found = {triple(r): r for r in result['pairs']}
    assert (('3005', '3005'), '3004') in found
    assert (('3005', '3005'), '98283') not in found  # same dimensions, masonry relief
    assert (('11477', '11477'), '15068') in found
    assert (('7891', '7891'), '18671') in found
    assert (('3298', '50956'), '42060') in found
    assert found[('3795', '3795'), '2445']['layout'] == 'matching'
    assert found[('3070b', '3070b'), '3069b']['seam_changes'] > 0
    assert found[('54200', '54200'), '85984']['seam_changes'] > 0
    inverted = found[('24201', '24201'), '32803']
    assert inverted['top_changed'] and not inverted['bottom_changed']
    assert inverted['layout'] == 'different' and inverted['added'] == 2


def test_all_reviewed_pair_sizes_rediscovered():
    # The catalogue covers size combinations, not every possible yaw of a mould.
    found = {triple(r) for r in json.loads((DATA/'lint-pairs.json').read_bytes())['pairs']}
    regular = profiles()

    def sizes(code):
        x, z = regular[code]['x_studs'], regular[code]['z_studs']
        return {(x, z), (z, x)}

    for target, family in FAMILY.items():
        codes = sorted(c for c in FAMILY if FAMILY[c] == family)
        for a, b in combinations_with_replacement(codes, 2):
            if any(d == e and (w+x, d) in sizes(target) for (w, d), (x, e) in product(sizes(a), sizes(b))):
                assert ((a, b), target) in found
    for profile in SLOPES.values():
        for width, target in enumerate(profile.widths, 1):
            for x in range(1, width):
                pair = sorted((profile.widths[x-1], profile.widths[width-x-1]))
                assert (tuple(pair), target) in found


def test_s4_layout_controls():
    pairs = json.loads((DATA/'lint-pairs.json').read_bytes())['pairs']

    def layouts(left, right, target):
        return {(r['layout'], r['removed'], r['added']) for r in pairs
                if triple(r) == (tuple(sorted((left, right))), target)}

    # S4 supplies a raw hole on 7126. Evidence stays incomplete if the
    # proposed target is unknown, even when the sampled outlines match.
    assert layouts('7126', '7126', '7134') == {('incomplete', 2, 0)}
    assert layouts('7126', '7126', '37352') == {('different', 2, 6)}
    assert layouts('69729', '10202', '6320') == {('different', 0, 30)}
    assert layouts('54200', '7825', '7835') == {('matching', 0, 0)}


def test_reviewed_slope_precedes_catalogue(tmp_path, official):
    path = plan_file(tmp_path/'strip.json', strip(4))
    baseline = lint(path, official)
    report = lint(path, official, catalogue=True, stacks=True)
    assert report == lint(path, official, catalogue=True, stacks=True, reference=True)
    assert len(report['candidates']) == 6 and all(c['rule'] == SLOPE for c in report['candidates'])
    assert report['candidates'] == baseline['candidates']
    assert report['optimization']['parts_saved'] == baseline['optimization']['parts_saved']


def test_reject_relief_and_wrong_orientation(official):
    mesh = mesh_reader(official)
    a = view('a', mesh('3005'))
    t = view('t', mesh('3004'))
    assert verify(a, a, t)
    t.top[19, 10] -= 1  # raised relief in the middle of the seam
    assert verify(a, a, t) is None
    curve = view('c', mesh('24201'))
    assert verify(curve, curve.rotated().rotated(), view('t', mesh('32803'))) is None


def inverted():
    # Attach from above. Reverse the authored order to exercise the left-hand pose lookup.
    return section([[row('rail', '3023b', [0, -8, 0])],
                    [row('right', '24201', [10, 0, 0]), row('left', '24201', [-10, 0, 0])]])


def test_installed_inverted_pair(tmp_path, official):
    path = plan_file(tmp_path/'curve.json', inverted())
    before = path.read_bytes()
    assert not lint(path, official)['candidates']
    assert not lint(path, official, stacks=True)['candidates']
    r = lint(path, official, catalogue=True)
    assert r == lint(path, official, catalogue=True, reference=True)
    assert path.read_bytes() == before
    c, = r['candidates']
    assert c['rule'] == CATALOGUE and c['status'] == 'conditional' and c['selected']
    assert c['replacement']['id'] == 'right' and c['replacement']['ref'] == '32803.dat'
    assert c['replacement']['at'] == [0, 0, 0]
    assert c['discovery']['layout'] == 'different' and 'connector_layout_changed' in c['caveats']
    ev, = c['evidence']
    assert ev['occupied_sites_before'] == ev['occupied_sites_after'] == 2
    assert ev['seams'] and c['visual_impact'] == 'visible_seam'
    assert r['optimization']['parts_saved'] == 1


@pytest.mark.parametrize('change,reason', [('colour', 'different_colour_bindings'), ('step', 'different_build_steps'),
                                           ('stale_source', 'stale_pair_catalogue'), ('stale_target', 'stale_pair_catalogue'),
                                           ('shift', None), ('turn', None)])
def test_pair_boundaries(tmp_path, official, monkeypatch, change, reason):
    module = inverted()
    last = module['steps'][1][-1]
    if change == 'colour':
        last['colour'] = 2
    elif change == 'step':
        module['steps'].append([module['steps'][1].pop()])
    elif change.startswith('stale_'):
        code = '24201' if change == 'stale_source' else '32803'
        _, hashes, _, _ = lint_catalogue.catalogue()
        monkeypatch.setitem(hashes, code, 'changed')
    elif change == 'shift':
        last['at'][0] -= 0.01
    else:
        last['yaw'] = 180
    r = lint(plan_file(tmp_path/'boundary.json', module), official, catalogue=True)
    assert r['validation']['checks_passed'] and not r['optimization']['recommended']
    assert [c['reason'] for c in r['candidates']] == ([reason] if reason else [])
    if change.startswith('stale_'):
        assert r['candidates'][0]['status'] == 'unassessed'


def test_two_bracket_alternatives_share_one_installed_pair(tmp_path, official):
    module = section([[row('base', '3004', [0, 32, 0])],
                      [row('a', '7891', [-10, 0, 0]), row('b', '7891', [10, 0, 0])]])
    root = section([[dict(id='one', ref='deck.ldr', colour=4, at=[0, 0, 0]),
                     dict(id='two', ref='deck.ldr', colour=4, at=[200, 0, 0], matrix=TURNS[1].tolist())]], 'main.ldr')
    r = lint(plan_file(tmp_path/'two.json', root, module), official, catalogue=True)
    assert {c['replacement']['ref'] for c in r['candidates']} == {'18671.dat', '73562.dat'}
    assert all(c['affected_copies'] == len(c['evidence']) == 2 for c in r['candidates'])
    assert len(r['optimization']['recommended']) == 1 and r['optimization']['parts_saved'] == 2


def test_rotated_wedge_requires_the_same_occupied_sites(tmp_path, official):
    # An otherwise unused socket at the join would engage the extra stud.
    pair = [row('wedge', '50956', [190, 4, 10], matrix=TURNS[1].tolist()),
            row('slope', '3298', [220, 4, 10], matrix=TURNS[2].tolist())]
    module = section([[row('rail', '3710', [200, -4, 10])], pair])
    path = plan_file(tmp_path/'wedge.json', module)
    c, = lint(path, official, catalogue=True)['candidates']
    assert c['replacement']['ref'] == '42060.dat' and c['replacement']['at'] == [230, 4, 10]
    assert c['selected'] and c['discovery']['layout'] == 'different'
    module['steps'].append([row('extra', '3024', [200, 28, 20])])
    report = lint(plan_file(path, module), official, catalogue=True)
    assert report == lint(path, official, catalogue=True, reference=True)
    c, = report['candidates']
    assert c['status'] == 'rejected' and c['reason'] == 'occupied_sites_changed'
    evidence, = c['evidence']
    assert (evidence['occupied_sites_before'], evidence['occupied_sites_after']) == (4, 5)
    assert not report['optimization']['recommended']


def test_incomplete_pair_cannot_be_selected(tmp_path, official):
    poses = [row('a', '2310', [30, 4, 10], matrix=TURNS[1].tolist()),
             row('b', '2310', [50, 4, 10], matrix=TURNS[3].tolist())]
    r = lint(plan_file(tmp_path/'incomplete.json', section([poses])), official, catalogue=True)
    assert r['validation']['checks_passed'] and not r['optimization']['recommended']
    assert all(c['status'] == 'unassessed' for c in r['candidates']) and r['candidates']


@pytest.mark.exhaustive
def test_catalogue_recalculation(official):
    codes = [k for k, desc in official.by_code.items() if in_scope(k, desc)]
    assert encode(build(official, codes)) == (DATA/'lint-pairs.json').read_bytes()
