"""Bounded survey, offset joins and contextual stack controls."""
from collections import Counter
from dataclasses import replace
import json

import numpy as np
import pytest
from ldraw import Matrix, Model, Piece, Vector

from ldraw_tools import design_lint as design
from ldraw_tools.builder import load_plan
from ldraw_tools.common import DATA, jsonable
from ldraw_tools.lint_catalogue import TURNS, runs
from ldraw_tools.lint_runs import CATALOGUE, STACK
from ldraw_tools.workflow import build_checked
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
    report = design.lint(path, official, catalogue=True)
    assert report == design.lint(path, official, reference=True, catalogue=True)
    c, = [c for c in report['candidates'] if c.get('selected')]
    assert c['rule'] == CATALOGUE and c['status'] == 'conditional'
    assert c['replacement']['at'] == [0, 0, 0] and c['replacement']['ref'] == target+'.dat'
    e, = c['evidence']
    assert e['occupied_sites_before'] == e['occupied_sites_after'] == seats
    if target == '4600':
        assert len(report['candidates']) == 1  # not twice for symmetric, opposite facing sources
    if target == '78256':
        pair[0]['at'][0] += 0.01
        assert not design.lint(plan_file(path, section([[row('rail', *rail)], pair])), official, catalogue=True)['candidates']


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
    assert not design.lint(path, official)['candidates']
    assert not design.lint(path, official, catalogue=True)['candidates']
    report = design.lint(path, official, stacks=True)
    assert report == design.lint(path, official, stacks=True, reference=True)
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
    limited = design.lint(path, official, stacks=True, max_candidates=0)
    assert not limited['optimization']['recommended']
    assert all(c['status'] == 'unassessed' for c in limited['candidates'])


def test_stack_boundaries_and_missing_internal_evidence(tmp_path, official, monkeypatch):
    stack = tower()
    path = tmp_path/'stack.json'
    for steps, reason in [([stack[:1], stack[1:]], 'different_build_steps'),
                          ([[dict(stack[0], colour=2), *stack[1:]]], 'different_colour_bindings')]:
        r = design.lint(plan_file(path, section(steps)), official, stacks=True)
        assert not r['optimization']['recommended'] and r['candidates'][0]['reason'] == reason
    assert not design.lint(plan_file(path, section([stack[:2]])), official, stacks=True)['candidates']
    assert not design.lint(plan_file(path, section([[*stack[:2], dict(stack[2], yaw=90)]])), official, stacks=True)['candidates']
    plan_file(path, section([stack]))
    original = design.matched_index

    def incomplete(baseline):
        index = original(baseline)
        index.contacts[0].pop()
        return index

    monkeypatch.setattr(design, 'matched_index', incomplete)
    r = design.lint(path, official, stacks=True)
    c, = r['candidates']
    assert c['reason'] == 'unverified_stack_interface' and not r['optimization']['recommended']


def test_stack_retains_target_reader_seats(tmp_path, official, monkeypatch):
    path = plan_file(tmp_path/'rail.json', section([[row('rail', '3710', [0, 0, 0])], tower('3004', 3)]))

    def tall_brick():
        report = design.lint(path, official, stacks=True)
        assert report == design.lint(path, official, stacks=True, reference=True)
        return next(c for c in report['candidates'] if c['replacement']['ref'] == '22886.dat')

    # Unlike the donor's generic reading, the target recognises both authored
    # deep holes as potential stud seats. Do not remove these external joints.
    c = tall_brick()
    e, = c['evidence']
    assert c['status'] == 'conditional' and c['selected']
    assert e['potential_before'] == e['potential_after'] == 2
    assert e['lost_sites'] == e['gained_sites'] == 0
    assert e['internal_seats_removed'] == {'potential': 4}
    assert {tuple(site['world_ldu']) for site in e['sites']} == {(-10, 0, 0), (10, 0, 0)}

    # Counterfactual negative: withhold ONE trial endpoint, not the catalogue
    # fingerprint or the original contacts. Its loss must not count as a seam.
    original = design.replacement_inspection

    def missing_socket(parts, first, target):
        trial = original(parts, first, target)
        if target['ref'] == '22886.dat':
            return replace(trial, connections=tuple(f for f in trial.connections
                                                    if (f.position.x, f.position.y) != (-10, 0)))
        return trial

    monkeypatch.setattr(design, 'replacement_inspection', missing_socket)
    c = tall_brick()
    assert c['reason'] == 'occupied_sites_changed' and c['status'] == 'rejected' and not c.get('selected')
    assert c['evidence'][0]['lost_sites'] == 1
    assert c['evidence'][0]['internal_seats_removed'] == {'potential': 4}


