"""Bounded survey, offset joins and contextual stack controls."""
from collections import Counter
import json

import numpy as np
import pytest

from ldraw_tools import design_lint as design
from ldraw_tools.common import DATA
from ldraw_tools.lint_catalogue import TURNS
from ldraw_tools.lint_runs import CATALOGUE, STACK
from scripts.lint_pairs import build, encode, in_scope, mesh_reader, view
from test_design_lint import plan_file, row, section


def test_survey_limits_and_names(official):
    for code in ('2377', '4863', '6541', '32000', '3026', '4460b'):
        assert in_scope(code, official.by_code[code])
    for code in ('3001p01', '14716d01', '77834-f1', 'u8200', '003238a', '10199', '10197', '15588'):
        assert not in_scope(code, official.by_code[code])
    read = mesh_reader(official)
    exclusions = Counter()
    for code in ('3026', '14716', '4215b', '24307', '4733'):
        assert view(code, read(code), exclusions) is not None
    for code in ('6156', '2453a', '54093', '4735'):
        assert view(code, read(code), exclusions) is None
    assert exclusions == {'unavailable_or_coloured_mesh': 1, 'size_limit': 2, 'narrow_or_empty': 1}


def test_bounded_discovery_without_assembly(official):
    positives = [('24307', '24299', '51739'), ('3024', '60897', '78256'), ('21445', '21445', '4600'),
                 ('2377', '2377', '4863'), ('6541', '6541', '32000'), ('4460b', '4460b', '3684a'),
                 ('3028', '3028', '3026')]
    codes = {c for triple in positives for c in triple} | {'3004', '3245a', '3700', '3701', '3023b', '3245b'}
    result = build(official, sorted(codes))
    assert encode(result) == encode(build(official, reversed(sorted(codes))))
    stored = json.loads((DATA/'lint-pairs.json').read_bytes())
    assert all(r in stored['pairs'] for r in result['pairs'])
    triples = {(r['left'][0], r['right'][0], r['target'][0]): r for r in result['pairs']}
    assert set(positives) <= triples.keys()
    assert ('3700', '3700', '3701') not in triples  # an extra exposed hole
    # Turning a one-hole brick through 180° can change its recorded pin axis.
    assert {r['layout'] for r in result['pairs'] if r['target'][0] == '32000'} == {'matching', 'different'}
    assert triples[positives[0]]['seam_x'] == 39  # pad the 38.5 edge; don't trim the wing
    assert triples[positives[1]]['right'][1] == 3
    assert triples[positives[2]]['seam_x'] == 34
    assert {(s['source'], s['count'], s['target']) for s in result['stacks']} == {
        ('3004', 2, '3245a'), ('3023b', 3, '3004')}
    assert all(s in stored['stacks'] for s in result['stacks'])


@pytest.mark.parametrize('a,b,target,rail,seats', [
    (('24307', -20, 0), ('24299', 20, 0), '51739', ('3710', [0, -8, -10]), 2),
    (('3024', -10, 0), ('60897', 10, 3), '78256', ('3023a', [0, 8, 0]), 2),
    (('21445', -10, 1), ('21445', 10, 3), '4600', ('3022', [0, -8, 0]), 4),
    (('2377', -20, 0), ('2377', 20, 0), '4863', ('3710', [0, -8, 0]), 4),
    (('6541', -10, 0), ('6541', 10, 0), '32000', ('3023b', [0, -8, 0]), 2),
])
def test_installed_join(tmp_path, official, a, b, target, rail, seats):
    pair = [row(name, code, [x, 0, 0], matrix=TURNS[turn].tolist())
            for name, (code, x, turn) in zip(('right', 'left'), (b, a), strict=True)]
    path = plan_file(tmp_path/'pair.json', section([[row('rail', *rail)], pair]))
    report = design.lint(path, official)
    assert report == design.lint(path, official, reference=True)
    c, = [c for c in report['candidates'] if c.get('selected')]
    assert c['rule'] == CATALOGUE and c['status'] == 'conditional'
    assert c['replacement']['at'] == [0, 0, 0] and c['replacement']['ref'] == target+'.dat'
    e, = c['evidence']
    assert e['occupied_sites_before'] == e['occupied_sites_after'] == seats
    if target == '4600':
        assert len(report['candidates']) == 1  # not twice for symmetric, opposite facing sources
    if target == '78256':
        pair[0]['at'][0] += 0.01
        assert not design.lint(plan_file(path, section([[row('rail', *rail)], pair])), official)['candidates']


