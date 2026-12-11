"""Deployed-surface continuity of a key's printed blades: gap width, step height and tangent mismatch across the joint's
seams, each side separately, along chordwise and spanwise lines, nominal and with the outer blade at its play extremes.

    ./venv/bin/python reports/prototype_13in_20261118/r13_closure_20261210/tools/surface.py R13
    ./venv/bin/python .../surface.py R13B [--design-key R13]     STEPs found under outputs/private/r13_closure_20261210/R13B/
    ./venv/bin/python .../surface.py R13B --steps INNER.step OUTER.step     the two printed blade parts named explicitly
    ./venv/bin/python .../surface.py selfcheck                   a synthetic seam of known gap, step and angle (no CAD)

Geometry: the key's printed STEPs (inner blade with root, outer blade), deployed, in the blade frame. The design key gives
the hinge frame, the zones and the two reference surfaces: the key itself when r13.py knows it (R13B once this record's
``r13b.py`` has registered it), else R13's (``--design-key`` overrides); the far-field check (the parts' skin on the envelope
outside the joint) shows whether that fits.

Method. Parts and references are meshed (``MESH_TOL`` chordal deviation) and moved to the hinge frame (u chord to the
trailing edge, v span outboard, w along the pin; +w is the suction side). Rays along w on lines of constant v (chordwise)
and of constant u (spanwise), ``H`` apart along a line and ``LINE`` between lines, over the openings survey's window, give
per side the outermost printed material (pivot hardware not counted). References: the *envelope* (the thickened continuous
lofts the parts are cut from, inner loft for the inner blade, outer loft for the outer: the joint's intended continuous skin)
and the *ideal* surface (the same lofts with the thickness scale 1: the parent design's blade without the joint).

On a line, a sample has surface where a body's material lies within ``OPEN_MM`` of that body's own skin (the outer blade's
skin moves with it in a displaced pose, so a rigid offset is a step, not an opening). Surface samples form pieces (one body,
no jump above ``JUMP_MM`` in the deviation from its envelope, at least ``MIN_PIECE`` samples); a seam lies between two
consecutive pieces. Per seam crossing: gap = the open samples between them as arc length on the envelope, reduced to the
width across the seam with the other line set's open run through the gap's middle (a straight strip crossed in runs L1 and
L2 is L1 L2 / hypot(L1, L2) wide at any angle; an elongated opening gives its narrow width), else with the crossing angle
found from the same seam on the neighbouring lines; step = the normal offset between the two pieces, each a straight-line
fit of its deviation from its envelope over ``NFIT`` samples, extrapolated toward the seam by at most ``EXTRAP_MM``; tangent =
the angle between the two sides' surface normals at the seam: each side's slope against its envelope (exact normals of the
B-rep at the mesh nodes, interpolated in the triangles, averaged over the fit samples) added to the envelope's slope at the
seam, so the skin's own curvature between the two sides drops out. Crossings on a skin tilted more than 60 deg from the pin
(the blade's edges) are counted, not measured. Poses: the outer blade moved rigidly by the face-bounded axial float and rocking of
``clevis.admissible_play`` and by the pin's in-plane float (``clevis_motion``), 95 % toward each limit: tolerance positions,
not poses under load. Public ``surface_<KEY>.json``: statistics in mm and degrees, counts and verdicts; positions, maps,
floor depths, tilt angles and the deviation from the ideal surface go to ``outputs/private/r13_closure_20261210/<KEY>/surface/``.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
P13 = HERE.parent
sys.path.insert(0, str(P13 / "full_rotor_13in_20261209" / "tools"))
import r13  # noqa: E402  (R13's contexts; puts joint_continuity_20261208/tools on the path)
from pyfoldable.prototype import cad, clevis, clevis_kit, clevis_motion  # noqa: E402

PRIVATE = r13.alt.REPO / "outputs/private/r13_closure_20261210"
STEPS = {"R13": r13.PRIVATE / "R13" / "print"}
PARTS = ("ic_kanat_kok", "dis_kanat")           # inner blade with root (clevis), outer blade (tongue)
NAMES = (("ic_kanat_kok", "ic_kanat"), ("dis_kanat",))   # accepted file names, first preferred: the root lies outside the window
H, LINE = 0.02, 0.25                             # sample spacing along a line, spacing between lines [mm]
MESH_TOL = 0.002                                 # chordal deviation of every mesh [mm]
OPEN_MM = 0.10                                   # the openings survey's threshold (openings.OPEN_MM)
JUMP_MM = 0.01                                   # a larger jump between two neighbouring samples splits a piece
MIN_PIECE, NFIT, SKIP = 3, 15, 1                 # shortest piece, fit length, edge samples skipped [samples]
MIN_FIT_TANGENT = 5                              # a tangent needs this many fitted samples on each side
EXTRAP_MM = 0.3                                  # a fit is extrapolated toward the seam centre by at most this much
MIN_COS = 0.45                                   # crossings more oblique than about 63 deg are left to the other line set
STEEP_C = 0.5                                    # a skin tilted more than 60 deg from the pin axis (blade edges) is not measured
MATCH_MM = 1.0                                   # a seam on the neighbouring line within this along-line distance is the same seam
FLUSH_MM, FLUSH_DEG = 0.05, 1.0                  # verdict thresholds (no acceptance criterion exists; these are reading aids)
SIDES = {"suction": 1, "pressure": -1}
ZONES = ("pivot seat and its land (washer seat and skirt; hardware not counted)", "fold-side corner (bite, pad, facet)",
         "sliding tail (tail, flanks, pocket channel)", "wall circle (cheek rim | outer shoulder)",
         "inboard of the split inside the wall circle (cheeks, cheek fill, tongue fill, tab)",
         "outboard of the split inside the wall circle (cheeks over the tongue)", "outside the wall circle (blend and far field)")
KINDS = ("inner|inner", "inner|outer", "outer|outer")
# What the openings survey's published shares do not reproduce, and why: diagnostic runs, not recomputed by this tool
# (outputs/review/r13c/surface/mesh_sensitivity.py and diag_shortjoint.py, 2026-12-10)
NOTES = {"R13": {
    "openings_json_pressure_share": "openings.json gives 0.272 open on the pressure side at nominal; this tool measures 0.1275. The survey's own short joint, "
                                    "measured by this tool, gives 0.2597 (suction 0.1243) when meshed as the survey meshed it (cad.tessellate 0.02/0.1: "
                                    "build123d's mesher takes the deviation relative to each edge's size) and 0.1275 (suction 0.1256) at an absolute "
                                    "0.002 mm, the same as the full printed parts (0.1275 / 0.1255); the full parts meshed the survey's way give 0.1689 / "
                                    "0.1363. The pressure share and its shallow class (floor 0.1 to 0.5 mm, 0.166) are mostly the mesh's deviation on the "
                                    "flat pressure skin; the suction (0.122) and through (0.029) shares hold. The displaced-pose shares and depth classes of "
                                    "openings.json used the same meshing (not re-run). The archived record is left unchanged."}}
BODIES = ("inner", "outer")


# ---------------------------------------------------------------- geometry in (CAD)
def step_files(key, given=None):
    """The key's inner (with root) and outer printed blade STEPs: ``given``, else ``PARTS`` names under the key's folder (print/ first)."""
    if given:
        return [Path(x) for x in given]
    root = STEPS.get(key, PRIVATE / key)
    found = []
    for names in NAMES:
        hits = sorted((p for n in names for p in root.rglob(f"{n}.step")), key=lambda p: (names.index(p.stem), p.parent.name != "print", len(p.parts)))
        if not hits:
            raise SystemExit(f"{key}: none of {names} (.step) under {root}")
        found.append(hits[0])
    return found


def design(key):
    c = r13.context(key)
    d, s = c["d"], c["spec"]
    fr = clevis.frame(d, s)
    stop = clevis._fold_stop_tools(cad._b3d(), d, s, fr)[2] if s.fold_stop_deg > 0.0 else None
    return d, s, fr, stop


def references(d, s, fr):
    """``clevis.build``'s full-blade lofts (same radii and steps), with the joint's thickness scale and with scale 1."""
    rj, Rw, hub_r = s.hinge_radius_mm, s.wall_radius_mm, d.hub_radius_mm
    radii_in = cad._radii(d, hub_r - 1.5, rj + Rw + 6.0, 3.0)
    scale_of, _ = clevis.zone_scale(d, s, fr)
    out = {}
    for name, k in (("env", scale_of), ("ideal", lambda r: 1.0)):
        out[f"{name}_in"] = clevis._zone_loft(d, radii_in, clevis._root_chord(d), k)
        out[f"{name}_out"] = clevis.span_loft(d, rj - Rw - 6.0, d.planform.tip_radius_mm, 3.0, s.tip_loft, k)
    return out


def absolute_mesh(shape, tol=MESH_TOL):
    """(vertices, triangles, outward unit normals of the exact surface at the vertices) at an absolute chordal deviation of ``tol``. ``cad.tessellate`` (build123d's ``mesh``) asks the
    mesher for a deviation relative to each edge's size: tens of micrometres on these parts, too coarse for 0.05 mm steps."""
    from OCP.BRep import BRep_Tool
    from OCP.BRepLib import BRepLib_ToolTriangulatedShape
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.TopAbs import TopAbs_Orientation
    from OCP.TopLoc import TopLoc_Location
    BRepTools.Clean_s(shape.wrapped)
    BRepMesh_IncrementalMesh(shape.wrapped, tol, False, 0.2, True)
    vs, fs, ns, k = [], [], [], 0
    for face in shape.faces():
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face.wrapped, loc)
        if tri is None:
            raise RuntimeError("absolute_mesh: a face without triangles (fail closed)")
        BRepLib_ToolTriangulatedShape.ComputeNormals_s(face.wrapped, tri)      # from the surface at each node's (u, v)
        trsf, rev = loc.Transformation(), face.wrapped.Orientation() == TopAbs_Orientation.TopAbs_REVERSED
        vs.append(np.array([[q.X(), q.Y(), q.Z()] for q in (tri.Node(i).Transformed(trsf) for i in range(1, tri.NbNodes() + 1))]))
        ns.append((-1.0 if rev else 1.0) * np.array([[q.X(), q.Y(), q.Z()] for q in (tri.Normal(i).Transformed(trsf) for i in range(1, tri.NbNodes() + 1))]))
        t = np.array([[x.Value(1), x.Value(2), x.Value(3)] for x in tri.Triangles()]) - 1 + k
        fs.append(t[:, [0, 2, 1]] if rev else t)
        k += tri.NbNodes()
    BRepTools.Clean_s(shape.wrapped)                                      # the shape keeps no triangulation: memory on a shared host
    return np.concatenate(vs), np.concatenate(fs), np.concatenate(ns)


