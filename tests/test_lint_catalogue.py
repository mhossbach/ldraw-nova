"""Library-only discovery controls and the normal installed-run evaluation path."""
from itertools import combinations_with_replacement, product
import json
import sys

import pytest

from bench import design_lint_rebuilds

from ldraw_tools import lint_catalogue
from ldraw_tools.common import DATA
from ldraw_tools.design_lint import lint
from ldraw_tools.geometry import profiles
from ldraw_tools.lint_catalogue import TURNS
from ldraw_tools.lint_runs import CATALOGUE, FAMILY, SLOPES
from scripts.lint_pairs import build, encode, mesh_reader, verify, view
from test_design_lint import plan_file, row, section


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
    r = lint(path, official)
    assert r == lint(path, official, reference=True)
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
    assert r['cantilever']['outcomes'] == {'no_projection': 1}


@pytest.mark.parametrize('change,reason', [('colour', 'different_colour_bindings'), ('step', 'different_build_steps'),
                                           ('stale', 'stale_pair_catalogue'), ('shift', None), ('turn', None)])
def test_pair_boundaries(tmp_path, official, monkeypatch, change, reason):
    module = inverted()
    last = module['steps'][1][-1]
    if change == 'colour':
        last['colour'] = 2
    elif change == 'step':
        module['steps'].append([module['steps'][1].pop()])
    elif change == 'stale':
        monkeypatch.setattr(lint_catalogue, 'fingerprint', lambda g: 'changed')
    elif change == 'shift':
        last['at'][0] -= 0.01
    else:
        last['yaw'] = 180
    r = lint(plan_file(tmp_path/'boundary.json', module), official)
    assert r['validation']['checks_passed'] and not r['optimization']['recommended']
    assert [c['reason'] for c in r['candidates']] == ([reason] if reason else [])


def test_two_bracket_alternatives_share_one_installed_pair(tmp_path, official):
    module = section([[row('base', '3004', [0, 32, 0])],
                      [row('a', '7891', [-10, 0, 0]), row('b', '7891', [10, 0, 0])]])
    root = section([[dict(id='one', ref='deck.ldr', colour=4, at=[0, 0, 0]),
                     dict(id='two', ref='deck.ldr', colour=4, at=[200, 0, 0], matrix=TURNS[1].tolist())]], 'main.ldr')
    r = lint(plan_file(tmp_path/'two.json', root, module), official)
    assert {c['replacement']['ref'] for c in r['candidates']} == {'18671.dat', '73562.dat'}
    assert all(c['affected_copies'] == len(c['evidence']) == 2 for c in r['candidates'])
    assert len(r['optimization']['recommended']) == 1 and r['optimization']['parts_saved'] == 2


def test_rotated_wedge_requires_the_same_occupied_sites(tmp_path, official):
    # An otherwise unused socket at the join would engage the extra stud.
    pair = [row('wedge', '50956', [190, 4, 10], matrix=TURNS[1].tolist()),
            row('slope', '3298', [220, 4, 10], matrix=TURNS[2].tolist())]
    module = section([[row('rail', '3710', [200, -4, 10])], pair])
    path = plan_file(tmp_path/'wedge.json', module)
    c, = lint(path, official)['candidates']
    assert c['replacement']['ref'] == '42060.dat' and c['replacement']['at'] == [230, 4, 10]
    assert c['selected'] and c['discovery']['layout'] == 'different'
    module['steps'].append([row('extra', '3024', [200, 28, 20])])
    report = lint(plan_file(path, module), official)
    assert report == lint(path, official, reference=True)
    c, = report['candidates']
    assert c['status'] == 'rejected' and c['reason'] == 'occupied_sites_changed'
    evidence, = c['evidence']
    assert (evidence['occupied_sites_before'], evidence['occupied_sites_after']) == (4, 5)
    assert not report['optimization']['recommended']


def test_incomplete_pair_cannot_be_selected(tmp_path, official):
    poses = [row('a', '2310', [30, 4, 10], matrix=TURNS[1].tolist()),
             row('b', '2310', [50, 4, 10], matrix=TURNS[3].tolist())]
    r = lint(plan_file(tmp_path/'incomplete.json', section([poses])), official)
    assert r['validation']['checks_passed'] and not r['optimization']['recommended']
    assert all(c['status'] == 'unassessed' for c in r['candidates']) and r['candidates']


def test_rebuilt_round_exposes_longer_run_without_writing(tmp_path, official, monkeypatch, capsys):
    wall = [row(f'b{i}', '3005', [20*i-70, -24, 0]) for i in range(8)]
    path = plan_file(tmp_path/'long.json', section([[row('base', '3460', [0, 0, 0])], wall]))
    original = path.read_bytes()
    report = tmp_path/'report.json'
    report.write_text(json.dumps(lint(path, official)))
    monkeypatch.setattr(sys, 'argv', ['rebuilds', str(path), str(report), '--recommended', '--iterate'])
    design_lint_rebuilds.main()
    output = capsys.readouterr().out
    assert '9 to 3 parts' in output and '3 to 2 parts' in output and 'No further selection' in output
    assert path.read_bytes() == original


def test_no_intermediate_size_still_allows_three_member_run(tmp_path, official):
    # 3+2+3 studs: neither 5-stud prefix nor suffix has a replacement.
    wall = [row('a', '3622', [-50, -24, 0]), row('b', '3004', [0, -24, 0]), row('c', '3622', [50, -24, 0])]
    module = section([[row('base', '3460', [0, 0, 0])], wall])
    r = lint(plan_file(tmp_path/'wall.json', module), official)
    c, = r['candidates']
    assert len(c['placements']) == 3 and c['selected'] and c['replacement']['ref'] == '3008.dat'
