"""Sideways seating and bounded socket adaptation."""
from dataclasses import replace

import numpy as np
import pytest
from ldraw import Model, Piece, Vector
from ldraw.connection_types import ConnectionKind, CylindricalCaps, SectionShape

from ldraw_tools.builder import rotation
from ldraw_tools.common import jsonable
from ldraw_tools.connection_adapter import query_frames
from ldraw_tools.connectivity import inspect_connections, snap_report, apply_snap
from ldraw_tools.geometry import analyze_geometry


@pytest.mark.parametrize('code,height', [('22885',40), ('67329',40), ('47457',16)])
@pytest.mark.parametrize('axis,degrees', [('y',0), ('z',90), ('x',90), ('z',37)])
def test_deep_socket_snap_in_rigid_orientations(official, code, height, axis, degrees):
    orient = rotation(axis, degrees)
    origin = Vector(130,50,80)
    original = official.connections(code)
    hole = next(f for f in original if f.kind is ConnectionKind.PIN_HOLE
                and f.position.x == -10 and f.position.z == 0)
    stud = next(f for f in official.connections('3023b') if f.kind is ConnectionKind.STUD
                and f.position.x == -10 and f.position.z == 0)
    model = Model.from_pieces([
        Piece.place('3023b', colour=4, position=origin, matrix=orient),
        Piece.place(code, colour=15, position=origin+orient*Vector(0,-height-20,0), matrix=orient),
    ], name='socket.ldr')
    report = snap_report(model, official, 1, 0,
                         moving_feature=hole.feature_id, fixed_feature=stud.feature_id)
    candidate = report['candidates'][0]
    assert candidate['position'] == pytest.approx(jsonable(origin+orient*Vector(0,-height,0)))
    assert np.allclose(candidate['matrix'], orient.rows)
    assert candidate['contact_status'] == 'potential'
    assert candidate['collision']['status'] != 'blocked'
    assert analyze_geometry(apply_snap(model,report),official)['optimistic_component_count'] == 1
    assert official.connections(code) == original  # Native metadata is not rewritten.


@pytest.mark.parametrize('change', ['unknown_part','open','centered','radius','length','flexible','axle'])
def test_deep_socket_projection_does_not_generalize_to_other_holes(official, change):
    model = Model.from_pieces([Piece.place('67329',colour=15)], name='socket.ldr')
    inspection = inspect_connections(model,official)
    item = inspection.occurrences[0]
    feature = next(f for f in item.connections if f.kind is ConnectionKind.PIN_HOLE)
    profile = feature.profile
    section = profile.sections[0]
    if change == 'unknown_part':
        occurrence = replace(item.occurrence,reference='3001.dat',part_code='3001')
        item = replace(item,attribution=replace(item.attribution,occurrence=occurrence))
    elif change == 'open':
        profile = replace(profile,caps=CylindricalCaps.NONE)
    elif change == 'centered':
        profile = replace(profile,centered=True)
    elif change == 'radius':
        section = replace(section,radius=4)
    elif change == 'length':
        section = replace(section,length=20)
    elif change == 'flexible':
        section = replace(section,flexible=True)
    elif change == 'axle':
        section = replace(section,shape=SectionShape.AXLE)
    feature = replace(feature,profile=replace(profile,sections=(section,)))
    inspection = replace(inspection,occurrences=(replace(item,connections=(feature,)),))
    assert query_frames(inspection).occurrences[0].connections == (feature,)