def hinge_mesh(shape, fr, window, tol=MESH_TOL):
    """Mesh of ``shape`` in the hinge frame, only triangles near the window (u0, u1, v0, v1)."""
    v, f, nv = absolute_mesh(shape, tol)
    R = np.column_stack([fr["e1"], fr["e2"], fr["n"]])
    q = (v - fr["P"]) @ R
    u0, u1, v0, v1 = window
    t = q[f]
    keep = (t[:, :, 0].max(1) > u0 - 2.0) & (t[:, :, 0].min(1) < u1 + 2.0) & (t[:, :, 1].max(1) > v0 - 2.0) & (t[:, :, 1].min(1) < v1 + 2.0)
    return q, f[keep], nv @ R


def poses(s, fr):
    """name -> (tilt about u and v [deg], shift (u, v, w) [mm]) of the outer blade, about the pin point."""
    faces = clevis.admissible_play({"spec": s, "meta": {"frame": fr}}, clevis_motion.FRACTION)
    pin = clevis_kit.PIVOT_HARDWARE[r13.PIVOT]["sleeve"]["outer_diameter_mm"]
    rho = clevis_motion.FRACTION * clevis_motion.pin_fit(s, pin)["tongue_in_plane_float_mm"]
    out = {"nominal": ((0.0, 0.0), (0.0, 0.0, 0.0))}
    for name, k in (("axial +w", "w+1 rx+0 ry+0"), ("axial -w", "w-1 rx+0 ry+0"), ("rocked +rx", "w+0 rx+1 ry+0"), ("rocked -rx", "w+0 rx-1 ry+0"),
                    ("rocked +ry", "w+0 rx+0 ry+1"), ("rocked -ry", "w+0 rx+0 ry-1"), ("corner +w+rx+ry", "w+1 rx+1 ry+1"), ("corner -w-rx-ry", "w-1 rx-1 ry-1")):
        out[name] = (tuple(float(x) for x in faces[k]["tilt"]), (0.0, 0.0, float(faces[k]["shift_w_mm"])))
    for name, uv in (("in-plane +u", (rho, 0.0)), ("in-plane -u", (-rho, 0.0)), ("in-plane +v", (0.0, rho)), ("in-plane -v", (0.0, -rho))):
        out[name] = ((0.0, 0.0), (uv[0], uv[1], 0.0))
    return out


# ---------------------------------------------------------------- measurement (no CAD)
def moved(mesh, pose):
    """A hinge-frame mesh turned about u, then about v (through the pin point), then shifted: ``clevis.outer_played``."""
    (rx, ry), shift = pose
    a, b = math.radians(rx), math.radians(ry)
    Ru = np.array([[1.0, 0.0, 0.0], [0.0, math.cos(a), -math.sin(a)], [0.0, math.sin(a), math.cos(a)]])
    Rv = np.array([[math.cos(b), 0.0, math.sin(b)], [0.0, 1.0, 0.0], [-math.sin(b), 0.0, math.cos(b)]])
    R = (Rv @ Ru).T
    return mesh[0] @ R + np.asarray(shift, dtype=float), mesh[1], mesh[2] @ R


def grids(window):
    """Chordwise lines (fine along u, lines 0.25 mm apart in v) and spanwise lines (fine along v)."""
    u0, u1, v0, v1 = window
    out = {}
    for name, hu, hv in (("chordwise", H, LINE), ("spanwise", LINE, H)):
        nu, nv = int(round((u1 - u0) / hu)) + 1, int(round((v1 - v0) / hv)) + 1
        out[name] = (u0, v0, nu, nv, hu, hv)
    return out


