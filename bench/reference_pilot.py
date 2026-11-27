"""Eight reference runs. Dry-run by default; one explicit, isolated Linux Docker worker per --execute.

The evaluator is NOT installed in the worker. Read reference-pilot.md before spending.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
import uuid

from pilot_capture import Recorder, install
from pilot_usage import index, seal
from reference_cases import mesh_bytes
from run import BRIEFS, REPO, command, git

ARMS = {'without': '4070dfeab438a75719a9777b49be52a38c654f2b',
        'with': '0d484541d4e30fe4befed7968970dbde234f2339'}
MODEL, EFFORT = 'claude-opus-4-5-20251101', 'high'
TASK = 'output/task'
# Explicit allowlist, not a worktree or an overlay of the operator checkout.
SOURCE = ['AGENTS.md', 'ldraw-agent', 'ldraw-xray', 'ldraw_tools', 'docs/agent', 'docs/ldraw-specs.pdf',
          '.agents/skills/ldraw-nova', '.agents/skills/ldraw-xray']
COMMON = ['.venv', 'bin', 'data', 'examples']


def schedule():
    data = json.loads(BRIEFS.read_text())
    jobs = []
    for repeat in (1, 2):
        for case, first in [('palm-rest', 'without'), ('cable-cradle', 'with')]:
            arms = [first, next(a for a in ARMS if a != first)]
            brief = next(b for b in data['briefs'] if b.get('reference_case') == case)
            usd, minutes = brief['budget']['usd'], brief['budget']['minutes']
            prompt = (data['harness'].format(outdir=TASK) + '\n\n' + brief['prompt'] +
                      f'\nThe reference surface is {TASK}/target.obj. Keep exactly one final ai-NAME.mpd directly in '
                      f'{TASK}. You have {minutes} minutes and USD {usd}. Use the tools and documentation provided '
                      'in this workspace. Build with ordinary LDraw library parts, not an embedded copy or '
                      'tessellation of the target surface. You may inspect, render and take dimensions or sections of the OBJ. '
                      'Do not implement or obtain a substitute automated model-to-reference scorer. Do not look '
                      'for benchmark code, other runs, or evaluation materials.')
            for arm in arms if repeat == 1 else reversed(arms):
                jobs.append(dict(slot=len(jobs)+1, arm=arm, revision=ARMS[arm], brief=brief['id'], case=case,
                                 repeat=repeat, model=MODEL, effort=EFFORT, minutes=minutes, usd=usd, prompt=prompt,
                                 target_sha256=hashlib.sha256(mesh_bytes(case)).hexdigest()))
    return jobs


def stage_worker(root, job):
    """Only frozen tracked regular files; no history, results, cache, scorer, or host links."""
    with tempfile.TemporaryFile() as f:
        subprocess.run(['git', '-c', 'core.autocrlf=false', 'archive', job['revision'], '--', *SOURCE], cwd=REPO,
                       check=True, stdout=f)
        f.seek(0)
        with tarfile.open(fileobj=f) as tar:
            for m in tar:
                if not (m.isfile() or m.isdir()) or not (root/m.name).resolve().is_relative_to(root.resolve()):
                    raise ValueError(f'Unexpected worker source member: {m.name}')
                tar.extract(m, root, filter='data')
    # Container-only paths; immutable identical resources baked into the worker image.
    for name in COMMON:
        (root/name).symlink_to('/runtime/'+name, target_is_directory=True)
    (root/'.cache').mkdir(); (root/TASK).mkdir(parents=True)
    (root/'target.obj').write_bytes(mesh_bytes(job['case']))


def worker_args(job):
    return command(job['prompt'], MODEL, effort=EFFORT, budget=job['usd'], max_turns=None, workspace='/arm') + [
        '--include-partial-messages', '--settings', '/arm/.observe/settings.json']


def integrity(delivered):
    # Do not hand operator tools a link or special file created by a worker.
    return all(not p.is_symlink() and (p.is_dir() or p.is_file()) for p in delivered.rglob('*'))


def verify_probe(capture):
    events = {json.loads(p.read_bytes()).get('tool_use_id') for p in capture.events.glob('*/payload.json')}
    requests = capture.delivered/'replay-requests.jsonl'
    sent = [json.loads(line) for line in requests.read_text().splitlines()] if requests.exists() else []
    return ({r['model'] for r in sent} == {MODEL} and {r['effort'] for r in sent if r['tool_count']} == {EFFORT}
            and events >= {f'toolu_fixture{i}' for i in range(5)}
            and all((capture.objects/hashlib.sha256(data).hexdigest()).is_file()
                    for data in (b'preflight-A\n',b'preflight-B\n',b'preflight-C\n'))
            and any(p.stat().st_size == 180000 for p in capture.shell.glob('*/stdout.bin'))
            and any(p.read_bytes() == b'sentinel\n' for p in capture.shell.glob('*/stderr.bin')))


def live_release(results, job, image, gateway):
    """Check operator sign-off and evidence identity, not a substitute for a real gateway ledger."""
    release = json.loads((results/'live-release.json').read_bytes())
    metadata = (results/'model-metadata.json').read_bytes()
    audit = (results/'gateway-audit.txt').read_bytes()
    n = release.get('slots')
    if (n not in (4,8) or job['slot'] > n or release.get('total_usd') != 6*n or release.get('slot_usd') != 6
        or release.get('image') != image or release.get('gateway') != gateway or not audit.strip()
        or json.loads(metadata).get('id') != MODEL or release.get('effort') != EFFORT
        or release.get('metadata_sha256') != hashlib.sha256(metadata).hexdigest()
        or release.get('audit_sha256') != hashlib.sha256(audit).hexdigest()):
        raise ValueError('Release, model metadata or gateway audit does not match this attempt')
    return hashlib.sha256((results/'live-release.json').read_bytes()).hexdigest()


def execute(job, results, image, *, preflight=False, offline=False):
    if os.name != 'posix' or os.getuid() == 0:
        raise ValueError('Use a non-root Linux operator on a dedicated worker host')
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', image or ''):
        raise ValueError('Pin the audited local runtime by image ID (not a tag)')
    if not preflight and not os.environ.get('ANTHROPIC_API_KEY'):
        raise ValueError('Set a fresh USD 6 gateway token for THIS slot')
    network = 'nova-pilot-internal'
    if offline:
        if not preflight:
            raise ValueError('Offline mode is only for no-agent preflight')
        network = 'none'
    else:
        net, = json.loads(subprocess.check_output(['docker', 'network', 'inspect', network], text=True))
        peers = [v['Name'] for v in net.get('Containers', {}).values()]
        if not net['Internal'] or peers != ['model-gateway']:
            raise ValueError('Require a dedicated internal network containing only the model-gateway container')
    commit = git('rev-parse', 'HEAD').strip()
    if git('status','--porcelain').strip():
        raise ValueError('Freeze a clean operator/scorer checkout first')
    results.mkdir(parents=True, exist_ok=True)
    lock = results/'freeze.json'
    config = dict(image=image, scorer=commit, arms=ARMS, model=MODEL, effort=EFFORT, cpu=4, memory='8g',
                  schedule_sha256=hashlib.sha256(json.dumps(schedule(), sort_keys=True).encode()).hexdigest())
    if lock.exists() and json.loads(lock.read_text()) != config:
        raise ValueError('Runtime/scorer/schedule differs from the frozen pilot')
    if not lock.exists():
        with lock.open('x') as f: json.dump(config, f, indent=2)
    name = f"slot-{job['slot']:02d}"
    folder = results/(('offline-' if offline else 'preflight-' if preflight else '')+name)
    if not preflight:
        probes = [json.loads(p.read_text()) for p in results.glob('preflight-*/run.json')]
        for arm in ARMS:
            if not any(p['arm'] == arm and p['status'] == 0 and p['runtime'] == image and
                       p.get('capture_verified') and p.get('network') == network for p in probes):
                raise ValueError('Both frozen arms must pass the no-agent preflight first')
        release_sha = live_release(results, job, image, next(iter(net['Containers'])))
    folder.mkdir(mode=0o700)  # never rerun a paid attempt under the same ID
    delivered = folder/'delivered'; delivered.mkdir(); (delivered/'target.obj').write_bytes(mesh_bytes(job['case']))
    cid = 'nova-pilot-'+uuid.uuid4().hex
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve(); root.chmod(0o755); stage_worker(root,job)
        install(root)
        capture = Recorder(folder, delivered)
        # Only the current task and ephemeral recording mailbox are writable host mounts.
        args = ['docker','run','--name',cid,'--pull=never','--init','--read-only','--cap-drop=ALL',
                '--security-opt=no-new-privileges','--pids-limit=512','--network',network,'--cpus=4','--memory=8g',
                '--user',f'{os.getuid()}:{os.getgid()}','--tmpfs','/tmp:rw,mode=1777','--tmpfs','/arm/.cache:rw,mode=1777',
                '-v',f'{root}:/arm:ro','-v',f'{delivered.resolve()}:/arm/{TASK}:rw',
                '-v',f'{root}/target.obj:/arm/{TASK}/target.obj:ro','-v',f'{capture.box.resolve()}:/capture:rw','-w','/arm',
                '-e','CLAUDE_CODE_SHELL=/arm/.observe/bash','-e',f'ANTHROPIC_DEFAULT_HAIKU_MODEL={MODEL}',
                '-e',f'ANTHROPIC_SMALL_FAST_MODEL={MODEL}',
                '-e','CLAUDE_CODE_EXTRA_BODY='+json.dumps({'output_config':{'effort':EFFORT}}),
                '-e','HOME=/tmp/worker','-e','PYTHONPATH=/arm','-e','LDRAW_DIR=/runtime/data/ldraw',
                '-e','LDRAW_XRAY_CACHE=/arm/.cache/xray','-e',f'LDRAW_AGENT_TRACE=/arm/{TASK}/trace.jsonl',
                '-e','ANTHROPIC_BASE_URL=http://model-gateway:8080',*([] if preflight else ['-e','ANTHROPIC_API_KEY']),
                '-e','CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1','--entrypoint','sh',image,'-ec']
        if preflight:
            # Fixed responses from loopback only; never mount the replay in paid workers.
            shutil.copyfile(Path(__file__).with_name('pilot_replay.py'), root/'.observe/replay.py')
            args += [
                'set -x; mkdir -p "$HOME"; test ! -e /arm/.git; test ! -e /arm/bench; test ! -e /runtime/bench; '
                'test ! -e /runtime/ldraw_tools; test -z "$ANTHROPIC_API_KEY"; '
                f'echo "{job["target_sha256"]}  {TASK}/target.obj" | sha256sum -c -; '
                'test ! -e /var/run/docker.sock; test ! -w /arm; test ! -w /runtime; test ! -w /arm/output/task/target.obj; '
                'test "$(cat /sys/fs/cgroup/memory.max)" = 8589934592; '
                'test "$(cat /sys/fs/cgroup/cpu.max)" = "400000 100000"; '
                'rc=0; timeout -s KILL 1 sleep 30 || rc=$?; case "$rc" in 124|137) ;; *) exit 1;; esac; '
                '/runtime/.venv/bin/python /arm/.observe/replay.py; '
                'claude --version; xvfb-run -a ./ldraw-agent doctor; xvfb-run -a bin/ldraw-xray doctor; '
                './ldraw-agent part 3001 >/dev/null; '
                'printf "0 FILE test.ldr\\n0 probe\\n1 1 0 0 0 1 0 0 0 1 0 0 0 1 3001.dat\\n0 NOFILE\\n" >/tmp/test.mpd; '
                'xvfb-run -a ./ldraw-agent render /tmp/test.mpd --outdir /tmp/images --views home; test -s /tmp/images/home.png; '
                + ('./ldraw-agent shape --help >/dev/null' if job['arm']=='with' else '! ./ldraw-agent shape --help >/dev/null 2>&1')]
        else:
            args += [f'mkdir -p "$HOME"; exec timeout -s KILL {60*job["minutes"]} xvfb-run -a "$@"', 'worker', *worker_args(job)]
        start = time.monotonic()
        with capture, (folder/'transcript.jsonl').open('wb') as out, (folder/'stderr.txt').open('wb') as err:
            try:
                status=subprocess.run(args, stdout=out, stderr=err,timeout=60*job['minutes']).returncode
            except subprocess.TimeoutExpired:
                status='timeout'
            finally:
                worker_seconds = time.monotonic()-start
                # Absence is normal if docker itself failed before creating a container.
                subprocess.run(['docker','rm','-f',cid],check=False,stdout=subprocess.DEVNULL)
                if subprocess.check_output(['docker','ps','-aq','--filter',f'name=^/{cid}$']).strip():
                    raise RuntimeError('Worker not removed; stop experiment and remove it manually')
        safe=integrity(delivered)
        if safe: (delivered/'target.obj').write_bytes(mesh_bytes(job['case']))
        record = dict(**job, run=name, status=status, seconds=round(time.monotonic()-start, 2),
                      worker_seconds=round(worker_seconds, 2),
                      artifact_safe=safe, runtime=image, scorer=commit, network=network,
                      capture_problems=capture.problems)
        if preflight:
            record['capture_verified'] = not capture.problems and verify_probe(capture)
        else:
            from score import transcript_metrics
            actual = transcript_metrics(folder/'transcript.jsonl')
            record['release_sha256'] = release_sha
            record['observed_models'] = actual.get('models', [])
            record['billed_usd'] = actual.get('usd')
            record['accounted_models'] = []
            with (folder/'transcript.jsonl').open('rb') as lines:
                for line in lines:
                    try:
                        entry = json.loads(line)
                    except (UnicodeError, ValueError):
                        continue
                    if entry.get('type') == 'result':
                        record['accounted_models'] = sorted(entry.get('modelUsage', {}))
        (folder/'run.json').write_text(json.dumps(record,indent=2)+'\n')
        if not safe: raise ValueError('Quarantine unsafe delivery; do not score it')
        seal(folder)  # fail closed on unsafe entries; do not share raw captures with reviewers
        if not preflight and (record['observed_models'] != [MODEL] or record['accounted_models'] != [MODEL]
                              or record['billed_usd'] is None or record['billed_usd'] > job['usd']):
            raise ValueError('Model unavailable, changed, or budget exceeded: retain attempt and stop for audit')
        if preflight and (status != 0 or not record['capture_verified']): raise ValueError(f'Preflight failed: inspect {folder}')
        if not preflight:
            gaps = index(folder)['gaps']
            (folder/'capture-gaps.json').write_text(json.dumps(gaps, indent=2)+'\n')
            if gaps:
                raise ValueError('Incomplete observation; keep this attempt and pause for operator review')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--execute', action='store_true')
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--preflight', action='store_true', help='Probe a provisioned container without a model request')
    mode.add_argument('--offline-preflight', action='store_true', help='Network-none rehearsal; never authorizes spending')
    p.add_argument('--slot', type=int, choices=range(1, 9))
    p.add_argument('--results', type=Path)
    p.add_argument('--runtime')
    a = p.parse_args(argv)
    jobs = [j for j in schedule() if a.slot is None or j['slot'] == a.slot]
    if a.execute or a.preflight or a.offline_preflight:
        if a.slot is None or a.results is None:
            p.error('Explicit --slot, --results and --runtime required')
        execute(jobs[0], a.results.resolve(), a.runtime, preflight=a.preflight or a.offline_preflight, offline=a.offline_preflight)
        return
    print(json.dumps(dict(mode='dry-run', workers_started=0, total_usd_cap=sum(j['usd'] for j in jobs),
                          jobs=[dict(**j, argv=worker_args(j)) for j in jobs]), indent=2))


if __name__ == '__main__':
    main()
