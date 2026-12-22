"""Real connector and build-step fixtures for design.cantilever."""
import json
import subprocess

import numpy as np
import pytest
from ldraw import Parts

from ldraw_tools.common import ROOT, dumps
from ldraw_tools.design_lint import lint
from ldraw_tools.cantilever_review import apply_review


def model(path, support='end', extra=None, sign=1, turn=False):
    rotation = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]]) if turn else np.eye(3, dtype=int)

    def piece(name, code, x, y, z=0, across=False):
        matrix = rotation @ [[0, 0, 1], [0, 1, 0], [-1, 0, 0]] if across else rotation
        return dict(id=name, ref=code+'.dat', at=(rotation @ [sign*x, y, z]).tolist(),
                    matrix=matrix.tolist(), colour=4)

    base = [piece('mount', '3004', -30, 0, across=True)]
    if support == 'plate':
        base = [piece('mount', '3020', -60, 0)]
    if support == 'both':
        base.append(piece('other', '3004', 30, 0, across=True))
    if support == 'middle':
        base = [piece('mount', '3003', 0, 0)]
    if support == 'full':
        base = [piece('mount', '3001', 0, 0)]
    steps = [base, [piece('plate', '3020', 0, -8)]]
    if extra == 'tip':
        steps.append([piece('tip', '3023b', 30, -16, across=True)])
    if extra == 'tower':
        for i in range(5):
            steps.append([piece(f'tower{i}', '3003', 0, -32-i*24)])
    if extra == 'brace':
        # A loop closes one step AFTER the end socket is occupied, with no new plate seat.
        steps.append([piece('tip', '3004', 30, 0, across=True)])
        steps.append([piece('bridge', '3020', 0, 24)])
    if extra == 'upper_brace':
        base.extend([piece('foundation', '3795', 0, 24), piece('post', '3004', 50, 0, across=True),
                     piece('cap', '3023b', 50, -8, across=True)])
        steps.append([piece('strap', '3022', 40, -16)])
    if extra == 'top':
        steps[0][0] = piece('mount', '3004', -30, -32, across=True)
    if support == 'none':
        steps.pop(0)
    path.write_text(json.dumps(dict(author='Tests', version=1, sections=[dict(name='deck.ldr',
                                    description='Screening fixture', steps=steps)])))
    return path


def target(report):
    assert report['validation']['checks_passed'], report['validation']
    return next(f for f in report['cantilever']['findings'] if f['installed_step'] == 2)


@pytest.mark.parametrize('turn,sign', [(False, 1), (True, 1), (False, -1), (True, -1)])
def test_geometric_controls(tmp_path, official, turn, sign):
    path = tmp_path/'deck.json'
    for extra in [None, 'top']:
        f = target(lint(model(path, extra=extra, sign=sign, turn=turn), official))
        m = f['completed']
        assert {s['face'] for s in f['sites']} == {'top' if extra else 'bottom'}
        assert {s['xz'][0] for s in f['sites']} == {-30*sign}
        assert m['unsupported_ldu2'] == 2400 and m['max_overhang_ldu'] == 60
        assert m['overhang_to_thickness'] == 7.5 and m['score'] == 5.625
    for support in ['both', 'middle']:
        report = lint(model(path, support, sign=sign, turn=turn), official)
        assert report['cantilever']['findings'] == []
    m = target(lint(path, official, cantilever_score=0))['completed']
    assert m['score'] == 1.25 and m['max_overhang_ldu'] == 20


@pytest.mark.parametrize('turn,sign', [(False, 1), (True, -1)])
def test_load_path_and_pressure(tmp_path, official, turn, sign):
    path = tmp_path/'deck.json'
    f = target(lint(model(path, extra='tip', turn=turn, sign=sign), official))
    assert f['completed']['dependent_branch'] and f['completed']['score'] == 5.625
    presses = f['section_stages'][-1]['press_outside_previous']
    assert len(presses) == 2 and all(p['arm_ldu'] == 50 and p['direction'] == [0, 1, 0] for p in presses)
    f = target(lint(model(path, extra='brace', turn=turn, sign=sign), official))
    assert [s['score'] for s in f['section_stages']] == [5.625, 5.625, 0]
    assert not f['completed']['dependent_branch'] and f['completed']['review_score'] == 0
    f = target(lint(model(path, extra='upper_brace', turn=turn, sign=sign), official))
    assert f['completed']['score'] == 0 and not f['completed']['dependent_branch']
    assert f['section_stages'][0]['score'] == 5.625
    assert {s['face'] for s in f['sites']} == {'top', 'bottom'}
    f = target(lint(model(path, 'full', 'tower', sign, turn), official))
    assert f['completed']['score'] == 0 and f['completed']['branch_normal_arm_ldu'] == 128
    assert f['completed']['review_score'] == 3.2


