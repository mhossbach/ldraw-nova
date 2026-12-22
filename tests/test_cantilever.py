"""Real connector and build-step fixtures for design.cantilever."""
import gzip
import json
import subprocess

import numpy as np
import pytest
from ldraw import Parts

from ldraw_tools.common import ROOT, dumps
from ldraw_tools.design_lint import lint
from ldraw_tools.cantilever_fixture import fixture_stages, observation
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
    if support == 'inset':
        base = [piece('mount', '3004', -10, 0, across=True)]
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
        assert m['occupied'] == 2 and m['faces']['top' if extra else 'bottom'] == 2
        assert m['confined_to_edges'] == ['-x' if sign == 1 else '+x']
        assert m['rows_ldu'] == dict(x=[-30*sign], z=[-10, 10])
        assert m['max_empty_strip_ldu'] == dict(x=60, z=0)
    screen = lint(model(path, 'both', sign=sign, turn=turn), official, cantilever_index=2)['cantilever']
    assert not screen['findings'] and screen['outcomes'] == {'no_projection': 1}
    # A span between two end supports is not an overhang.
    m = screen['selected']['completed']
    assert m['max_empty_strip_ldu']['x'] == 40 and m['max_overhang_ldu'] == 0
    m = target(lint(model(path, 'middle', sign=sign, turn=turn), official))['completed']
    assert m['max_overhang_ldu'] == 20 and not m['confined_to_edges']


@pytest.mark.parametrize('turn,sign', [(False, 1), (True, -1)])
def test_load_path_and_pressure(tmp_path, official, turn, sign):
    path = tmp_path/'deck.json'
    f = target(lint(model(path, extra='tip', turn=turn, sign=sign), official))
    assert f['completed']['faces'] == {'top': 2, 'bottom': 2}
    assert f['completed']['max_overhang_ldu'] == 0
    outside = f['section_stages'][-1]['outside_previous']
    assert len(outside) == 2 and all(p['distance_ldu'] == 50 for p in outside)
    assert all(f['sites'][p['site']]['face'] == 'top' for p in outside)
    report = lint(model(path, extra='brace', turn=turn, sign=sign), official)
    f = target(report)
    assert [s['max_overhang_ldu'] for s in f['section_stages']] == [60, 0]
    # The remote bridge changes fixture paths but not direct seat geometry.
    fixture = fixture_stages(report['cantilever']['probe_scene'], f, [0])
    assert [s['max_overhang_ldu'] for s in fixture['section_stages']] == [60, 60, 0]
    assert not fixture['completed']['dependent_branch']
    report = lint(model(path, extra='upper_brace', turn=turn, sign=sign), official)
    f = target(report)
    assert f['section_stages'][0]['max_overhang_ldu'] == 60
    assert {s['face'] for s in f['sites']} == {'top', 'bottom'}
    assert not fixture_stages(report['cantilever']['probe_scene'], f, [0])['completed']['dependent_branch']
    screen = lint(model(path, 'full', 'tower', sign, turn), official, cantilever_index=1)['cantilever']
    assert not screen['findings']
    assert fixture_stages(screen['probe_scene'], screen['selected'], [0])['completed']['branch_normal_arm_ldu'] == 128


def test_inset_row_and_later_seats(tmp_path, official):
    # Same area outside as the end row, but a shorter projection and no edge-only attachment.
    from ldraw_tools.report import lint_summary
    report = lint(model(tmp_path/'inset.json', 'inset', 'tip'), official)
    f = target(report)
    start, later = f['section_stages']
    assert start['unsupported_ldu2'] == 2400 and start['max_overhang_ldu'] == 40
    assert not start['confined_to_edges']
    assert [p['distance_ldu'] for p in later['outside_previous']] == [30, 30]
    assert 'details' in lint_summary(report)


def test_evidence_gaps(tmp_path, official):
    path = model(tmp_path/'deck.json', 'none')
    assert lint(path, official)['cantilever']['outcomes'] == {'no_observed_seats': 1}
    r = lint(model(path), Parts(official.path))['cantilever']
    assert r['outcomes'] == {'incomplete_connector_neighbourhood': 1} and not r['findings']


def test_original_pair_is_only_geometry(tmp_path, official, monkeypatch):
    import ldraw_tools.cantilever_fixture as fixture
    monkeypatch.setattr(fixture, 'fixture_stages', lambda *a, **kw: pytest.fail('unexpected fixture inference'))
    path = model(tmp_path/'pair.json', 'plate', 'tip')
    before = path.read_bytes()
    r = lint(path, official)
    f = target(r)
    assert not {'mounts', 'peak_score', 'review_status', 'severity'} & f.keys()
    assert not {'score', 'review_score', 'dependent_branch'} & f['completed'].keys()
    assert f['section_stages'][0]['max_overhang_ldu'] == 60
    assert r == lint(path, official, reference=True) and path.read_bytes() == before


