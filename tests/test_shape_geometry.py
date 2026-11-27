"""Regressions for ordinary exported geometry (no external models or materials)."""
import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from ldraw import Parts

from ldraw_tools.shape.adapter import model_scene
from ldraw_tools.shape.reference import load_reference, registration, sampler
from ldraw_tools.shape.sampling import Orthographic

FIX = Path(__file__).parent / "fixtures/shape"


def load(tmp_path, filename, content, transform=None):
    (tmp_path / filename).write_bytes(content)
    spec = json.loads((FIX / "reference.json").read_text())
    spec.update(mesh=filename, source_to_ldu=(np.eye(4) if transform is None else transform).tolist())
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(spec))
    return load_reference(path)


def test_texture_geometry_without_double_counting_fallback(tmp_path):
    path = tmp_path / "texture.mpd"
    path.write_text("0 FILE main.ldr\n0 Assembly\n"
                    "1 4 0 0 0 1 0 0 0 1 0 0 0 1 sticker.dat\n0 NOFILE\n"
                    "0 FILE sticker.dat\n0 Sticker\n0 !LDRAW_ORG Unofficial_Part\n"
                    "0 !TEXMAP START PLANAR 0 0 0 1 0 0 0 1 0 texture.png\n"
                    "0 !: 3 16 0 0 0 1 0 0 0 1 0\n0 !TEXMAP FALLBACK\n"
                    "3 16 0 0 0 1 0 0 0 1 0\n0 !TEXMAP END\n"
                    "0 !TEXMAP NEXT PLANAR 0 0 0 1 0 0 0 1 0 texture.png\n"
                    "0 !: 3 16 0 0 2 1 0 2 0 1 2\n0 NOFILE\n")
    scene, rows, _ = model_scene(path, Parts(FIX / "library/parts.lst"))
    assert len(rows) == 1 and rows[0]["line_number"] == 3
    np.testing.assert_array_equal(scene.meshes[0][:, 0, 2], [0, 2])


def test_library_texmap_and_encoded_image_are_distinct(tmp_path):
    library = tmp_path / 'library'
    shutil.copytree(FIX/'library', library)
    (library/'parts/labwedge.dat').write_text(
        '0 Textured wedge\n0 !TEXMAP START PLANAR 0 0 0 1 0 0 0 1 0 texture.png\n'
        '0 !: 1 16 0 0 0 1 0 0 0 1 0 0 0 1 prism.dat\n0 !TEXMAP FALLBACK\n'
        '3 16 0 0 0 1 0 0 0 1 0\n0 !TEXMAP END\n0 !DATA texture.png\n0 !: aGVsbG8=\n')
    path = tmp_path/'assembly.ldr'
    path.write_text('0 Model\n1 4 0 0 0 1 0 0 0 1 0 0 0 1 labwedge.dat\n')
    scene, rows, _ = model_scene(path, Parts(library/'parts.lst'))
    assert len(scene.meshes[0]) == 8 and len(rows) == 1


@pytest.mark.parametrize("fmt", ["obj", "stl"])
def test_multiple_surfaces(tmp_path, fmt):
    pytest.importorskip("trimesh")
    if fmt == "obj":
        text = ("v 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 0 2\nv 1 0 2\nv 0 1 2\n"
                "usemtl red\nf 1 2 3\nusemtl blue\nf 4 5 6\n")
    else:
        text = "".join(f"solid s{z}\nfacet normal 0 0 1\nouter loop\nvertex 0 0 {z}\n"
                       f"vertex 1 0 {z}\nvertex 0 1 {z}\nendloop\nendfacet\nendsolid s{z}\n" for z in (0, 2))
    scene, _, _ = load(tmp_path, "two." + fmt, text.encode())
    assert sorted(scene.meshes[0][:, 0, 2]) == [0, 2]


def test_one_collapsed_stl_facet(tmp_path):
    trimesh = pytest.importorskip("trimesh")
    surface = trimesh.Trimesh(vertices=np.eye(3), faces=[[0, 1, 2], [0, 0, 0]], process=False)
    scene, _, info = load(tmp_path, "mixed.stl", surface.export(file_type="stl"))
    assert len(scene.meshes[0]) == 1 and info["discarded_degenerate"] == 1


