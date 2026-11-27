"""Operator-only capture and indexing. These tests do not contact a provider."""
import hashlib
import json
import os
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'bench'))
from pilot_capture import Recorder
from pilot_hook import send
from pilot_usage import index, seal


@pytest.mark.skipif(os.name != 'posix', reason='operator uses Linux fd-relative traversal')
def test_boundary_history_survives_overwrite_and_deletion(tmp_path):
    slot=tmp_path/'slot-01'; task=slot/'delivered'; task.mkdir(parents=True)
    raw=b'abc\0\xff'; (task/'model.mpd').write_bytes(raw)
    tid='toolu_example'
    with Recorder(slot,task) as obs:
        send(json.dumps(dict(hook_event_name='PreToolUse',tool_use_id=tid)).encode(),obs.box)
        (task/'model.mpd').write_bytes(b'changed')
        send(json.dumps(dict(hook_event_name='PostToolUse',tool_use_id=tid,tool_response={'stdout':'example'})).encode(),obs.box)
        (task/'model.mpd').unlink()
    messages=[('assistant',dict(type='tool_use',id=tid,name='Bash')),('user',dict(type='tool_result',tool_use_id=tid))]
    with (slot/'transcript.jsonl').open('w') as out:
        for k,b in messages: print(json.dumps(dict(type=k,message=dict(content=[b]))),file=out)
        print(json.dumps(dict(type='result')),file=out)
    (slot/'stderr.txt').touch();(slot/'run.json').write_text('{}');seal(slot)
    result=index(slot); assert not result['gaps'] and not set(obs.box.iterdir())
    assert result['calls'][0]['results'][0]['line']==2
    changes=[r['changes']['model.mpd'] for r in result['checkpoints'] if 'model.mpd' in r['changes']]
    assert changes==[hashlib.sha256(raw).hexdigest(),hashlib.sha256(b'changed').hexdigest(),None]
    assert (obs.objects/changes[0]).read_bytes()==raw
    (slot/'transcript.jsonl').write_text('tampered')
    with pytest.raises(ValueError,match='checksum'):index(slot)


@pytest.mark.skipif(os.name != 'posix',reason='Linux worker')
def test_capture_never_follows_worker_link(tmp_path):
    slot=tmp_path/'slot'; task=slot/'delivered';task.mkdir(parents=True)
    outside=tmp_path/'operator-secret';outside.write_text('never-copy');(task/'trap').symlink_to(outside)
    with Recorder(slot,task) as obs: pass
    assert obs.problems and not list(obs.objects.iterdir())
