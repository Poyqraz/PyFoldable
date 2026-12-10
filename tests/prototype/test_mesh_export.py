"""Full-part meshes: a face the mesher leaves without triangles is never written silently, and a written mesh is closed.

An independent inspection (2026-12-09) found that the mesher can return a mesh of a valid solid with two faces left out and no
error: the result has open edges although the CAD body has no hole. These tests hold the export path to an explicit count.
"""
import numpy as np
import pytest

from pyfoldable.prototype import cad

CUBE_V = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], dtype=float)
CUBE_F = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                   [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])


def test_a_closed_mesh_reports_no_open_edge_and_its_volume():
    r = cad.mesh_report(CUBE_V, CUBE_F)
    assert (r["boundary_edges"], r["nonmanifold_edges"], r["degenerate_triangles"], r["orientation_conflicts"], r["components"]) == (0, 0, 0, 0, 1)
    assert r["closed"] and r["volume_mm3"] == pytest.approx(1.0)


def test_the_report_counts_a_missing_face_a_flipped_face_a_collapsed_triangle_and_a_second_body():
    assert cad.mesh_report(CUBE_V, CUBE_F[:-2])["boundary_edges"] == 4         # one side of the cube left out: its square's rim
    flipped = CUBE_F.copy()
    flipped[0] = flipped[0][::-1]
    assert cad.mesh_report(CUBE_V, flipped)["orientation_conflicts"] > 0 and not cad.mesh_report(CUBE_V, flipped)["closed"]
    v = np.vstack([CUBE_V, [[0.5, 0.5, 0.0]]])
    collapsed = np.vstack([CUBE_F, [[0, 1, 1]]])
    assert cad.mesh_report(v, collapsed)["degenerate_triangles"] == 1
    two = cad.mesh_report(np.vstack([CUBE_V, CUBE_V + 5.0]), np.vstack([CUBE_F, CUBE_F + 8]))
    assert two["components"] == 2 and two["closed"]


def test_tessellate_meshes_again_when_a_face_comes_back_without_triangles(monkeypatch):
    """The silent case: no exception, a face without a triangulation. The body is meshed again with its same-surface faces
    merged; if a face is still left out, nothing is returned."""
    b3d = pytest.importorskip("build123d")
    box = b3d.Box(10, 10, 10).solids()[0]
    calls = []

    def missing(shape):
        calls.append(1)
        return [0] if len(calls) == 1 else []
    monkeypatch.setattr(cad, "untriangulated_faces", missing)
    v, f = cad.tessellate(box)
    assert len(calls) == 2 and cad.mesh_report(v, f)["closed"]
    monkeypatch.setattr(cad, "untriangulated_faces", lambda shape: [3])
    with pytest.raises(RuntimeError, match="left without triangles"):
        cad.tessellate(box)


def test_a_full_part_is_written_closed_with_its_bore_and_refused_when_open(tmp_path, monkeypatch):
    b3d = pytest.importorskip("build123d")
    part = (b3d.Box(30, 12, 4) - b3d.Cylinder(2.6, 10)).solids()[0]            # a bore must stay a bore: no hole filling
    path = tmp_path / "part.stl"
    r = cad.write_closed_stl(part, path)
    assert path.exists() and r["closed"] and r["components"] == 1
    assert r["volume_mm3"] == pytest.approx(part.volume, rel=2e-3) and r["volume_ratio_to_solid"] == pytest.approx(1.0, abs=2e-3)
    v, f = cad.read_stl(path)
    assert cad.mesh_report(v, f)["closed"] and cad.mesh_report(v, f)["volume_mm3"] == pytest.approx(r["volume_mm3"], rel=1e-5)
    real = cad.tessellate
    monkeypatch.setattr(cad, "tessellate", lambda shape, tol=0.01, angular_tol=0.1: (lambda vf: (vf[0], vf[1][:-1]))(real(shape, tol, angular_tol)))
    with pytest.raises(RuntimeError, match="not closed"):
        cad.write_closed_stl(part, tmp_path / "open.stl")
    assert not (tmp_path / "open.stl").exists()