def test_collinear_reference_face_before_oblique_registration(tmp_path):
    pytest.importorskip('trimesh')
    tx = np.eye(4)
    tx[:3, :3] = np.linalg.qr(np.random.default_rng(12).normal(size=(3, 3)))[0]
    tx[:3, 3] = [3, 5, 19]
    scene, _, info = load(tmp_path, 'flat.obj', b'v 1 2 3\nv 2 5 7\nv 4 11 15\nv 0 0 0\nf 1 2 3\nf 1 2 4\n', tx)
    assert len(scene.meshes[0]) == 1 and info['discarded_degenerate'] == 1
    np.testing.assert_allclose(info['source_to_ldu'], tx, atol=1e-14)


def test_default_views_frame_the_registered_target_and_replay(tmp_path):
    pytest.importorskip('trimesh')
    spec = json.loads((FIX/'reference.json').read_text())
    spec.pop('views')
    spec['mesh'] = str((FIX/spec['mesh']).resolve())
    path = tmp_path/'spec.json'
    path.write_text(json.dumps(spec))
    scene, views, _ = load_reference(path)
    assert list(views) == ['top', 'front', 'right', 'iso']
    for name, sensor in views.items():
        offsets = scene.meshes[0].reshape(-1, 3) - sensor.corner
        assert (offsets @ sensor.direction > 0).all()
        for axis, size in zip((sensor.v, sensor.u), sensor.shape):
            coords = offsets @ axis / sensor.pitch
            assert 0 < coords.min() <= coords.max() < size
        replay = sampler(sensor.spec(name))
        indices = np.array([0, np.prod(sensor.shape)-1])
        np.testing.assert_array_equal(replay.rays_at(indices).origins, sensor.rays_at(indices).origins)
        np.testing.assert_array_equal(replay.direction, sensor.direction)


@pytest.mark.parametrize('name,d,u,v', [
    ('front', [0, 0, 1], [1, 0, 0], [0, 1, 0]),
    ('right', [-1, 0, 0], [0, 0, 1], [0, 1, 0]),
    ('side', [-1, 0, 0], [0, 0, 1], [0, 1, 0]),
    ('top', [0, 1, 0], [1, 0, 0], [0, 0, -1]),
    ('iso', [-1, 1, 1], [1, 0, 1], [1, 2, -1]),
])
def test_preset_camera_axes(name, d, u, v):
    sensor = Orthographic.fitted(name, dict(min=[-12, 3, -4], max=[7, 10, 22]))
    for actual, expected in ((sensor.direction, d), (sensor.u, u), (sensor.v, v)):
        np.testing.assert_allclose(actual, expected / np.linalg.norm(expected), atol=1e-14)
    assert np.linalg.det([sensor.u, sensor.v, sensor.direction]) == pytest.approx(1)


def test_manual_framing_reports_fully_hidden_and_lateral_bounds():
    sensor = Orthographic(corner=[0, 0, 0], u=[1, 0, 0], v=[0, 1, 0], direction=[0, 0, 1],
                          pitch=1, width=10, height=10)
    warnings = list(sensor.framing_warnings(dict(min=[20, -8, -5], max=[22, -3, -1]), 'model'))
    assert len(warnings) == 3 and 'Entire model bounds behind' in warnings[0]


@pytest.mark.parametrize("digits", [6, 8])
def test_rounded_axes(digits):
    c = round(2**-.5, digits)
    axes = [[c, 0, -c], [0, 1, 0], [c, 0, c]]
    tx = np.eye(4)
    tx[:3, :3] = axes
    corrected = registration(tx)[:3, :3]
    np.testing.assert_allclose(corrected.T @ corrected, np.eye(3) * np.linalg.norm(corrected[0])**2, atol=1e-14)
    view = Orthographic(corner=[0]*3, u=axes[0], v=axes[1], direction=axes[2], width=2, height=2, pitch=1)
    basis = np.array([view.u, view.v, view.direction])
    np.testing.assert_allclose(basis @ basis.T, np.eye(3), atol=1e-14)
