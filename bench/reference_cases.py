"""Frozen synthetic inputs for both arms of the external-reference experiment."""
from math import cos, pi, sin
from pathlib import Path


def mesh_bytes(case):
    if case == 'ramp':
        return Path(__file__).with_name('ramp.obj').read_bytes().replace(b'\r\n', b'\n')
    if case not in ('palm-rest', 'cable-cradle'):
        raise ValueError(f'Unknown reference case: {case}')
    # Cross sections in arbitrary source units, +Z up. The seam connects the
    # two feet of each arch across the flat underside. Indices here are zero-based.
    vertices, faces = [], []
    rings, points = 25, 17
    for i in range(rings):
        t = i / (rings-1)
        half_width = .22 + .18*sin(pi*t) + .06*t
        crown = .14 + .32*sin(pi*t)*(.55 + t)
        for j in range(points):
            angle = pi*j/(points-1)
            lateral = cos(angle)
            arch = 0 if j in (0, points-1) else sin(angle)
            if case == 'palm-rest':
                height = crown * arch * (1 + .28*lateral)
            else:
                # Two shoulders with a deep longitudinal channel, not a dome.
                height = arch * (.09 + crown * 5*lateral**2 * arch**2)
            vertices.append((1.6*t, half_width*lateral, height))
    for i in range(rings-1):
        for j in range(points):
            a = i*points+j
            b = i*points+(j+1)%points
            faces.extend(((a, b, a+points), (b, b+points, a+points)))
    # Drop each (possibly concave) end profile vertically onto the base.
    for i in (0, rings-1):
        floor = []
        for j in range(points):
            a = i*points+j
            if j in (0, points-1):
                floor.append(a)
            else:
                floor.append(len(vertices))
                vertices.append((*vertices[a][:2], 0))
        for j in range(points-1):
            a = i*points+j
            for face in ((a, a+1, floor[j]), (a+1, floor[j+1], floor[j])):
                if len(set(face)) == 3:
                    faces.append(face if i else face[::-1])
    rows = [f'v {x:.8f} {y:.8f} {z:.8f}' for x, y, z in vertices]
    rows.extend(f'f {a+1} {b+1} {c+1}' for a, b, c in faces)
    return ('\n'.join(rows)+'\n').encode('ascii')
