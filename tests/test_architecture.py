"""Module naming and part support checks independent of bundled designs."""
import pytest

from ldraw_tools.architecture import Module
from ldraw_tools.builder import build_plan
from ldraw_tools.geometry import analyze_geometry


def test_tiles_are_checked_for_overlap_but_not_offered_as_stud_support(official):
    m=Module('tile-overlap','Regression: paving used to escape rectangular body checks')
    a=m.add('3068b',71,0,8,0)
    m.add('3070b',71,.5,8,.5)
    _,model,_=build_plan(m.plan(),official)
    assert any(d['code']=='assembly.body_overlap' for d in analyze_geometry(model,official)['diagnostics'])
    m=Module('tile-support','Tiles do not expose studs')
    m.add('3068b',71,id='tile')
    p=m.plan();p['sections'][0]['steps'][0].append(dict(id='brick',ref='3003.dat',colour=4,on='tile'))
    with pytest.raises(ValueError,match='studded'):build_plan(p,official)


def test_module_name_conflicts_include_transitive_children():
    root=Module('root','Root');a=Module('same-parent','Same parent');b=Module('same-parent','Same parent')
    x=Module('child','Original');x.add('3003',4)
    y=Module('child','Changed');y.add('3003',1)
    a.add(x,4);b.add(y,4)
    root.add(a,4);root.add(b,4)
    with pytest.raises(ValueError,match='Conflicting'):root.plan()
