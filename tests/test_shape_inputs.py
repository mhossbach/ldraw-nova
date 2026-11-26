import json
from pathlib import Path

import numpy as np
import pytest
from ldraw import Parts

from ldraw_tools.shape.adapter import model_scene
from ldraw_tools.shape.reference import load_reference, registration

FIX = Path(__file__).parent / 'fixtures/shape'


def test_rotated_plan_shares_facets_not_identity():
    scene, rows, provenance = model_scene(FIX/'example.plan.json', Parts(FIX/'library/parts.lst'))
    assert len(scene.meshes) == 1 and len(scene.meshes[0]) == 8
    assert [i.mesh for i in scene.instances] == [0, 0, 0]
    assert [r['plan_path'] for r in rows] == ['rear/skin', 'good/skin', 'shifted/skin']
    assert all(r['authored'] and r['sources'][-1]['pointer'] == '/sections/1/steps/0/0' for r in rows)
    assert len({tuple(r['placement_path']) for r in rows}) == 3
    assert provenance['model_sha256'] != provenance['source_sha256']


def test_document_local_override(tmp_path, monkeypatch):
    from ldraw_tools import document
    monkeypatch.setattr(document, 'CACHE', tmp_path/'cache')
    model = tmp_path/'test.mpd'
    main = '0 FILE main.ldr\n0 Example\n1 4 0 0 0 1 0 0 0 1 0 0 0 1 labwedge.dat\n0 NOFILE\n'
    parts = Parts(FIX/'library/parts.lst')
    model.write_text(main)
    base, _, _ = model_scene(model, parts)
    model.write_text(main + '0 FILE labwedge.dat\n0 Embedded wedge\n0 !LDRAW_ORG Unofficial_Part\n'
                     '1 16 1 -4 0 1 0 0 0 1 0 0 0 1 prism.dat\n0 NOFILE\n')
    override, rows, _ = model_scene(model, parts)
    np.testing.assert_array_equal(override.meshes[0], base.meshes[0]+[0, -4, 0])
    assert len(rows) == 1 and rows[0]['placement_path'] == [0] and 'plan_path' not in rows[0]
    model.write_text(main)
    np.testing.assert_array_equal(model_scene(model, parts)[0].meshes[0], base.meshes[0])


def test_raw_assembly_faces_not_silently_omitted(tmp_path):
    path = tmp_path/'raw.ldr'
    path.write_text('0 Raw model\n3 16 0 0 0 1 0 0 0 0 1\n')
    with pytest.raises(ValueError, match='no physical owner'):
        model_scene(path, Parts(FIX/'library/parts.lst'))


def test_registered_open_reference():
    pytest.importorskip('trimesh')
    ref, views, info = load_reference(FIX/'reference.json')
    assert info['triangles'] == 4 and views['top'].shape == (10, 22)
    np.testing.assert_array_equal(ref.meshes[0].min(axis=(0, 1)), [3, 2, 3])
    np.testing.assert_array_equal(ref.meshes[0].max(axis=(0, 1)), [18, 5, 7])


@pytest.mark.parametrize('fmt', ['stl', 'ply'])
def test_binary_reference_formats(fmt, tmp_path):
    trimesh = pytest.importorskip('trimesh')
    spec = json.loads((FIX/'reference.json').read_text())
    spec['mesh'] = f'plane.{fmt}'
    external = trimesh.Trimesh(vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]], faces=[[0, 1, 2]], process=False)
    external.export(tmp_path/spec['mesh'])
    path = tmp_path/'spec.json'
    path.write_text(json.dumps(spec))
    ref, _, _ = load_reference(path)
    np.testing.assert_array_equal(ref.meshes[0].min(axis=(0, 1)), [1, 0, 1])
    np.testing.assert_array_equal(ref.meshes[0].max(axis=(0, 1)), [3, 0, 3])


def test_invalid_reference_specs(tmp_path):
    with pytest.raises(ValueError, match='uniform'):
        registration(np.diag([1, 2, 1, 1]))
    spec = json.loads((FIX/'reference.json').read_text())
    spec['views'] *= 2
    path = tmp_path/'reference.json'
    path.write_text(json.dumps(spec))
    with pytest.raises(ValueError, match='Duplicate view'):
        load_reference(path)
