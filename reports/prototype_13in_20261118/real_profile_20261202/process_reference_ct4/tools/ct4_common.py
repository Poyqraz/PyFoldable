"""Shared loading for the CT4 slicing analysis: parsed G-code segments in print and hinge coordinates.
Run: not run directly. Copy of outputs/tools/ct4_common.py with ROOT made relative; this package uses to_issued, to_hinge,
section, mesh_hinge, ISSUED and COLORS (load() expects the earlier outputs/manufacturing case layout and is not used here)."""
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import gcode_parse  # noqa: E402
from mesh_probe import read_stl  # noqa: E402

ROOT = Path(__file__).resolve().parents[5]  # repo root (this copy lives in <repo>/reports/.../process_reference_ct4/tools)
OUT = ROOT / "outputs/manufacturing"
# Pin-hole centre and knuckle mid-plane in the issued STL frame (X = -w, Y = v, Z = u), from mesh_probe.py
ISSUED = {"clevis": {"file": "catal", "x_mid": 3.71, "y_pin": 58.8, "z_pin": 12.134},
          "tongue": {"file": "dil", "x_mid": 2.82, "y_pin": 107.8, "z_pin": 12.128}}
COLORS = {"Outer wall": "#ff7f0e", "Inner wall": "#e8c800", "Sparse infill": "#b05a5a", "Internal solid infill": "#9467bd",
          "Top surface": "#d62728", "Bottom surface": "#8c564b", "Gap infill": "#aaaaaa", "Bridge": "#1f3fff",
          "Overhang wall": "#00b7ff", "Floating vertical shell": "#ff00c8", "Support": "#2ca02c",
          "Support interface": "#005a00", "Support transition": "#7fd37f", "Brim": "#555555"}


def to_issued(R, t, p):
    """Print coordinates -> issued STL coordinates (inverse of make_stl.py)."""
    return (p - t) @ R


def to_hinge(role, p_issued):
    """Issued STL coordinates -> hinge frame (u chord, v span, w pin axis), origin on the pin axis at mid-knuckle."""
    c = ISSUED[role]
    return np.c_[p_issued[:, 2] - c["z_pin"], p_issued[:, 1] - c["y_pin"], -(p_issued[:, 0] - c["x_mid"])]


def load(case):
    """Segments of plate 1 with per-object role, hinge coordinates of segment midpoints and the placed meshes."""
    d = OUT / case
    s = gcode_parse.segments(str(d / "plate_1.gcode"))
    # G-code coordinates are model coordinates minus the machine extruder_offset (P1S: 0x2); undo it (checked by dbg_reg.py)
    ox, oy = (float(v) for v in json.loads((d / "machine.json").read_text())["extruder_offset"][0].split("x"))
    for k, o in (("x0", ox), ("x1", ox), ("y0", oy), ("y1", oy)):
        s[k] = s[k] + o
    # STL inputs carry no names in slice_info.config: label ids follow the load order (clevis, tongue); checked by position
    a, b = s["header"]["model label id"].split(",")
    ids = {a: "catal", b: "dil"}
    assert s["x0"][s["obj"] == int(a)].mean() < 140 < s["x0"][s["obj"] == int(b)].mean()
    tag = (d / "placement_tag.txt").read_text().strip()
    s["tag"] = tag
    s["roles"], s["mesh"], s["xf"] = {}, {}, {}
    n = len(s["e"])
    s["hinge"] = np.full((n, 3), np.nan)
    s["role"] = np.full(n, "", dtype=object)
    mid = np.c_[(s["x0"] + s["x1"]) / 2, (s["y0"] + s["y1"]) / 2, s["z"] - 0.1]
    for oid, name in ids.items():
        role = "clevis" if "catal" in name else "tongue"
        xf = json.loads((OUT / "stl_in" / f"{tag}_{ISSUED[role]['file']}.json").read_text())
        R, t = np.array(xf["R"]), np.array(xf["t"])
        m = s["obj"] == int(oid)
        s["hinge"][m] = to_hinge(role, to_issued(R, t, mid[m]))
        s["role"][m] = role
        s["roles"][role] = int(oid)
        s["xf"][role] = (R, t)
        s["mesh"][role] = read_stl(str(OUT / "stl_in" / f"{tag}_{ISSUED[role]['file']}.stl"))
    s["mid"] = mid
    s["len"] = np.hypot(s["x1"] - s["x0"], s["y1"] - s["y0"])
    s["fname"] = np.array(s["features"], dtype=object)[s["feat"]]
    return s


def mesh_hinge(role):
    """Issued mesh of a part as triangles in hinge coordinates."""
    tri = read_stl(str(ROOT / "reports/prototype_13in_20261118/CT4_clevis_specimen_p2/stl" / f"CT4_{ISSUED[role]['file']}.stl"))
    return to_hinge(role, tri.reshape(-1, 3)).reshape(-1, 3, 3)


def section(tri, axis, value):
    """Segments (n, 2, 3) where the triangles cross the plane coordinate[axis] = value."""
    d = tri[:, :, axis] - value
    out = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        cross = (d[:, i] * d[:, j]) < 0
        f = d[:, i] / np.where(cross, d[:, i] - d[:, j], 1.0)
        out.append((cross, tri[:, i] + f[:, None] * (tri[:, j] - tri[:, i])))
    count = sum(c.astype(int) for c, _ in out)
    keep = count == 2
    pts = np.stack([p for _, p in out], axis=1)[keep]          # (k, 3 edges, 3)
    flags = np.stack([c for c, _ in out], axis=1)[keep]
    order = np.argsort(~flags, axis=1, kind="stable")[:, :2]     # the two crossing edges first
    return np.take_along_axis(pts, order[:, :, None], axis=1)
