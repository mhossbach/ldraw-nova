"""Author structural plans with declared mounting pairs."""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from .builder import rotation
from .common import jsonable
from .technic import canonical, registry

RECIPES = {}


class Structure:
    def __init__(self, name):
        self.name = name
        self.entries = {}
        self.wires = []
        self.required = []
        self.assembly = []

    def add(self, name, ref, at, colour=71, matrix=None, phase=20):
        if name in self.entries:
            raise ValueError('Duplicate structural placement name')
        self.entries[name] = dict(id=name, ref=ref+'.dat', at=list(at), colour=colour,
                                 matrix=jsonable(matrix or rotation()), phase=phase)
        return name

    def hole(self, name, point, axis):
        entry = self.entries[name]
        part = registry()['parts'][canonical(entry['ref'])]
        matrix, at = np.array(entry['matrix']), np.array(entry['at'])
        for port in part['ports']:
            if port['kind'] != 'pin_hole':
                continue
            position = at + matrix @ port['at']
            direction = matrix @ port['axis']
            if np.allclose(position, point, atol=1e-6) and abs(np.dot(direction, axis)) > .9999:
                return
        raise ValueError(f'No reviewed pin hole at {point} on {name}')

    def wire(self, first, first_point, second, second_point, axis):
        self.hole(first, first_point, axis)
        self.hole(second, second_point, axis)
        self.wires.append((first, tuple(first_point), second, tuple(second_point), tuple(axis)))

    def install_pins(self):
        # Merge adjacent two-layer connections into a shared three-layer pin.
        lines = defaultdict(set)
        for a, p, b, q, axis in self.wires:
            index = next(i for i, v in enumerate(axis) if v)
            key = (index, *[p[i] for i in range(3) if i != index])
            lines[key].update([(a, p), (b, q)])
        groups = []
        for key, members in sorted(lines.items()):
            index = key[0]
            group = []
            for name, point in sorted(members, key=lambda m: m[1][index]):
                if group and abs(point[index]-group[-1][1][index]-20) > 1e-6:
                    groups.append((index, group))
                    group = []
                group.append((name, point))
            groups.append((index, group))
        for n, (axis, group) in enumerate(groups):
            if len(group) not in {2, 3}:
                raise ValueError('Structural recipe needs a two- or three-layer pin stack')
            centre = np.mean([p for _, p in group], axis=0).tolist()
            matrix = rotation() if axis == 0 else rotation('z', 90) if axis == 1 else rotation('y', -90)
            phase = min(self.entries[name]['phase'] for name, _ in group)+1
            pin = self.add(f'pin-{n}', '2780' if len(group) == 2 else '6558', centre,
                           0 if len(group) == 2 else 1, matrix, phase)
            for name, _ in group:
                self.required.append((pin, name))
            self.assembly.append((pin, [name for name, _ in group if self.entries[name]['phase'] > phase]))

    def finish(self):
        self.install_pins()
        ordered = sorted(self.entries.values(), key=lambda e: (e['phase'], e['id']))
        phases = defaultdict(list)
        indices = {}
        for i, entry in enumerate(ordered):
            indices[entry['id']] = i
            phases[entry['phase']].append({k: v for k, v in entry.items() if k != 'phase'})
        plan = dict(version=1, author='ldraw-nova', sections=[dict(
            name=self.name+'.ldr', description=self.name,
            steps=list(phases.values()), anchors={'origin': {'at': [0, 0, 0]}})])
        contract = dict(version=1, require_rigid=True,
            required_joints=[dict(between=[indices[a], indices[b]]) for a, b in self.required],
            assembly=[dict(connector=indices[p], before=[indices[n] for n in later])
                      for p, later in self.assembly if later])
        return plan, contract


def structure_plan(name, *, levels=2, colour=71, accent=14):
    raise ValueError(f'No bundled structural recipe: {name}')