def tower(code='3023b', count=3, offset=0, prefix=''):
    height = 24 if code == '3004' else 8
    return [row(prefix+str(i), code, [offset, -height*(i+1), 0], yaw=180 if i == 0 else 0)
            for i in range(count)]


@pytest.mark.parametrize('code,count,target', [('3023b', 3, '3004'), ('3004', 2, '3245a')])
def test_internal_and_external_seats(tmp_path, official, code, count, target):
    stack = tower(code, count)
    path = plan_file(tmp_path/'tower.json', section([[row('rail', '3710', [0, 0, 0])], stack,
                                                      [row('cap', '3710', [0, stack[-1]['at'][1]-8, 0])]]))
    original = path.read_bytes()
    report = design.lint(path, official)
    assert report == design.lint(path, official, reference=True)
    assert path.read_bytes() == original
    c, = [c for c in report['candidates'] if c.get('selected')]
    assert c['rule'] == STACK and c['status'] == 'conditional'
    assert c['replacement']['ref'] == target+'.dat' and c['replacement']['id'] == '0'
    assert c['replacement']['at'] == stack[-1]['at']
    assert 'stack_interfaces_removed' in c['caveats'] and 'potential_contact' in c['caveats']
    assert c['visual_impact'] == 'visible_seam'
    e, = c['evidence']
    assert e['internal_seats_removed'] == {'potential': 2*(count-1)}
    assert e['caveats'].count('potential_contact') == 1
    assert len(e['seams']) == count-1
    assert e['occupied_sites_before'] == e['occupied_sites_after'] == 4
    assert report['optimization']['combined']['occupied_sites'] == 4
    assert report['optimization']['parts_saved'] == count-1
    limited = design.lint(path, official, max_candidates=0)
    assert limited['cantilever'] == report['cantilever'] and not limited['optimization']['recommended']


def test_stack_boundaries_and_missing_internal_evidence(tmp_path, official, monkeypatch):
    stack = tower()
    path = tmp_path/'stack.json'
    for steps, reason in [([stack[:1], stack[1:]], 'different_build_steps'),
                          ([[dict(stack[0], colour=2), *stack[1:]]], 'different_colour_bindings')]:
        r = design.lint(plan_file(path, section(steps)), official)
        assert not r['optimization']['recommended'] and r['candidates'][0]['reason'] == reason
    assert not design.lint(plan_file(path, section([stack[:2]])), official)['candidates']
    assert not design.lint(plan_file(path, section([[*stack[:2], dict(stack[2], yaw=90)]])), official)['candidates']
    plan_file(path, section([stack]))
    original = design.matched_index

    def incomplete(baseline):
        index = original(baseline)
        index.contacts[0].pop()
        return index

    monkeypatch.setattr(design, 'matched_index', incomplete)
    r = design.lint(path, official)
    c, = r['candidates']
    assert c['reason'] == 'unverified_stack_interface' and not r['optimization']['recommended']


def test_lost_external_site_is_not_internal(tmp_path, official):
    path = plan_file(tmp_path/'lost.json', section([[row('rail', '3710', [0, 0, 0])], tower('3004', 3)]))
    report = design.lint(path, official)
    assert report == design.lint(path, official, reference=True)
    c, = [c for c in report['candidates'] if c['replacement']['ref'] == '22886.dat']
    assert c['reason'] == 'occupied_sites_changed' and c['status'] == 'rejected'
    assert c['evidence'][0]['lost_sites'] == 2


def test_two_adjacent_stacks_in_a_rotated_module(tmp_path, official):
    # Different colours exclude windows crossing the seam between the two stacks.
    bottom = tower(prefix='a')
    top = [dict(r, colour=2, at=[0, r['at'][1]-24, 0]) for r in tower(prefix='b')]
    module = section([bottom+top])
    matrix = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
    root = section([[dict(id='one', ref='deck.ldr', colour=4, at=[0, 0, 0]),
                     dict(id='two', ref='deck.ldr', colour=4, at=[200, 0, 0], matrix=matrix)]], 'main.ldr')
    path = plan_file(tmp_path/'copies.json', root, module)
    report = design.lint(path, official)
    assert report == design.lint(path, official, reference=True)
    chosen = [c for c in report['candidates'] if c.get('selected')]
    assert len(chosen) == 2 and all(c['affected_copies'] == 2 for c in chosen)
    assert report['optimization']['combined']['occupied_sites'] == 4
    assert report['optimization']['parts_saved'] == 8
    for c in chosen:
        assert [len(e['seams']) for e in c['evidence']] == [2, 2]
        np.testing.assert_allclose(c['replacement']['matrix'], np.eye(3))