def raster(mesh, grid):
    """Rays along w through the grid against a mesh: per ray the lowest and highest crossing and the interpolated exact normal there
    (NaN where the mesh is not crossed twice). The openings survey's ``hits``/``spans`` with separate steps in u and v and normals."""
    q, f, nq = mesh
    u0, v0, nu, nv, hu, hv = grid
    idx, ws, nn = [], [], []
    for (a, b, c), (na, nb, nc) in zip(q[f], nq[f]):
        i0, i1 = max(0, math.ceil((min(a[0], b[0], c[0]) - u0) / hu)), min(nu - 1, math.floor((max(a[0], b[0], c[0]) - u0) / hu))
        j0, j1 = max(0, math.ceil((min(a[1], b[1], c[1]) - v0) / hv)), min(nv - 1, math.floor((max(a[1], b[1], c[1]) - v0) / hv))
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if i1 < i0 or j1 < j0 or abs(den) < 1e-12:                        # outside, or a wall along the rays
            continue
        uu, vv = u0 + hu * np.arange(i0, i1 + 1)[:, None], v0 + hv * np.arange(j0, j1 + 1)[None, :]
        l1 = ((b[1] - c[1]) * (uu - c[0]) + (c[0] - b[0]) * (vv - c[1])) / den
        l2 = ((c[1] - a[1]) * (uu - c[0]) + (a[0] - c[0]) * (vv - c[1])) / den
        l3 = 1.0 - l1 - l2
        ii, jj = np.nonzero((l1 >= 0.0) & (l2 >= 0.0) & (l3 >= 0.0))
        if not len(ii):
            continue
        L = np.column_stack([l1[ii, jj], l2[ii, jj], l3[ii, jj]])
        idx.append((i0 + ii) * nv + (j0 + jj))
        ws.append(L @ np.array([a[2], b[2], c[2]]))
        nn.append(L @ np.array([na, nb, nc]))
    n = nu * nv
    lo, hi, nlo, nhi = np.full(n, np.nan), np.full(n, np.nan), np.full((n, 3), np.nan), np.full((n, 3), np.nan)
    if idx:
        idx, ws, nn = np.concatenate(idx), np.concatenate(ws), np.concatenate(nn)
        o = np.lexsort((ws, idx))
        idx, ws, nn = idx[o], ws[o], nn[o]
        keep = np.r_[True, (idx[1:] != idx[:-1]) | (np.abs(np.diff(ws)) > 1e-6)]      # a ray through a shared edge counts once
        idx, ws, nn = idx[keep], ws[keep], nn[keep]
        two = np.bincount(idx, minlength=n) >= 2
        first, last = np.r_[True, idx[1:] != idx[:-1]], np.r_[idx[1:] != idx[:-1], True]
        lo[idx[first]], hi[idx[last]], nlo[idx[first]], nhi[idx[last]] = ws[first], ws[last], nn[first], nn[last]
        lo[~two], hi[~two], nlo[~two], nhi[~two] = np.nan, np.nan, np.nan, np.nan
    sh = (nu, nv)
    return lo.reshape(sh), hi.reshape(sh), nlo.reshape(sh + (3,)), nhi.reshape(sh + (3,))


def side_maps(F, M, V, sg, grid):
    """Per ray of one grid and one side (sg = +1: +w). F: fixed rasters, M: the pose's (outer, env_out moved)."""
    pk = 1 if sg > 0 else 0
    p_in, p_out = F["inner"][pk], M["outer"][pk]
    E_in, E_out, I_in, I_out = F["env_in"][pk], F["env_out"][pk], F["ideal_in"][pk], F["ideal_out"][pk]
    with np.errstate(invalid="ignore"):
        pres_in, pres_out = sg * (p_in - E_in) >= -OPEN_MM, sg * (p_out - M["env_out"][pk]) >= -OPEN_MM
        outer = pres_out & (~pres_in | (sg * p_out > sg * p_in))
    p = np.where(outer, p_out, p_in)
    Ec = np.where(V < 0.0, E_in, E_out)                                  # the composite envelope (the openings survey's)
    present = pres_in | pres_out
    top = np.fmax(sg * p_in, sg * p_out)
    slope = lambda r: -r[pk + 2][..., :2] / r[pk + 2][..., 2:3]          # noqa: E731  gradient of w(u, v) from the exact normal
    with np.errstate(invalid="ignore", divide="ignore"):
        dG = np.where(outer[..., None], slope(M["outer"]) - slope(F["env_out"]), slope(F["inner"]) - slope(F["env_in"]))
        G0 = np.where((V < 0.0)[..., None], slope(F["env_in"]), slope(F["env_out"]))
    return {"present": present, "label": outer.astype(np.int8), "inside": np.isfinite(Ec), "dG": dG, "G0": G0,
            "d_env": np.where(present, sg * (p - np.where(outer, E_out, E_in)), np.nan),
            "d_ideal": np.where(present, sg * (p - np.where(outer, I_out, I_in)), np.nan),
            "depth": sg * Ec - top, "through": ~np.isfinite(p_in) & ~np.isfinite(p_out),
            "E_in": E_in, "E_out": E_out, "I_in": I_in, "I_out": I_out, "Ec": Ec, "c": 1.0 / np.sqrt(1.0 + (G0 * G0).sum(-1))}


def _fit(t, y, lo, hi, t0):
    tt, yy = t[lo:hi + 1] - t0, y[lo:hi + 1]
    b, a = np.polyfit(tt, yy, 1) if len(tt) >= 2 else (0.0, float(yy[0]))
    return float(a), float(b)


