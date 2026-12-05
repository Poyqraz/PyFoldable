"""Shared code of the CT4 process-reference inspection. It reads ONLY the delivered .3mf projects beside tools/
(G-code and settings from inside the zip) and the issued CT4 p2 geometry.
Run: not run directly; imported by inspect_toolpaths.py and render_figures.py. Self-check: python -I tools/pr_common.py
"""
import json
import math
import re
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import ct4_common as cc  # noqa: E402
import gcode_parse  # noqa: E402
from mesh_probe import read_stl  # noqa: E402

PKG = Path(__file__).resolve().parents[1]
ISSUED = cc.ROOT / "reports/prototype_13in_20261118/CT4_clevis_specimen_p2"
SUPPORT = ("Support", "Support interface", "Support transition")
PX = 0.05          # raster pixel [mm]
STEP = 0.1         # sampling step along bead centrelines [mm]


def kinematics(path):
    """Per layer: time of all G0-G3 moves at the commanded feed rate, WITHOUT acceleration [s] (a lower bound of
    the real layer time, not a slicer statement) and the commanded feed-rate range [mm/s] of extrusion per feature."""
    t, feed = defaultdict(float), defaultdict(dict)
    x = y = z = f = 0.0
    layer, feat = -1, ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line[0] == ";":
                s = line[2:].strip()
                if s == "CHANGE_LAYER":
                    layer += 1
                elif s.startswith("FEATURE: "):
                    feat = s[9:]
                continue
            code = line.split(";", 1)[0].strip()
            word = code.split(None, 1)[0] if code else ""
            if word not in ("G0", "G1", "G2", "G3"):
                continue
            p = {k: float(v) for k, v in gcode_parse._NUM.findall(code[len(word):])}
            f = p.get("F", f)
            nx, ny, nz = p.get("X", x), p.get("Y", y), p.get("Z", z)
            d = math.hypot(nx - x, ny - y)
            if word in ("G2", "G3") and d > 0:
                r = math.hypot(p.get("I", 0.0), p.get("J", 0.0))
                d = 2 * r * math.asin(min(1.0, d / (2 * r))) if r > 0 else d   # shortcut: minor arc; fitted arcs are short
            d = math.hypot(d, nz - z)
            if layer >= 0 and f > 0 and d > 0:
                t[layer] += d / f * 60
                if p.get("E", 0.0) > 0 and math.hypot(nx - x, ny - y) > 0:
                    lo, hi = feed[layer].get(feat, (1e9, 0.0))
                    feed[layer][feat] = (min(lo, f / 60), max(hi, f / 60))
            x, y, z = nx, ny, nz
    return {"time_s": dict(t), "feed_mm_s": dict(feed)}


def project(name):
    """Segments (print coordinates, extruder offset undone), project settings and the open zip of a delivered project."""
    z = zipfile.ZipFile(PKG / name)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "plate_1.gcode"
        p.write_bytes(z.read("Metadata/plate_1.gcode"))
        s = gcode_parse.segments(str(p))
        s["kin"] = kinematics(p)
    ps = json.loads(z.read("Metadata/project_settings.config"))
    # G-code coordinates are model coordinates minus the machine extruder_offset (P1S: 0x2); undo it
    ox, oy = (float(v) for v in ps["extruder_offset"][0].split("x"))
    for k, o in (("x0", ox), ("x1", ox), ("y0", oy), ("y1", oy)):
        s[k] = s[k] + o
    s["len"] = np.hypot(s["x1"] - s["x0"], s["y1"] - s["y0"])
    s["fname"] = np.array(s["features"], dtype=object)[s["feat"]]
    s["zl"] = np.zeros(int(s["layer"].max()) + 1)
    s["zl"][s["layer"]] = s["z"]
    assert np.allclose(s["zl"][s["layer"]], s["z"]), "more than one Z in a layer"
    return s, ps, z


def load_01b():
    """Plate 01B: adds per-object role, hinge coordinates (mid, both ends) and the placed issued meshes."""
    s, ps, z = project("CT4_01B_process_reference.3mf")
    a, b = (int(v) for v in s["header"]["model label id"].split(","))
    # STL inputs: label ids follow the load order (clevis, tongue); checked by bed position
    assert s["x0"][s["obj"] == a].mean() < 140 < s["x0"][s["obj"] == b].mean()
    n = len(s["e"])
    s["role"] = np.full(n, "", dtype=object)
    s["hinge"], s["h0"], s["h1"] = (np.full((n, 3), np.nan) for _ in range(3))
    s["xf"], s["mesh"] = {}, {}
    zc = s["z"] - 0.1                                    # bead mid-height
    for role, oid in (("clevis", a), ("tongue", b)):
        f = cc.ISSUED[role]["file"]
        xf = json.loads((PKG / "settings" / f"CT4_{f}.placement.json").read_text())
        R, t = np.array(xf["R"]), np.array(xf["t"])
        m = s["obj"] == oid
        s["role"][m] = role
        s["h0"][m] = cc.to_hinge(role, cc.to_issued(R, t, np.c_[s["x0"][m], s["y0"][m], zc[m]]))
        s["h1"][m] = cc.to_hinge(role, cc.to_issued(R, t, np.c_[s["x1"][m], s["y1"][m], zc[m]]))
        s["hinge"][m] = (s["h0"][m] + s["h1"][m]) / 2
        s["xf"][role] = (R, t)
        s["mesh"][role] = read_stl(str(ISSUED / "stl" / f"CT4_{f}.stl")) @ R.T + t
    return s, ps, z


