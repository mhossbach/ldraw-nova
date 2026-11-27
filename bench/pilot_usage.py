"""Operator-only evidence index; no scores, inferred motives, inference API or edits to the delivery."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def seal(slot):
    # After removal of the container, before handing any evidence to an analyst.
    paths = [slot/'transcript.jsonl', slot/'stderr.txt', slot/'run.json', *(slot/'evidence').rglob('*')]
    hashes = {}
    for p in paths:
        if p.is_symlink() or not (p.is_file() or p.is_dir()):
            raise ValueError(f'Unsafe evidence: {p}')
        if p.is_file(): hashes[str(p.relative_to(slot))] = digest(p)
    (slot/'evidence-sha256.json').write_text(json.dumps(hashes, indent=1)+'\n')


def lines(path):
    with path.open('rb') as f:
        for i,line in enumerate(f, 1):
            try: yield i, json.loads(line)
            except (UnicodeError, ValueError): yield i, None


def index(slot, transcript=None):
    hashes = json.loads((slot/'evidence-sha256.json').read_bytes())
    current = {str(p.relative_to(slot)) for p in (slot/'evidence').rglob('*') if p.is_file() or p.is_symlink()}
    if current != {n for n in hashes if Path(n).parts[0] == 'evidence'}:
        raise ValueError('Evidence inventory changed after sealing')
    for name, checksum in hashes.items():
        path = slot/name
        if not path.resolve().is_relative_to(slot.resolve()) or digest(path) != checksum:
            raise ValueError(f'Evidence checksum mismatch: {name}')
    calls, gaps, notes = {}, [], []
    def tool(tid):
        return calls.setdefault(tid, dict(tool_use_id=tid, calls=[], results=[], checkpoints=[]))
    final = False
    for i, msg in lines(transcript or slot/'transcript.jsonl'):
        if msg is None:
            gaps.append(f'malformed transcript line {i}'); continue
        kind = msg.get('type')
        if kind in ('result','agent_settled'): final = True
        if kind == 'tool_execution_start':
            t = tool(msg['toolCallId']); t['name'] = msg['toolName']; t['calls'].append(i)
        elif kind == 'tool_execution_end':
            tool(msg['toolCallId'])['results'].append(dict(line=i,error=msg['isError']))
        elif kind == 'message_end' and msg['message'].get('role') == 'assistant':
            if any(b.get('type') == 'text' for b in msg['message']['content']): notes.append(i)
        if kind not in ('assistant','user'): continue
        content = msg.get('message',{}).get('content',[])
        for b in content if isinstance(content,list) else []:
            if b.get('type') == 'tool_use':
                t = tool(b['id']); t['name'] = b['name']; t['calls'].append(i)
            elif b.get('type') == 'tool_result':
                tool(b['tool_use_id'])['results'].append(dict(line=i, error=b.get('is_error',False)))
            elif kind == 'assistant' and b.get('type') == 'text': notes.append(i)
    if not final: gaps.append('no terminal result (partial transcript)')
    capture = slot/'evidence'
    gaps.extend(json.loads((capture/'capture.json').read_bytes())['problems'])
    boundaries = []
    for _, row in lines(capture/'checkpoints.jsonl'):
        key = row['event']; entry = dict(row)
        if key not in ('start','final'):
            raw = capture/'events'/key/'payload.json'
            data = json.loads(raw.read_bytes()); entry['kind'] = data['hook_event_name']
            entry['payload'] = str(raw.relative_to(slot))
            if tid := data.get('tool_use_id'):
                tool(tid)['checkpoints'].append(dict(seq=row['seq'], kind=entry['kind'], payload=entry['payload']))
            if inv := data.get('invocation'): entry['invocation'] = inv
            response = data.get('tool_response')
            if isinstance(response, dict) and response.get('persistedOutputPath'):
                spill = raw.with_name('persisted.bin'); size = response.get('persistedOutputSize')
                if not spill.is_file() or (size is not None and spill.stat().st_size != size):
                    gaps.append(f'{tid}: missing or shortened native spill; inspect raw Bash stream separately')
        boundaries.append(entry)
    for tid,t in calls.items():
        stages = {r['kind'] for r in t['checkpoints']}
        if not t['calls'] or not t['results'] or 'PreToolUse' not in stages or not stages & {'PostToolUse','PostToolUseFailure'}:
            gaps.append(f'{tid}: unmatched call/result/hook; possible refusal, interruption or missing telemetry')
    invocations = []
    for p in sorted((capture/'shell').iterdir()):
        done = (p/'exit').is_file()
        if not done: gaps.append(f'{p.name}: partial process streams')
        invocations.append(dict(path=str(p.relative_to(slot)), start=(p/'start').read_text().strip() if (p/'start').is_file() else None,
                                exit=(p/'exit').read_text().strip() if done else None))
    return dict(slot=slot.name, transcript=str((transcript or slot/'transcript.jsonl').relative_to(slot)),
                calls=list(calls.values()), assistant_text_lines=sorted(set(notes)),
                checkpoints=boundaries, processes=invocations, gaps=gaps)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('results',type=Path); p.add_argument('--out',type=Path,required=True)
    args = p.parse_args(); args.out.mkdir(parents=True, exist_ok=False)
    for slot in sorted(args.results.glob('slot-*')):
        if not (slot/'evidence-sha256.json').is_file():
            data = dict(slot=slot.name,gaps=['unsealed or interrupted run; inventory manually in quarantine'])
        else: data = index(slot)
        (args.out/(slot.name+'.json')).write_text(json.dumps(data,indent=2)+'\n')
    for name, fields in [('episodes', 'slot case repeat episode phase tool_ids transcript_lines checkpoints before_sha trigger output_exposed interpretation action placement after_sha remeasure comparable outcome gap rival evidence_grade coder'),
                         ('recommendations', 'hypothesis obstacle slot_count case_count episode_refs counterevidence workaround observed_cost smallest_change future_test confidence')]:
        with (args.out/(name+'.csv')).open('x', newline='') as f:
            csv.writer(f).writerow(fields.split())
    print(f'Private qualitative indexes: {args.out}; review gaps before coding. No outcomes inferred.')


if __name__ == '__main__': main()