def test_evidence_gaps(tmp_path, official):
    path = model(tmp_path/'deck.json', 'none')
    assert lint(path, official)['cantilever']['outcomes'] == {'no_observed_seats': 1}
    r = lint(model(path), Parts(official.path))['cantilever']
    assert r['outcomes'] == {'incomplete_connector_neighbourhood': 1} and not r['findings']


def test_original_pair_and_screening_threshold(tmp_path, official):
    path = model(tmp_path/'pair.json', 'plate', 'tip')
    before = path.read_bytes()
    r = lint(path, official)
    f = target(r)
    assert f['review_status'] == 'unreviewed_geometric_warning'
    assert f['completed']['score'] == 5.625
    assert len(f['completed']['dependent_branch']) == 1
    assert not lint(path, official, cantilever_score=10)['cantilever']['findings']
    assert r == lint(path, official, reference=True) and path.read_bytes() == before


@pytest.mark.parametrize('value', ['-1', 'inf', 'nan'])
def test_cli_rejects_invalid_review_threshold(value):
    from ldraw_tools.cli import parser
    with pytest.raises(SystemExit) as error:
        parser().parse_args(['lint', 'scene.mpd', '--cantilever-score', value])
    assert error.value.code == 2


def test_same_step_has_no_invented_root(tmp_path, official):
    path = model(tmp_path/'same.json', extra='tip')
    plan = json.loads(path.read_text())
    steps = plan['sections'][0]['steps']
    steps[0].extend(steps.pop(1))
    path.write_text(json.dumps(plan))
    f = lint(path, official)['cantilever']['findings'][0]
    assert not f['mounts'] and f['completed']['basis'] == 'contact_envelope_only'
    assert f['section_stages'][0]['score'] == 5.625 and f['completed']['score'] == 0
    assert len(f['section_stages'][1]['press_outside_previous']) == 2


def test_probe_decisions_and_staleness(tmp_path, official):
    python = ROOT/'bin/uv-tools/ldraw-mujoco/bin/python'
    if not python.exists():
        pytest.skip('Run setup.sh for the isolated MuJoCo interpreter')
    path = model(tmp_path/'deck.json')
    original = path.read_bytes()
    report = tmp_path/'lint.json'
    report.write_text(dumps(lint(path, official)))

    def probe(force):
        args = [str(python), '-m', 'ldraw_tools.cantilever_probe', str(report), '--index', '1',
                '--records', str(tmp_path/'records'), '--force-n', str(force), '--release-mm', '0.5',
                '--max-mm', '1', '--max-deg', '5', '--max-gap-mm', '0.25', '--accept-reason',
                'Motion within the agreed limits for this display fixture.']
        return tmp_path/subprocess.check_output(args, cwd=ROOT, text=True).strip()

    accepted = probe(0.01)
    stamp = accepted.stat().st_mtime_ns
    assert probe(0.01).stat().st_mtime_ns == stamp
    screen = lint(path, official)['cantilever']
    apply_review(screen, accepted)
    assert screen['findings'][0]['review_status'] == 'reviewed_and_accepted'
    unrelated = lint(path, official)['cantilever']
    unrelated['probe_scene']['bodies'].append(dict(index=999, ref='3024.dat'))
    apply_review(unrelated, accepted)
    assert unrelated['review_match'] == 'current'
    high = probe(0.3)
    assert high != accepted and path.read_bytes() == original
    record = json.loads(high.read_text())
    assert record['status'] == 'confirmed_mechanical_concern'
    assert any(t['lost_attachment'] for t in record['stages'][-1]['trials'])
    assert len(record['stages'][-1]['trials']) == 6
    # A valid record for another load must not be reused just because it has the cache filename.
    saved = accepted.read_bytes()
    accepted.write_bytes(high.read_bytes())
    with pytest.raises(subprocess.CalledProcessError):
        probe(0.01)
    accepted.write_text('{}')
    with pytest.raises(ValueError, match='Invalid or obsolete'):
        apply_review(screen, accepted)
    accepted.write_bytes(saved)
    changed = lint(model(path, extra='tip'), official)['cantilever']
    apply_review(changed, accepted)
    assert changed['review_match'] == 'stale'
    assert changed['findings'][0]['review_status'] == 'unreviewed_geometric_warning'
    report.write_text(dumps(dict(cantilever=changed)))
    results = json.loads(probe(0.1).read_text())
    assert results['status'] == 'inconclusive'
    assert any(t['case'] == 'press' for t in results['stages'][0]['trials'])
    assert results['stages'][-1]['through_step'] is None