def line_seams(t, m, sg):
    """Seam crossings on one line; ``m``: 1-D arrays along it (``side_maps`` sliced)."""
    ok = m["present"] & m["inside"]
    idx = np.flatnonzero(ok)
    if len(idx) < 2 * MIN_PIECE:
        return []
    lab, d = m["label"][idx], m["d_env"][idx]
    cut = np.flatnonzero((np.diff(idx) > 1) | (np.diff(lab) != 0) | (np.abs(np.diff(d)) > JUMP_MM))
    starts, ends = np.r_[idx[0], idx[cut + 1]], np.r_[idx[cut], idx[-1]]
    keep = ends - starts + 1 >= MIN_PIECE
    starts, ends = starts[keep], ends[keep]
    grad = {k: np.gradient(m[k], H) for k in ("E_in", "E_out", "I_in", "I_out", "Ec")}
    out = []
    for a0, a1, b0, b1 in zip(starts[:-1], ends[:-1], starts[1:], ends[1:]):
        gap = slice(a1 + 1, b0)
        if not m["inside"][gap].all():
            continue                                                     # across a blade edge, not a seam
        t0, i0 = 0.5 * (t[a1] + t[b0]), (a1 + b0) // 2
        rows = []
        for lo, hi, edge, sense in ((max(a0, a1 - SKIP - NFIT + 1), a1 - SKIP, a1, 1.0), (b0 + SKIP, min(b1, b0 + SKIP + NFIT - 1), b0, -1.0)):
            if hi - lo + 1 < 3:
                lo, hi = (a0, a1) if sense > 0 else (b0, b1)
            tx = t[edge] + sense * min(abs(t0 - t[edge]), EXTRAP_MM)     # where this side is read: the seam centre, or as near as allowed
            a, b = _fit(t, m["d_env"], lo, hi, tx)
            ai, _ = _fit(t, m["d_ideal"], lo, hi, tx)
            E = "E_out" if m["label"][edge] else "E_in"
            E0 = m[E][i0] + grad[E][i0] * (t0 - t[i0])                    # this side's reference at the seam centre
            rows.append((a, ai, E0, np.nanmean(m["dG"][lo:hi + 1], axis=0), int(m["label"][edge]), hi - lo + 1))
        (aL, iL, EL, dL, labL, nL), (aR, iR, ER, dR, labR, nR) = rows
        c = m["c"][i0] if np.isfinite(m["c"][i0]) else 1.0 / math.sqrt(1.0 + grad["Ec"][i0] ** 2)
        if not np.isfinite(aL + aR + EL + ER + c):
            continue
        nl, nr = np.r_[-(m["G0"][i0] + dL), 1.0], np.r_[-(m["G0"][i0] + dR), 1.0]   # the two sides' normals at the seam
        tang = math.degrees(math.atan2(np.linalg.norm(np.cross(nl, nr)), nl @ nr))
        g = ~m["present"][gap]
        arc = H * np.sqrt(1.0 + grad["Ec"][gap] ** 2)
        floor = m["depth"][gap][g]
        out.append({"t0": t0, "i0": int(i0), "kind": int(labL) + int(labR), "gap": float(arc[g].sum()), "gap_plan": float(H * g.sum()),
                    "through": bool(m["through"][gap].any()), "steep": bool(c < STEEP_C),
                    "fit_ok": min(nL, nR) >= MIN_FIT_TANGENT,
                    "floor": float(np.nanmax(floor)) if np.isfinite(floor).any() else math.nan, "transition": float(H * (~g).sum()),
                    "step": float((aR - aL + sg * (ER - EL)) * c),
                    "tangent": tang if min(nL, nR) >= MIN_FIT_TANGENT else math.nan,
                    "off_env": (aL * c, aR * c), "off_ideal": (iL * c, iR * c)})
    return out


def orient(seams_by_line):
    """Crossing angle of each seam from the same seam (same kind, nearest within ``MATCH_MM``) on the neighbouring lines."""
    for k, row in seams_by_line.items():
        for s in row:
            m = []
            for j in (k - 1, k + 1):
                near = [o["t0"] for o in seams_by_line.get(j, ()) if o["kind"] == s["kind"] and abs(o["t0"] - s["t0"]) <= MATCH_MM]
                if near:
                    m.append(min(near, key=lambda x: abs(x - s["t0"])) - s["t0"])
            s["cos"] = 1.0 / math.sqrt(1.0 + (np.mean(np.abs(m)) / LINE) ** 2) if m else math.nan


def run_lengths(mask, axis):
    """Plan length of the run of ``mask`` along ``axis`` through each sample (0 where the mask is false, and where the run reaches
    the end of the line: cut by the window, its length is not known)."""
    m = np.moveaxis(mask, axis, -1)
    out = np.zeros(m.shape)
    n = m.shape[-1]
    for idx in np.ndindex(m.shape[:-1]):
        d = np.diff(np.r_[0, m[idx].astype(np.int8), 0])
        for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
            if a > 0 and b < n:
                out[idx][a:b] = (b - a) * H
    return np.moveaxis(out, -1, axis)


def analyse(fixed, outer, env_out, pose_set, window, zone_of):
    """Every pose: seam crossings (a flat table), the area statistics and, for the nominal pose, the maps. ``fixed``: hinge-frame
    meshes inner, env_in, env_out, ideal_in, ideal_out; ``outer``/``env_out``: the meshes that move with the outer blade."""
    G = grids(window)
    F = {g: {k: raster(fixed[k], grid) for k in ("inner", "env_in", "env_out", "ideal_in", "ideal_out")} for g, grid in G.items()}
    UV = {g: np.meshgrid(gr[0] + gr[4] * np.arange(gr[2]), gr[1] + gr[5] * np.arange(gr[3]), indexing="ij") for g, gr in G.items()}
    Z = {g: zone_of(*UV[g]) for g in G}
    table, maps, area = [], {}, {}
    for pname, pose in pose_set.items():
        M = {g: {"outer": raster(moved(outer, pose), gr), "env_out": raster(moved(env_out, pose), gr)} for g, gr in G.items()}
        for side, sg in SIDES.items():
            sm = {g: side_maps(F[g], M[g], UV[g][1], sg, G[g]) for g in G}
            runs = {g: run_lengths(sm[g]["inside"] & ~sm[g]["present"], 0 if g == "chordwise" else 1) for g in G}
            for g, (U, V) in UV.items():
                along_u, other = g == "chordwise", "spanwise" if g == "chordwise" else "chordwise"
                u0, v0, nu, nv, hu, hv = G[other]
                by_line = {}
                for k in range(U.shape[1] if along_u else U.shape[0]):
                    sl = (slice(None), k) if along_u else (k, slice(None))
                    by_line[k] = line_seams((U if along_u else V)[sl], {key: v[sl] for key, v in sm[g].items()}, sg)
                    for s in by_line[k]:
                        s["u"], s["v"] = (s["t0"], V[0, k]) if along_u else (U[k, 0], s["t0"])
                        s["zone"] = int(Z[g][sl][s["i0"]])
                        i, j = min(max(int(round((s["u"] - u0) / hu)), 0), nu - 1), min(max(int(round((s["v"] - v0) / hv)), 0), nv - 1)
                        s["L2"] = float(runs[other][i, j])          # the other line set's open run through the gap's middle
                orient(by_line)
                table += [{**s, "pose": pname, "grid": g, "side": side, "line": k} for k, row in by_line.items() for s in row]
                if pname == "nominal":
                    maps[(g, side)] = {**{k: v for k, v in sm[g].items() if k in ("present", "label", "d_env", "d_ideal", "depth", "through", "inside", "c")},
                                       "U": U, "V": V, "zone": Z[g]}
            m, Zc = sm["chordwise"], Z["chordwise"]                        # area statistics: chordwise grid, cells 0.02 x 0.25 mm
            ins = m["inside"]
            sel = ins & m["present"] & (m["c"] >= STEEP_C)
            area[(pname, side)] = {"open_share": float((ins & ~m["present"]).sum() / ins.sum()), "through_share": float((ins & m["through"]).sum() / ins.sum()),
                                   "dev": {(z, b): (m["d_env"] * m["c"])[sel & (Zc == z) & (m["label"] == b)] for z in range(len(ZONES)) for b in (0, 1)},
                                   "dev_ideal": {(z, b): (m["d_ideal"] * m["c"])[sel & (Zc == z) & (m["label"] == b)] for z in range(len(ZONES)) for b in (0, 1)}}
        print(f"  {pname:18s} seam crossings so far {len(table)}", flush=True)
    return table, maps, area


def gap_w(r):
    """Gap width across the seam [mm, along the surface]. A straight strip crossed by the two line sets in runs L1 and L2 (plan) is
    L1 L2 / hypot(L1, L2) wide at any angle (and an elongated opening its narrow width); without a run of the other set at the gap's
    middle, the crossing angle's cosine from the neighbouring lines."""
    if r["gap"] <= 0.0 or r["steep"]:
        return math.nan
    if r["L2"] > 0.0:
        return r["gap"] * r["L2"] / math.hypot(r["gap_plan"], r["L2"])
    return r["gap"] * r["cos"] if r["cos"] >= MIN_COS else math.nan


