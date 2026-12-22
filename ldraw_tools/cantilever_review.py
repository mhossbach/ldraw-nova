"""Portable review identity shared by Nova and the isolated MuJoCo interpreter."""
import hashlib
import json
from pathlib import Path

from .cantilever_fixture import legacy_finding, observation, reachable

LEGACY = 'nova-cantilever-2'
PROTOCOL = 'nova-cantilever-3'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def fingerprint(scene, finding, protocol=PROTOCOL):
    # Disconnected scenery, line numbers and review notes do not change a collision-free fixture.
    nodes = reachable([finding['index']], scene['links'])
    component = dict(scene, bodies=[b for b in scene['bodies'] if b['index'] in nodes],
                     links=[link for link in scene['links'] if link['stud'] in nodes])
    if protocol == LEGACY and 'body_half_xz' in finding:
        component['handling_axes'] = 'plate-local ±X ±Y ±Z'
        finding = legacy_finding(scene, finding)
    evidence = {k: v for k, v in finding.items() if k not in ('line', 'review', 'review_status')}
    return digest([protocol, component, evidence])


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
                return 'limits_exceeded', 'Exceeded the simulated fixture criteria.'
    if reason:
        return 'reviewed_and_accepted', reason
    return 'within_limits', 'Within simulation limits; no acceptance rationale supplied.'


def read_record(filename):
    record = json.loads(Path(filename).read_text(encoding='utf-8'))
    if not isinstance(record, dict):
        raise ValueError('Expected a cantilever review object')
    checksum = record.pop('record_hash', None)
    if (checksum != digest(record) or record.get('protocol') not in (PROTOCOL, LEGACY) or
            record.get('conditions_hash') != digest(record.get('conditions'))):
        raise ValueError('Invalid or obsolete cantilever review record')
    return record


def apply_review(report, filename, *, record=None):
    """Attach the selected record alongside the geometry, never change the finding."""
    if record is None:
        record = read_record(filename)
    report.pop('review', None)
    report['review_match'] = 'stale'
    finding = observation(report, record['index'])
    if finding and record['fingerprint'] == fingerprint(report['probe_scene'], finding, record['protocol']):
        report['review_match'] = 'current'
        report['review'] = dict(file=str(filename), index=record['index'], protocol=record['protocol'],
                                status=record['status'], reason=record['reason'], conditions=record['conditions'])
