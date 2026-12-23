"""Technic overlap, seating, and retention diagnostics."""
from ldraw_tools.builder import check_schema
from ldraw_tools.identity import Plan
from ldraw_tools.workflow import build_checked

RAIL = dict(id='rail', ref='32524.dat', colour=71, at=[0, 0, 0], orient=dict(up='+X', x='+Z'))
OPTIONS = dict(detail='summary', contacts='auto', output_limit=200, pair_limit=200, offset=0, instance_limit=100000)


def built(official, steps):
    section = dict(name='m.ldr', description='test', steps=steps)
    plan = Plan(dict(version=1, author='tests', sections=[section]))
    check_schema(plan)
    return build_checked(plan, official, **OPTIONS)


def codes(report):
    return {d['code'] for d in report['diagnostics']}


def named(report, code):
    return [p['path'] for d in report['diagnostics'] if d['code'] == code for p in d.get('placements', [])]


def test_probe_defects_now_fail_the_build(official):
    beam = lambda name, at, **kw: dict(id=name, ref='32524.dat', colour=71, at=at, **kw)
    _, _, report = built(official, [[beam('a', [0, 0, 0]), beam('b', [0, 0, 0], yaw=90)]])
    assert not report['checks_passed'] and 'technic.cell_overlap' in codes(report)
    _, _, report = built(official, [[beam('a', [0, 0, 0]), beam('b', [0, 0, 130])]])
    assert not report['checks_passed'] and 'technic.cell_overlap' in codes(report)
    _, _, report = built(official, [[beam('a', [0, 0, 0]),
                                     dict(id='x', ref='3705.dat', colour=0, at=[0, 0, 10], orient=dict(up='-Z', x='+Y'))]])
    assert not report['checks_passed'] and 'technic.through_solid' in codes(report)
    _, _, report = built(official, [[beam('a', [0, 0, 0]), beam('b', [20, 0, 0])]])
    assert not codes(report) & {'technic.cell_overlap', 'technic.through_solid'}


def test_loose_axle_open_pin_and_unbacked_worm(official):
    steps = [[RAIL],
             [dict(id='axle', ref='3706.dat', colour=0, on=dict(to='rail', hole='hole-3', pin='shaft', end='-X', past=20))],
             [dict(id='worm', ref='4716.dat', colour=7, on=dict(to='axle', hole='hole-0', pin='shaft', slide=60))],
             [dict(id='pin', ref='2780.dat', colour=0, on=dict(to='rail', hole='hole-0', pin='grip-0', side='-X'))]]
    _, _, report = built(official, steps)
    assert named(report, 'technic.loose_axle') == ['axle']
    assert named(report, 'technic.open_pin') == ['pin']
    assert named(report, 'technic.thrust_unbacked') == ['worm']
    backed = steps[:2] + [
        [dict(id='stop', ref='3713.dat', colour=71, on=dict(to='axle', hole='hole-0', pin='shaft', next_to='rail', side='-X'))],
        [dict(id='worm', ref='4716.dat', colour=7, on=dict(to='axle', hole='hole-0', pin='shaft', next_to='rail', side='+X'))],
        [dict(id='cap', ref='3713.dat', colour=71, on=dict(to='axle', hole='hole-0', pin='shaft', next_to='worm', side='+X'))]]
    _, _, report = built(official, backed)
    assert not codes(report) & {'technic.loose_axle', 'technic.thrust_unbacked', 'technic.open_pin'}
