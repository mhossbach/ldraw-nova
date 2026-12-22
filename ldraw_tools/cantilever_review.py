"""Portable review identity shared by Nova and the isolated MuJoCo interpreter."""
import hashlib
import json
from pathlib import Path


PROTOCOL = 'nova-cantilever-2'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def reachable(start, links):
    graph = {}
    for link in links:
        a, b = link['stud'], link['socket']
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    found, stack = set(start), list(start)
    while stack:
        for node in graph.get(stack.pop(), set()) - found:
            found.add(node)
            stack.append(node)
    return found


def fingerprint(scene, finding):
    # Disconnected scenery, line numbers and review notes do not change a collision-free fixture.
    nodes = reachable([finding['index']], scene['links'])
    component = dict(scene, bodies=[b for b in scene['bodies'] if b['index'] in nodes],
                     links=[link for link in scene['links'] if link['stud'] in nodes])
    evidence = {k: v for k, v in finding.items() if k not in ('line', 'review', 'review_status')}
    return digest([PROTOCOL, component, evidence])


def classify(stages, settings, reason):
    if not stages or any(not stage['trials'] for stage in stages):
        return 'inconclusive', 'Missing load cases.'
    if any(link['grade'] != 'confirmed' for stage in stages for link in stage['links']):
        return 'inconclusive', 'Exploratory results only: fixture includes potential seats.'
    for stage in stages:
        for trial in stage['trials']:
            if (trial['released_sites'] or trial['lost_attachment'] or
                    trial['max_displacement_mm'] > settings['max_mm'] or
                    trial['max_rotation_deg'] > settings['max_deg'] or
                    trial['max_separation_mm'] > settings['max_gap_mm']):
                return 'confirmed_mechanical_concern', 'Exceeded the simulated fixture criteria.'
    if reason:
        return 'reviewed_and_accepted', reason
    return 'inconclusive', 'Within simulation limits; no acceptance rationale supplied.'


def read_record(filename):
    record = json.loads(Path(filename).read_text(encoding='utf-8'))
    if not isinstance(record, dict):
        raise ValueError('Expected a cantilever review object')
    checksum = record.pop('record_hash', None)
    if (checksum != digest(record) or record.get('protocol') != PROTOCOL or
            record.get('conditions_hash') != digest(record.get('conditions'))):
        raise ValueError('Invalid or obsolete cantilever review record')
    return record


def apply_review(report, filename):
    """Explicit selection of a recorded test envelope, never a global suppression."""
    record = read_record(filename)
    report['review_match'] = 'stale'
    for finding in report['findings']:
        if record['index'] != finding['index'] or record['fingerprint'] != fingerprint(report['probe_scene'], finding):
            continue
        finding['review_status'] = record['status']
        finding['review'] = dict(file=str(filename), reason=record['reason'], conditions=record['conditions'])
        report['review_match'] = 'current'
        break