def tangent(r):
    """Angle between the two sides' surface normals at the seam [deg] (both components), where both fits are long enough."""
    return r["tangent"] if r["fit_ok"] and not r["steep"] else math.nan


def stats(x):
    """[max, p95, median, count] of |x| (finite values), or None."""
    x = np.abs(np.asarray(x, dtype=float))
    x = x[np.isfinite(x)]
    return None if not len(x) else [round(float(x.max()), 4), round(float(np.percentile(x, 95)), 4), round(float(np.median(x)), 4), int(len(x))]


def seam_row(rows):
    """Statistics of a set of seam crossings (those on a skin steeper than ``STEEP_C`` counted apart): step over every crossing, gap
    over those with one, tangent where both fits are long enough and the crossing angle is known (``gap_w``, ``tangent``)."""
    ok = [r for r in rows if not r["steep"]]
    t = np.array([tangent(r) for r in ok])
    return {"crossings": len(ok), "steep_crossings_not_measured": len(rows) - len(ok), "with_a_gap": sum(r["gap"] > 0.0 for r in ok),
            "through_gaps": sum(r["through"] for r in ok), "gap_mm": stats([gap_w(r) for r in ok if r["gap"] > 0.0]), "step_mm": stats([r["step"] for r in ok]),
            "tangent_deg": stats(t), "seam_side_offset_vs_envelope_mm": stats([x for r in ok for x in r["off_env"]]),
            "steps_at_least_0p05_mm": sum(abs(r["step"]) >= FLUSH_MM for r in ok), "tangent_at_least_1_deg": int(np.sum(t[np.isfinite(t)] >= FLUSH_DEG))}


def dev_row(arrs):
    x = np.concatenate([a for a in arrs if len(a)]) if any(len(a) for a in arrs) else np.zeros(0)
    x = x[np.isfinite(x)]
    if not len(x):
        return None
    return {"abs": stats(x), "proud_max": round(float(max(x.max(), 0.0)), 4), "recessed_max": round(float(max(-x.min(), 0.0)), 4)}


# ---------------------------------------------------------------- zones, figures, outputs
def zone_fn(s, fr, stop):
    Rw, Rt, dl, f = s.wall_radius_mm, s.lap_radius_mm, s.tail_half_angle_deg, s.fold
    travel = s.fold_stop_deg if s.fold_stop_deg > 0.0 else clevis.travel_law(clevis.fold_edge_distance(fr, s), Rw) + s.fold_relief_deg

    def zone_of(U, V):
        rr, psi = np.hypot(U, V), np.degrees(np.arctan2(V, U)) % 360.0
        ring = (rr >= Rt - 0.6) & (rr <= Rt + s.tail_reach_mm + s.radial_gap_mm)
        ang = (psi - (270.0 + f * dl)) * f % 360.0                        # as ``openings.survey``
        tail = ring & (((ang > 0.0) & (ang <= travel + 8.0)) | (np.abs((psi - 270.0 + 180.0) % 360.0 - 180.0) <= dl + 3.0))
        corner = np.zeros(U.shape, dtype=bool)
        if stop:
            lo, hi = stop["sector_deg"]
            corner = (rr >= Rt - 0.05) & (rr <= Rw + stop["max_reach_mm"] + 0.5) & (((psi >= lo - 1.0) & (psi <= hi + 1.0)) |
                                                                                   ((psi >= lo - 1.0 + 86.0) & (psi <= hi + 1.0 + f * stop["stop_deg"])))
        masks = [rr <= s.seat_radius_mm + s.cheek_mm + 0.1, corner, tail, np.abs(rr - Rw) <= 0.9, (rr < Rw) & (V < -0.5 * s.face_gap_mm), rr < Rw]
        z = np.full(U.shape, len(ZONES) - 1, dtype=np.int8)
        for i in range(len(masks) - 1, -1, -1):                           # the first named zone wins
            z[masks[i]] = i
        return z
    return zone_of