class Stack:
    """Per-layer rasters in print X, Y (PX mm) of one object's beads at their real line width:
    M = model feature index + 1 (brim excluded), S = support (1 base or transition, 2 interface); 0 = nothing."""

    def __init__(self, s, mask, pad=1.0, caps=True):
        x, y = np.r_[s["x0"][mask], s["x1"][mask]], np.r_[s["y0"][mask], s["y1"][mask]]
        self.lo = np.array([x.min() - pad, y.min() - pad])
        self.W, self.H = int((x.max() + pad - self.lo[0]) / PX) + 1, int((y.max() + pad - self.lo[1]) / PX) + 1
        n = len(s["zl"])
        self.M, self.S = np.zeros((n, self.H, self.W), np.uint8), np.zeros((n, self.H, self.W), np.uint8)
        sup = np.isin(s["fname"], SUPPORT)
        val = np.where(sup, np.where(s["fname"] == "Support interface", 2, 1), s["feat"] + 1)
        for arr, sel in ((self.M, mask & ~sup & (s["fname"] != "Brim")), (self.S, mask & sup)):
            for L in np.unique(s["layer"][sel]):
                k = sel & (s["layer"] == L)
                img = Image.new("L", (self.W, self.H), 0)
                drw = ImageDraw.Draw(img)
                for x0, y0, x1, y1, wd, v in zip(s["x0"][k], s["y0"][k], s["x1"][k], s["y1"][k], s["width"][k], val[k]):
                    a, b = ((x0 - self.lo[0]) / PX, (y0 - self.lo[1]) / PX), ((x1 - self.lo[0]) / PX, (y1 - self.lo[1]) / PX)
                    w = max(1, round(wd / PX))
                    drw.line([a, b], fill=int(v), width=w)
                    if caps:   # round bead end; also closes the joint between consecutive segments
                        drw.ellipse([b[0] - w / 2, b[1] - w / 2, b[0] + w / 2, b[1] + w / 2], fill=int(v))
                arr[L] = np.asarray(img)

    def ij(self, x, y):
        return (np.clip(((y - self.lo[1]) / PX).astype(int), 0, self.H - 1),
                np.clip(((x - self.lo[0]) / PX).astype(int), 0, self.W - 1))

    def xy(self):
        """Print X, Y of every pixel centre: two (H, W) arrays."""
        return np.meshgrid(self.lo[0] + (np.arange(self.W) + 0.5) * PX, self.lo[1] + (np.arange(self.H) + 0.5) * PX)

    def beneath(self, L):
        """For layer L >= 1: (down, kind) where down = model pixel with no model bead in layer L-1 and kind =
        2 interface bead in L-1, 3 interface bead in L-2 (one empty layer), 4 support-base bead in L-1,
        1 support-base bead in L-2, 0 no support bead directly beneath within two layers."""
        down = (self.M[L] > 0) & (self.M[L - 1] == 0)
        s1 = self.S[L - 1]
        s2 = self.S[L - 2] if L >= 2 else np.zeros_like(s1)
        kind = np.where(s1 == 2, 2, np.where(s2 == 2, 3, np.where(s1 == 1, 4, np.where(s2 == 1, 1, 0))))
        return down, kind


def over_air(s, st, mask):
    """Per segment of `mask`: centreline length [mm] that has no model bead in the layer below (sampled every STEP),
    as columns [all, on interface in L-1, on interface in L-2, on support base, on nothing]. Layer 0 is the bed."""
    out = np.zeros((len(s["e"]), 5))
    idx = np.where(mask & (s["layer"] > 0))[0]
    n = np.maximum(1, np.ceil(s["len"][idx] / STEP)).astype(int)
    rep = np.repeat(idx, n)
    frac = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + 0.5) / np.repeat(n, n)
    i, j = st.ij(s["x0"][rep] + frac * (s["x1"][rep] - s["x0"][rep]), s["y0"][rep] + frac * (s["y1"][rep] - s["y0"][rep]))
    L = s["layer"][rep]
    air = st.M[L - 1, i, j] == 0
    s1, s2 = st.S[L - 1, i, j], np.where(L >= 2, st.S[np.maximum(L - 2, 0), i, j], 0)
    d = np.repeat(s["len"][idx] / n, n)
    for col, sel in enumerate((air, air & (s1 == 2), air & (s1 != 2) & (s2 == 2),
                               air & (s1 != 2) & (s2 != 2) & ((s1 == 1) | (s2 == 1)), air & (s1 == 0) & (s2 == 0))):
        np.add.at(out[:, col], rep[sel], d[sel])
    return out


