"""Operator-side tool-boundary checkpoints. Nothing here is a worker tool or scorer input."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import threading
import time


def install(root):
    dst = root/'.observe'
    dst.mkdir()
    for src, name in [('pilot_shell.sh', 'bash'), ('pilot_hook.py', 'hook.py')]:
        path = dst/name
        path.write_bytes(Path(__file__).with_name(src).read_bytes().replace(b'\r\n', b'\n'))
        path.chmod(0o755)
    # Wrap only the entrypoint, not either revision's Nova implementation. This also
    # checkpoints consecutive CLI calls inside one compound Bash command.
    (root/'ldraw-agent').rename(root/'.ldraw-agent-original')
    (root/'ldraw-agent').write_bytes((dst/'bash').read_bytes())
    (root/'ldraw-agent').chmod(0o755)
    cmd = dict(type='command', command='/runtime/.venv/bin/python /arm/.observe/hook.py', timeout=60)
    hooks = {k:[dict(matcher='.*', hooks=[cmd])] for k in ('PreToolUse','PostToolUse','PostToolUseFailure')}
    (dst/'settings.json').write_text(json.dumps(dict(hooks=hooks)))


class Recorder:
    def __init__(self, folder, delivered):
        self.root = folder/'evidence'
        self.root.mkdir(mode=0o700)
        self.box = self.root/'inbox'
        self.box.mkdir(mode=0o700)
        self.events = self.root/'events'
        self.events.mkdir()
        self.shell = self.root/'shell'
        self.shell.mkdir()
        self.objects = self.root/'objects'
        self.objects.mkdir()
        self.delivered = delivered
        self.cache = {}
        self.problems = []
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.listen, daemon=True)
        self.seq = 0

    def checkpoint(self, event):
        # fd-relative no-follow reads: even a concurrent worker rename or symlink cannot
        # cause host files to be copied. Preserve all task file types/extensions as bytes.
        live, changes = {}, {}
        def problem(exc):
            self.problems.append(str(exc))
        for base, dirs, files, fd in os.fwalk(self.delivered, onerror=problem):
            for name in files:
                key = str((Path(base)/name).relative_to(self.delivered))
                try:
                    st = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    if not stat.S_ISREG(st.st_mode):
                        raise ValueError('not a regular file: '+key)
                    sig = (st.st_dev, st.st_ino, st.st_ctime_ns, st.st_size)
                    if key in self.cache and self.cache[key][0] == sig:
                        live[key] = self.cache[key]
                        continue
                    with os.fdopen(os.open(name, os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK, dir_fd=fd), 'rb') as src:
                        if not stat.S_ISREG(os.fstat(src.fileno()).st_mode):
                            raise ValueError('file changed type: '+key)
                        with tempfile.NamedTemporaryFile(dir=self.objects, delete=False) as out:
                            h = hashlib.sha256()
                            while chunk := src.read(1 << 20):
                                h.update(chunk); out.write(chunk)
                        end = os.fstat(src.fileno())
                    dest = self.objects/h.hexdigest()
                    if dest.exists(): Path(out.name).unlink()
                    else: Path(out.name).replace(dest)
                    if (end.st_dev,end.st_ino,end.st_ctime_ns,end.st_size) != sig:
                        problem('raced read: '+key)
                    live[key] = (sig, dest.name)
                    if self.cache.get(key, (None,None))[1] != dest.name:
                        changes[key] = dest.name
                except (OSError, ValueError) as exc:
                    problem(exc)
        changes.update({key:None for key in self.cache.keys()-live.keys()})
        self.cache = live
        self.seq += 1
        with (self.root/'checkpoints.jsonl').open('a') as out:
            print(json.dumps(dict(seq=self.seq, time_ns=time.time_ns(), event=event, changes=changes)), file=out)

    def collect(self):
        for p in sorted(self.box.iterdir()):
            if re.fullmatch(r'ready-[a-f0-9]{32}', p.name):
                key = p.name[6:]
                p.rename(self.events/key)  # opaque worker data; never extract archives or follow links
                self.checkpoint(key)
                (self.box/('ack-'+key)).open('xb').close()
            elif re.fullmatch(r'(bash|nova)\.\w+\.done', p.name):
                p.rename(self.shell/p.name)

    def listen(self):
        try:
            while not self.stop.wait(.02):
                self.collect()
        except Exception as exc:
            self.problems.append(repr(exc))

    def __enter__(self):
        self.checkpoint('start')
        self.thread.start()
        return self

    def __exit__(self, *_):
        # Called AFTER container removal, including timeout/interrupt paths.
        self.stop.set(); self.thread.join()
        self.collect()
        for p in (*self.box.glob('bash.*'), *self.box.glob('nova.*')):
            p.rename(self.shell/p.name)   # interrupted command: retain partial streams
        self.checkpoint('final')
        leftovers = [p.name for p in self.box.iterdir()]
        if leftovers: self.problems.append('incomplete hook handshakes: '+str(leftovers))
        for base, dirs, files in os.walk(self.root, followlinks=False):
            for name in dirs+files:
                mode = (Path(base)/name).lstat().st_mode
                if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                    self.problems.append('unsafe evidence entry: '+name)
        (self.root/'capture.json').write_text(json.dumps(dict(version=1, checkpoints=self.seq, problems=self.problems), indent=2))
