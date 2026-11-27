"""No-model CLI transport check, ONLY installed in preflight containers. Fixed loopback SSE fixture."""
import json
import os
import shutil
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FILE = '/arm/output/task/observer-test'
ACTIONS = [('Write', dict(file_path=FILE, content='preflight-A\n')),
           ('Bash', dict(command=f"printf 'preflight-B\\n' > {FILE}; head -c 180000 /dev/zero | tr '\\0' X; echo sentinel >&2")),
           ('Read', dict(file_path=FILE)), ('Edit', dict(file_path=FILE,old_string='preflight-B',new_string='preflight-C')),
           ('Bash', dict(command='echo controlled-failure >&2; exit 9'))]


class Replay(BaseHTTPRequestHandler):
    def log_message(self, *_): pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path.split('?')[0] == '/v1/messages/count_tokens':
            self.send_response(200); self.end_headers(); self.wfile.write(b'{"input_tokens":40}'); return
        if self.path.split('?')[0] != '/v1/messages':
            self.send_error(404); return
        with Path('/arm/output/task/replay-requests.jsonl').open('a') as out:
            print(json.dumps(dict(model=body.get('model'), effort=body.get('output_config',{}).get('effort'),
                                  tool_count=len(body.get('tools',[])))), file=out)
        seen = {b.get('tool_use_id') for m in body['messages'] if isinstance(m['content'], list)
                for b in m['content'] if b.get('type') == 'tool_result'}
        n = sum(f'toolu_fixture{i}' in seen for i in range(len(ACTIONS)))
        use = n < len(ACTIONS)
        content = (dict(type='tool_use', id=f'toolu_fixture{n}', name=ACTIONS[n][0], input=ACTIONS[n][1]) if use
                   else dict(type='text', text='DONE'))
        msg = dict(id=f'msg_fixture{n}', type='message', role='assistant', model=body['model'], content=[],
                   stop_reason=None, stop_sequence=None, usage=dict(input_tokens=(2000000 if self.server.over_cap else 40), output_tokens=1))
        self.send_response(200); self.send_header('Content-Type','text/event-stream'); self.end_headers()
        def emit(kind, **fields):
            data = json.dumps(dict(type=kind, **fields))
            self.wfile.write(f'event: {kind}\ndata: {data}\n\n'.encode())
        emit('message_start', message=msg)
        emit('content_block_start', index=0, content_block=dict(content, input={}) if use else dict(type='text', text=''))
        delta = dict(type='input_json_delta', partial_json=json.dumps(content['input'])) if use else dict(type='text_delta', text='DONE')
        emit('content_block_delta', index=0, delta=delta); emit('content_block_stop', index=0)
        emit('message_delta', delta=dict(stop_reason='tool_use' if use else 'end_turn', stop_sequence=None), usage=dict(output_tokens=4))
        emit('message_stop')


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1',0), Replay)
    server.over_cap = False
    threading.Thread(target=server.serve_forever, daemon=True).start()
    env = dict(os.environ, ANTHROPIC_BASE_URL=f'http://127.0.0.1:{server.server_port}', ANTHROPIC_API_KEY='offline-test-only',
               NO_PROXY='127.0.0.1', CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1')
    cmd = ['claude','-p','Offline transport probe','--model','claude-opus-4-5-20251101','--effort','high','--max-budget-usd','6',
                        '--max-turns','8','--include-partial-messages','--output-format','stream-json','--verbose','--setting-sources','project',
                        '--strict-mcp-config','--disable-slash-commands','--no-session-persistence','--permission-mode','dontAsk',
                        '--tools','Bash,Read,Write,Edit','--allowedTools','Bash,Read,Write,Edit','--settings','/arm/.observe/settings.json']
    with Path('/tmp/replay.jsonl').open('wb') as out:
        subprocess.run(cmd, env=env, stdout=out, timeout=90, check=True)
    shutil.copyfile('/tmp/replay.jsonl','/arm/output/task/replay.jsonl')
    # A deliberately enormous *fictional* usage receipt tests CLI overrun handling,
    # not the upstream gateway ledger. No real token or outbound model connection.
    server.over_cap = True
    path = Path('/tmp/replay-budget.jsonl')
    with path.open('wb') as out:
        subprocess.run(cmd, env=env, stdout=out, timeout=90)
    shutil.copyfile(path,'/arm/output/task/replay-budget.jsonl')
    last = json.loads(path.read_bytes().splitlines()[-1])
    if last.get('subtype') != 'error_max_budget_usd' or last.get('total_cost_usd',0) <= 6:
        raise RuntimeError('CLI did not report the expected simulated over-budget result')
