"""Translate Pi's native LF-delimited stream for ordinary accounting, not shape scoring."""
from collections import Counter

from pilot_usage import lines


def metrics(path):
    prompts, outputs, models, tools = [], [], set(), Counter()
    settled = False; stop = None; verdict = None; images = 0
    first = last = None
    for _, e in lines(path):
        if not e: continue
        kind = e.get('type')
        if kind == 'agent_settled': settled = e.get('aborted') is False
        if kind == 'tool_execution_start': tools[e['toolName']] += 1
        if kind == 'tool_execution_end' and e['toolName']=='view_image' and not e.get('isError'): images += 1
        if kind != 'message_end': continue
        m = e['message']; ts = m.get('timestamp')
        if ts is not None:
            if first is None: first = ts
            last = ts
        if m.get('role')!='assistant': continue
        models.add(m.get('model') or 'unknown'); u = m.get('usage',{})
        prompts.append(sum(u.get(k,0) for k in ('input','cacheRead','cacheWrite'))); outputs.append(u.get('output',0))
        stop = m.get('stopReason'); text = ''.join(b.get('text','') for b in m['content'] if b['type']=='text').strip().splitlines()
        verdict = text[-1][:200] if text else None
    return dict(available=bool(prompts), models=sorted(models), requests=len(prompts), turns=len(prompts),
                prompt_tokens=sum(prompts),max_context=max(prompts,default=0),output_tokens=sum(outputs),
                tool_calls=dict(tools),images_opened=images,usd=None,
                minutes=round((last-first)/60000,1) if first is not None else None,
                is_error=not (settled and stop=='stop'),verdict=verdict)
