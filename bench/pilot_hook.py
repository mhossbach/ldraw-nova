"""Worker-side recorder transport. Command hook: no stdout, advice or tool decisions."""
import json
from pathlib import Path
import shutil
import sys
import time
import uuid


def send(raw, box):
    key = uuid.uuid4().hex
    work = box / ('pending-' + key)
    work.mkdir(mode=0o700)
    (work/'payload.json').write_bytes(raw)
    data = json.loads(raw)
    reply = data.get('tool_response')
    if isinstance(reply, dict) and reply.get('persistedOutputPath'):
        # Copy inside the guest, never resolve a worker-provided path on the operator.
        path = Path(reply['persistedOutputPath']).resolve()
        if path.is_relative_to(Path.home()/'.claude/projects') and 'tool-results' in path.parts and path.is_file():
            shutil.copyfile(path, work/'persisted.bin')
    work.rename(box/('ready-' + key))
    ack = box/('ack-' + key)
    until = time.monotonic()+50
    while not ack.exists():
        if time.monotonic() > until:
            (box/('expired-'+key)).touch()
            return
        time.sleep(.02)
    ack.unlink()


if __name__ == '__main__':
    raw = (json.dumps(dict(hook_event_name=sys.argv[1], invocation=sys.argv[2], argv=sys.argv[3:])).encode()
           if len(sys.argv) > 1 else sys.stdin.buffer.read())
    send(raw, Path('/capture'))
