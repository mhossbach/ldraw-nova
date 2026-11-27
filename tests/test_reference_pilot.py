"""No workers, containers, credentials or network. Test the pilot's actual inputs."""
import json
import os
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'bench'))
import reference_pilot as pilot


def test_eight_fresh_matched_attempts(capsys, monkeypatch):
    monkeypatch.setattr(pilot.subprocess, 'run', lambda *a, **k: pytest.fail('dry-run launched a process'))
    pilot.main(['--dry-run'])
    manifest = json.loads(capsys.readouterr().out)
    jobs = manifest['jobs']
    assert len(jobs) == 8 and manifest['workers_started'] == 0 and manifest['total_usd_cap'] == 48
    assert sum(j['usd'] for j in jobs[:4]) == 24
    for half in (jobs[:4], jobs[4:]):
        assert len({(j['arm'], j['case']) for j in half}) == 4
    for case in ('palm-rest', 'cable-cradle'):
        rows = [j for j in jobs if j['case'] == case]
        assert len({(j['repeat'], j['arm']) for j in rows}) == 4
        assert len({(j['prompt'], j['target_sha256'], tuple(j['argv'])) for j in rows}) == 1
        assert all(j['effort'] == 'high' and j['minutes'] == 45 and j['usd'] == 6 for j in rows)
        assert rows[0]['arm'] == rows[-1]['arm'] and rows[1]['arm'] == rows[2]['arm']


@pytest.mark.skipif(os.name != 'posix', reason='Linux worker staging uses container-absolute resource symlinks')
def test_worker_exports_have_no_operator_material(tmp_path):
    for job in pilot.schedule()[:2]:
        root = tmp_path / job['arm']
        root.mkdir()
        pilot.stage_worker(root, job)
        assert (root/'target.obj').read_bytes() == pilot.mesh_bytes(job['case'])
        assert not any((root/p).exists() for p in ('.git', 'bench', 'tests', 'docs/reports', 'docs/maintainers'))
        assert not any((root/pilot.TASK).iterdir()) and not any((root/'.cache').iterdir())
        assert (root/'ldraw_tools/shape').is_dir() == (job['arm'] == 'with')
        assert all((root/p).readlink() == Path('/runtime')/p for p in pilot.COMMON)


def test_legacy_reference_launch_refuses_before_setup(tmp_path):
    import run
    with pytest.raises(SystemExit):
        run.main(['--suite', 'held-out', '--model', 'opus', '--brief', 'reference-palm-rest', '--workspace', str(tmp_path)])
    assert not list(tmp_path.iterdir())


def test_live_release_does_not_substitute_for_gateway_but_binds_its_evidence(tmp_path):
    from hashlib import sha256
    a = b'recorded external audit'; m = json.dumps({'id':pilot.MODEL}).encode()
    (tmp_path/'gateway-audit.txt').write_bytes(a); (tmp_path/'model-metadata.json').write_bytes(m)
    doc = dict(slots=4,total_usd=24,slot_usd=6,image='image',gateway='gw',effort='high',
               metadata_sha256=sha256(m).hexdigest(), audit_sha256=sha256(a).hexdigest())
    (tmp_path/'live-release.json').write_text(json.dumps(doc))
    assert pilot.live_release(tmp_path, {'slot':4}, 'image', 'gw')
    for job,gw in [({'slot':5},'gw'), ({'slot':1},'different')]:
        with pytest.raises(ValueError): pilot.live_release(tmp_path, job, 'image', gw)
    (tmp_path/'gateway-audit.txt').write_bytes(b'replaced')
    with pytest.raises(ValueError): pilot.live_release(tmp_path, {'slot':1}, 'image', 'gw')


def test_table_includes_unstarted_and_unscored_slots(tmp_path):
    from pilot_table import rows
    (tmp_path/'slot-04').mkdir()
    data = list(rows(tmp_path))
    assert len(data) == 8 and [r['slot'] for r in data if r['status'] == 'unscored_attempt'] == [4]


@pytest.mark.skipif(os.name != 'posix', reason='Linux container command')
def test_execution_gate_and_container_contract_without_workers(tmp_path, monkeypatch):
    from types import SimpleNamespace
    calls = []
    monkeypatch.setattr(pilot.os, 'getuid', lambda: 1000)
    monkeypatch.setenv('ANTHROPIC_API_KEY', 'dummy-token')
    monkeypatch.setattr(pilot, 'git', lambda *args: 'frozen' if args[0] == 'rev-parse' else '')
    monkeypatch.setattr(pilot, 'stage_worker', lambda root, job: (root/'ldraw-agent').touch())
    monkeypatch.setattr(pilot, 'verify_probe', lambda *_: True)
    monkeypatch.setattr(pilot, 'live_release', lambda *_: 'test-only')
    net = json.dumps([dict(Internal=True, Containers={'gateway': {'Name': 'model-gateway'}})])
    monkeypatch.setattr(pilot.subprocess, 'check_output', lambda cmd, **kw: net if 'network' in cmd else '')
    def fake(cmd, **kw):
        calls.append(cmd)
        if cmd[:2] == ['docker','run'] and 'ANTHROPIC_API_KEY' in cmd:
            for event in [dict(type='assistant', message=dict(model=pilot.MODEL)),
                          dict(type='result', total_cost_usd=0, modelUsage={pilot.MODEL:{}})]:
                kw['stdout'].write(json.dumps(event).encode()+b'\n')
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(pilot.subprocess, 'run', fake)
    a, b = pilot.schedule()[:2]
    image = 'sha256:'+'1'*64
    with pytest.raises(ValueError, match='preflight'):
        pilot.execute(a,tmp_path,image)
    for job in (a,b):
        pilot.execute(job,tmp_path,image,preflight=True)
    pilot.execute(a,tmp_path,image)
    cmds = [c for c in calls if c[:2] == ['docker','run']]
    assert len(cmds) == 3 and all('ANTHROPIC_API_KEY' not in c for c in cmds[:-1])
    assert 'ANTHROPIC_API_KEY' in cmds[-1] and 'dummy-token' not in str(cmds[-1])
    assert '--read-only' in cmds[-1] and 'nova-pilot-internal' in cmds[-1] and '--max-budget-usd' in cmds[-1]
    with pytest.raises(FileExistsError):
        pilot.execute(a,tmp_path,image)