def figure(key, side, table, maps, frame_r, folder):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    Rw, Rt = frame_r
    m = maps[("chordwise", side)]
    rows = [r for r in table if r["side"] == side]
    fig, axes = plt.subplots(2, 3, figsize=(20, 15))
    measures = (("gap width along the surface [mm]", gap_w, 1.0), ("|step height| [mm]", lambda r: math.nan if r["steep"] else abs(r["step"]), 0.3),
                ("tangent mismatch [deg]", tangent, 10.0))
    bg = np.where(m["inside"], np.where(m["present"], 0.0, 1.0), np.nan)
    t = np.linspace(0.0, 2.0 * math.pi, 361)
    for row, sel, label in ((0, [r for r in rows if r["pose"] == "nominal"], "nominal"), (1, rows, "all poses (largest drawn last)")):
        for col, (title, val, vmax) in enumerate(measures):
            ax = axes[row, col]
            ax.pcolormesh(m["U"], m["V"], np.ma.masked_invalid(bg), cmap="Greys", vmin=0.0, vmax=3.0, shading="nearest")
            x = np.array([val(r) for r in sel])
            ok = np.isfinite(x)
            o = np.argsort(x[ok])
            sc = ax.scatter(np.array([r["u"] for r in sel])[ok][o], np.array([r["v"] for r in sel])[ok][o], c=x[ok][o], s=3, cmap="turbo", vmin=0.0, vmax=vmax)
            fig.colorbar(sc, ax=ax, shrink=0.7)
            for R in (Rw, Rt):
                ax.plot(R * np.cos(t), R * np.sin(t), "k--", lw=0.4)
            ax.plot(0.0, 0.0, "k+", ms=8)
            ax.set_aspect("equal")
            ax.set_title(f"{side}: {title}, {label}", fontsize=9)
            ax.set_xlabel("u [mm] (chord, trailing edge +u)")
            ax.set_ylabel("v [mm] (span, outboard +v)")
    fig.suptitle(f"{key} deployed surface, {side} side: seam crossings on chordwise and spanwise lines ({H:g} mm samples, lines {LINE:g} mm apart). "
                 "Grey: no surface within the open threshold. Nominal CAD, rigid play positions; not a flow result", fontsize=10)
    fig.tight_layout()
    fig.savefig(folder / f"fig_surface_{key}_{side}.png", dpi=110)
    plt.close(fig)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(key, design_key, given=None):
    import time
    t_start = time.time()
    d, s, fr, stop = design(design_key)
    a, b, Rw = fr["to_le_mm"], fr["to_te_mm"], s.wall_radius_mm
    window = (-(a + 4.0), b + 4.0, -(Rw + 12.0), Rw + 12.0)              # the openings survey's window
    inner_step, outer_step = step_files(key, given)
    b3d = cad._b3d()
    shapes = {name: b3d.import_step(str(path)) for name, path in (("inner", inner_step), ("outer", outer_step))}
    for name, path in (("inner", inner_step), ("outer", outer_step)):
        if len(shapes[name].solids()) != 1:
            raise SystemExit(f"{path}: {len(shapes[name].solids())} solids, one expected")
    shapes.update(references(d, s, fr))
    meshes = {name: hinge_mesh(shape, fr, window) for name, shape in shapes.items()}
    print(key, "meshes:", {k: len(v[1]) for k, v in meshes.items()}, round(time.time() - t_start), "s", flush=True)
    pose_set = poses(s, fr)
    table, maps, area = analyse(meshes, meshes["outer"], meshes["env_out"], pose_set, window, zone_fn(s, fr, stop))
    folder = PRIVATE / key / "surface"
    folder.mkdir(parents=True, exist_ok=True)
    # the parts' skin against the envelope away from the joint: a wrong frame or reference shows here
    far = dev_row([area[("nominal", side)]["dev"][(len(ZONES) - 1, bb)] for side in SIDES for bb in (0, 1)])
    public, private = {}, {}
    for side in SIDES:
        rows = [r for r in table if r["side"] == side]
        by_pose = {p: seam_row([r for r in rows if r["pose"] == p]) for p in pose_set}
        by_zone, by_zone_priv = {}, {}
        for z, zname in enumerate(ZONES):
            zr = [r for r in rows if r["zone"] == z]
            by_zone[zname] = {
                "nominal": {"seams": seam_row([r for r in zr if r["pose"] == "nominal"]),
                            "seams_between_the_two_blades": seam_row([r for r in zr if r["pose"] == "nominal" and r["kind"] == 1]),
                            "surface_vs_envelope_mm": {BODIES[bb]: dev_row([area[("nominal", side)]["dev"][(z, bb)]]) for bb in (0, 1)}},
                "all_poses": {"seams": seam_row(zr), "seams_between_the_two_blades": seam_row([r for r in zr if r["kind"] == 1]),
                              "surface_vs_envelope_mm": {BODIES[bb]: dev_row([area[(p, side)]["dev"][(z, bb)] for p in pose_set]) for bb in (0, 1)}}}
            by_zone_priv[zname] = {"surface_vs_ideal_mm_nominal": {BODIES[bb]: dev_row([area[("nominal", side)]["dev_ideal"][(z, bb)]]) for bb in (0, 1)},
                                   "gap_floor_depth_mm_all_poses": stats([r["floor"] for r in zr if r["gap"] > 0])}
        by_kind = {kind: {"nominal": seam_row([r for r in rows if r["kind"] == i and r["pose"] == "nominal"]),
                          "all_poses": seam_row([r for r in rows if r["kind"] == i])} for i, kind in enumerate(KINDS)}
        by_gap = {name: {"nominal": seam_row([r for r in rows if test(r) and r["pose"] == "nominal"]), "all_poses": seam_row([r for r in rows if test(r)])}
                  for name, test in (("adjacent surfaces (no gap)", lambda r: r["gap"] <= 0.0), ("across an opening", lambda r: r["gap"] > 0.0))}
        public[side] = {"by_pose_all_zones": by_pose, "by_zone": by_zone, "by_seam_kind": by_kind, "by_gap": by_gap,
                        "open_share_of_the_window": {p: round(area[(p, side)]["open_share"], 4) for p in pose_set}}
        worst = {}
        for name, val in (("step", lambda r: math.nan if r["steep"] else abs(r["step"])), ("gap", gap_w), ("tangent", tangent)):
            best = {}
            for r in rows:                                                # one entry per place: the largest over the poses
                x, k = val(r), (r["grid"], r["line"], round(r["t0"], 1))
                if np.isfinite(x) and (k not in best or x > best[k][0]):
                    best[k] = (x, r)
            top = sorted(best.values(), key=lambda e: e[0], reverse=True)[:12]
            worst[name] = [{"value": round(x, 4), "pose_of_the_largest": r["pose"], "grid": r["grid"], "zone": ZONES[r["zone"]], "kind": KINDS[r["kind"]],
                            "u_mm": round(r["u"], 3), "v_mm": round(r["v"], 3),
                            "blade_frame_mm": np.round(fr["P"] + r["u"] * fr["e1"] + r["v"] * fr["e2"], 3).tolist(),
                            "gap_mm": round(r["gap"], 4), "cos": round(r["cos"], 3) if np.isfinite(r["cos"]) else None, "step_mm": round(r["step"], 4),
                            "tangent_deg": round(r["tangent"], 3), "floor_mm": None if not np.isfinite(r["floor"]) else round(r["floor"], 3),
                            "through": r["through"]} for x, r in top]
        private[side] = {"by_zone": by_zone_priv, "worst": worst,
                         "by_zone_and_pose": {zname: {p: seam_row([r for r in rows if r["zone"] == z and r["pose"] == p]) for p in pose_set}
                                              for z, zname in enumerate(ZONES)}}
    nom = {side: public[side]["by_pose_all_zones"]["nominal"] for side in SIDES}
    allp = {side: seam_row([r for r in table if r["side"] == side]) for side in SIDES}
    ref_open = json.loads((P13 / "full_rotor_13in_20261209" / "openings.json").read_text(encoding="utf-8"))["designs"].get(key, {}).get("open_share_of_the_window")
    check = selfcheck()
    # mesh convergence: the nominal pose again at half the chordal deviation
    half = {name: hinge_mesh(shape, fr, window, 0.5 * MESH_TOL) for name, shape in shapes.items()}
    t2, _, a2 = analyse(half, half["outer"], half["env_out"], {"nominal": pose_set["nominal"]}, window, zone_fn(s, fr, stop))
    conv = {"mesh_chordal_deviation_mm": [MESH_TOL, 0.5 * MESH_TOL]}
    for side in SIDES:
        r1, r2 = seam_row([r for r in table if r["side"] == side and r["pose"] == "nominal"]), seam_row([r for r in t2 if r["side"] == side])
        conv[side] = {"open_share": [round(area[("nominal", side)]["open_share"], 4), round(a2[("nominal", side)]["open_share"], 4)],
                      **{k: [r1[k], r2[k]] for k in ("crossings", "gap_mm", "step_mm", "tangent_deg")}}
    doc = {"schema": "pyfoldable.prototype.deployed_surface/1", "physical_qualification": False, "key": key, "design_key_for_frame_and_references": design_key,
           "design": s.name, "joint_sha256": clevis.identity(d, s), "parts_step_sha256": {PARTS[0]: sha256(inner_step), PARTS[1]: sha256(outer_step)},
           "what": "continuity of the deployed printed surface on each side across the joint's seams: gap width (no surface within the open threshold, "
                   "as arc length on the envelope, perpendicular to the seam), step height (normal offset between the surfaces on either side of a seam) "
                   "and tangent mismatch (angle between their slopes across the seam), on chordwise and spanwise sample lines; and each printed surface "
                   "against the envelope (the thickened continuous loft the parts are cut from)",
           "sides": {"suction": "+w, the side the pin axis points to; the blade's camber is convex toward it (+z)", "pressure": "-w"},
           "method": {"sample_spacing_along_a_line_mm": H, "line_spacing_mm": LINE, "mesh_chordal_deviation_mm": MESH_TOL, "open_threshold_mm": OPEN_MM,
                      "jump_splitting_a_piece_mm": JUMP_MM, "fit_samples_each_side": NFIT, "shortest_piece_samples": MIN_PIECE,
                      "oblique_limit_cos": MIN_COS, "window": "the openings survey's joint window", "rays": "along the pin axis",
                      "references": {"envelope": "clevis.build's full-blade lofts with the joint's thickness scale (inner loft for the inner blade, outer for the outer)",
                                     "ideal": "the same lofts with scale 1: the parent design's blade without the joint (statistics private: with the public knuckle "
                                              "they give the section thickness back)"},
                      "hardware": "pivot hardware not counted; its seat is a zone of its own",
                      "gap": "open run along the line as arc length on the envelope, reduced to the width across the seam by the other line set's run "
                             "through the gap's middle (strip width L1 L2 / hypot(L1, L2)), else by the crossing angle from the neighbouring lines",
                      "step": "difference of the two sides' straight-line fits of their deviation from the envelope (15 samples, 0.02-0.30 mm from "
                              "the edge), extrapolated toward the seam by at most 0.3 mm, times the cosine of the envelope's tilt",
                      "tangent": "angle between the two sides' normals at the seam: the envelope's slope there plus each side's mean slope against "
                                 "its own envelope over the fit samples, from the exact surface normals at the mesh nodes",
                      "mesh_convergence": "the nominal pose repeated at half the mesh deviation (method_check)"},
           "poses": {p: ({"shift_mm": [round(x, 4) for x in v[1]]} if not any(v[0]) else {"rocked_to_the_face_bound": True, "axial_shift": bool(v[1][2])})
                     for p, v in pose_set.items()},
           "poses_note": "the outer blade moved rigidly about the pin point to 95 % of a clearance limit (clevis.admissible_play, clevis_motion.pin_fit): "
                         "tolerance positions, not poses under load; rocking angles private (with the public gap they give the lap radius back)",
           "stats_are": "[max, p95, median, count] of absolute values over seam crossings: step over every crossing; gap over those with one, as the "
                        "strip width from both line sets (or the crossing angle); tangent where both fits hold 5 samples and the crossing angle is known. "
                        "Crossings on a skin tilted more than 60 deg from the pin (the blade's edges) are counted apart and not measured",
           "results": public,
           "verdicts": {side: {"nominal_largest_step_mm": (nom[side]["step_mm"] or [None])[0], "any_pose_largest_step_mm": (allp[side]["step_mm"] or [None])[0],
                               "nominal_largest_gap_mm": (nom[side]["gap_mm"] or [None])[0], "any_pose_largest_gap_mm": (allp[side]["gap_mm"] or [None])[0],
                               "nominal_largest_tangent_deg": (nom[side]["tangent_deg"] or [None])[0], "any_pose_largest_tangent_deg": (allp[side]["tangent_deg"] or [None])[0],
                               "nominal_every_seam_within_0p05_mm_and_1_deg": nom[side]["steps_at_least_0p05_mm"] == 0 and nom[side]["tangent_at_least_1_deg"] == 0,
                               "nominal_crossings_with_a_gap": nom[side]["with_a_gap"]} for side in SIDES}
           | {"method_check_on_a_synthetic_seam_passed": check["passed"],
              "nominal_open_share_reproduces_openings_json_within_0p01": None if not ref_open else {
                  side: abs(public[side]["open_share_of_the_window"]["nominal"] - ref_open[w]) <= 0.01 for side, w in (("suction", "plus_w"), ("pressure", "minus_w"))},
              "parts_on_the_envelope_outside_the_wall_circle_p95_mm": None if not far else far["abs"][1]},
           "method_check": {"synthetic_seam": check, "mesh_convergence_nominal": conv},
           "cross_check_with_openings_json": {"this_tool_nominal": {sd: public[sd]["open_share_of_the_window"]["nominal"] for sd in SIDES},
                                              "openings_json_nominal": ref_open, "note": NOTES.get(key, {}).get("openings_json_pressure_share")},
           "limits": ["nominal CAD of the printed parts: no layer steps, seam lines, elephant foot or shrinkage; no as-printed measurement",
                      "displaced poses are rigid tolerance positions of the outer blade, one clearance at a time (no combined in-plane and axial pose), not poses under load",
                      "a view along the pin axis: overhangs are hidden, walls parallel to it bound the gaps; floors of gaps are private",
                      f"positions on a line to {H:g} mm, heights to about {2 * MESH_TOL:g} mm (two mesh deviations); a jump below {JUMP_MM:g} mm inside one body is not a seam; "
                      f"a seam narrower than {H:g} mm reads as a step without a gap; seams closer together than the lines ({LINE:g} mm) along their length are "
                      "sampled once per line",
                      "the strip-width gap is exact for a straight strip; at a corner or a curved rim it lies between the two runs' values",
                      "rays along the pin see the blade's leading and trailing edges at a grazing angle: seams there are counted, not measured; in a "
                      "displaced pose the moved outer blade's curved leading-edge skin can split into pieces against the fixed envelope (outer|outer "
                      "crossings outside the wall circle): a misfit of the moved skin, not a seam",
                      "steps and tangents describe the 0.3 mm next to the seam on each side: a fillet, cove or chamfer at a rim enters them (the "
                      "large tangents are rims that turn down into an opening, not kinks between flush skins)",
                      "zones are geometric (the design's wall circle, lap radius, tail and stop sector), the first named zone wins; seams are counted as crossings "
                      "(a seam is crossed once per line, so the statistics weight seams by length)",
                      "no flow, drag or power statement"]}
    (HERE / f"surface_{key}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8", newline="\n")
    priv = {"key": key, "public": doc["results"], "private": private, "poses": {p: {"tilt_deg": v[0], "shift_mm": v[1]} for p, v in pose_set.items()},
            "window_hinge_mm": window, "far_field_vs_envelope_mm": far, "openings_json_open_share": ref_open,
            "steps": [str(inner_step), str(outer_step)], "seconds": round(time.time() - t_start)}
    (folder / f"surface_{key}_private.json").write_text(json.dumps(priv, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8", newline="\n")
    cols = ("t0", "u", "v", "gap", "gap_plan", "L2", "floor", "transition", "step", "tangent", "cos", "kind", "zone", "line", "through", "steep", "fit_ok")
    np.savez_compressed(folder / f"surface_{key}_seams.npz", **{c: np.array([r[c] for r in table]) for c in cols},
                        pose=np.array([r["pose"] for r in table]), grid=np.array([r["grid"] for r in table]), side=np.array([r["side"] for r in table]),
                        off_env=np.array([r["off_env"] for r in table]), off_ideal=np.array([r["off_ideal"] for r in table]))
    np.savez_compressed(folder / f"surface_{key}_maps_nominal.npz", **{f"{g}_{side}_{k}": v for (g, side), m in maps.items() for k, v in m.items()})
    for side in SIDES:
        figure(key, side, table, maps, (Rw, s.lap_radius_mm), folder)
    print("written", HERE / f"surface_{key}.json", folder, round(time.time() - t_start), "s", flush=True)
    for side in SIDES:
        print(side, "nominal", nom[side], "\n  all poses", allp[side], flush=True)
    print("far field vs envelope", far, "| open shares", {sd: public[sd]["open_share_of_the_window"]["nominal"] for sd in SIDES}, "openings.json", ref_open)


# ---------------------------------------------------------------- the synthetic check
def _sheet(s0, s1, t0, t1, fw, dfw, up, n=80):
    """A height-field sheet w = fw(s) with its exact outward normals (``up``: +1 a top skin, -1 a bottom skin)."""
    S, T = np.meshgrid(np.linspace(s0, s1, n), np.linspace(t0, t1, n), indexing="ij")
    v = np.column_stack([S.ravel(), T.ravel(), fw(S).ravel()])
    nv = up * np.column_stack([-dfw(S).ravel(), np.zeros(n * n), np.ones(n * n)])
    i = np.arange(n * n).reshape(n, n)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    return v, np.concatenate([np.column_stack([a, b, c]), np.column_stack([a, c, d])]), nv / np.linalg.norm(nv, axis=1)[:, None]


def _body(sheets, turn_deg):
    vs, fs, ns, k = [], [], [], 0
    for v, f, nv in sheets:
        vs.append(v)
        fs.append(f + k)
        ns.append(nv)
        k += len(v)
    c, s = math.cos(math.radians(turn_deg)), math.sin(math.radians(turn_deg))
    turn = lambda x: np.column_stack([x[:, 0] * c - x[:, 1] * s, x[:, 0] * s + x[:, 1] * c, x[:, 2]])      # noqa: E731
    return turn(np.concatenate(vs)), np.concatenate(fs), turn(np.concatenate(ns))


def selfcheck(turn_deg=30.0):
    """Two synthetic bodies on a curved reference, seam turned ``turn_deg`` to the lines: a 0.3 mm gap; on the suction side the
    outer body 0.05 mm proud and turned 1 deg about the seam, on the pressure side 0.08 mm proud; a 0.05 mm step inside the
    inner body's suction skin. The same raster, pieces, fits and crossing angles as the real run."""
    top, bot = (lambda s: 1.0 + 0.1 * s - 0.01 * s * s), (lambda s: -1.0 + 0.05 * s)
    dtop, dbot = (lambda s: 0.1 - 0.02 * s), (lambda s: 0.05 + 0.0 * s)
    g, sc = 0.3, 0.15                                                     # gap, seam centre (s)
    tan1 = math.tan(math.radians(1.0))
    ref = _body([_sheet(-9, 9, -9, 9, top, dtop, 1), _sheet(-9, 9, -9, 9, bot, dbot, -1)], turn_deg)
    inner = _body([_sheet(-9, -4, -9, 9, lambda s: top(s) + 0.05, dtop, 1), _sheet(-4, 0, -9, 9, top, dtop, 1), _sheet(-9, 0, -9, 9, bot, dbot, -1)], turn_deg)
    outer = _body([_sheet(g, 9, -9, 9, lambda s: top(s) + 0.05 + tan1 * (s - sc), lambda s: dtop(s) + tan1, 1),
                   _sheet(g, 9, -9, 9, lambda s: bot(s) - 0.08, dbot, -1)], turn_deg)
    fixed = {"inner": inner, "env_in": ref, "env_out": ref, "ideal_in": ref, "ideal_out": ref}
    table, _, _ = analyse(fixed, outer, ref, {"nominal": ((0.0, 0.0), (0.0, 0.0, 0.0))}, (-5.0, 5.0, -3.0, 3.0), lambda U, V: np.zeros(U.shape, dtype=np.int8))
    slope_t = 0.1 - 0.02 * sc
    c_t, c_b = 1.0 / math.hypot(1.0, slope_t), 1.0 / math.hypot(1.0, 0.05)
    want = {("suction", 1): (0.05 * c_t, math.degrees(math.atan(slope_t + tan1) - math.atan(slope_t)), g * math.hypot(1.0, slope_t)),
            ("pressure", 1): (0.08 * c_b, 0.0, g * math.hypot(1.0, 0.05)),
            ("suction", 0): (0.05 / math.hypot(1.0, 0.1 + 0.08), 0.0, 0.0)}
    got, ok = {}, True
    for (side, kind), (st, tg, gp) in want.items():
        rows = [r for r in table if r["side"] == side and r["kind"] == kind]
        tg_, gp_ = np.array([tangent(r) for r in rows]), np.array([gap_w(r) for r in rows if r["gap"] > 0.0] or [0.0])
        m = {"crossings": len(rows), "step_mm": float(np.median([abs(r["step"]) for r in rows])) if rows else None,
             "tangent_deg": float(np.nanmedian(tg_)) if np.isfinite(tg_).any() else None, "crossings_without_a_tangent": int((~np.isfinite(tg_)).sum()),
             "tangent_spread_deg": float(np.nanmax(tg_) - np.nanmin(tg_)) if np.isfinite(tg_).any() else None,
             "gap_mm": float(np.nanmedian(gp_)), "gap_spread_mm": float(np.nanmax(gp_) - np.nanmin(gp_)),
             "step_spread_mm": float(np.ptp([abs(r["step"]) for r in rows])) if rows else None}
        m["want"] = {"step_mm": round(st, 5), "tangent_deg": round(tg, 4), "gap_mm": round(gp, 4)}
        good = (bool(rows) and m["tangent_deg"] is not None and abs(m["step_mm"] - st) <= 0.003 and abs(m["tangent_deg"] - tg) <= 0.01
                and abs(m["gap_mm"] - gp) <= 0.025 and m["step_spread_mm"] <= 0.01 and m["gap_spread_mm"] <= 0.05 and m["tangent_spread_deg"] <= 0.02)
        m["passed"] = good
        ok &= good
        got[f"{side} {KINDS[kind]}"] = {k: (round(v, 5) if isinstance(v, float) else v) for k, v in m.items()}
    extra = [r for r in table if (r["side"], r["kind"]) not in want]
    out = {"passed": ok and not extra, "seam_turned_to_the_lines_deg": turn_deg, "cases": got, "unexpected_crossings": len(extra),
           "tolerance": "medians within step 0.003 mm, tangent 0.01 deg, gap 0.025 mm; spreads over the crossings within step 0.01 mm, "
                        "tangent 0.02 deg, gap 0.05 mm"}
    print("selfcheck", json.dumps(out, indent=1), flush=True)
    return out


def main(argv):
    if argv and argv[0] == "selfcheck":
        if not selfcheck()["passed"]:
            raise SystemExit("selfcheck failed")
        return
    if not argv:
        raise SystemExit(__doc__)
    key = argv[0]
    if key not in r13.KEYS and "--design-key" not in argv:
        try:
            import r13b  # noqa: F401  (this record's joint tool: registers R13B in r13.KEYS)
        except Exception as exc:                                          # noqa: BLE001  (a tool under work elsewhere: say so, use R13)
            print(f"r13b.py not importable ({exc!r}): frame, zones and references from R13", flush=True)
    design_key = next((argv[i + 1] for i, a in enumerate(argv) if a == "--design-key"), key if key in r13.KEYS else "R13")
    given = next((argv[i + 1:i + 3] for i, a in enumerate(argv) if a == "--steps"), None)
    if given is not None and len(given) != 2:
        raise SystemExit("--steps INNER.step OUTER.step")
    run(key, design_key, given)


if __name__ == "__main__":
    main(sys.argv[1:])
