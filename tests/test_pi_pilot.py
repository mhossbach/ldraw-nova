"""Pi protocol compatibility, no agent or provider."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bench'))
from pi_pilot import MODEL, jobs, schedule
from pi_transcript import metrics
from pilot_table import rows
from pilot_usage import index, seal


def test_pi_block_is_same_construction_experiment(tmp_path):
    for old,new in zip(schedule()[:4],jobs(),strict=True):
        assert dict(old,model=MODEL,prompt=old['prompt'].replace('45 minutes and USD 6','45 minutes')) == dict(new,usd=6)
    (tmp_path/'freeze.json').write_text('{"protocol":"pi-oauth-v1"}')
    assert [r['status'] for r in rows(tmp_path)] == ['not_run']*4


def test_native_pi_stream_and_evidence(tmp_path):
    slot=tmp_path; ev=slot/'evidence'; ev.mkdir(); (ev/'shell').mkdir()
    checkpoints=[]
    for i,kind in enumerate(['PreToolUse','PostToolUse'],1):
        p=ev/'events'/str(i); p.mkdir(parents=True)
        (p/'payload.json').write_text(json.dumps(dict(hook_event_name=kind,tool_use_id='t')))
        checkpoints.append(json.dumps(dict(event=str(i),seq=i)))
    (ev/'checkpoints.jsonl').write_text('\n'.join(checkpoints)); (ev/'capture.json').write_text('{"problems":[]}')
    for f in ['run.json','stderr.txt']: (slot/f).touch()
    m=dict(role='assistant',model=MODEL,stopReason='stop',usage=dict(input=10,output=4,cacheRead=2),content=[dict(type='text',text='A\u2028B\nDONE')])
    stream=[dict(type='tool_execution_start',toolName='view_image',toolCallId='t'),dict(type='tool_execution_end',toolName='view_image',toolCallId='t',isError=False),dict(type='message_end',message=m)]
    path=slot/'transcript.jsonl'; path.write_bytes(b''.join(json.dumps(e,ensure_ascii=False).encode()+b'\n' for e in stream))
    assert metrics(path)['is_error']; seal(slot); assert index(slot)['gaps']
    with path.open('ab') as f: f.write(b'{"type":"agent_settled","aborted":false}\n')
    seal(slot); assert not index(slot)['gaps']; cost=metrics(path)
    assert (cost['models'],cost['verdict'],cost['usd'],cost['is_error'])==([MODEL],'DONE',None,False)
    assert (cost['images_opened'],cost['prompt_tokens'],cost['output_tokens'])==(1,12,4)
