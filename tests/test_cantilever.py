"""Plate-local seat geometry, on installed occurrences and never on merge trials."""
import json
import subprocess
import sys

import numpy as np
import pytest
from ldraw import Parts

from conftest import ref

from ldraw_tools.cantilever import snapshot
from ldraw_tools.common import ROOT
from ldraw_tools.design_lint import lint
from test_design_lint import deck, plan_file, row, section


def end_held(*, turn=False, support='end', tip=False):
    rotation = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]]) if turn else np.eye(3, dtype=int)

    def piece(name, code, x, y, across=False):
        matrix = rotation @ [[0, 0, 1], [0, 1, 0], [-1, 0, 0]] if across else rotation
        return row(name, code, (rotation @ [x, y, 0]).tolist(), matrix=matrix.tolist())

    base = [piece('mount', '3004', -30, 0, True)]
    if support == 'both':
        base.append(piece('other', '3004', 30, 0, True))
    steps = ([] if support == 'none' else [base]) + [[piece('plate', '3020', 0, -8)]]
    if tip:
        steps.append([piece('tip', '3023b', 30, -16, True)])
    return section(steps)


def screen(path, parts, **options):
    report = lint(path, parts, cantilever=True, **options)
    assert report['validation']['checks_passed'], report['validation']
    return report['cantilever']


def test_diagonal_seats_clip_pitch_cells_not_their_bounding_box():
    sites = [dict(xz=xz, face='bottom', grade='potential') for xz in [(-10, -10), (10, 10)]]
    metric = snapshot([20, 20], sites)
    assert metric['unsupported_ldu2'] == 400
    assert metric['max_overhang_ldu'] == pytest.approx(200 ** 0.5)
    assert metric['max_empty_strip_ldu'] == {'x': 0, 'z': 0}
    assert metric['grades'] == {'potential': 2}


@pytest.mark.parametrize('turn', [False, True])
def test_end_held_plate_and_later_top_seats(tmp_path, official, turn):
    path = plan_file(tmp_path/'deck.json', end_held(turn=turn, tip=True))
    result = screen(path, official)
    finding, = result['findings']
    start, later = finding['section_stages']
    assert (finding['installed_step'], start['step'], later['step']) == (2, 2, 3)
    assert start['rows_ldu'] == {'x': [-30], 'z': [-10, 10]}
    assert start['max_empty_strip_ldu'] == {'x': 60, 'z': 0}
    assert start['confined_to_edges'] == ['-x']
    assert (start['unsupported_ldu2'], start['max_overhang_ldu']) == (2400, 60)
    assert start['faces'] == {'top': 0, 'bottom': 2}
    assert finding['completed']['faces'] == {'top': 2, 'bottom': 2}
    assert finding['completed']['max_overhang_ldu'] == 0
    assert [p['distance_ldu'] for p in later['outside_previous']] == [50, 50]
    assert all(finding['sites'][p['site']]['face'] == 'top' for p in later['outside_previous'])
    assert 'probe_scene' not in result
    assert not {'mounts', 'review_status', 'severity'} & finding.keys()


def test_rotstep_recomputes_local_history_not_completed_geometry(tmp_path, official):
    path = tmp_path/'stage.ldr'
    turn = '0 0 1 0 1 0 -1 0 0'
    lines = ['0 Stage', '0 Author: Tests', ref('3004.dat', position='-30 0 0', matrix=turn), '0 STEP',
             ref('3020.dat', position='0 -8 0'), ref('3004.dat', position='30 0 0', matrix=turn)]
    path.write_text('\n'.join(lines))
    together = screen(path, official, cantilever_index=1)['selected']
    assert [s['max_overhang_ldu'] for s in together['section_stages']] == [0]
    lines.insert(-1, '0 ROTSTEP 0 90 0 REL')
    path.write_text('\n'.join(lines))
    staged, = screen(path, official)['findings']
    assert [(s['step'], s['max_overhang_ldu']) for s in staged['section_stages']] == [(2, 60), (3, 0)]
    assert staged['completed'] == together['completed']


def test_both_ends_leave_a_gap_not_a_projection(tmp_path, official):
    path = plan_file(tmp_path/'deck.json', end_held(support='both'))
    result = lint(path, official, cantilever_index=2)['cantilever']
    assert result['outcomes'] == {'no_projection': 1} and not result['findings']
    metric = result['selected']['completed']
    assert (metric['unsupported_ldu2'], metric['max_overhang_ldu']) == (0, 0)
    assert metric['max_empty_strip_ldu'] == {'x': 40, 'z': 0}


def test_missing_connector_evidence_is_not_a_geometric_result(tmp_path, official):
    path = plan_file(tmp_path/'deck.json', end_held(support='none'))
    assert screen(path, official)['outcomes'] == {'no_observed_seats': 1}
    result = screen(plan_file(path, end_held()), Parts(official.path))
    assert result['outcomes'] == {'incomplete_connector_neighbourhood': 1} and not result['findings']


def test_repeated_submodel_cross_section_seats_only_at_completion(tmp_path, official):
    child = end_held()
    main = section([[dict(id='first', ref='deck.ldr', colour=4, at=[0, 0, 0]),
                     dict(id='second', ref='deck.ldr', colour=4, at=[200, 0, 0])],
                    [row('other', '3004', [30, 0, 0], matrix=[[0, 0, 1], [0, 1, 0], [-1, 0, 0]])]], 'main.ldr')
    result = screen(plan_file(tmp_path/'main.json', main, child), official)
    first, second = sorted(result['findings'], key=lambda f: f['path'])
    assert first['path'] != second['path']
    for finding in (first, second):
        stage, = finding['section_stages']
        assert stage['step'] == 2 and stage['max_overhang_ldu'] == 60
    assert first['completed']['max_overhang_ldu'] == 0 and second['completed']['max_overhang_ldu'] == 60
    assert sum(s['peer_step'] is None for s in first['sites']) == 2


def test_merge_budget_and_selection_do_not_change_screen(tmp_path, official):
    module = end_held()
    # A supported, selectable pair elsewhere in the scene, not a screening input filter.
    for step, additions in zip(module['steps'], deck()['steps']):
        for placement in additions:
            placement['at'][0] += 160
            step.append(placement)
    path = plan_file(tmp_path/'deck.json', module)
    original = path.read_bytes()
    full = lint(path, official, cantilever=True)
    limited = lint(path, official, cantilever=True, max_candidates=0)
    assert full['optimization']['recommended'] and not limited['optimization']['recommended']
    assert limited['budget_exhausted']
    assert limited['cantilever'] == full['cantilever'] == screen(path, official, reference=True)
    assert full['cantilever']['outcomes']['projection'] == 1
    assert 'cantilever' not in lint(path, official)
    assert path.read_bytes() == original


def test_build_contacts_none_withholds_screen_not_build(tmp_path, official):
    path = plan_file(tmp_path/'deck.json', end_held())
    report = tmp_path/'report.json'
    run = subprocess.run([sys.executable, '-m', 'ldraw_tools.cli', 'build', str(path), '--cantilever',
                          '--contacts', 'none', '--report', str(report)], cwd=ROOT, capture_output=True, text=True)
    assert run.returncode == 0, (run.stdout, run.stderr)
    build = json.loads(report.read_bytes())
    assert build['written'] and path.with_suffix('.mpd').is_file()
    result = build['lint']['cantilever']
    assert result['outcomes'] == {'contacts_not_checked': 1} and result['findings'] == []
