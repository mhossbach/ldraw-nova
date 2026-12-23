"""Vehicle review boundaries and measured part offsets."""
import pytest
from ldraw import Piece

from ldraw_tools.builder import build_plan
from ldraw_tools.common import jsonable
from ldraw_tools.vehicle_review import review_vehicle
from ldraw_tools.vehicles import WHEEL_PACKS, wheel_report


@pytest.mark.parametrize('name', WHEEL_PACKS)
def test_wheel_metadata_matches_official_shortcut_offsets(official, name):
    pack = wheel_report(official, name)[name]
    shortcut = official.part(code=pack['source'].removesuffix('.dat'))
    refs = {o.reference: o for o in shortcut.objects if isinstance(o, Piece)}
    assert jsonable(refs[pack['tyre']+'.dat'].position) == [0, 0, pack['tyre_offset']]


def test_no_wheels_is_not_a_successful_vehicle_review(official):
    from ldraw_tools.architecture import Module
    m=Module('box','Not a vehicle');m.add('3001',4,h=24)
    _,model,_=build_plan(m.plan(),official)
    assert not review_vehicle(model,official)['checks_passed']


@pytest.mark.parametrize(('content', 'error'), [
    ('{', 'Cannot read vehicle recipe'),
    ('[]', 'not of type'),
    ('{"profile":"road","required":{}}', 'non-empty'),
    ('{"profile":"road","required":{"r":"a"},"mate":[]}', 'Additional properties'),
    ('{"profile":"road","required":{"r":"a"},"mates":[["a","b",[0,1]]]}', 'mates'),
    ('{"profile":"road","required":{"r":"a"},"axles":[["a","b",[NaN,0,0]]]}', 'not a JSON number'),
    ('{"profile":"road","required":{"r":"a"},"orientations":[["a",[[-1,0,0],[0,1,0],[0,0,1]]]]}', 'proper rotation'),
    ('{"profile":"aircraft","required":{"r":"a"}}', 'does not match'),
])
def test_vehicle_check_rejects_invalid_external_recipe_before_loading_library(tmp_path, monkeypatch, content, error):
    from ldraw_tools import cli
    path = tmp_path / 'contract.json'
    path.write_text(content)
    monkeypatch.setattr(cli, 'library_path', lambda *_: pytest.fail('loaded library'))
    with pytest.raises(ValueError, match=error) as raised:
        cli.run(cli.parser().parse_args(['vehicle', 'check', 'input.mpd', '--recipe', str(path)]))
    assert str(path) in str(raised.value)


def test_vehicle_check_runs_user_supplied_interface_requirements(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace
    from ldraw import Vector
    from ldraw_tools import cli, vehicle_review

    identity = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    items = [SimpleNamespace(index=i, occurrence=SimpleNamespace(part_code=code, position=Vector(x, 0, 0),
                             matrix=SimpleNamespace(rows=identity))) for i, (code, x) in enumerate([('a', -1), ('b', 1)])]
    inspection = SimpleNamespace(occurrences=items, complete=True, diagnostics=[])
    model = SimpleNamespace(iter_occurrences=lambda: iter(i.occurrence for i in items))
    monkeypatch.setattr(cli, 'get_parts', lambda *a, **kw: SimpleNamespace(by_code={}))
    monkeypatch.setattr(cli, 'validate_file', lambda *a, **kw: (model, []))
    monkeypatch.setattr(vehicle_review, 'physical_context', lambda model, parts: (model, parts))
    monkeypatch.setattr(vehicle_review, 'inspect_model', lambda *a, **kw: inspection)
    path = tmp_path / 'contract.json'
    rules = dict(profile='watercraft', required={'first': 'a'}, mates=[['a', 'b', [2, 0, 0]]],
                 symmetric_pairs=[['a', 'b']], axles=[['a', 'b', [2, 0, 0]]], orientations=[['a', identity]])
    args = cli.parser().parse_args(['--library', str(tmp_path), 'vehicle', 'check', 'input.mpd',
                                    '--profile', 'watercraft', '--recipe', str(path)])
    path.write_text(json.dumps(rules))
    report, status = cli.run(args)
    assert status == 0 and report['recipe'] == str(path) and report['family_parts'] == {'first': [0]}
    rules.update(required={'absent': 'c'}, symmetric_pairs=[['a', 'a']],
                 orientations=[['b', [[-1, 0, 0], [0, -1, 0], [0, 0, 1]]]])
    for field in ('mates', 'axles'):
        rules[field][0][2] = [0, 0, 0]
    path.write_text(json.dumps(rules))
    report, status = cli.run(args)
    assert status == 1
    assert {d['code'] for d in report['diagnostics']} == {
        'vehicle.family_part', 'vehicle.family_pair', 'vehicle.assembly_fit', 'vehicle.wing_orientation', 'vehicle.motorcycle_axle'}
