"""Operator launcher: Pi on the host, two tools in a network-none Docker guest. Plan by default."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess as sp
import tempfile
import time
import uuid

from pilot_capture import Recorder, install
from pilot_usage import index, seal
from reference_pilot import ARMS, TASK, git, integrity, mesh_bytes, schedule, stage_worker

IMAGE = 'sha256:8ad93b80d87755ac4b28b47ea54d3140e7240a4211549beea6c6b46e32a9f4bb'
VERSION = '1.6.0'
MODEL = 'gpt-6.2-astra'
EXT = Path(__file__).with_name('pilot-pi-tools.ts').resolve()


def jobs():
    result = []
    for j in schedule()[:4]:
        clause = f"{j['minutes']} minutes and USD {j.pop('usd')}"
        assert j['prompt'].count(clause) == 1
        result.append(dict(j, prompt=j['prompt'].replace(clause, f"{j['minutes']} minutes"), model=MODEL))
    return result


def config():
    return dict(protocol='pi-oauth-v1', scorer=git('rev-parse','HEAD').strip(), image=IMAGE, arms=ARMS,
                pi=VERSION, provider='openai', model=MODEL, effort='high', cpu=4, memory='8g',
                schedule_sha256=hashlib.sha256(json.dumps(jobs(),sort_keys=True).encode()).hexdigest())


def run(job, folder, frozen, check):
    auth = Path(os.environ.get('PI_AUTH_FILE', '~/.pi/agent/auth.json')).expanduser().resolve(strict=True)
    pi = shutil.which('pi')
    if not pi: raise ValueError('Install Pi 1.6.0 on the operator host')
    # Separate temp dirs: host config (one link to existing login), immutable guest toolkit.
    with tempfile.TemporaryDirectory() as private, tempfile.TemporaryDirectory() as staged:
        home, arm = Path(private), Path(staged)
        cfg = home/'config'; cfg.mkdir(); (cfg/'auth.json').symlink_to(auth)
        env = dict(HOME=private, PATH=os.defpath+':/usr/local/bin', PI_CODING_AGENT_DIR=str(cfg),
                   PI_OFFLINE='1', PI_SKIP_VERSION_CHECK='1', PI_TELEMETRY='0')
        def local(*args):
            return sp.check_output([pi,*args], env=env, cwd=home, text=True, timeout=30).strip()
        if local('--version') != VERSION or json.loads(local('auth','check','--provider','openai','--json','--no-refresh')) != dict(status='ready',provider='openai',authType='oauth'):
            raise ValueError('Expected pinned Pi and a ready ChatGPT OAuth login (no API keys)')
        arm.chmod(0o755); stage_worker(arm, job); install(arm)
        folder.mkdir(mode=0o700); delivered = folder/'delivered'; delivered.mkdir()
        (delivered/'target.obj').write_bytes(mesh_bytes(job['case']))
        capture = Recorder(folder, delivered); cid = 'nova-pi-'+uuid.uuid4().hex
        env.update(NOVA_GUEST=cid, NOVA_PROBE=str(int(check)))
        # Docker Desktop may require the existing host docker context for `docker exec`.
        # Only docker CLI config, not provider settings; never pass either into the guest.
        env['DOCKER_CONFIG'] = str(Path.home()/'.docker')
        args = ['docker','run','-d','--name',cid,'--pull=never','--init','--read-only','--network=none',
                '--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=512','--cpus=4','--memory=8g',
                '--user',f'{os.getuid()}:{os.getgid()}','--tmpfs','/tmp:rw,mode=1777','--tmpfs','/arm/.cache:rw,mode=1777',
                '-v',f'{arm}:/arm:ro','-v',f'{delivered}:/arm/{TASK}:rw','-v',f'{arm}/target.obj:/arm/{TASK}/target.obj:ro',
                '-v',f'{capture.box}:/capture:rw','-w','/arm','-e','HOME=/tmp/worker','-e','PYTHONPATH=/arm',
                '-e','LDRAW_DIR=/runtime/data/ldraw','-e','LDRAW_XRAY_CACHE=/arm/.cache/xray','-e',f'LDRAW_AGENT_TRACE=/arm/{TASK}/trace.jsonl',
                '-e','DISPLAY=:88','--entrypoint','bash',IMAGE,'-ec','mkdir -p "$HOME"; Xvfb :88 -screen 0 1280x1024x24 -ac -nolisten tcp & exec sleep 2700']
        cli = [pi,'--mode','rpc' if check else 'json','--offline','--no-session','--no-builtin-tools','--no-extensions',
               '--no-mcp','--no-skills','--no-context-files','--no-prompt-templates','--no-themes','--no-approve',
               '-e',str(EXT),'--tools','workspace_shell,view_image','--provider','openai','--model',MODEL,'--thinking','high',
               '--system-prompt','You are a coding assistant using Pi 1.6.0 and openai/gpt-6.2-astra. Your workspace is /arm. '+
               'Use workspace_shell to read and edit files and run commands; use view_image to inspect images. Follow AGENTS.md.']
        if not check: cli += [job['prompt']]
        start = time.monotonic(); status = 'startup_failed'
        with capture, (folder/'transcript.jsonl').open('wb') as out, (folder/'stderr.txt').open('wb') as err:
            try:
                sp.run(args,check=True,stdout=sp.DEVNULL,timeout=30)
                if check:
                    probe = ('test ! -e /arm/bench && test ! -e /runtime/bench && test ! -e /arm/.git && test ! -e /var/run/docker.sock && '
                             'test ! -w /arm/output/task/target.obj && test ! -w /arm && test ! -d "$HOME/.pi" && '
                             'test "$(cat /sys/fs/cgroup/memory.max)" = 8589934592 && test "$(cat /sys/fs/cgroup/cpu.max)" = "400000 100000" && '
                             f'echo "{job["target_sha256"]}  {TASK}/target.obj" | sha256sum -c - && '
                             'printf "0 FILE probe.ldr\\n0 probe\\n1 1 0 0 0 1 0 0 0 1 0 0 0 1 3001.dat\\n0 NOFILE\\n" >/tmp/probe.mpd && '
                             './ldraw-agent render /tmp/probe.mpd --outdir /tmp/render --views home && cp /tmp/render/home.png /tmp/probe.png && '+
                             ('./ldraw-agent shape --help' if job['arm']=='with' else '! ./ldraw-agent shape --help'))
                    sp.run(['docker','exec',cid,'bash','-ec',probe],check=True,stdout=err,stderr=err,timeout=120)
                with sp.Popen(cli, env=env,cwd=home, stdin=sp.DEVNULL,stdout=out,stderr=err,start_new_session=True) as proc:
                    try: status = proc.wait(timeout=max(1,(180 if check else 60*job['minutes'])-(time.monotonic()-start)))
                    except sp.TimeoutExpired: status = 'timeout'
                    finally:
                        if proc.poll() is None: os.killpg(proc.pid,signal.SIGKILL); proc.wait()
            finally:
                sp.run(['docker','rm','-f',cid],stdout=sp.DEVNULL,check=False,timeout=30)
                if sp.check_output(['docker','ps','-aq','--filter',f'name=^/{cid}$']).strip(): raise RuntimeError('Guest removal failed')
        safe = integrity(delivered)
        record = dict(job, run=folder.name,status=status,seconds=round(time.monotonic()-start,2),artifact_safe=safe,
                      runtime=IMAGE,scorer=frozen['scorer'],protocol=frozen['protocol'],capture_problems=capture.problems)
        (folder/'run.json').write_text(json.dumps(record,indent=2)+'\n'); seal(folder)
        if not safe: raise ValueError('Unsafe delivery; quarantine slot')
        if check:
            if (status != 0 or b'NOVA_NO_INFERENCE_OK' not in (folder/'stderr.txt').read_bytes() or capture.problems or
                    not all((capture.objects/hashlib.sha256(s).hexdigest()).exists() for s in (b'first\n',b'second\n'))):
                raise ValueError(f'No-inference preflight failed: {folder}')
        else:
            from pi_transcript import metrics
            observed = metrics(folder/'transcript.jsonl'); gaps = index(folder)['gaps']
            (folder/'capture-gaps.json').write_text(json.dumps(gaps,indent=2)+'\n')
            with (folder/'stderr.txt').open('rb') as err:
                pinned = any(line.rstrip() == b'NOVA_REQUEST openai/gpt-6.2-astra high' for line in err)
            if not pinned or status != 0 or gaps or observed['models'] != [MODEL] or observed['is_error'] is not False:
                raise ValueError(f'Retained interrupted, failed or incompletely recorded attempt: {folder}; inspect before continuing')


def main():
    p = argparse.ArgumentParser(description=__doc__); mode = p.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='Both arms; no prompt or inference')
    mode.add_argument('--execute',type=int,choices=range(1,5),metavar='SLOT'); p.add_argument('--results',type=Path)
    a=p.parse_args(); planned=jobs()
    if not (a.check or a.execute): print(json.dumps(planned,indent=2)); return
    if not a.results or os.name!='posix' or os.getuid()==0: p.error('Use non-root Linux and --results PRIVATE_DIRECTORY')
    import fcntl
    os.umask(0o077); r=a.results.resolve(); r.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (r/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if git('status','--porcelain').strip(): p.error('Use a clean operator checkout')
        frozen=config(); freeze=r/'freeze.json'
        if a.check:
            if set(r.iterdir())!={r/'.lock'}: p.error('Use a new empty results directory')
            for j in planned[:2]: run(j,r/f"check-{j['arm']}",frozen,True)
            freeze.write_text(json.dumps(frozen,indent=2)+'\n'); print('Both no-inference preflights passed; no slots started.'); return
        if not freeze.exists() or json.loads(freeze.read_bytes())!=frozen: p.error('Missing or mismatched two-arm preflight freeze')
        for i in range(1,a.execute):
            if not (r/f'slot-{i:02d}'/'run.json').exists(): p.error('Use scheduled order; do not skip slots')
        run(planned[a.execute-1],r/f'slot-{a.execute:02d}',frozen,False)


if __name__=='__main__': main()
