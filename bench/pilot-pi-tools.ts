// Trusted host extension. Tool arguments only become argv/stdin inside the fixed guest.
// No local Pi tools, project extensions, MCP, or host file-reading fallback.
import { Type } from 'typebox';
import type { ExtensionAPI } from '@earendil-works/pi-coding-agent';

export default function (pi: ExtensionAPI) {
  const guest = process.env.NOVA_GUEST!;
  if (!/^nova-pi-[a-f0-9]{32}$/.test(guest)) throw Error('Missing fixed guest');
  const exec = (args: string[], signal?: AbortSignal) => pi.exec('docker', ['exec', guest, ...args], { signal, maxBuffer: 8 << 20 });
  const boundary = async (id: string, kind: string) => {
    const r = await exec(['/runtime/.venv/bin/python', '-c',
      'import sys,json;sys.path.insert(0,"/arm/.observe");from hook import send;from pathlib import Path;send(json.dumps(dict(hook_event_name=sys.argv[1],tool_use_id=sys.argv[2])).encode(),Path("/capture"))', kind, id]);
    if (r.code !== 0) throw Error('Checkpoint failed');
  };
  async function shell(command: string, signal?: AbortSignal) {
    // The wrapper saves full stdout and stderr; only bound the model-facing reply.
    const r = await exec(['bash', '-c', 'f=$(mktemp) || exit 1; /arm/.observe/bash -c "$1" >"$f" 2>&1; rc=$?; if (( $(wc -c <"$f") > 51200 )); then echo "[truncated: last 51200 bytes]"; fi; tail -c 51200 "$f"; rm -f "$f"; exit "$rc"', 'worker', command], signal);
    return { content: [{ type: 'text' as const, text: (r.stdout + r.stderr) || `(exit ${r.code})` }], details: {exit: r.code}, isError: r.code !== 0 };
  }
  async function image(path: string, signal?: AbortSignal) {
    const r = await exec(['/runtime/.venv/bin/python', '-c',
      'import sys,base64,io;from PIL import Image; im=Image.open(sys.argv[1]);im.thumbnail((1600,1600));b=io.BytesIO();im.convert("RGB").save(b,"PNG");print(base64.b64encode(b.getvalue()).decode())', path], signal);
    if (r.code !== 0 || r.truncated) throw Error(r.stderr || 'Could not open image');
    return { content: [{ type: 'image' as const, mimeType: 'image/png', data: r.stdout.trim() }], details: {} };
  }
  pi.registerTool({ name: 'workspace_shell', label: 'Workspace shell', description: 'Run Bash in /arm. Use for file reads, writes, edits, and Nova commands. Returns the last 50 KiB.', parameters: Type.Object({command: Type.String()}), executionMode: 'sequential', execute: (_id,p,s) => shell(p.command,s) });
  pi.registerTool({ name: 'view_image', label: 'Open image', description: 'Open a workspace image for visual inspection.', parameters: Type.Object({path: Type.String()}), executionMode: 'sequential', execute: (_id,p,s) => image(p.path,s) });
  pi.on('tool_call', async e => { await boundary(e.toolCallId,'PreToolUse'); });
  pi.on('tool_execution_end', async e => { await boundary(e.toolCallId,e.isError ? 'PostToolUseFailure' : 'PostToolUse'); });
  pi.on('session_start', async (_e,ctx) => {
    const state = [ctx.model?.provider,ctx.model?.id,ctx.thinkingLevel,...pi.getActiveTools().sort()];
    if (state.join('|') !== 'openai|gpt-6.2-astra|high|view_image|workspace_shell') process.exit(72);
    if (process.env.NOVA_PROBE === '1') {
      // No prompt, provider request or construction. Exercise both actual tool transports.
      await boundary('probe','PreToolUse');
      const r = await shell('echo first >output/task/probe; ./ldraw-agent part 3001 >/dev/null && echo second >output/task/probe && echo OK');
      await boundary('probe','PostToolUse');
      if (r.isError || !r.content[0].text.includes('OK') || !(await image('/tmp/probe.png')).content[0].data) process.exit(73);
      console.error('NOVA_NO_INFERENCE_OK '+JSON.stringify(state)); process.exit(0);
    }
  });
  pi.on('before_provider_request', (e,ctx) => {
    const p = e.payload as { model?: string, reasoning?: {effort?:string} };
    if (process.env.NOVA_PROBE === '1' || ctx.model?.provider !== 'openai' || p.model !== 'gpt-6.2-astra' || p.reasoning?.effort !== 'high') process.exit(74);
    console.error('NOVA_REQUEST openai/gpt-6.2-astra high'); // never log payloads or headers
  });
}