def test_stack_rejects_gained_centre_socket(tmp_path, official):
    # The same replacement really does change the occupied layout when the
    # rail is half a stud off centre. No data or matcher override in this case.
    path = plan_file(tmp_path/'offset.json', section([[row('rail', '3710', [10, 0, 0])], tower('3004', 3)]))
    report = design.lint(path, official, stacks=True)
    assert report == design.lint(path, official, stacks=True, reference=True)
    c, = [c for c in report['candidates'] if c['replacement']['ref'] == '22886.dat']
    assert c['reason'] == 'occupied_sites_changed' and c['status'] == 'rejected' and not c.get('selected')
    assert c['evidence'][0]['gained_sites'] == 1


def test_sideways_stack_requires_a_unique_middle_layer(official):
    sideways = Matrix([[0, -1, 0], [1, 0, 0], [0, 0, 1]])

    def discover_at(xs):
        pieces = [Piece.place('3023b.dat', colour=4, position=Vector(x, 0, 0), matrix=sideways) for x in xs]
        model = Model.from_pieces(pieces, name='test.ldr')
        members = dict(enumerate(design.inspect_connections(model, official).occurrences))
        return list(runs(members, design.profiles(), Counter(), lateral=False, stacks=True))

    valid, = discover_at([0, -8, -16])
    assert valid.rule == STACK and valid.target == dict(ref='3004.dat', at=[0, 0, 0], matrix=sideways.rows)
    assert not discover_at([0, -8, -8, -16])


def test_two_adjacent_stacks_in_a_rotated_module(tmp_path, official):
    # Different colours exclude windows crossing the seam between the two stacks.
    bottom = tower(prefix='a')
    top = [dict(r, colour=2, at=[0, r['at'][1]-24, 0]) for r in tower(prefix='b')]
    module = section([bottom+top])
    matrix = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]
    root = section([[dict(id='one', ref='deck.ldr', colour=4, at=[0, 0, 0]),
                     dict(id='two', ref='deck.ldr', colour=4, at=[200, 0, 0], matrix=matrix)]], 'main.ldr')
    path = plan_file(tmp_path/'copies.json', root, module)
    report = design.lint(path, official, stacks=True)
    assert report == design.lint(path, official, stacks=True, reference=True)
    chosen = [c for c in report['candidates'] if c.get('selected')]
    assert len(chosen) == 2 and all(c['affected_copies'] == 2 for c in chosen)
    assert report['optimization']['combined']['occupied_sites'] == 4
    assert report['optimization']['parts_saved'] == 8
    for c in chosen:
        assert [len(e['seams']) for e in c['evidence']] == [2, 2]
        np.testing.assert_allclose(c['replacement']['matrix'], np.eye(3))


def test_mixed_selected_edits_rebuild_both_copies_in_memory(tmp_path, official):
    rails = [row('foot', '3710', [0, 0, 0]), row('rail', '3023b', [200, -8, 0])]
    module = section([rails, [*tower(), row('right', '24201', [210, 0, 0]), row('left', '24201', [190, 0, 0])]])
    root = section([[dict(id='first', ref='deck.ldr', colour=4, at=[0, 0, 0]),
                     dict(id='second', ref='deck.ldr', colour=2, at=[400, 0, 0],
                          matrix=[[0, -1, 0], [1, 0, 0], [0, 0, 1]])]], 'main.ldr')
    path = plan_file(tmp_path/'mixed.json', root, module)
    original = path.read_bytes()
    report = design.lint(path, official, catalogue=True, stacks=True)
    assert report == design.lint(path, official, catalogue=True, stacks=True, reference=True)
    chosen = [c for c in report['candidates'] if c.get('selected')]
    assert {(c['rule'], c['parts_saved'], c['status']) for c in chosen} == {
        (CATALOGUE, 2, 'conditional'), (STACK, 4, 'conditional')}
    assert report['optimization']['parts_saved'] == 6
    assert report['optimization']['combined']['occupied_sites'] == 8

    def poses(plan):
        _, model, checked = build_checked(plan, official)
        assert checked['checks_passed']
        return {r['path']: (o.reference, o.colour.code, jsonable(o.position), o.matrix.rows)
                for r, o in zip(checked['source_map'], model.iter_occurrences(), strict=True)}

    trial = load_plan(path)
    before = poses(trial)
    # The second step consists entirely of these two disjoint edits.
    step = trial['sections'][1]['steps'][1]
    members = [p['id'] for c in chosen for p in c['placements']]
    assert sorted(members) == sorted(p['id'] for p in step)
    step[:] = [c['replacement'] for c in chosen]
    after = poses(trial)
    assert (len(before), len(after)) == (14, 8)
    for mount in ('first', 'second'):
        for rail in ('foot', 'rail'):
            assert before[f'{mount}/{rail}'] == after[f'{mount}/{rail}']
        assert after[f'{mount}/0'][0] == '3004.dat' and after[f'{mount}/right'][0] == '32803.dat'
    assert path.read_bytes() == original
