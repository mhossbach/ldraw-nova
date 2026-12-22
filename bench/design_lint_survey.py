"""Count new relative poses in explicit example placements, not installed edits.

Pass the previous lint-pairs.json, e.g. from 9c65ec17. This is a cheap source
census: no snapping, submodel expansion, assessment, selection or source writes.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from types import SimpleNamespace

from ldraw import Matrix, Model, Piece, Vector

from ldraw_tools.builder import repeated, rotation
from ldraw_tools.geometry import profiles
from ldraw_tools.lint_catalogue import catalogue, runs
from ldraw_tools.lint_runs import CATALOGUE, STACK


def combinations(data):
    keys = {(*sorted((r['left'][0], r['right'][0])), r['target'][0]) for r in data['pairs']}
    keys.update((r['source'],)*r['count'] + (r['target'],) for r in data.get('stacks', []))
    return keys


def scan(section, sources, regular, previous, counts):
    pieces, entries = [], []
    for step, placements in enumerate(section['steps']):
        for entry in placements:
            code = entry.get('ref', '').casefold().removesuffix('.dat')
            if code not in sources:
                continue
            if 'at' not in entry:
                counts['skipped_indirect_entries'] += 1
                continue
            for pose in repeated([entry]):
                matrix = Matrix(pose['matrix']) if 'matrix' in pose else rotation('y', pose.get('yaw', 0))
                pieces.append(Piece.place(code+'.dat', colour=16, position=Vector(*pose['at']), matrix=matrix))
                entries.append((step, entry['colour'], 'repeat' in entry))
    if not pieces:
        return
    model = Model.from_pieces(pieces, name='survey.ldr')
    members = {i: SimpleNamespace(occurrence=o) for i, o in enumerate(model.iter_occurrences())}
    for run in runs(members, regular, Counter()):
        if run.rule not in (CATALOGUE, STACK):
            continue
        key = (*sorted(members[i].occurrence.part_code for i in run.members), run.target['ref'][:-4])
        if key in previous:
            continue
        rows = [entries[i] for i in run.members]
        if any(step != rows[0][0] for step, _, _ in rows):
            group = 'different_step'
        elif any(colour != rows[0][1] for _, colour, _ in rows):
            group = 'different_colour'
        elif any(derived for _, _, derived in rows):
            group = 'repeat'
        else:
            group = 'direct'
        yield run.rule, group, key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous', type=Path, help='Prior catalogue for combination-level comparison')
    args = parser.parse_args()
    previous = combinations(json.loads(args.previous.read_bytes()))
    sources, regular = catalogue()[0], profiles()
    counts, direct = Counter(), Counter()
    for path in sorted(Path('examples').rglob('*.plan.json')):
        counts['files'] += 1
        groups = set()
        for section in json.loads(path.read_bytes()).get('sections', []):
            for rule, group, key in scan(section, sources, regular, previous, counts):
                groups.add(group)
                counts[rule+'.'+group] += 1
                if group == 'direct':
                    direct[' + '.join(key[:-1])+' -> '+key[-1]] += 1
        counts['files_with_matches'] += bool(groups)
        counts['files_with_direct_matches'] += 'direct' in groups
    print(json.dumps(dict(counts=counts, direct=direct), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