def inside(seg, pts):
    """Even-odd test of points (n, 2) against unordered boundary segments (m, 2, 2)."""
    a, b = seg[:, 0], seg[:, 1]
    px, py = pts[:, 0][:, None], pts[:, 1][:, None]
    straddle = (a[:, 1] > py) != (b[:, 1] > py)
    with np.errstate(divide="ignore", invalid="ignore"):
        xx = a[:, 0] + (py - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])
    return ((straddle & (px < xx)).sum(1) % 2) == 1


def rot(p, deg):
    """Rotate (u, v) points about the pin axis; positive = forward fold (blade tip toward the leading edge, -u)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.c_[p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c]


def rows(tri, z, axis, step=0.25, grid=None):
    """Material intervals of the mesh section at height z along `axis` (0 = X, 1 = Y), one scan line every `step`
    across the other axis. Yields (scan coordinate, start, end)."""
    seg = cc.section(tri, 2, z)[:, :, :2]
    if not len(seg):
        return
    o = 1 - axis
    if grid is None:
        lo, hi = tri.reshape(-1, 3).min(0) - 1.0, tri.reshape(-1, 3).max(0) + 1.0
        grid = np.arange(lo[o] + 1.125, hi[o] - 1.0, step)      # same lines as ct4_analyze.thin_walls
    for c in grid:
        d0, d1 = seg[:, 0, o] - c, seg[:, 1, o] - c
        k = (d0 * d1) < 0
        if k.sum() < 2 or k.sum() % 2:
            continue
        xs = np.sort(seg[k, 0, axis] + d0[k] / (d0[k] - d1[k]) * (seg[k, 1, axis] - seg[k, 0, axis]))
        for a, b in zip(xs[::2], xs[1::2]):
            yield float(c), float(a), float(b)


_NUMBER = r"[-+0-9.eE]+"


def m44(text):
    """3MF transform (12 numbers, row-vector convention p' = p @ M3 + t) as a 4x4 with the translation in the last row."""
    m = np.eye(4)
    m[:, :3] = np.array(text.split(), float).reshape(4, 3)
    return m


def project_objects(z):
    """Per object name of a Bambu Studio project zip: the placement as stored (build item, component, model_settings
    part matrix), the composed mesh-to-bed transform, and the mesh vertices in the object frame and in bed coordinates."""
    model = z.read("3D/3dmodel.model").decode()
    cfg = z.read("Metadata/model_settings.config").decode()
    items = dict(re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', model))
    comps = {o: (p, t) for o, p, t in re.findall(
        r'<object id="(\d+)"[^>]*>\s*<components>\s*<component p:path="/([^"]+)"[^>]*transform="([^"]+)"', model)}
    out = {}
    for oid, body in re.findall(r'<object id="(\d+)">(.*?)</object>', cfg, re.S):
        name = re.search(r'key="name" value="([^"]+)"', body).group(1)
        xml = z.read(comps[oid][0]).decode()
        v = np.array(re.findall(rf'<vertex x="({_NUMBER})" y="({_NUMBER})" z="({_NUMBER})"', xml), float)
        composed = m44(comps[oid][1]) @ m44(items[oid])
        out[name] = {"build_item": items[oid], "component": comps[oid][1], "part_matrix": re.search(r'key="matrix" value="([^"]+)"', body).group(1),
                     "composed": composed, "vertices_local": v, "vertices_bed": v @ composed[:3, :3] + composed[3, :3],
                     "triangles": len(re.findall("<triangle ", xml))}
    return out


def rnd(x, n=2):
    if isinstance(x, dict):
        return {k: rnd(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [rnd(v, n) for v in x]
    return round(float(x), n) if isinstance(x, (float, np.floating)) else (int(x) if isinstance(x, np.integer) else x)


if __name__ == "__main__":  # self-check: square test, rotation sense, raster/over-air on a synthetic two-layer bead
    sq = np.array([[[0, 0], [1, 0]], [[1, 0], [1, 1]], [[1, 1], [0, 1]], [[0, 1], [0, 0]]], float)
    assert inside(sq, np.array([[0.5, 0.5], [1.5, 0.5]])).tolist() == [True, False]
    assert np.allclose(rot(np.array([[0.0, 1.0]]), 90), [[-1.0, 0.0]])          # +v (blade) folds toward -u
    s = {"x0": np.array([0.0, 0.0]), "x1": np.array([4.0, 8.0]), "y0": np.zeros(2), "y1": np.zeros(2), "width": np.full(2, 0.4),
         "feat": np.zeros(2, int), "layer": np.array([0, 1]), "fname": np.array(["Outer wall"] * 2, dtype=object),
         "zl": np.array([0.2, 0.4]), "e": np.ones(2), "len": np.array([4.0, 8.0])}
    st = Stack(s, np.ones(2, bool))
    oa = over_air(s, st, np.ones(2, bool))
    assert oa[0].sum() == 0 and abs(oa[1, 0] - 4.0) < 0.31 and abs(oa[1, 4] - oa[1, 0]) < 1e-9, oa
    print("pr_common self-check ok")