def test_legacy_records_bind_to_fresh_geometry(tmp_path, official):
    with gzip.open(ROOT/'bench/design-lint/cantilever-evidence.json.gz') as source:
        archive = json.load(source)
    paths = dict(pickup='archive/vehicle-atlas/pickup', porch='building-fittings/porch')
    for name, entry in archive.items():
        if 'fixture' in entry:
            path = tmp_path/'fixture.json'
            path.write_text(json.dumps(entry['fixture']))
        else:
            path = ROOT/'examples'/paths.get(name, name)/'scene.plan.json'
        index = entry['records'][0]['index']
        screen = lint(path, official, cantilever_index=index)['cantilever']
        before = dumps(observation(screen, index))
        for record in entry['records']:
            file = tmp_path/'record.json'
            file.write_text(json.dumps(record))
            apply_review(screen, file)
            assert screen['review_match'] == 'current', name
            assert screen['review']['status'] == record['status']
            assert dumps(observation(screen, index)) == before
        screen['probe_scene']['bodies'][index]['step'] += 1
        apply_review(screen, file)
        assert screen['review_match'] == 'stale' and 'review' not in screen


def test_same_step_has_no_invented_root(tmp_path, official):
    path = model(tmp_path/'same.json', extra='tip')
    plan = json.loads(path.read_text())
    steps = plan['sections'][0]['steps']
    steps[0].extend(steps.pop(1))
    path.write_text(json.dumps(plan))
    f = lint(path, official)['cantilever']['findings'][0]
    assert 'mounts' not in f and 'basis' not in f['completed']
    assert f['section_stages'][0]['max_overhang_ldu'] == 60 and f['completed']['max_overhang_ldu'] == 0
    assert not f['section_stages'][0]['outside_previous']
    assert len(f['section_stages'][1]['outside_previous']) == 2


def test_probe_decisions_and_staleness(tmp_path, official):
    python = ROOT/'bin/uv-tools/ldraw-mujoco/bin/python'
    if not python.exists():
        pytest.skip('Run setup.sh for the isolated MuJoCo interpreter')
    path = model(tmp_path/'deck.json')
    original = path.read_bytes()
    report = tmp_path/'lint.json'
    report.write_text(dumps(lint(path, official)))

    def probe(force, case='both', mounts=(0,), reason='Motion within the agreed limits for this display fixture.'):
        args = [str(python), '-m', 'ldraw_tools.cantilever_probe', str(report), '--index', '1',
                '--records', str(tmp_path/'records'), '--force-n', str(force), '--release-mm', '0.5',
                '--max-mm', '1', '--max-deg', '5', '--max-gap-mm', '0.25', '--case', case]
        if mounts:
            args.extend(['--mounts', *map(str, mounts)])
        if reason:
            args.extend(['--accept-reason', reason])
        return tmp_path/subprocess.check_output(args, cwd=ROOT, text=True).strip()

    with pytest.raises(subprocess.CalledProcessError):
        probe(0.01, mounts=())
    assert json.loads(probe(0.01, reason=None).read_text())['status'] == 'within_limits'
    assert json.loads(probe(0.01, case='press').read_text())['status'] == 'inconclusive'
    accepted = probe(0.01)
    assert probe(0.01, case='final') != accepted
    stamp = accepted.stat().st_mtime_ns
    assert probe(0.01).stat().st_mtime_ns == stamp
    screen = lint(path, official)['cantilever']
    apply_review(screen, accepted)
    assert screen['review']['status'] == 'reviewed_and_accepted'
    assert 'review_status' not in screen['findings'][0]
    unrelated = lint(path, official)['cantilever']
    unrelated['probe_scene']['bodies'].append(dict(index=999, ref='3024.dat'))
    apply_review(unrelated, accepted)
    assert unrelated['review_match'] == 'current'
    high = probe(0.3)
    assert high != accepted and path.read_bytes() == original
    record = json.loads(high.read_text())
    assert record['status'] == 'limits_exceeded'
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
    assert 'review' not in changed
    report.write_text(dumps(dict(cantilever=changed)))
    results = json.loads(probe(0.1).read_text())
    assert results['status'] == 'inconclusive'
    assert any(t['case'] == 'press' for t in results['stages'][0]['trials'])
    assert results['stages'][-1]['through_step'] is None
    presses = json.loads(probe(0.1, case='press').read_text())
    assert {t['case'] for stage in presses['stages'] for t in stage['trials']} == {'press'}
