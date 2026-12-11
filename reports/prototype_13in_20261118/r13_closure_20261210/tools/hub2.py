"""R13 closure, hub/root work package: the clamped root, the revised split hub and its hardware, the root load resultant.

    ./venv/bin/python reports/prototype_13in_20261118/r13_closure_20261210/tools/hub2.py before
    ./venv/bin/python .../hub2.py R13 [--context MODULE] [--inner STEP] [--outer STEP]

``before``: probes the archived R13 hub halves and root (``outputs/private/full_rotor_13in_20261209/R13/step``) with exact
line probes (vertical and radial grids, inward-normal rays) and the pitch-rotation Boolean; private ``before_probes.json``.

``KEY``: builds the inner blade with its root exactly as ``parts.hub`` does (sizes, shank, collar, flat, spar, the checked
unions) and the revised hub around it, measures it and writes the record:
  * clamped root: each half's split face relieved by ``DELTA`` so the bolt preload goes into the root; the shank and collar
    bores (with the collar's flat) at nominal size; the collar pocket with ``AXIAL`` mm axial clearance on each side;
  * every other root surface inside the hub (the airfoil from its inboard end, the spar cone, the shank beyond the grip) cut
    with at least ``CLEAR`` mm clearance, so nothing but the bores and the flat can bear (one loft through the root piece's
    sections offset in their planes; the clearance measured);
  * each half opened toward its split face over that cutter (the same sections swept along the hub axis), so the roots drop
    into the lower half and the upper half closes over them straight along the axis: checked by sampled straight lifts
    (``lift KEY [--dir STEP_DIR]`` runs that check alone on STEP files). Each half's airfoil cavity is cut once, by its swept
    cutter alone (the loft is not cut as well: the two surfaces nearly coincide and left sliver faces no closed mesh was made of);
    the clamp hardware's wall to that opened cavity is checked as the pattern scan checks the loft;
  * hub ``HUB_D`` x ``HUB_H``; 4 x ISO 4762 M3 from the upper face in counterbores, ISO 7092 washers, ISO 4032 nuts captive in
    hex traps in the lower face, flat facing the rim; the pattern turned to clear the roots with the complete hardware envelopes;
  * motor interface UNRESOLVED (no bore, no pattern).
Private: STEP of both halves, the inner blade with root and each hardware solid, closed STLs (``cad.write_closed_stl``),
probe data, the load resultants and a section picture, in ``outputs/private/r13_closure_20261210/<KEY>/``. Public:
``hub_<KEY>.json`` here (first-party hub values, ratios, verdicts and bands; no root-axis place, CG coordinates, root extent
or exact hub-to-root distance). ``pitch KEY`` repeats the pitch first-contact check alone on the recorded halves and writes
the records again.
A key other than R13 is resolved by ``r13.context`` after importing ``--context MODULE`` (a module of this tools folder that
registers it, e.g. the joint package's R13B); its inner and outer blade STEPs default to ``<private>/<KEY>/step``.
"""
import hashlib
import json
import math
import shutil
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
TOOLS = HERE.parent / "full_rotor_13in_20261209" / "tools"
sys.path[:0] = [str(Path(__file__).resolve().parent), str(TOOLS)]
import r13  # noqa: E402
import parts  # noqa: E402
from pyfoldable.prototype import cad, clevis, clevis_kit, mass  # noqa: E402
from pyfoldable.prototype.design import MATERIALS  # noqa: E402

CODE_SHA256 = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()      # the code as imported: the records' provenance
               for p in (Path(__file__), Path(clevis_kit.__file__), Path(mass.__file__))}
REPO = r13.alt.REPO
ARCHIVE = r13.PRIVATE / "R13"                                  # the archived R13 (before)
PRIVATE = REPO / "outputs/private/r13_closure_20261210"
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


# ------------------------------------------------------------------------------------------------------------ exact probes
class Probe:
    """Exact line probes on one solid: the material segments of a line (kernel line/face intersections, each gap between
    consecutive intersections classified by its midpoint, adjacent material pieces merged)."""

    def __init__(self, shape):
        from OCP.BRepClass3d import BRepClass3d_SolidClassifier
        from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
        self.w = clevis._w(shape)
        self.ix = IntCurvesFace_ShapeIntersector()
        self.ix.Load(self.w, 1e-7)
        self.cl = BRepClass3d_SolidClassifier(self.w)

    def hits(self, p, d, span=200.0):
        from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
        p, d = np.asarray(p, float), np.asarray(d, float) / np.linalg.norm(d)
        p0 = p - 0.5 * span * d
        self.ix.Perform(gp_Lin(gp_Pnt(*p0), gp_Dir(*d)), 0.0, span)
        return p0, d, sorted({round(self.ix.WParameter(i), 9) for i in range(1, self.ix.NbPnt() + 1)})

    def inside(self, q):
        from OCP.gp import gp_Pnt
        from OCP.TopAbs import TopAbs_IN
        self.cl.Perform(gp_Pnt(*map(float, q)), 1e-7)
        return self.cl.State() == TopAbs_IN

    def segments(self, p, d, span=200.0):
        """[(t0, t1)] material along the line p + t d (t from p)."""
        p0, d, ts = self.hits(p, d, span)
        segs = []
        for a, b in zip(ts, ts[1:]):
            if b - a > 1e-7 and self.inside(p0 + 0.5 * (a + b) * d):
                if segs and abs(segs[-1][1] - a) < 1e-9:
                    segs[-1][1] = b
                else:
                    segs.append([a, b])
        return [(a - 0.5 * span, b - 0.5 * span) for a, b in segs]


def z_hits(shape, x, y):
    """Every z where the vertical line (x, y) crosses the solid's surface (the audit's probe)."""
    p0, d, ts = Probe(shape).hits((x, y, 0.0), (0.0, 0.0, 1.0))
    return [round(float(p0[2] + t), 9) for t in ts]


def _keep(best, key, t, where):
    if not math.isfinite(t):                         # a NaN would never be kept and the gate would never see it
        raise clevis.KernelFailure(f"probe reading not finite: {key}")
    if t < best.get(key, (math.inf, None))[0]:
        best[key] = (float(t), where)


def _table(best):
    return {k: {"mm": v[0], "at": v[1]} for k, v in sorted(best.items(), key=lambda kv: kv[1][0])}


def vertical_grid(probe, r_hub, z_lo, z_hi, step=0.25, label=None):
    """Material segments of vertical lines on an x/y grid over the disc. A segment from one outer face (z_lo or z_hi) to a
    cavity is a cover; the smallest cover of each feature (``label``) and the smallest segment of any kind, with places."""
    cover, anyseg = {}, {}
    n = 0
    for x in np.arange(-r_hub + 0.5 * step, r_hub, step):
        for y in np.arange(-r_hub + 0.5 * step, r_hub, step):
            if x * x + y * y > (r_hub - 0.02) ** 2:
                continue
            n += 1
            for a, b in probe.segments((x, y, 0.5 * (z_lo + z_hi)), (0, 0, 1), span=4.0 * (z_hi - z_lo)):
                z0, z1 = a + 0.5 * (z_lo + z_hi), b + 0.5 * (z_lo + z_hi)
                on_lo, on_hi = abs(z0 - z_lo) < 1e-6, abs(z1 - z_hi) < 1e-6
                zc = z1 if on_lo else z0                                   # the cavity end of a cover
                what = label(x, y, zc) if label else "all"
                where = {"x": float(x), "y": float(y), "z0": float(z0), "z1": float(z1)}
                _keep(anyseg, what, z1 - z0, where)
                if on_lo != on_hi:
                    _keep(cover, what, z1 - z0, where)
    return {"lines": n, "step_mm": step, "smallest_cover_by_feature": _table(cover), "smallest_segment_by_feature": _table(anyseg)}


def radial_grid(probe, r_hub, z_lo, z_hi, dphi=0.5, dz=0.1, label=None, thin=0.45):
    """Material segments of horizontal radial lines from the rotor axis. The outermost segment that starts at a cavity and
    ends at the rim is the wall from that cavity to the rim; its smallest value for each feature (the cavity's), and how
    many lines read less than ``thin``."""
    rim, inner, nthin = {}, {}, {}
    n = 0
    for z in np.arange(z_lo + 0.5 * dz, z_hi, dz):
        for phi in np.arange(0.0, 360.0, dphi):
            c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
            segs = [(a + 0.5 * r_hub, b + 0.5 * r_hub) for a, b in probe.segments((0.5 * r_hub * c, 0.5 * r_hub * s, z), (c, s, 0), span=r_hub * 1.5)]
            segs = [(max(a, 0.0), b) for a, b in segs if b > 1e-6]
            n += 1
            for i, (a, b) in enumerate(segs):
                if a < 1e-6:
                    continue
                what = label((a - 0.05) * c, (a - 0.05) * s, z) if label else "all"
                where = {"phi_deg": float(phi), "z": float(z), "r0": float(a), "r1": float(b)}
                _keep(inner, what, b - a, where)
                if i == len(segs) - 1 and abs(b - r_hub) < 1e-3:
                    _keep(rim, what, b - a, where)
                    if b - a < thin:
                        nthin[what] = nthin.get(what, 0) + 1
    return {"lines": n, "dphi_deg": dphi, "dz_mm": dz, "smallest_rim_wall_by_feature": _table(rim), "smallest_segment_by_feature": _table(inner),
            f"rim_lines_below_{thin}_mm_by_feature": nthin}


def normal_rays(shape, probe, area_per_point=0.04, seed=0, label=None, keep=12):
    """Wall thickness anywhere: points spread over the surface (one per ``area_per_point`` mm2 of the mesh, uniform in each
    triangle), each followed along its inward normal to the first exit through the solid (exact face intersections).
    Thin features (knife edges, slivers, thin covers) show as short rays; a smooth wall reads its own thickness."""
    v, f = cad.tessellate(shape, 0.02, 0.1)
    v = np.asarray(v, float)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    nrm = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(nrm, axis=1)
    sign = 1.0 if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() > 0 else -1.0          # outward if the mesh's volume is positive
    nrm = sign * nrm / np.maximum(2.0 * area, 1e-15)[:, None]
    rng = np.random.default_rng(seed)
    cnt = rng.poisson(area / area_per_point)
    idx = np.repeat(np.arange(len(f)), cnt)
    r1, r2 = rng.random(len(idx)), rng.random(len(idx))
    flip = r1 + r2 > 1
    r1[flip], r2[flip] = 1 - r1[flip], 1 - r2[flip]
    pts = a[idx] + r1[:, None] * (b[idx] - a[idx]) + r2[:, None] * (c[idx] - a[idx])
    out = []
    for p, n in zip(pts, nrm[idx]):
        p0, d, ts = probe.hits(p, -n, span=120.0)
        ts = [t - 60.0 for t in ts]
        if not ts:
            continue
        entry = min(ts, key=abs)                       # the surface the point lies on (the mesh is within its tolerance of it)
        ahead = [t for t in ts if t > entry + 1e-7]
        if ahead:
            out.append((ahead[0] - entry, p + entry * d))
    th = np.array([t for t, _ in out])
    whats = [label(*q) if label else "all" for _, q in out]
    by = {}
    for t, (_, q), w in zip(th, out, whats):
        _keep(by, w, t, [float(x) for x in q])
    order = np.argsort(th)[:keep]
    return {"points": len(th), "area_per_point_mm2": area_per_point, "smallest_mm": float(th.min()),
            "smallest_by_feature": _table(by),
            "smallest": [{"t_mm": float(th[i]), "at": [float(x) for x in out[i][1]], "what": whats[i]} for i in order],
            "fraction_below_mm": {str(k): float((th < k).mean()) for k in (0.45, 0.8, 1.2, 1.5)},
            "points_below_0.45_mm_by_feature": {w: int(sum(1 for t, ww in zip(th, whats) if ww == w and t < 0.45)) for w in sorted(set(whats))}}


def pitch_contacts(root_piece, halves, axis_xz, angles=(-2.0, -1.0, -0.5, -0.1, 0.1, 0.5, 1.0, 2.0), label=None):
    """The root piece turned about its shank axis: its common volume with each half, split into solids with where they lie."""
    b3d = cad._b3d()
    xc, zc = axis_xz
    out = {}
    for ang in (0.0,) + tuple(angles):
        rp = root_piece if ang == 0.0 else root_piece.rotate(b3d.Axis((xc, 0.0, zc), (0.0, 1.0, 0.0)), ang)
        row = {}
        for name, h in halves.items():
            com = b3d.Compound(clevis._bool("&", rp, h))
            sol = [s for s in com.solids() if s.volume > 1e-9]
            row[name] = {"volume_mm3": float(sum(s.volume for s in sol)),
                         "solids": [{"volume_mm3": float(s.volume), "centroid": [float(c) for c in s.center()],
                                     "y_range": [float(s.bounding_box().min.Y), float(s.bounding_box().max.Y)],
                                     "what": label(*s.center()) if label else None} for s in sorted(sol, key=lambda s: -s.volume)]}
        out[f"{ang:+g} deg"] = row
        log("pitch", ang, {k: round(v["volume_mm3"], 4) for k, v in row.items()}, [s["what"] for v in row.values() for s in v["solids"][:3]])
    return out


def labeller(z, axis_xz, r_hub, holes, airfoil_y0):
    """Names the feature nearest a point of a hub half (for the probe records): clamp hardware, the collar pocket (over the
    flat or the round part), the shank bore, the airfoil/spar cut, the rim, or the core between the two root ends."""
    xc, zc = axis_xz

    def what(x, y, zz):
        for hx, hy in holes:
            if math.hypot(x - hx, y - hy) < 4.0:
                return "clamp hardware"
        xx, yy = (x, y) if y >= 0 else (-x, -y)                    # blade 2 is blade 1 turned 180 deg about z
        side = "upper" if zz > zc else "lower"
        if math.hypot(x, y) > r_hub - 0.6 and yy > airfoil_y0 - 1.0:
            return f"rim beside the airfoil cut ({side})"
        if yy < z["R_IN"] - 0.3:
            return f"core between the root ends ({side})"
        if yy < z["R_IN"] + z["COLLAR_L"] + 0.3:
            return f"collar pocket, {'over the flat' if side == 'upper' and abs(xx - xc) < 2.8 else 'round part'} ({side})"
        if yy < airfoil_y0 - 0.5:
            return f"shank bore ({side})"
        return f"airfoil/spar cut ({side})"
    return what


def axis_lines(halves, root, axis_xz, z, ys):
    """Vertical lines on the shank axis: every crossing of each body, and the covers (outer face to the first cavity)."""
    xc, _ = axis_xz
    rows = {}
    for y in ys:
        rows[f"y={y:g}"] = {n: z_hits(s, xc, y) for n, s in {**halves, "root": root}.items()}
    return rows


def covers_from(rows):
    """Lower cover = lower half's first cavity crossing above its bottom; upper cover = top face less the upper half's last
    cavity crossing; root/socket gaps from the root's own crossings."""
    out = {}
    for k, r in rows.items():
        lo, up, rt = r["gobek_alt"], r["gobek_ust"], r["root"]
        out[k] = {"lower_cover_mm": lo[1] - lo[0] if len(lo) >= 2 else None, "upper_cover_mm": up[-1] - up[-2] if len(up) >= 2 else None,
                  "gap_below_root_mm": rt[0] - lo[1] if len(lo) >= 2 and rt else None, "gap_above_root_mm": up[-2] - rt[-1] if len(up) >= 2 and rt else None}
    return out


def before():
    """Step 0: the archived R13 hub and root, probed (private ``before_probes.json``)."""
    b3d = cad._b3d()
    pub = json.loads((TOOLS.parent / "hub_R13.json").read_text(encoding="utf-8"))
    priv = json.loads((ARCHIVE / "hub_private.json").read_text(encoding="utf-8"))
    xc, zc = priv["shank_axis_x_mm"], priv["shank_axis_z_mm"]
    s = {n: b3d.import_step(str(ARCHIVE / "step" / f"{n}.step")).solids()[0] for n in ("ic_kanat_kok", "gobek_alt", "gobek_ust", "ic_kanat")}
    z = parts.sizes(None)
    r_hub, h = 0.5 * pub["hub"]["diameter_mm"], pub["hub"]["height_mm"]
    cl = pub["hub"]["clamp"]
    holes = [(0.5 * cl["circle_mm"] * math.cos(math.radians(cl["angle_deg"] + 90 * k)), 0.5 * cl["circle_mm"] * math.sin(math.radians(cl["angle_deg"] + 90 * k)))
             for k in range(cl["count"])]
    y0 = s["ic_kanat"].bounding_box().min.Y
    label = labeller(z, (xc, zc), r_hub, holes, y0)
    halves = {"gobek_alt": s["gobek_alt"], "gobek_ust": s["gobek_ust"]}
    doc = {"what": "archived R13 hub halves and root (full_rotor_13in_20261209), probed before any change", "axis_xz_mm": [xc, zc],
           "hub": {"diameter_mm": 2 * r_hub, "height_mm": h, "clamp": cl}, "airfoil_inboard_end_y_mm": y0}
    rows = axis_lines(halves, s["ic_kanat_kok"], (xc, zc), z, (5.25, 9.0, 12.0))
    doc["axis_lines_z_mm"], doc["axis_covers_mm"] = rows, covers_from(rows)
    log("axis lines", json.dumps(doc["axis_covers_mm"]))
    doc["rim_ligament_through_hole_centres_mm"] = {}
    for name, sh in halves.items():
        p = Probe(sh)
        bb = sh.bounding_box()
        zm = 0.5 * (bb.min.Z + bb.max.Z)
        lig = []
        for hx, hy in holes:
            phi = math.atan2(hy, hx)
            segs = p.segments((0.5 * r_hub * math.cos(phi), 0.5 * r_hub * math.sin(phi), zm), (math.cos(phi), math.sin(phi), 0), span=1.5 * r_hub)
            lig.append(round(segs[-1][1] - segs[-1][0], 6))
        doc["rim_ligament_through_hole_centres_mm"][name] = lig
    log("ligament", doc["rim_ligament_through_hole_centres_mm"])
    for name, sh in halves.items():
        bb = sh.bounding_box()
        p = Probe(sh)
        doc[name] = {"z_range_mm": [bb.min.Z, bb.max.Z]}
        doc[name]["vertical_grid"] = vertical_grid(p, r_hub, bb.min.Z, bb.max.Z, 0.25, label)
        log(name, "vertical", {k: round(v["mm"], 4) for k, v in doc[name]["vertical_grid"]["smallest_cover_by_feature"].items()})
        doc[name]["radial_grid"] = radial_grid(p, r_hub, bb.min.Z, bb.max.Z, 1.0, 0.1, label)
        log(name, "radial", {k: round(v["mm"], 4) for k, v in doc[name]["radial_grid"]["smallest_rim_wall_by_feature"].items()}, doc[name]["radial_grid"]["rim_lines_below_0.45_mm_by_feature"])
        doc[name]["normal_rays"] = normal_rays(sh, p, 0.1, 0, label)
        log(name, "rays", {k: round(v["mm"], 4) for k, v in doc[name]["normal_rays"]["smallest_by_feature"].items()}, doc[name]["normal_rays"]["points_below_0.45_mm_by_feature"])
    root_piece = clevis._solid(clevis._bool("&", s["ic_kanat_kok"], b3d.Pos(-35, -20, -20) * b3d.Box(70, 50, 60, align=(b3d.Align.MIN,) * 3)), "root piece")
    doc["pitch_rotation"] = pitch_contacts(root_piece, halves, (xc, zc), label=label)
    out = PRIVATE / "R13"
    out.mkdir(parents=True, exist_ok=True)
    (out / "before_probes.json").write_text(json.dumps(doc, indent=1, default=float) + "\n", encoding="utf-8")
    log("written", out / "before_probes.json")
    return doc



# ------------------------------------------------------------------------------------------------------------ the revision
HUB_D, HUB_H = 35.0, 14.0      # was 33 x 12: the collar's lower cover 0.35 -> 1.5 mm, the flat's 1.10 -> 2.25 mm (load path, layers)
DELTA = 0.40                   # split-face relief per half: coordinator's start 0.30; 0.40 makes each half 6.6 mm = 33 layers of 0.2 mm
AXIAL = 0.10                   # collar pocket axial clearance on each side (the outboard shoulder is the pull-out restraint)
CLEAR = 0.30                   # every root surface inside the hub other than the bores and the flat
SHIFT = 0.75                   # in-plane offset of the root sections lofted into the cutter: the root's surface leans along the span
                               # where it leaves the shank, so a smaller in-plane offset measured below CLEAR normal; >= CLEAR measured
SECTION_STEP = 0.25            # spacing of those sections along the span [mm]
WALL = 0.5                     # wall asked between a hardware envelope and any root cavity (as the archived scan)
CIRCLE = 27.0                  # bolt circle (unchanged)
LAYER = 0.2                    # the print model's layer: depths from a bed face are whole layers
TOL_D = 0.15                   # ASSUMPTION: printed diameters of the bores and of the root within +-0.15 mm (not measured)
MU = 0.3                       # ASSUMPTION: PLA on PLA static friction for the friction row only (not measured)
HW = {
    "screw": {"standard": "ISO 4762 hexagon socket head cap screw", "thread": "M3", "pitch_mm": 0.5, "head_diameter_mm": 5.5,
              "head_height_mm": {"max": 3.0, "min": 2.86}, "socket_mm": 2.5, "socket_depth_min_mm": 1.3,
              "length_limits_mm": {8: [7.71, 8.29], 10: [9.71, 10.29], 12: [11.65, 12.35], 16: [15.65, 16.35], 20: [19.58, 20.42]},
              "material": "steel, property class 8.8 or A2-70 (either: the clamp is set by the printed parts, not the screw)"},
    "washer": {"standard": "ISO 7092 plain washer, small series", "size": "M3", "inner_diameter_mm": 3.2, "outer_diameter_mm": 6.0,
               "outer_diameter_min_mm": 5.7, "thickness_mm": {"nominal": 0.5, "min": 0.45, "max": 0.55}},
    "nut": {"standard": "ISO 4032 hexagon nut, style 1", "thread": "M3", "across_flats_mm": 5.5, "across_corners_min_mm": 6.01,
            "height_mm": {"max": 2.4, "min": 2.15}},
    "source": "ISO 4762:2004, ISO 7092:2000 and ISO 4032:1999 tables, read on 2026-12-11 in the standards' public previews "
              "(cdn.standards.iteh.ai) and distributor tables (fasteners.eu); check the bought parts with a caliper",
    "clearance_hole_mm": 3.4, "clearance_hole_note": "ISO 273 medium series for M3 (as the archived hub)",
    "counterbore_diameter_mm": 6.4, "counterbore_note": "washer 6.0 + 0.2 mm radial print allowance; the head (5.5) sits inside the washer",
    "trap_across_flats_mm": 5.7, "trap_note": "nut 5.5 + 0.1 mm on each flat (print allowance for a vertical hex hole; to confirm on the print)",
    "key": "2.5 mm hexagon key (ISO 2936)", "key_free_length_mm": 25.0, "access_diameter_mm": 6.4,
}


def gap_window():
    """Split gap after seating, from the governing (tightest) element: g = 2 DELTA + max(D_root - D_bore). With every printed
    diameter within +-TOL_D the misfit of an element lies within +-2 TOL_D."""
    e = 2.0 * TOL_D
    return {"min": 2 * DELTA - e, "nominal": 2 * DELTA, "max": 2 * DELTA + e}


def bolt_stack():
    """Counterbore depth c (from the upper outer face) and nut-trap depth t (from the lower outer face), whole layers, for each
    standard length: the head never above the upper face, the tip never beyond the lower face, the nut fully engaged with one
    pitch of the (chamfered) tip beyond it, over the outer-face distance S = HUB_H - 2 DELTA + g and the hardware limits.
    The feasible length with the thickest of the two floors (counterbore and trap to the split face) is chosen."""
    sc, wa, nu = HW["screw"], HW["washer"], HW["nut"]
    g = gap_window()
    s_min, s_max = HUB_H - 2 * DELTA + g["min"], HUB_H - 2 * DELTA + g["max"]
    half = 0.5 * HUB_H - DELTA
    w_lo, w_hi, k_hi, m_lo, m_hi = wa["thickness_mm"]["min"], wa["thickness_mm"]["max"], sc["head_height_mm"]["max"], nu["height_mm"]["min"], nu["height_mm"]["max"]
    rows = {}
    for L, (l_lo, l_hi) in sc["length_limits_mm"].items():
        best = None
        for c in np.arange(LAYER, half, LAYER):
            c = round(float(c), 6)
            if c - w_hi - k_hi < 0.0 or c - w_lo + l_hi > s_min:            # head proud / tip beyond the lower face
                continue
            t = math.ceil(round((s_max - (c - w_hi + l_lo) + m_hi + sc["pitch_mm"]) / LAYER, 6)) * LAYER
            if t >= half:
                continue
            row = {"counterbore_depth_mm": c, "trap_depth_mm": round(t, 6), "upper_floor_mm": round(half - c, 6), "lower_floor_mm": round(half - t, 6)}
            if best is None or min(row["upper_floor_mm"], row["lower_floor_mm"]) > min(best["upper_floor_mm"], best["lower_floor_mm"]):
                best = row
        if best is None:
            rows[L] = {"feasible": False}
            continue
        c, t = best["counterbore_depth_mm"], best["trap_depth_mm"]
        best.update(feasible=True,
                    head_below_upper_face_mm=[round(c - w_hi - k_hi, 3), round(c - w_lo - sc["head_height_mm"]["min"], 3)],
                    tip_below_lower_face_mm=[round(s_min - (c - w_lo + l_hi), 3), round(s_max - (c - w_hi + l_lo), 3)],
                    tip_beyond_nut_mm=[round((c - w_hi + l_lo) - (s_max - t + m_hi), 3), round((c - w_lo + l_hi) - (s_min - t + m_lo), 3)],
                    thread_engaged_mm=[m_lo, m_hi], engagement="the whole nut height at every limit")
        rows[L] = best
    ok = {L: r for L, r in rows.items() if r["feasible"]}
    L = max(ok, key=lambda k: min(ok[k]["upper_floor_mm"], ok[k]["lower_floor_mm"]))
    return {"length_mm": L, "rows": rows, "outer_face_distance_mm": [s_min, s_max], "gap_mm": g}


RIM_MIN = 0.45                 # smallest load-bearing cover or wall (the probes' flag; two extrusion lines are about 0.8 mm)
FEATHER = "rim beside the airfoil cut"   # where the relieved cavity leaves the rim at a shallow angle: a knife edge, no load


def rim_margins():
    """The clamp hardware to the rim, from first-party sizes: counterbore and trap (a flat facing the rim, so its nearest
    corners sit 30 deg off the radial line) to the hub's circle; the washer inside its counterbore, the nut inside its trap.
    Raises below ``RIM_MIN`` or on a misfit (the audit's washer beyond the rim)."""
    cr, r_hub = 0.5 * CIRCLE, 0.5 * HUB_D
    a = HW["trap_across_flats_mm"] / math.sqrt(3.0)
    trap = max(math.hypot(cr + a * math.cos(math.radians(t)), a * math.sin(math.radians(t))) for t in range(30, 360, 60))
    m = {"counterbore_to_rim_mm": round(r_hub - cr - 0.5 * HW["counterbore_diameter_mm"], 4), "trap_corner_to_rim_mm": round(r_hub - trap, 4),
         "washer_inside_counterbore_on_radius_mm": round(0.5 * (HW["counterbore_diameter_mm"] - HW["washer"]["outer_diameter_mm"]), 4),
         "nut_inside_trap_on_each_flat_mm": round(0.5 * (HW["trap_across_flats_mm"] - HW["nut"]["across_flats_mm"]), 4)}
    if not (all(m[k] >= RIM_MIN for k in ("counterbore_to_rim_mm", "trap_corner_to_rim_mm"))             # all(): a NaN fails,
            and all(m[k] >= 0.0 for k in ("washer_inside_counterbore_on_radius_mm", "nut_inside_trap_on_each_flat_mm"))):  # min() could drop it
        raise SystemExit(f"clamp hardware beyond or within {RIM_MIN} mm of the rim: {m}")
    return m


def gate_sections(m):
    """Every probed cover, rim wall and wall, by feature, at least ``RIM_MIN`` (the feather edge excepted), and the rim walls
    through the hole centres too; NaN fails. Raises with the offenders."""
    low = {}
    for h, p in m["probes"].items():
        for fam, table in (("vertical_grid", "smallest_cover_by_feature"), ("radial_grid", "smallest_rim_wall_by_feature"), ("normal_rays", "smallest_by_feature")):
            low.update({f"{h} {fam} {k}": v["mm"] for k, v in p[fam][table].items() if not k.startswith(FEATHER) and not v["mm"] >= RIM_MIN})
    low.update({f"rim wall through the hole centres, {k}": v for k, v in m["hole_lines_rim_wall_mm"].items() if not all(x >= RIM_MIN for x in v)})
    if low:
        raise SystemExit(f"load-bearing covers or walls below {RIM_MIN} mm: {low}")
    return {"rule_mm": RIM_MIN, "exempt": FEATHER + " (knife edge where the relieved cavity leaves the rim)", "checked": True}


def first_contact(gap, hi, step, rate, touch=1e-3, min_step=1e-3):
    """First angle in (0, hi] deg where ``gap(t)`` (mm) reaches ``touch``, or None. Sampled every ``step``; an interval between
    clear samples is split until they rule a contact out inside it: a point of the turning piece moves at most ``rate`` mm per
    radian (its largest distance from the axis), so there gap >= (g0 + g1) / 2 - rate * width / 2. A touching sample's interval
    is split down to ``min_step`` deg, from the left, so the first contact is found, not a later one. Below ``min_step`` an
    interval with a clear end counts as clear: inside it the gap stays above ``touch`` less rate * min_step / 2, so no true
    contact is passed over while that is below ``touch`` (checked)."""
    if not rate * math.radians(min_step) / 2.0 < touch:
        raise ValueError(f"min_step {min_step} deg too coarse for a rate of {rate} mm per radian")
    n = [0]

    def g(t):
        n[0] += 1
        v = gap(t)
        if not math.isfinite(v):
            raise clevis.KernelFailure(f"gap not finite at {t} deg")
        return v

    def search(a, ga, b, gb):                       # the first touching angle in (a, b]; ga is clear
        if gb > touch and 0.5 * (ga + gb) - 0.5 * rate * math.radians(b - a) > touch:
            return None
        if b - a <= min_step:
            return b if gb <= touch else None
        mid = 0.5 * (a + b)
        gm = g(mid)
        if gm <= touch:
            return search(a, ga, mid, gm)
        left = search(a, ga, mid, gm)
        return left if left is not None else search(mid, gm, b, gb)

    a, ga = 0.0, g(0.0)
    if ga <= touch:
        return {"deg": 0.0, "gap_evaluations": n[0]}
    for b in [min(hi, step * k) for k in range(1, int(math.ceil(hi / step - 1e-9)) + 1)]:
        gb = g(b)
        t = search(a, ga, b, gb)
        if t is not None:
            return {"deg": round(t, 4), "gap_evaluations": n[0]}
        a, ga = b, gb
    return {"deg": None, "no_contact_between_samples": True, "up_to_deg": hi, "gap_evaluations": n[0]}


def _code_sha():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def _hexagon(b3d, x, y, z0, z1, af, facing_deg):
    """Hex prism, across flats ``af``, one flat's normal at ``facing_deg`` (radially outward: the flat faces the rim)."""
    rc = af / math.sqrt(3.0)
    pts = [(x + rc * math.cos(math.radians(facing_deg + 30 + 60 * k)), y + rc * math.sin(math.radians(facing_deg + 30 + 60 * k)), z0) for k in range(6)]
    return b3d.Solid.extrude(b3d.Face(b3d.Wire.make_polygon(pts, close=True)), (0, 0, z1 - z0))


def _zc(b3d, x, y, z0, z1, r):
    return b3d.Pos(x, y, z0) * b3d.Solid.make_cylinder(r, z1 - z0)


def bolt_places(pattern):
    """Bolt centres and angles: ``pattern`` is a single angle (four bolts 90 deg apart, the archived rule) or the two pair angles
    (a, b) of a pattern symmetric under the 180 deg turn that maps one blade on the other (bolts at a, b, a + 180, b + 180)."""
    angs = [pattern + 90 * k for k in range(4)] if isinstance(pattern, (int, float)) else [pattern[0], pattern[1], pattern[0] + 180, pattern[1] + 180]
    return [(0.5 * CIRCLE * math.cos(math.radians(a)), 0.5 * CIRCLE * math.sin(math.radians(a)), a) for a in angs]


def hardware_cavities(b3d, zc, pattern, stack, grow=0.0):
    """Per bolt: the clearance hole through both halves, the counterbore from the upper face, the hex trap from the lower face
    (all grown by ``grow``); {"upper": [...], "lower": [...], "all": [...]}."""
    c, t = stack["counterbore_depth_mm"], stack["trap_depth_mm"]
    top, bot = zc + 0.5 * HUB_H, zc - 0.5 * HUB_H
    out = {"upper": [], "lower": [], "all": []}
    for x, y, a in bolt_places(pattern):
        hole = _zc(b3d, x, y, bot - 1.0, top + 1.0, 0.5 * HW["clearance_hole_mm"] + grow)
        cb = _zc(b3d, x, y, top - c - grow, top + 1.0, 0.5 * HW["counterbore_diameter_mm"] + grow)
        trap = _hexagon(b3d, x, y, bot - 1.0, bot + t + grow, HW["trap_across_flats_mm"] + 2 * grow, a)
        out["upper"] += [hole, cb]
        out["lower"] += [hole, trap]
        out["all"] += [hole, cb, trap]
    return out


def hardware_solids(b3d, zc, pattern, stack):
    """The clamp hardware in its nominal tightened place (halves at their drawn places, gap 2 DELTA): plain envelopes
    (head with its hex socket, shank at the thread's nominal diameter, washer, nut as a sharp hexagon with a 3.0 mm hole)."""
    sc, wa, nu = HW["screw"], HW["washer"], HW["nut"]
    c, L = stack["counterbore_depth_mm"], stack["length_mm"]
    top = zc + 0.5 * HUB_H
    t = stack["trap_depth_mm"]
    bot = zc - 0.5 * HUB_H
    out = {}
    for i, (x, y, a) in enumerate(bolt_places(pattern), start=1):
        floor = top - c
        w0, w1 = floor, floor + wa["thickness_mm"]["nominal"]
        head = _zc(b3d, x, y, w1, w1 + sc["head_height_mm"]["max"], 0.5 * sc["head_diameter_mm"])
        head = clevis._solid(clevis._bool("-", head, _hexagon(b3d, x, y, w1 + sc["head_height_mm"]["max"] - sc["socket_depth_min_mm"], w1 + 4.0, sc["socket_mm"], a)), "screw head")
        screw = clevis._solid(clevis._bool("+", head, _zc(b3d, x, y, w1 - L, w1 + 0.01, 0.5 * 3.0)), "screw")
        washer = clevis._solid(clevis._bool("-", _zc(b3d, x, y, w0, w1, 0.5 * wa["outer_diameter_mm"]), _zc(b3d, x, y, w0 - 1, w1 + 1, 0.5 * wa["inner_diameter_mm"])), "washer")
        n1 = bot + t
        nut = clevis._solid(clevis._bool("-", _hexagon(b3d, x, y, n1 - nu["height_mm"]["max"], n1, nu["across_flats_mm"], a), _zc(b3d, x, y, n1 - 5, n1 + 1, 1.5)), "nut")
        out[f"m3_vida_{i}"], out[f"m3_pul_{i}"], out[f"m3_somun_{i}"] = screw, washer, nut
    return out


def resolve(key, argv):
    """Context, inner and outer blade STEPs of a key (R13: the archived record; another key: a module that registers it)."""
    import importlib
    opt = {argv[i]: argv[i + 1] for i in range(0, len(argv) - 1) if argv[i].startswith("--")}
    if "--context" in opt:
        importlib.import_module(opt["--context"])
    c = r13.context(key)
    def first(*paths):
        return next((Path(p) for p in paths if Path(p).exists()), None)
    inner = Path(opt["--inner"]) if "--inner" in opt else first(PRIVATE / key / "step" / "ic_kanat.step", r13.PRIVATE / key / "step" / "ic_kanat.step")
    outer = Path(opt["--outer"]) if "--outer" in opt else first(PRIVATE / key / "print" / "dis_kanat.step", PRIVATE / key / "step" / "dis_kanat.step",
                                                                 r13.PRIVATE / key / "print" / "dis_kanat.step", r13.PRIVATE / key / "step" / "dis_kanat.step")
    if inner is None or outer is None:
        raise SystemExit(f"{key}: inner or outer blade STEP not found (give --inner/--outer)")
    return c, inner, outer


def root_of(b3d, d, inner):
    """The inner blade with its root, exactly as ``parts.hub`` builds it (sizes, shank, collar with its flat, spar, the two
    checked unions); also the pieces the hub is cut with."""
    z = parts.sizes(d)
    r0 = z["R_SOCKET"] + 2.0 * z["scale_to_s95r"]
    rc = clevis._root_chord(d)
    sec = cad.section_points(d, r0, chord_mm=rc(r0))
    xc, zc = float(0.5 * (sec[:, 0].min() + sec[:, 0].max())), float(0.5 * (sec[:, 2].min() + sec[:, 2].max()))
    along_y = lambda body, y0: b3d.Pos(xc, y0, zc) * (b3d.Rot(-90.0, 0.0, 0.0) * body)       # noqa: E731
    shank = along_y(b3d.Solid.make_cylinder(0.5 * z["SHANK_D"], z["R_SOCKET"] - z["R_IN"]), z["R_IN"])
    spar = along_y(b3d.Solid.make_cone(0.5 * z["SHANK_D"], 0.5 * z["SPAR_TIP_D"], z["R_SPAR"] - z["R_SOCKET"]), z["R_SOCKET"])
    collar = along_y(b3d.Solid.make_cylinder(0.5 * z["COLLAR_D"], z["COLLAR_L"]), z["R_IN"])
    flat_cut = b3d.Pos(xc, z["R_IN"] + 0.5 * z["COLLAR_L"], zc + 0.5 * z["COLLAR_D"] - 0.5 * z["FLAT"]) * b3d.Box(z["COLLAR_D"] + 2.0, z["COLLAR_L"] + 0.02, z["FLAT"])
    collar = clevis._bool("-", collar, flat_cut)
    cut_y = z["R_SPAR"] + 5.0
    keep = b3d.Pos(0.0, cut_y - 100.0, 0.0) * b3d.Box(400.0, 200.0, 400.0)
    near, rest = clevis._solid(clevis._bool("&", inner, keep), "root piece"), clevis._solid(clevis._bool("-", inner, keep), "blade outboard of the root piece")
    root_piece = parts.union_checked(near, (shank, spar, collar), "root piece with its shank, spar and collar")
    root = parts.union_checked(root_piece, (rest,), "inner blade with its root shank")
    return {"z": z, "xc": xc, "zc": zc, "along_y": along_y, "shank": shank, "spar": spar, "collar": clevis._solid(collar, "collar"),
            "near": near, "root_piece": root_piece, "root": root, "airfoil_y0": float(near.bounding_box().min.Y)}


def cavities(b3d, R):
    """The root cavity of blade 1 in the hub: the analytic bores (nominal), pocket with its flat and the reliefs; the airfoil
    piece clipped to the hub (measured against) and its lofted offset cutter (``airfoil_cavity``)."""
    z, xc, zc, along_y = R["z"], R["xc"], R["zc"], R["along_y"]
    y_p0, y_p1 = z["R_IN"] - AXIAL, z["R_IN"] + z["COLLAR_L"] + AXIAL
    y_grip = R["airfoil_y0"] - CLEAR - 0.05              # the grip ends where the relief starts: CLEAR (+ 0.05) before the airfoil
    pocket = along_y(b3d.Solid.make_cylinder(0.5 * z["COLLAR_D"], y_p1 - y_p0), y_p0)
    fill = b3d.Pos(xc, 0.5 * (y_p0 + y_p1), zc + 0.5 * z["COLLAR_D"] - z["FLAT"] + 0.5 * (z["FLAT"] + 1.0)) * b3d.Box(z["COLLAR_D"] + 2.0, y_p1 - y_p0 + 0.02, z["FLAT"] + 1.0)
    pocket = clevis._solid(clevis._bool("-", pocket, fill), "collar pocket with its flat")
    bore = along_y(b3d.Solid.make_cylinder(0.5 * z["SHANK_D"], y_grip + 0.05 - y_p0 + 0.5), y_p0 - 0.5)   # ends inside the relief: no shared plane
    y_end = 0.5 * HUB_D + 2.0
    clip = b3d.Pos(0.0, 0.5 * (R["airfoil_y0"] - 1.0 + y_end), zc) * b3d.Box(60.0, y_end - R["airfoil_y0"] + 1.0, 60.0)
    airfoil = clevis._solid(clevis._bool("&", R["near"], clip), "airfoil piece inside the hub")
    # one cutter for the shank beyond the grip, the spar cone and the airfoil: sections of the whole root piece (their union)
    loft = airfoil_cavity(b3d, R["root_piece"], R["airfoil_y0"], y_end, y_grip)
    inside = max(clevis.volume(clevis._bool("-", airfoil, loft)), clevis.volume(clevis._bool("-", along_y(b3d.Solid.make_cone(0.5 * z["SHANK_D"], 0.5 * z["SHANK_D"] - (y_end - z["R_SOCKET"]) * 0.5 * (z["SHANK_D"] - z["SPAR_TIP_D"]) / (z["R_SPAR"] - z["R_SOCKET"]), y_end - z["R_SOCKET"]), z["R_SOCKET"]), loft)))
    if inside > clevis.OVERLAP_MM3:
        raise SystemExit(f"the root cutter leaves {inside:.3f} mm3 of the airfoil or spar outside it")
    # the same sections opened toward the split face: what a straight drop of the root into the lower half (and of the upper
    # half onto the root) sweeps through; the offset loft alone follows the twisted airfoil and left each half over or under its edges
    shadow = {k: airfoil_cavity(b3d, R["root_piece"], R["airfoil_y0"], y_end, y_grip, shadow=(s, zc + s * SHADOW_BEYOND))
              for k, s in (("shadow_up", 1.0), ("shadow_down", -1.0))}
    return {"analytic": [pocket, bore], "airfoil": airfoil, "airfoil_cutter": loft, "y_grip_end": y_grip, "y_pocket": [y_p0, y_p1], **shadow}


SHADOW_BEYOND = 12.0           # the swept cutters end this far past the root axis: beyond every section and the hub's faces (+-7)
SHADOW_N = (200, 24, 32)       # points of a swept section on its envelope, on each side, across the top (corners at the same index
                               # in every section, so the ruled loft does not twist across them; the top corners lie beyond the half)
SHADOW_DENSE = 2400            # points of the offset section the envelope is read from (chords of 96 lay up to ~0.05 mm inside it)


def shadow_ring(q, sense, z_lim, n=SHADOW_N, m=1200):
    """Section ring ``q`` (closed, one y) with everything beyond it along z up to ``z_lim``: sense +1 the region above its lower
    envelope (the lower half must leave it open for the root to drop in), -1 below its upper envelope (the upper half). The envelope
    is read on ``m`` vertical lines from its least to its greatest x and resampled by arc length; then the side at the greatest x,
    the top at ``z_lim`` and the side at the least x, each with its fixed count of points (``n``), starting at the envelope's first point."""
    x, z = q[:, 0], q[:, 2]
    x1, z1 = np.roll(x, -1), np.roll(z, -1)
    xs = np.linspace(x.min(), x.max(), m)
    env = np.empty(m)
    for i, xv in enumerate(xs):
        k = (np.minimum(x, x1) <= xv) & (xv <= np.maximum(x, x1))
        dx = x1[k] - x[k]
        flat = np.abs(dx) <= 1e-12
        zz = np.concatenate([z[k][~flat] + (xv - x[k][~flat]) / dx[~flat] * (z1[k][~flat] - z[k][~flat]), z[k][flat], z1[k][flat]])
        env[i] = zz.min() if sense > 0 else zz.max()
    if np.any(sense * (z_lim - z) < 0.5):                     # the swept outline would cross itself
        raise clevis.KernelFailure(f"section at y = {q[0, 1]:.2f} reaches within 0.5 mm of the sweep's end z = {z_lim:.2f}")
    ne, ns, nt = n
    e = np.column_stack([xs, env])
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))])
    u = np.linspace(0.0, s[-1], ne)
    inner = lambda a, b, k: a + np.outer(np.linspace(0.0, 1.0, k + 2)[1:-1], b - a)     # noqa: E731  k points strictly between a and b
    c0, c1, c2, c3 = np.array([xs[-1], env[-1]]), np.array([xs[-1], z_lim]), np.array([xs[0], z_lim]), np.array([xs[0], env[0]])
    poly = np.vstack([np.column_stack([np.interp(u, s, e[:, 0]), np.interp(u, s, e[:, 1])]), inner(c0, c1, ns), [c1], inner(c1, c2, nt), [c2], inner(c2, c3, ns)])
    px, pz = poly[:, 0], poly[:, 1]
    out = np.column_stack([px, np.full(len(px), q[0, 1]), pz])
    if 0.5 * float(np.sum(px * np.roll(pz, -1) - np.roll(px, -1) * pz)) < 0:      # the orientation ``airfoil_cavity`` gives its rings
        out = np.roll(out[::-1], 1, axis=0)
    return out


def airfoil_cavity(b3d, blade, y0, y_end, y_cap, d=None, step=None, n=96, shadow=None):
    """The airfoil's cavity in the hub as ONE smooth cutter: the blade's sections every ``step`` from its inboard end to beyond
    the rim, each offset in its plane by ``d`` (kernel 2D offset of the section sampled as a polygon, round joins), resampled
    and lofted; the first section repeated at ``y_cap``, before the inboard end. Translated copies of the blade's own skin (tried first)
    defeat the kernel: shifted copies of one spline surface meet at grazing angles and several cuts came back wrong or failed."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeOffset, BRepOffsetAPI_ThruSections
    from OCP.GeomAbs import GeomAbs_Arc
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    from OCP.TopoDS import TopoDS
    d, step = d or SHIFT, step or SECTION_STEP

    def area(q):
        return 0.5 * float(np.sum(q[:, 0] * np.roll(q[:, 2], -1) - np.roll(q[:, 0], -1) * q[:, 2]))

    def ring(w, y, k=None):
        q = np.array([tuple(w.position_at(t)) for t in np.linspace(0.0, 1.0, k or n, endpoint=False)])
        q[:, 1] = y
        if area(q) < 0:
            q = q[::-1]
        q = np.roll(q, -int(np.argmin(q[:, 0])), axis=0)            # one seam for every section: the point of least x
        return q
    rings = []
    for y in np.arange(y0 + 0.01, y_end + 1.5 * step, step):          # past the clipped piece's end
        op = BRepAlgoAPI_Section(clevis._w(blade), gp_Pln(gp_Pnt(0, float(y), 0), gp_Dir(0, 1, 0)), False)
        op.Build()
        wires = b3d.Wire.combine(b3d.Compound(op.Shape()).edges())
        if len(wires) != 1 or not wires[0].is_closed:
            raise clevis.KernelFailure(f"section of the blade at y = {y:.2f}: {len(wires)} wires")
        poly = b3d.Wire.make_polygon([tuple(v) for v in ring(wires[0], float(y))], close=True)
        a0 = abs(area(ring(poly, float(y))))
        for sign in (1.0, -1.0):
            o = BRepOffsetAPI_MakeOffset(poly.wrapped, GeomAbs_Arc)
            o.Perform(sign * d)
            if o.IsDone() and not o.Shape().IsNull():
                ow = b3d.Wire(TopoDS.Wire_s(o.Shape()))
                q = ring(ow, float(y))
                if abs(area(q)) > a0:
                    rings.append(q if shadow is None else shadow_ring(ring(ow, float(y), SHADOW_DENSE), *shadow))
                    break
        else:
            raise clevis.KernelFailure(f"in-plane offset of the section at y = {y:.2f} failed")
    first = rings[0].copy()
    first[:, 1] = y_cap                               # a cap coplanar with the bore's end defeated the cut: the bore ends inside
    ts = BRepOffsetAPI_ThruSections(True, True, 1e-6)        # ruled: a smooth loft overshot between the repeated cap ring and the next (pinched skin)
    for q in [first] + rings:
        ts.AddWire(b3d.Wire([b3d.Edge.make_spline([tuple(v) for v in q], periodic=True)]).wrapped)
    ts.Build()
    if not ts.IsDone():
        raise clevis.KernelFailure("airfoil cavity loft failed")
    return clevis._solid(ts.Shape(), "airfoil cavity loft")


def _turn(b3d, s):
    return (s if hasattr(s, "rotate") else b3d.Compound(s)).rotate(b3d.Axis.Z, 180.0)


def _near(a, b, gap=0.0):
    """Bounding boxes of ``a`` and ``b`` within ``gap`` of each other (a pair farther apart needs no Boolean)."""
    p, q = a.bounding_box(), b.bounding_box()
    return all(getattr(p.min, k) - gap <= getattr(q.max, k) and getattr(q.min, k) - gap <= getattr(p.max, k) for k in "XYZ")


def _overlap(prims, bodies):
    """Overlap volume of each primitive with each body, one pair at a time (a compound of overlapping solids as a Boolean
    argument has come back empty here, silently), each pair by ``clevis.contact``: None (unresolved) is never clear."""
    total = 0.0
    for a in prims:
        for b in bodies:
            if not _near(a, b):
                continue
            v = clevis.contact(a, b)
            if v is None:
                return None
            total += v if v > clevis.OVERLAP_MM3 else 0.0
    return total


SPREAD_DEG = (60.0, 120.0)     # the two bolt pairs' angular separation allowed (90: the archived square pattern)


def scan_pattern(b3d, R, C, stack, step=1.0):
    """The bolt pattern, symmetric under the 180 deg turn that maps one blade's root on the other's (so both roots are clamped
    alike): for each angle of one bolt pair (bolts at phi and phi + 180), the wall from its complete hardware (hole, counterbore
    with washer and head, trap) to every root cavity of both blades (exact distances; to the airfoil piece less SHIFT, the most
    its cutter reaches beyond it: conservative). Two pair angles with walls of at least WALL, spread within SPREAD_DEG, the largest smallest wall first
    (ties: nearest 90 deg). The chosen pattern is then checked as asked: envelopes grown by WALL by checked Booleans, and the key-access cylinders against both inner blades."""
    zc = R["zc"]
    cav = C["analytic"] + [_turn(b3d, s) for s in C["analytic"]]
    air = [C["airfoil_cutter"], _turn(b3d, C["airfoil_cutter"])]
    piece = [C["airfoil"], _turn(b3d, C["airfoil"])]               # the scan reads the piece less SHIFT (distances to the loft are slow)
    walls = {}
    for phi in np.arange(0.0, 180.0, step):
        prims = hardware_cavities(b3d, zc, (phi, phi + 90.0), stack)                 # bolts 0 and 2 are the pair at phi
        pair = prims["all"][:3]          # bolt 0 at phi; its twin at phi + 180 sees the same cavities turned (the set is symmetric)
        w = min([_dist(a, b) for a in pair for b in cav if _near(a, b, 3.0)] + [_dist(a, b) - SHIFT for a in pair for b in piece if _near(a, b, 3.0)] + [9.0])
        walls[round(float(phi), 3)] = w
    ok = [a for a, w in walls.items() if w >= WALL]
    log("pair walls >= WALL at", ok)
    best = None
    for a in ok:
        for b in ok:
            sep = (b - a) % 180.0
            if SPREAD_DEG[0] <= sep <= SPREAD_DEG[1]:
                score = (min(walls[a], walls[b]), -abs(sep - 90.0))
                if best is None or score > best[0]:
                    best = (score, (a, a + sep))
    if best is None:
        raise SystemExit(f"no 180-deg symmetric M3 pattern with {WALL} mm wall to the roots and pairs {SPREAD_DEG} deg apart: {walls}")
    pattern = best[1]
    acc = [_zc(b3d, x, y, zc + 0.5 * HUB_H, zc + 0.5 * HUB_H + HW["key_free_length_mm"] + 5.0, 0.5 * HW["access_diameter_mm"]) for x, y, _ in bolt_places(pattern)]
    check = {"bores_pocket_reliefs_mm3": _overlap(hardware_cavities(b3d, zc, pattern, stack, WALL)["all"], cav),
             "airfoil_mm3": _overlap(hardware_cavities(b3d, zc, pattern, stack, WALL)["all"], air),
             "key_access_mm3": _overlap(acc, [R["root_piece"], _turn(b3d, R["root_piece"])])}
    log("pattern", pattern, "walls", round(walls[pattern[0]], 3), round(walls[round(pattern[1] % 180.0, 3)], 3), "grown check", check)
    if not all(v is not None and v <= 1e-6 for v in check.values()):
        raise SystemExit(f"the chosen pattern {pattern} fails the grown-envelope check: {check}")
    return {"pair_wall_mm": walls, "pairs_clear_deg": ok, "angle_deg": [float(pattern[0]), float(pattern[1])], "separation_deg": float(pattern[1] - pattern[0]),
            "wall_mm": min(walls[pattern[0]], walls[round(pattern[1] % 180.0, 3)]), "grown_envelope_check_mm3": check,
            "square_pattern_note": "no turn of the archived square (90 deg) pattern leaves 0.5 mm between the complete hardware and both roots: one pair "
                                   "meets the collar pocket where the other clears the airfoil (1 deg scan)"}


def _dist_at(a, b):
    """Distance and the two nearest points (private record)."""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    x = BRepExtrema_DistShapeShape(clevis._w(a), clevis._w(b))
    if not x.IsDone():
        raise clevis.KernelFailure("distance not computed")
    p, q = x.PointOnShape1(1), x.PointOnShape2(1)
    if not math.isfinite(x.Value()):                         # min() and "<" would let a NaN pass every gate
        raise clevis.KernelFailure("distance not finite")
    return {"mm": float(x.Value()), "on_first": [p.X(), p.Y(), p.Z()], "on_second": [q.X(), q.Y(), q.Z()]}


def _dist(a, b):
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    x = BRepExtrema_DistShapeShape(clevis._w(a), clevis._w(b))
    if not x.IsDone() or not math.isfinite(x.Value()):
        raise clevis.KernelFailure("distance not computed")
    return float(x.Value())


CUT_TOL_MM3 = 0.01


def _fuzzy_cut(a, b, fuzz):
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.TopTools import TopTools_ListOfShape
    op, la, lb = BRepAlgoAPI_Cut(), TopTools_ListOfShape(), TopTools_ListOfShape()
    la.Append(clevis._w(a))
    lb.Append(clevis._w(b))
    op.SetArguments(la)
    op.SetTools(lb)
    op.SetFuzzyValue(fuzz)
    op.Build()
    if not op.IsDone() or op.Shape().IsNull():
        raise clevis.KernelFailure("fuzzy cut did not complete")
    return op.Shape()


CUTS = {}


def cut_checked(body, tool, what, nudge=None):
    """``body`` less ``tool``, accepted only when the volume it removes equals the common volume of the two, read by their
    common or else as the tool less what the body cuts from it (two different operations agree). The kernel has returned a body of 1 mm3 from such a cut here, with no error. On disagreement: the cut
    with a fuzzy value of 1e-5 mm, then (``nudge``: a tool moved by a few micrometres) the nudged tool; else KernelFailure."""
    v0 = clevis.volume(body)
    seen = []
    for how, t, make in (("cut", tool, lambda t: clevis._bool("-", body, t)), ("fuzzy cut 1e-5", tool, lambda t: _fuzzy_cut(body, t, 1e-5)),
                         *((("cut with the tool nudged", nudge(), lambda t: clevis._bool("-", body, t)),) if nudge is not None else ())):
        try:
            com = clevis.volume(clevis._bool("&", body, t))
            out = make(t)
        except clevis.KernelFailure as exc:
            seen.append(f"{how}: {exc}")
            continue
        removed = v0 - clevis.volume(out)
        tol = CUT_TOL_MM3 + 2e-5 * v0 + 5e-4 * abs(com)             # integration scatter: ~0.05 mm3 seen on 5000 to 13000 mm3 bodies
        if abs(removed - com) > tol:                                    # the common itself has come back empty here: the tool less the body
            com = clevis.volume(t) - clevis.volume(clevis._bool("-", t, body))
        if abs(removed - com) <= tol:
            if seen:
                CUTS[what] = {"how": how, "refused_before": seen}
            return out
        seen.append(f"{how}: removed {removed:.4f} against a common volume of {com:.4f} mm3")
    raise clevis.KernelFailure(f"{what}: no cut agreed with the common volume ({seen})")


def _copy(s):
    """An independent copy (a Boolean may widen the tolerances of its arguments' shared sub-shapes, and later Booleans on
    them then disagree: seen here after the pattern scan)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
    from OCP.TopoDS import TopoDS
    c = BRepBuilderAPI_Copy(clevis._w(s), True, False).Shape()
    return cad._b3d().Solid(TopoDS.Solid_s(c)) if hasattr(s, "solids") else c


def hub_body(b3d, R, C):
    """Disc less blade 1's analytic cavity (bores, collar pocket with its flat), each cut checked; blade 2's by symmetry: the
    disc is symmetric under the 180 deg turn, so the hub is (disc - cavity 1) intersected with its own turn, checked against
    the volume that must give. The airfoil/spar cavity is cut per half by its swept cutter alone (``split_halves``); the
    overlap with the roots and the airfoil's clearance are checked on the halves (``build``)."""
    zc = R["zc"]
    disc = _zc(b3d, 0.0, 0.0, zc - 0.5 * HUB_H, zc + 0.5 * HUB_H, 0.5 * HUB_D)
    v_disc = clevis.volume(disc)
    body = disc
    for i, s in enumerate(C["analytic"]):
        body = cut_checked(body, _copy(s), f"analytic cavity {i}")
    body = clevis._solid(body, "hub less blade 1's cavity")
    v1 = clevis.volume(body)
    log("blade 1's cavity cut: hub", round(v1, 3), "of the disc's", round(v_disc, 3))
    both = clevis._bool("&", body, _turn(b3d, _copy(body)))
    want = 2.0 * v1 - v_disc                                   # the two cavities do not meet (one per root, apart in y)
    if abs(clevis.volume(both) - want) > 0.05 + 1e-5 * v_disc:          # the integration scatter of a 13000 mm3 body is ~0.05
        log("symmetric intersection refused:", clevis.volume(both), "against", want, "; cutting blade 2's cavity")
        both = body
        for i, s in enumerate(C["analytic"]):
            both = cut_checked(both, _turn(b3d, _copy(s)), f"analytic cavity {i}, blade 2")
    body = clevis._solid(both, "hub with both analytic root cavities")
    log("both analytic cavities: hub", round(clevis.volume(body), 3), "expected", round(want, 3))
    return body


def half_box(b3d, zc, side):
    """The region of the lower (``side`` -1) or upper (+1) half: beyond its relieved split face."""
    return b3d.Pos(0.0, 0.0, zc + side * (DELTA + 0.5 * HUB_D)) * b3d.Box(2 * HUB_D, 2 * HUB_D, HUB_D)


def opened_cavity_walls(b3d, zc, pattern, stack, C):
    """Wall from each half's clamp hardware (hole, counterbore with washer and head, or trap) to that half's opened root cavity
    (its swept cutters within the half), both blades: the exact smallest distance, and the hardware grown by WALL against the
    same by checked overlaps, as the pattern scan checks the loft (the scan chose the pattern against the loft alone)."""
    hc, grown = hardware_cavities(b3d, zc, pattern, stack), hardware_cavities(b3d, zc, pattern, stack, WALL)
    out = {}
    for name, side, key, part in (("gobek_alt", -1.0, "shadow_up", "lower"), ("gobek_ust", 1.0, "shadow_down", "upper")):
        box = half_box(b3d, zc, side)
        opened = [clevis._solid(clevis._bool("&", s, box), f"{name}'s opened cavity") for s in (_copy(C[key]), _turn(b3d, _copy(C[key])))]
        wall = min(_dist(a, b) for a in hc[part] for b in opened)
        out[name] = {"wall_mm": round(wall, 4), "grown_by_wall_overlap_mm3": _overlap(grown[part], opened)}
    return out


def split_halves(b3d, R, body, angle, stack, C):
    """The hub body split with the relief on each side of the split plane; each half's airfoil/spar cavity cut by its swept cutter,
    open toward the split face over both roots (``shadow_up`` from the lower half, ``shadow_down`` from the upper: straight
    assembly along the hub axis); then each half's hardware cavities (all cuts checked)."""
    zc = R["zc"]
    lo_box, up_box = (half_box(b3d, zc, s) for s in (-1.0, 1.0))
    hc = hardware_cavities(b3d, zc, angle, stack)
    low, upp = clevis._bool("&", _copy(body), lo_box), clevis._bool("&", _copy(body), up_box)
    for i, t in enumerate((_copy(C["shadow_up"]), _turn(b3d, _copy(C["shadow_up"]))), start=1):
        low = cut_checked(low, t, f"lower half opened toward the split face, blade {i}")
    for i, t in enumerate((_copy(C["shadow_down"]), _turn(b3d, _copy(C["shadow_down"]))), start=1):
        upp = cut_checked(upp, t, f"upper half opened toward the split face, blade {i}")
    for i, s in enumerate(hc["lower"]):
        low = cut_checked(low, _copy(s), f"lower half hardware {i}")         # each hole is shared by both halves' lists: copies
    for i, s in enumerate(hc["upper"]):
        upp = cut_checked(upp, _copy(s), f"upper half hardware {i}")
    return {"gobek_alt": clevis._solid(low, "hub lower half"), "gobek_ust": clevis._solid(upp, "hub upper half")}


# ------------------------------------------------------------------------------------------------------------ measurement
LIFT_STEP, LIFT_TOP = 0.1, 7.0     # straight-assembly samples [mm]; at 7 mm every root surface is beyond the other part


def straight_lift(b3d, root, halves, step=LIFT_STEP, top=LIFT_TOP):
    """Straight assembly along the hub axis, sampled every ``step`` mm up to ``top``: each root (the inner blade within the hub's
    circle) lifted out of the lower half, and the upper half lifted off each root; the common volume at each lift by
    ``clevis.contact`` (None: unresolved, never clear). A lift is blocked above ``clevis.OVERLAP_MM3``."""
    piece = clevis._solid(clevis._bool("&", root, _zc(b3d, 0.0, 0.0, -100.0, 100.0, 0.5 * HUB_D + 0.5)), "inner blade within the hub circle")
    out = {}
    for name, r in (("root 1", piece), ("root 2", _turn(b3d, _copy(piece)))):
        for case, mov, fix in ((f"{name} up out of gobek_alt", r, halves["gobek_alt"]), (f"gobek_ust up off {name}", halves["gobek_ust"], r)):
            v_mov = clevis.volume(mov)
            rows = [[round(float(t), 3), clevis.contact(_copy(b3d.Pos(0.0, 0.0, float(t)) * mov), fix, v_mov)]
                    for t in np.arange(step, top + 1e-9, step)]
            bad = [r_ for r_ in rows if r_[1] is None or r_[1] > clevis.OVERLAP_MM3]
            out[case] = {"lifts": len(rows), "largest_mm3": max((r_[1] for r_ in rows if r_[1] is not None), default=None),
                         "blocked_or_unresolved": bad, "rows": rows}
            log("straight lift", case, "largest", out[case]["largest_mm3"], "blocked/unresolved", len(bad))
    return out


def lift(key, argv):
    """``lift KEY [--dir STEP_DIR]``: the straight-assembly check on halves and inner blade read from STEP files (default: this
    key's hub/step); written to ``<dir>/straight_lift.json``."""
    b3d = cad._b3d()
    opt = {argv[i]: argv[i + 1] for i in range(0, len(argv) - 1) if argv[i].startswith("--")}
    d = Path(opt.get("--dir", PRIVATE / key / "hub" / "step"))
    rd = {n: b3d.import_step(str(d / f"{n}.step")).solids()[0] for n in ("gobek_alt", "gobek_ust", "ic_kanat_kok")}
    res = straight_lift(b3d, rd.pop("ic_kanat_kok"), rd)
    dest = Path(opt.get("--out", d / "straight_lift.json"))           # --out for a read-only (issued) folder
    dest.write_text(json.dumps({"step_dir": str(d), "step_mm": LIFT_STEP, "top_mm": LIFT_TOP, **res}, indent=1, default=float) + "\n", encoding="utf-8")
    log("written", dest)


def pitch(key, argv):
    """``pitch KEY [--context MODULE]``: the pitch first-contact check alone, on the halves the private record lists (their
    sha256 checked) and the root rebuilt as the build makes it (its axis checked against the record); the private records
    take the result with this file's sha256, and the public one is written again."""
    b3d = cad._b3d()
    c, inner_path, _ = resolve(key, argv)
    out = PRIVATE / key / "hub"
    priv = json.loads((out / "hub_private.json").read_text(encoding="utf-8"))
    halves = {}
    for n in ("gobek_alt", "gobek_ust"):
        p = out / "step" / f"{n}.step"
        if parts.sha(p) != priv["files"][p.name]["sha256"]:
            raise SystemExit(f"{p} is not the part the record lists")
        halves[n] = clevis._solid(b3d.import_step(str(p)).solids()[0], f"{n} read back")
    R = root_of(b3d, c["d"], b3d.import_step(str(inner_path)).solids()[0])
    # the axis comes from the design, so it is checked with the turning body itself: the root the record's parts were cut for
    if max(abs(a - b) for a, b in zip((R["xc"], R["zc"]), priv["axis_xz_mm"])) > 1e-9 or \
            not abs(clevis.volume(R["root"]) / priv["files"]["ic_kanat_kok.step"]["volume_mm3"] - 1.0) <= 1e-9:
        raise SystemExit("the rebuilt root is not the recorded one (axis or volume)")
    C = cavities(b3d, R)
    gap0 = min(_dist(C["airfoil"], h) for h in halves.values())
    if not gap0 >= CLEAR - 5e-3:                                         # as the build's clearance gate, before any turn
        raise SystemExit(f"the airfoil is {gap0} mm from the halves before any pitch turn (at least {CLEAR} mm)")
    res = pitch_first_contact(b3d, R, C, halves)
    log("pitch first contact", res)
    if any((v["deg"] is None and not v.get("no_contact_between_samples")) or (v["deg"] is not None and not v["deg"] > 0.0) for v in res.values()):
        raise SystemExit(f"pitch first contact unresolved or at zero: {res}")
    run = {"by": "hub2.py pitch", "code_sha256": _code_sha(), "halves_sha256": {n: priv["files"][f"{n}.step"]["sha256"] for n in halves},
           "replaces": priv["measured"]["pitch_first_airfoil_contact_deg"]}
    for rec in (out / "hub_measured.json", out / "hub_private.json"):
        doc = json.loads(rec.read_text(encoding="utf-8"))
        mm = doc if rec.name == "hub_measured.json" else doc["measured"]
        mm["pitch_first_airfoil_contact_deg"], mm["pitch_check_run"] = res, run
        rec.write_text(json.dumps(doc, indent=1, default=float) + "\n", encoding="utf-8")
        log("written", rec)
    publish(key)


def pitch_first_contact(b3d, R, C, halves, hi=10.0, step=0.5):
    """Smallest turn of the root about its shank axis (each sense) at which the airfoil piece comes within 1 um of a hub half,
    on exact distances, by ``first_contact``: sampled every ``step`` deg, with the piece's farthest point from the axis bounding
    how fast the gap can close between samples; the shank, spar and collar's round part are round about that axis."""
    ax = b3d.Axis((R["xc"], 0.0, R["zc"]), (0.0, 1.0, 0.0))
    bb = C["airfoil"].bounding_box()
    rate = max(math.hypot(x - R["xc"], z - R["zc"]) for x in (bb.min.X, bb.max.X) for z in (bb.min.Z, bb.max.Z))
    out = {}
    for sgn in (1.0, -1.0):
        def gap(t):
            a = C["airfoil"].rotate(ax, sgn * t)
            return min(_dist(a, h) for h in halves.values())
        r = first_contact(gap, hi, step, rate)
        out["+" if sgn > 0 else "-"] = r if r["deg"] is not None else {**r, "note": f"no contact up to {hi} deg"}
    return out


def flat_free_play_deg(z, vertical_clearance_mm):
    """Turn of the collar before its flat's edge reaches the pocket's flat, when the collar has this clearance at the flat
    (small angles: the edge rises by the flat's half width per radian)."""
    r = 0.5 * z["COLLAR_D"]
    w = math.sqrt(r * r - (r - z["FLAT"]) ** 2)
    return math.degrees(vertical_clearance_mm / w), w


def shoulder_area(z, delta, n=4000):
    """Bearing area of the pocket's outboard shoulder on the hub: the annulus between the shank and the collar, less the flat
    and less the split strip each half's relief removes (numerical, 4000 x 4000 grid)."""
    r0, r1 = 0.5 * z["SHANK_D"], 0.5 * z["COLLAR_D"]
    u = np.linspace(-r1, r1, n)
    X, Z = np.meshgrid(u, u)
    rr = np.hypot(X, Z)
    m = (rr >= r0) & (rr <= r1) & (Z <= r1 - z["FLAT"]) & (np.abs(Z) >= delta)
    return float(m.sum() * (u[1] - u[0]) ** 2)


def root_loads(b3d, d, spec, R, C, outer, key):
    """Centrifugal resultant (``mass.centrifugal_resultant``) of the inner blade with root, the outer blade and the pivot
    steel at their own CGs, about three root points on the shank axis; the archived scalar row recomputed beside it."""
    z, xc, zc = R["z"], R["xc"], R["zc"]
    pivot = clevis_kit.pivot_parts(parts._frame_location(d, spec), r13.PIVOT, turned_over=True)      # the real parts as installed (head +w)
    steel = [mass.steel(s) for s in pivot.values()]
    m_out = mass.printed(outer, d)
    y_rim = math.sqrt((0.5 * HUB_D) ** 2 - xc * xc)

    def outboard(y0):
        return mass.printed(clevis._solid(clevis._bool("&", R["root"], b3d.Pos(0, y0 + 100.0, 0) * b3d.Box(400, 200, 400)), f"root outboard of {y0:.2f}"), d)
    sections = {"collar_shoulder": (z["R_IN"] + z["COLLAR_L"], [mass.printed(R["root"], d)]),
                "grip_end": (C["y_grip_end"], [outboard(C["y_grip_end"])]),
                "hub_rim_exit": (y_rim, [outboard(y_rim)])}
    rows = {}
    for rpm in r13.SPEEDS_RPM:
        om = rpm * 2.0 * math.pi / 60.0
        rows[f"{rpm:.0f}"] = {}
        for name, (y0, inner) in sections.items():
            res = mass.centrifugal_resultant(inner + [m_out] + steel, om, (xc, y0, zc))
            F, M = res["force_n"], res["moment_nmm"]
            rows[f"{rpm:.0f}"][name] = {"point_y_mm": y0, "mass_g": sum(p.mass_g for p in inner + [m_out] + steel),
                                         "pull_out_n": F[1], "in_plane_shear_n": F[0], "flap_shear_n": F[2],
                                         "flap_moment_nmm": M[0], "torsion_about_shank_nmm": M[1], "lead_lag_moment_nmm": M[2],
                                         "moment_point_mass_nmm": res["moment_point_mass_nmm"], "moment_products_of_inertia_nmm": res["moment_inertia_nmm"]}
    archived = None
    alt_full = next((p for p in (PRIVATE / key / "alternative_full.json", r13.PRIVATE / key / "alternative_full.json") if p.exists()), None)
    if alt_full:
        rec = json.loads(alt_full.read_text(encoding="utf-8"))
        m_root = mass.printed(R["root"], d)
        blade_g = m_root.mass_g + rec["mass"]["outer_g"] + rec["mass"]["pivot_total_g"]
        r_root = math.hypot(m_root.cg_mm[0], m_root.cg_mm[1])
        cg_r = (m_root.mass_g * r_root + (rec["mass"]["outer_g"] + rec["mass"]["pivot_total_g"]) * rec["placement"]["pin_point_P"][1]) / blade_g
        oc = rec["mass"]["outer_cg_mm"]
        cg_p = (m_root.mass_g * r_root + rec["mass"]["outer_g"] * math.hypot(oc[0], oc[1]) + rec["mass"]["pivot_total_g"] * rec["placement"]["pin_point_P"][1]) / blade_g
        archived = {f"{rpm:.0f}": {"archived_scalar_n": blade_g * 1e-6 * (rpm * math.pi / 30) ** 2 * cg_r,
                                   "outer_at_own_cg_same_convention_n": blade_g * 1e-6 * (rpm * math.pi / 30) ** 2 * cg_p} for rpm in r13.SPEEDS_RPM}
    return {"rows": rows, "archived": archived, "masses_g": {"inner_blade_with_root": sections["collar_shoulder"][1][0].mass_g, "outer_blade": m_out.mass_g,
                                                            "pivot_steel": sum(p.mass_g for p in steel)},
            "cg_mm": {"inner_blade_with_root": list(sections["collar_shoulder"][1][0].cg_mm), "outer_blade": list(m_out.cg_mm),
                      "pivot_steel": list(mass.combine(steel).cg_mm)}, "pivot": pivot, "steel": steel, "outer_props": m_out,
            "pivot_geometry": "real parts (clevis_kit.pivot_parts: bored sleeve and washers, full screw with socket, hexagon nut)"}


def joint_rows_with_pivot(alt, L):
    """The joint's cheek rows with the pivot hardware's own centrifugal force. The joint's hand rows (``alt``: the joint record,
    built by ``clevis.strength``) carry the outer blade's force P on the pin and its couple C. The hardware is clamped on the
    sleeve and bears on the two cheek holes through it, so its force F (m r w^2 at its centre of mass) adds to the cheeks' P
    terms only, not to the couple term and not to the tongue. The cheek nearer the hardware's centre of mass (``e``, along the pin
    from the knuckle's mid-plane) takes F (1/2 + |e| / arm), arm between the cheek mid-planes. Bearing: that share over the
    hole's projected area added to the row's stress; net section: the more loaded cheek's force over its half of P; cheek root:
    its tension share is not split out, so its whole row is scaled the same way as an upper bound. Centrifugal only, as the
    joint rows: {rpm: rows}."""
    s, sf = alt["spec"], alt["safety_factor"]
    m, r = L["masses_g"]["pivot_steel"] * 1e-3, math.hypot(*L["cg_mm"]["pivot_steel"][:2]) * 1e-3
    share = 0.5 + abs(L["pivot_axial_cg_mm"]) / (s["tongue_mm"] + 2.0 * s["axial_gap_mm"] + s["cheek_mm"])
    out = {}
    for e in alt["loads"].values():
        w = e["rpm"] * math.pi / 30.0
        f, P = m * r * w * w, e["pin_force_inplane_n"]
        rows, k = {h["key"]: h for h in e["hand_rows"]}, 1.0 + 2.0 * share * f / P
        u = lambda key, stress: sf * stress / rows[key]["allowable_mpa"]       # noqa: E731  as the joint record's utilisation
        out[f"{e['rpm']:.0f}"] = {
            "hardware_force_n": f, "pin_force_n": P, "share_of_the_nearer_cheek": share, "cheek_force_factor": k,
            "bearing_cheeks": u("bearing_cheeks", rows["bearing_cheeks"]["stress_mpa"] + share * f / (s["pin_diameter_mm"] * s["cheek_mm"])),
            "net_cheeks": u("net_cheeks", rows["net_cheeks"]["stress_mpa"] * k),
            "cheek_root_upper_bound": u("cheek_root", rows["cheek_root"]["stress_mpa"] * k),
            "bearing_tongue": rows["bearing_tongue"]["utilisation_with_safety_factor"],
            "without_hardware": {h: rows[h]["utilisation_with_safety_factor"] for h in ("bearing_cheeks", "net_cheeks", "cheek_root")}}
    return out


PRIVATE_LOADS = ("rows", "archived", "masses_g", "cg_mm", "pivot_geometry", "pivot_axial_cg_mm", "joint_with_pivot")  # kept of ``loads``


def loads_and_masses(b3d, key, d, spec, R, C, st, halves, hw, outer_path):
    """Root load (``root_loads``), hand rows and the masses of parts, blade and rotor, with the pivot as its real parts. Returns
    (loads, hand rows, masses, the printed outer blade)."""
    outer = b3d.import_step(str(outer_path)).solids()[0]
    trim = r13.KEYS.get(key, {}).get("trim_tip_mm")
    if trim:                                    # the printed outer blade, as ``parts.export`` trims it (no change on a trimmed one)
        outer = clevis._solid(clevis._bool("&", outer, cad._zcyl(b3d, 0.0, 0.0, -200.0, 200.0, trim)), "outer blade trimmed to the target circle")
    L = root_loads(b3d, d, spec, R, C, outer, key)
    ident = clevis_kit.pivot_parts({"spec": spec, "meta": {"location": b3d.Location()}}, r13.PIVOT, turned_over=True)
    L["pivot_axial_cg_mm"] = float(mass.combine([mass.steel(v) for v in ident.values()]).cg_mm[2])    # along the pin, from the knuckle's mid-plane
    jp = PRIVATE / key / "alternative_full.json"                         # the joint's hand rows (owner-private)
    L["joint_with_pivot"] = joint_rows_with_pivot(json.loads(jp.read_text(encoding="utf-8")), L) if jp.is_file() else None
    H = hand_rows(d, R["z"], C, L, st)
    for rpm in L["rows"]:
        sh = L["rows"][rpm]["collar_shoulder"]
        log(rpm, "rpm shoulder F", [round(sh[k], 2) for k in ("pull_out_n", "in_plane_shear_n")], "M flap/torsion/lead-lag",
            [round(sh[k], 1) for k in ("flap_moment_nmm", "torsion_about_shank_nmm", "lead_lag_moment_nmm")], "| archived",
            {k: round(v, 2) for k, v in (L["archived"] or {}).get(rpm, {}).items()}, "| rows", {k: round(v, 3) for k, v in H["rows"][rpm].items()})
    turn = lambda s: _turn(b3d, s)                                   # noqa: E731
    printed = {"ic_kanat_kok": mass.printed(R["root"], d), "dis_kanat": L["outer_props"], **{k: mass.printed(v, d) for k, v in halves.items()}}
    hwm = {k: mass.steel(v) for k, v in hw.items()}
    blade = mass.combine([printed["ic_kanat_kok"], printed["dis_kanat"], *L["steel"]])
    other = mass.combine([mass.printed(turn(R["root"]), d), mass.printed(turn(outer), d)] + [mass.steel(turn(s)) for s in L["pivot"].values()])
    rotor = mass.combine([blade, other, printed["gobek_alt"], printed["gobek_ust"], *hwm.values()])
    no_hw = mass.combine([blade, other, printed["gobek_alt"], printed["gobek_ust"]])
    e3 = np.array([0.0, 0.0, 1.0])
    M = {"parts_g": {k: v.mass_g for k, v in printed.items()}, "pivot_steel_per_blade_g": L["masses_g"]["pivot_steel"],
         "pivot_parts_g": {k: mass.steel(v).mass_g for k, v in L["pivot"].items()}, "pivot_geometry": L["pivot_geometry"],
         "hub_hardware_g": {k: v.mass_g for k, v in hwm.items()}, "hub_hardware_total_g": sum(v.mass_g for v in hwm.values()),
         "blade_g": blade.mass_g, "rotor_g": rotor.mass_g, "rotor_without_hub_hardware_g": no_hw.mass_g, "rotor_cg_mm": list(rotor.cg_mm),
         "rotor_inertia_about_axis_kg_m2": float(e3 @ rotor.inertia_about((0, 0, 0)) @ e3) * 1e-9,
         "rotor_inertia_without_hub_hardware_kg_m2": float(e3 @ no_hw.inertia_about((0, 0, 0)) @ e3) * 1e-9,
         "kind": "CAD mass: drawn volumes at PLA 1.24 and steel 7.85 g/cm3 (the 18-8 sleeve taken as steel); no catalogue or measured mass here"}
    log("mass", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in M.items() if not isinstance(v, dict)})
    return L, H, M, outer


def _run_record(by, inner_path, outer_path, L, before):
    """Provenance of the loads and masses: the code as imported (this file, clevis_kit, mass) and both blade STEPs by sha256,
    the pivot's geometry, and what the record ``before`` gave for an earlier pivot geometry. ``replaces`` is set by the run that
    changes the pivot's geometry and kept (with its source) by later runs; a fresh build (``before`` None) replaces nothing."""
    prev = (before or {}).get("loads_run") or {}
    changed = before is not None and prev.get("pivot_geometry", "round envelopes (clevis_kit.pivot_solids)") != L["pivot_geometry"]
    run = {"by": by, "code_sha256": CODE_SHA256["hub2.py"], "code_sha256_by_file": CODE_SHA256,
           "inputs_sha256": {"inner_step": parts.sha(inner_path), "outer_step": parts.sha(outer_path)}, "pivot_geometry": L["pivot_geometry"],
           "replaces": ({"pivot_steel_per_blade_g": before["mass"]["pivot_steel_per_blade_g"], "rotor_g": before["mass"]["rotor_g"]}
                        if changed else prev.get("replaces"))}
    if not changed and "replaces_source" in prev:
        run["replaces_source"] = prev["replaces_source"]
    return run


def loads(key, argv):
    """``loads KEY [--context MODULE]``: the root load, hand rows and masses again (``loads_and_masses``, the pivot as its real
    parts) on the recorded halves and hub hardware (their sha256 checked) and the root rebuilt as the build makes it (its axis
    and volume checked against the record; the outer blade against the print manifest); the private record takes the result
    with the sha256 of this file, clevis_kit.py, mass.py and both blade STEPs, the public one is
    written again. The halves' geometry is not touched."""
    b3d = cad._b3d()
    c, inner_path, outer_path = resolve(key, argv)
    d, spec = c["d"], c["spec"]
    out = PRIVATE / key / "hub"
    priv = json.loads((out / "hub_private.json").read_text(encoding="utf-8"))

    def back(n):
        p = out / "step" / f"{n}.step"
        if parts.sha(p) != priv["files"][p.name]["sha256"]:
            raise SystemExit(f"{p} is not the part the record lists")
        return clevis._solid(b3d.import_step(str(p)).solids()[0], f"{n} read back")
    halves = {n: back(n) for n in ("gobek_alt", "gobek_ust")}
    hw = {n: back(n) for n in priv["mass"]["hub_hardware_g"]}
    R = root_of(b3d, d, b3d.import_step(str(inner_path)).solids()[0])
    if max(abs(a - b) for a, b in zip((R["xc"], R["zc"]), priv["axis_xz_mm"])) > 1e-9 or \
            not abs(clevis.volume(R["root"]) / priv["files"]["ic_kanat_kok.step"]["volume_mm3"] - 1.0) <= 1e-9:
        raise SystemExit("the rebuilt root is not the recorded one (axis or volume)")
    man = PRIVATE / key / "print" / "manifest.json"                     # the outer blade must be the delivered print part
    want = json.loads(man.read_text(encoding="utf-8"))["parts"]["dis_kanat"]["step_sha256"] if man.is_file() else None
    if want and parts.sha(outer_path) != want:
        raise SystemExit(f"{outer_path} is not the outer blade the print manifest lists")
    bs = priv["bolt_stack"]
    st = {**(bs["rows"].get(str(bs["length_mm"])) or bs["rows"][bs["length_mm"]]), "length_mm": bs["length_mm"]}
    L, H, M, _ = loads_and_masses(b3d, key, d, spec, R, cavities(b3d, R), st, halves, hw, outer_path)
    run = _run_record("hub2.py loads", inner_path, outer_path, L, priv)
    priv["loads"] = {k: v for k, v in L.items() if k in PRIVATE_LOADS}
    priv["hand"], priv["mass"], priv["loads_run"] = H, M, run
    (out / "hub_private.json").write_text(json.dumps(priv, indent=1, default=float) + "\n", encoding="utf-8")
    log("written", out / "hub_private.json")
    publish(key)


def hand_rows(d, z, C, loads, stack):
    """Exploratory hand rows on plain sections, centrifugal only, PLA (``MATERIALS``); ASA has no allowable here."""
    mat, sf = MATERIALS["PLA"], d.operating.safety_factor
    a_sh = shoulder_area(z, DELTA)
    ds = z["SHANK_D"]
    A, W, Wt = math.pi * ds * ds / 4.0, math.pi * ds ** 3 / 32.0, math.pi * ds ** 3 / 16.0
    Lg = C["y_grip_end"] - C["y_pocket"][1]
    fr_per_n = 16.0 / math.pi * MU * 0.5 * ds                       # friction torque on the shank per newton of preload per bolt
    out = {}
    for rpm, r in loads["rows"].items():
        sh, gr = r["collar_shoulder"], r["grip_end"]
        N, Mb, T, V = gr["pull_out_n"], math.hypot(gr["flap_moment_nmm"], gr["lead_lag_moment_nmm"]), gr["torsion_about_shank_nmm"], math.hypot(gr["in_plane_shear_n"], gr["flap_shear_n"])
        sig, tau = N / A + Mb / W, abs(T) / Wt + 4.0 * V / (3.0 * A)
        eq = math.sqrt(sig * sig + 3 * tau * tau)
        p_flap = 6.0 * abs(gr["flap_moment_nmm"]) / (ds * Lg * Lg)
        p_ll = 6.0 * abs(gr["lead_lag_moment_nmm"]) / (ds * Lg * Lg)
        out[rpm] = {
            "collar_shoulder_bearing_mpa": sh["pull_out_n"] / a_sh, "collar_shoulder_bearing_utilisation": sf * sh["pull_out_n"] / a_sh / mat["bearing_mpa"],
            "shank_tension_only_mpa": N / A, "shank_tension_only_utilisation_xy": sf * N / A / mat["tensile_xy_mpa"],
            "shank_tension_plus_bending_mpa": sig, "shank_equivalent_mpa": eq,
            "shank_combined_utilisation_xy": sf * eq / mat["tensile_xy_mpa"], "shank_combined_utilisation_across_layers": sf * eq / mat["tensile_z_mpa"],
            "bore_flap_bearing_peak_mpa": p_flap, "bore_lead_lag_bearing_peak_mpa": p_ll,
            "bore_bearing_peak_utilisation": sf * max(p_flap, p_ll) / mat["bearing_mpa"],
            "preload_per_bolt_to_keep_the_halves_bearing_under_flap_n": 3.0 * abs(gr["flap_moment_nmm"]) / Lg,
            "preload_per_bolt_for_friction_alone_to_hold_the_torsion_n": abs(sh["torsion_about_shank_nmm"]) / fr_per_n,
        }
    w, nu = HW["washer"], HW["nut"]
    a_w = math.pi / 4 * (w["outer_diameter_min_mm"] ** 2 - HW["clearance_hole_mm"] ** 2)
    a_n = math.sqrt(3) / 2 * nu["across_flats_mm"] ** 2 - math.pi / 4 * HW["clearance_hole_mm"] ** 2
    per_n = {"washer_on_counterbore_floor_mpa": 1 / a_w, "nut_on_trap_ceiling_mpa": 1 / a_n,
             "upper_floor_punch_shear_mpa": 1 / (math.pi * w["outer_diameter_min_mm"] * stack["upper_floor_mm"]),
             "lower_floor_punch_shear_mpa": 1 / (6 * HW["trap_across_flats_mm"] / math.sqrt(3) * stack["lower_floor_mm"])}
    # the cover under the collar: a panel spanning the pocket's length (its short side), under the collar's share of the clamp
    share = z["COLLAR_D"] * z["COLLAR_L"] / (z["COLLAR_D"] * z["COLLAR_L"] + ds * Lg)
    p_per_n = 2.0 * share / (z["COLLAR_D"] * z["COLLAR_L"])            # 4 bolts, 2 roots: 2 P per root
    span = C["y_pocket"][1] - C["y_pocket"][0]
    for name, t in (("lower_cover_under_collar", 0.5 * HUB_H - 0.5 * z["COLLAR_D"]), ("upper_cover_over_flat", 0.5 * HUB_H - 0.5 * z["COLLAR_D"] + z["FLAT"])):
        per_n[f"{name}_bending_mpa"] = p_per_n * span * span / (2.0 * t * t)
    return {"rows": out, "per_newton_of_preload_per_bolt": per_n, "shoulder_area_mm2": a_sh, "grip_length_mm": Lg,
            "friction_torque_per_newton_preload_per_bolt_nmm": fr_per_n, "pla": {k: mat[k] for k in ("tensile_xy_mpa", "tensile_z_mpa", "bearing_mpa", "shear_mpa")},
            "safety_factor": sf, "collar_share_of_clamp": share}



def section_picture(b3d, R, halves, hw, angle, path):
    """Private picture: the hub and root cut on the collar's mid plane, on the shank and on the radial plane of one bolt."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    z = R["z"]
    x, y, a = bolt_places(angle)[0]
    u = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0])
    planes = [("collar mid plane y = %.2f" % (z["R_IN"] + 0.5 * z["COLLAR_L"]), (0, z["R_IN"] + 0.5 * z["COLLAR_L"], 0), (0, 1, 0), lambda q: (q[0], q[2])),
              ("shank plane y = 10", (0, 10.0, 0), (0, 1, 0), lambda q: (q[0], q[2])),
              ("radial plane through bolt 1", (0, 0, 0), (-u[1], u[0], 0), lambda q: (float(np.dot(q, u)), q[2]))]
    y_a = R["airfoil_y0"]                       # the airfoil inside the hub: its cavity open toward each split face (straight assembly)
    planes += [("airfoil plane y = %.2f" % y, (0, y, 0), (0, 1, 0), lambda q: (q[0], q[2])) for y in (y_a + 0.7, 0.5 * (y_a + 0.5 * HUB_D) + 0.6)]
    bodies = {"lower half": (halves["gobek_alt"], "tab:blue"), "upper half": (halves["gobek_ust"], "tab:orange"), "root": (R["root_piece"], "tab:green"),
              "root 2": (_turn(b3d, R["root_piece"]), "tab:green"), **{k: (v, "black") for k, v in hw.items() if k.endswith("_1")}}
    fig, axs = plt.subplots(2, 3, figsize=(18, 11))
    axs = axs.ravel()
    axs[-1].axis("off")
    for ax, (title, p0, n, proj) in zip(axs, planes):
        for name, (sh, col) in bodies.items():
            op = BRepAlgoAPI_Section(clevis._w(sh), gp_Pln(gp_Pnt(*p0), gp_Dir(*n)), False)
            op.Build()
            if not op.IsDone():
                raise clevis.KernelFailure(f"section {title} of {name}")
            for e in b3d.Compound(op.Shape()).edges():
                pts = np.array([proj(np.array(tuple(e.position_at(t / 40.0)))) for t in range(41)])
                ax.plot(pts[:, 0], pts[:, 1], color=col, lw=0.8)
        ax.set_title(title)
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
        ax.set_xlabel("mm")
    fig.suptitle(f"PRIVATE: revised hub {HUB_D:g} x {HUB_H:g}, relief {DELTA} per half, bores nominal, M3 ISO 4762 + ISO 7092 + ISO 4032 (to scale)")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def export_files(b3d, out, solids, stl_names):
    files = {}
    for name, sh in solids.items():
        path = out / "step" / f"{name}.step"
        b3d.export_step(sh, str(path))
        files[path.name] = {"sha256": parts.sha(path), "volume_mm3": clevis.volume(sh), "solids": len(sh.solids())}
    for name in stl_names:
        path = out / "stl" / f"{name}.stl"
        path.unlink(missing_ok=True)                 # a refused mesh writes nothing: an earlier part's file must not stay in its place
        refused = []
        for tol, ang in ((0.01, 0.1), (0.005, 0.1), (0.02, 0.1)):   # the export rule's mesh first; finer, then coarser if it is refused
            try:
                rep = cad.write_closed_stl(solids[name], path, tol=tol, angular_tol=ang)    # refuses a mesh that is not closed (never repaired)
                if not abs(rep["volume_ratio_to_solid"] - 1.0) <= 0.01:                  # NaN refused too
                    raise RuntimeError(f"closed mesh holds {rep['volume_ratio_to_solid']:.4f} of the solid's volume")
                v, f = cad.read_stl(path)
                back = cad.mesh_report(v, f)
                if not (back["closed"] and back["components"] == 1):
                    raise RuntimeError(f"read back: closed {back['closed']}, components {back['components']}")
                break
            except RuntimeError as exc:
                path.unlink(missing_ok=True)
                refused.append(f"tol {tol}: {exc}")
        else:
            files[path.name] = {"refused": refused}
            log("stl", name, "REFUSED at every tolerance", refused)
            continue
        files[path.name] = {"sha256": parts.sha(path), "closed": rep["closed"], "read_back_closed": back["closed"], "triangles": rep["triangles"],
                            "components": rep["components"], "volume_ratio_to_solid": rep["volume_ratio_to_solid"], "mesh_tolerance_mm": tol,
                            "refused_before": refused}
        log("stl", name, {k: files[path.name][k] for k in ("closed", "read_back_closed", "components", "volume_ratio_to_solid", "mesh_tolerance_mm", "refused_before")})
    return files


def build(key, argv):
    b3d = cad._b3d()
    c, inner_path, outer_path = resolve(key, argv)
    d, spec = c["d"], c["spec"]
    out = PRIVATE / key / "hub"                     # apart from the joint package's files of the same key
    margins = rim_margins()                         # the hardware inside the rim, before anything is built
    for sub in ("step", "stl"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    if "--resume" not in argv:                        # an earlier run's parts and records leave, kept together in previous_run/
        prev = out / "previous_run"
        shutil.rmtree(prev, ignore_errors=True)
        for p in [*(out / "step").glob("*"), *(out / "stl").glob("*"), out / "hub_section.png", out / "hub_private.json", out / "hub_measured.json"]:
            if p.is_file():
                (prev / p.parent.relative_to(out)).mkdir(parents=True, exist_ok=True)
                p.rename(prev / p.relative_to(out))
    for stale in (out / "hub_private.json", out / "hub_measured.json", HERE / f"hub_{key}.json"):
        stale.unlink(missing_ok=True)                 # a build that stops leaves no record of an earlier one in its place
    log(key, "inner", inner_path, "outer", outer_path)
    R = root_of(b3d, d, b3d.import_step(str(inner_path)).solids()[0])
    z, xc, zc = R["z"], R["xc"], R["zc"]
    log("root", round(clevis.volume(R["root"]), 3), "mm3; axis", round(xc, 4), round(zc, 4), "; airfoil from y", round(R["airfoil_y0"], 3))
    C = cavities(b3d, R)
    bs = bolt_stack()
    st = {**bs["rows"][bs["length_mm"]], "length_mm": bs["length_mm"]}
    log("bolt stack", st)
    body_key = {"root_mm3": round(clevis.volume(R["root"]), 3), "loft_mm3": round(clevis.volume(C["airfoil_cutter"]), 3), "HUB": [HUB_D, HUB_H],
                "AXIAL": AXIAL, "CLEAR": CLEAR, "SHIFT": SHIFT, "analytic_mm3": [round(clevis.volume(x), 3) for x in C["analytic"]],
                "airfoil_cavity": "per half, swept cutter alone", "axis_xz": [round(xc, 6), round(zc, 6)],
                "code_sha256": _code_sha()}                  # an edit of this file rebuilds the body, the scan and the halves
    bfile, bkey = out / "hub_body.brep", out / "hub_body.json"
    if bfile.exists() and bkey.exists() and json.loads(bkey.read_text(encoding="utf-8")) == json.loads(json.dumps(body_key)):
        body = b3d.import_brep(str(bfile))
        body = body if isinstance(body, b3d.Solid) else body.solids()[0]
        log("hub body reused from", bfile.name, round(clevis.volume(body), 3))
    else:
        body = hub_body(b3d, R, C)
        b3d.export_brep(body, str(bfile))
        bkey.write_text(json.dumps(body_key) + "\n", encoding="utf-8")
    cache = out / "pattern_scan.json"
    rules = {"WALL": WALL, "SHIFT": SHIFT, "CLEAR": CLEAR, "HUB": [HUB_D, HUB_H, DELTA], "CIRCLE": CIRCLE, "stack": st,
             "HW": [HW["counterbore_diameter_mm"], HW["trap_across_flats_mm"], HW["clearance_hole_mm"]], "body": body_key,
             "root_mm3": round(clevis.volume(R["root"]), 3), "SPREAD": list(SPREAD_DEG), "cutter": "root-piece sections lofted", "loft_mm3": round(clevis.volume(C["airfoil_cutter"]), 3)}
    old_scan = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    if old_scan.get("rules") == json.loads(json.dumps(rules, default=float)):
        pat = old_scan["pattern"]
        log("pattern scan reused from", cache.name)
    else:
        pat = scan_pattern(b3d, {**R, "root_piece": _copy(R["root_piece"])}, {k: ([_copy(x) for x in v] if k == "analytic" else _copy(v) if k in ("airfoil", "airfoil_cutter") else v)
                                                                                for k, v in C.items()}, st)
        cache.write_text(json.dumps({"rules": rules, "pattern": pat}, indent=1, default=float) + "\n", encoding="utf-8")
    hw_names = [f"m3_{k}_{i}" for i in range(1, 5) for k in ("vida", "pul", "somun")]
    halves_key = json.loads(json.dumps({"body": body_key, "pattern": pat["angle_deg"], "stack": st, "DELTA": DELTA, "SECTION_STEP": SECTION_STEP,
                                        "SHADOW": [SHADOW_BEYOND, list(SHADOW_N), SHADOW_DENSE], "CIRCLE": CIRCLE, "HW": HW,
                                        "code_sha256": _code_sha()}, default=float))
    hkey = out / "step" / "halves_key.json"
    same = hkey.exists() and json.loads(hkey.read_text(encoding="utf-8")) == halves_key
    if "--resume" in argv and same and all((out / "step" / f"{n}.step").exists() for n in ["gobek_alt", "gobek_ust"] + hw_names):
        # the halves and hardware of an earlier run of this same file (its body and pattern caches matched above), read back
        def back(n):
            return clevis._solid(b3d.import_step(str(out / "step" / f"{n}.step")).solids()[0], f"{n} read back")
        halves = {n: back(n) for n in ("gobek_alt", "gobek_ust")}
        hw = {n: back(n) for n in hw_names}
        log("halves and hardware read back from", out / "step")
    else:
        halves = split_halves(b3d, R, body, tuple(pat["angle_deg"]), st, C)
        hw = hardware_solids(b3d, zc, tuple(pat["angle_deg"]), st)
        hkey.unlink(missing_ok=True)
        for n, sh in {**halves, **hw}.items():                      # kept at once: the measurements below take an hour
            b3d.export_step(sh, str(out / "step" / f"{n}.step"))
        hkey.write_text(json.dumps(halves_key) + "\n", encoding="utf-8")       # what ``--resume`` may read them back for
    log("halves", {k: round(clevis.volume(v), 3) for k, v in halves.items()}, "valid", {k: v.is_valid() for k, v in halves.items()})
    early = export_files(b3d, out, halves, list(halves))             # a half no closed mesh is made of stops the build here
    if any("refused" in v for v in early.values()):
        raise SystemExit("hub halves: no closed mesh " + json.dumps({k: v["refused"] for k, v in early.items() if "refused" in v}))

    # ---- contacts, clearances, fits (measured on the solids)
    m = {}
    m["opened_cavity_hardware_wall"] = opened_cavity_walls(b3d, zc, tuple(pat["angle_deg"]), st, C)
    log("hardware to the opened cavity", m["opened_cavity_hardware_wall"])
    if any(v["wall_mm"] < WALL - 1e-3 or v["grown_by_wall_overlap_mm3"] is None or v["grown_by_wall_overlap_mm3"] > 1e-6
           for v in m["opened_cavity_hardware_wall"].values()):
        raise SystemExit(f"clamp hardware within {WALL} mm of a half's opened root cavity: " + json.dumps(m["opened_cavity_hardware_wall"]))
    rp2 = _turn(b3d, R["root_piece"])
    m["overlap_mm3"] = {f"{r} / {h}": clevis.contact(rs, hs) for r, rs in (("root 1", R["root_piece"]), ("root 2", rp2)) for h, hs in halves.items()}
    m["overlap_mm3"].update({f"{k} / {h}": clevis.contact(v, hs) for k, v in hw.items() for h, hs in halves.items()})
    m["overlap_mm3"].update({f"{k} / root {i}": clevis.contact(v, rs) for k, v in hw.items() for i, rs in ((1, R["root_piece"]), (2, rp2))})
    bad = {k: v for k, v in m["overlap_mm3"].items() if v is None or v > clevis.OVERLAP_MM3}
    log("overlaps", "none" if not bad else bad)
    m["clearance_at"] = {f"airfoil / {h}": _dist_at(C["airfoil"], hs) for h, hs in halves.items()}
    m["clearance_mm"] = {k: v["mm"] for k, v in m["clearance_at"].items()}
    m["clearance_mm"].update({f"spar cone / {h}": _dist(R["spar"], hs) for h, hs in halves.items()})
    beyond = b3d.Pos(xc, R["airfoil_y0"] + 50.0, zc) * b3d.Box(40.0, 100.0, 40.0)        # the shank from the airfoil's inboard end on
    shank_out = clevis._bool("&", R["shank"], beyond)
    if clevis.volume(shank_out) > 1e-3:
        m["clearance_mm"].update({f"shank beyond the airfoil's inboard end / {h}": _dist(shank_out, hs) for h, hs in halves.items()})
    m["grip_distance_mm"] = {f"{k} / {h}": _dist(R[k], hs) for k in ("shank", "collar") for h, hs in halves.items()}
    log("clearance", {k: round(v, 4) for k, v in m["clearance_mm"].items()}, "grip", {k: round(v, 5) for k, v in m["grip_distance_mm"].items()})
    if bad or min(m["clearance_mm"].values()) < CLEAR - 5e-3:          # the halves carry the airfoil cavity: their check, not the body's
        raise SystemExit(f"the halves fail their check: overlaps {bad}, clearances {m['clearance_mm']} (at least {CLEAR} mm)")
    m["axis_lines_z_mm"] = axis_lines(halves, R["root"], (xc, zc), z, (z["R_IN"] + 0.5 * z["COLLAR_L"], 9.0, 12.0))
    m["axis_covers_mm"] = covers_from(m["axis_lines_z_mm"])
    yl = {n: Probe(sh).hits((xc, 0.0, zc - 4.75), (0, 1, 0), 60.0) for n, sh in {**halves, "root": R["root"]}.items()}
    m["collar_axial_line_y_mm"] = {n: [round(float(p0[1] + t), 6) for t in ts] for n, (p0, dd, ts) in yl.items()}
    log("axis covers", json.dumps(m["axis_covers_mm"]), "collar axial", m["collar_axial_line_y_mm"])
    m["pitch_first_airfoil_contact_deg"] = pitch_first_contact(b3d, R, C, halves)
    log("pitch first contact", m["pitch_first_airfoil_contact_deg"])
    m["straight_assembly"] = straight_lift(b3d, R["root"], halves)
    label = labeller(z, (xc, zc), 0.5 * HUB_D, [(x, y) for x, y, _ in bolt_places(tuple(pat["angle_deg"]))], R["airfoil_y0"])
    m["hole_lines_rim_wall_mm"] = {}
    for name, sh in halves.items():
        p = Probe(sh)
        zs = {"gobek_ust": {"counterbore": zc + 0.5 * HUB_H - 0.5 * st["counterbore_depth_mm"], "hole": zc + DELTA + 0.5 * st["upper_floor_mm"]},
              "gobek_alt": {"trap": zc - 0.5 * HUB_H + 0.5 * st["trap_depth_mm"], "hole": zc - DELTA - 0.5 * st["lower_floor_mm"]}}[name]
        for what, zz in zs.items():
            vals = []
            for x, y, a in bolt_places(tuple(pat["angle_deg"])):
                cs, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
                sg = p.segments((0.25 * HUB_D * cs, 0.25 * HUB_D * sn, zz), (cs, sn, 0), span=0.75 * HUB_D)
                vals.append(round(sg[-1][1] - sg[-1][0], 6))
            m["hole_lines_rim_wall_mm"][f"{name} {what}"] = vals
    log("rim walls through the hole centres", m["hole_lines_rim_wall_mm"])
    m["probes"] = {}
    for name, sh in halves.items():
        bb = sh.bounding_box()
        p = Probe(sh)
        m["probes"][name] = {"z_range_mm": [bb.min.Z, bb.max.Z], "vertical_grid": vertical_grid(p, 0.5 * HUB_D, bb.min.Z, bb.max.Z, 0.25, label)}
        log(name, "vertical", {k: round(v["mm"], 4) for k, v in m["probes"][name]["vertical_grid"]["smallest_cover_by_feature"].items()})
        m["probes"][name]["radial_grid"] = radial_grid(p, 0.5 * HUB_D, bb.min.Z, bb.max.Z, 1.0, 0.1, label)
        log(name, "radial", {k: round(v["mm"], 4) for k, v in m["probes"][name]["radial_grid"]["smallest_rim_wall_by_feature"].items()},
            m["probes"][name]["radial_grid"]["rim_lines_below_0.45_mm_by_feature"])
        m["probes"][name]["normal_rays"] = normal_rays(sh, p, 0.1, 0, label)
        log(name, "rays", {k: round(v["mm"], 4) for k, v in m["probes"][name]["normal_rays"]["smallest_by_feature"].items()},
            m["probes"][name]["normal_rays"]["points_below_0.45_mm_by_feature"])

    (out / "hub_measured.json").write_text(json.dumps(m, indent=1, default=float) + "\n", encoding="utf-8")     # kept before the rest
    if any(v["blocked_or_unresolved"] for v in m["straight_assembly"].values()):
        raise SystemExit("straight assembly along the hub axis blocked or unresolved: "
                         + json.dumps({k: v["blocked_or_unresolved"] for k, v in m["straight_assembly"].items()}))
    m["section_gate"] = gate_sections(m)
    if any(v["deg"] is None and not v.get("no_contact_between_samples") for v in m["pitch_first_airfoil_contact_deg"].values()):
        raise SystemExit(f"pitch first contact unresolved: {m['pitch_first_airfoil_contact_deg']}")

    # ---- loads, hand rows, mass
    L, H, M, outer = loads_and_masses(b3d, key, d, spec, R, C, st, halves, hw, outer_path)

    # ---- files and picture
    solids = {"gobek_alt": halves["gobek_alt"], "gobek_ust": halves["gobek_ust"], "ic_kanat_kok": R["root"], **hw}
    files = export_files(b3d, out, solids, ("gobek_alt", "gobek_ust"))  # the blades' print meshes come from the print step, finer
    if any("refused" in v for v in files.values()):                  # no record of a part without its closed mesh
        raise SystemExit("no closed mesh: " + json.dumps({k: v["refused"] for k, v in files.items() if "refused" in v}))
    asm = out / "step" / "gobek_montaj.step"
    b3d.export_step(b3d.Compound([halves["gobek_alt"], halves["gobek_ust"], R["root"], _turn(b3d, R["root"]), *hw.values()]), str(asm))
    files[asm.name] = {"sha256": parts.sha(asm), "what": "both halves, both inner blades with root, the 12 hardware solids (fixed places, no mates)"}
    section_picture(b3d, R, halves, hw, tuple(pat["angle_deg"]), out / "hub_section.png")
    priv = {"key": key, "inner_step": str(inner_path), "outer_step": str(outer_path), "axis_xz_mm": [xc, zc], "airfoil_inboard_end_y_mm": R["airfoil_y0"],
            "y_grip_end_mm": C["y_grip_end"], "y_pocket_mm": C["y_pocket"], "bolt_stack": bs, "pattern": pat, "measured": m, "loads": {k: v for k, v in L.items() if k in PRIVATE_LOADS},
            "hand": H, "mass": M, "files": files, "root_union": parts.UNIONS, "cuts_retried": CUTS, "rim_margins": margins,
            "code_sha256": _code_sha(), "loads_run": _run_record("hub2.py build", inner_path, outer_path, L, None)}
    (out / "hub_private.json").write_text(json.dumps(priv, indent=1, default=float) + "\n", encoding="utf-8")
    log("written", out / "hub_private.json")
    publish(key, priv, d, spec)



def _ranges(angles, step=1.0):
    """[[first, last], ...] of runs of a sorted list of angles one ``step`` apart (wrapping at 180)."""
    out = []
    for a in sorted(angles):
        if out and abs(a - out[-1][1] - step) < 1e-6:
            out[-1][1] = a
        else:
            out.append([a, a])
    if len(out) > 1 and out[0][0] == 0.0 and abs(out[-1][1] + step - 180.0) < 1e-6:
        out[0][0] = out.pop()[0] - 180.0
    return out


def _band(u):
    return "below 0.5" if u < 0.5 else "0.5 to 1" if u < 1.0 else "1 to 2" if u < 2.0 else "2 or more"


def _force_band(f):
    """A load row as a 50 N range (the owner's decision of 2026-12-11: exact load rows stay in the private record; beside the
    archived row and the published masses an exact pull-out gives the outer blade's centre-of-mass lever back)."""
    lo = 50.0 * math.floor(f / 50.0)
    return f"{lo:.0f} to {lo + 50.0:.0f} N"


def _wall_band(v):
    """A distance from the hub to the source-derived root, published as a 1 mm band: exact, beside the published offsets and
    first-party places, it gives the root's extent or its axis's place back."""
    return "below 0.45" if not v >= RIM_MIN else "0.45 to 1" if v < 1.0 else "1 to 2" if v < 2.0 else "2 to 3" if v < 3.0 else "3 or more"


def _pitch_band(v):
    """The first-contact pitch angle, published as a lower bound: exact, beside the published clearance, it gives the radius of
    the root's contact point about its axis."""
    if v.get("deg") is not None:
        return f"more than {math.floor(v['deg'])} deg"
    how = ("sampled every 0.5 deg; the gap's rate bound rules out a contact between samples" if v.get("no_contact_between_samples")
           else "a single sample at the end of the range")
    return f"none up to {v.get('up_to_deg', 10.0):g} deg ({how})"


def _mins(probes, family, table):
    """Smallest value of each feature over both halves, by feature name (no places), as a band: even a first-party feature's
    probed minimum lies on a grid line placed against the root's private axis, or beside a part placed on it (the archived
    hub's holes beside its pocket gave that axis back). The first-party walls are published exactly from their own sources:
    the axis covers, ``rim_margins``, the stack's floors, the rim walls through the hole centres."""
    low = {}
    for h in ("gobek_alt", "gobek_ust"):
        for k, v in probes[h][family][table].items():
            low[k] = min(v["mm"], low.get(k, math.inf))
    return {k: _wall_band(v) for k, v in sorted(low.items())}


def publish(key, priv=None, d=None, spec=None):
    """``hub_<KEY>.json`` here from the private record: first-party hub values, ratios, bands and verdicts. Withheld: the root
    axis place, every probe place, the airfoil's inboard end, CG coordinates, moments, the in-plane force and every exact load
    row (pull-outs as 50 N ranges, utilisations and the joint's cheek rows as bands: the owner's decision of 2026-12-11), every
    probed minimum and every exact distance or angle from the hub to the source-derived root (bands and verdicts instead:
    ``_mins``, ``_wall_band``, ``_pitch_band``). The sections are gated again here (``gate_sections``), so no record is
    written of a failing hub. The inner blade's STL is not listed: its print mesh is exported by the print step, finer."""
    out = PRIVATE / key / "hub"
    priv = priv or json.loads((out / "hub_private.json").read_text(encoding="utf-8"))
    bef = json.loads((PRIVATE / "R13" / "before_probes.json").read_text(encoding="utf-8"))
    m, H, M, bs = priv["measured"], priv["hand"], priv["mass"], priv["bolt_stack"]
    st = {**bs["rows"][str(bs["length_mm"])], "length_mm": bs["length_mm"]} if str(bs["length_mm"]) in bs["rows"] else {**bs["rows"][bs["length_mm"]], "length_mm": bs["length_mm"]}
    pat, g = priv["pattern"], bs["gap_mm"]
    z = parts.sizes(None)
    w_flat = math.sqrt((0.5 * z["COLLAR_D"]) ** 2 - (0.5 * z["COLLAR_D"] - z["FLAT"]) ** 2)
    pf = m["pitch_first_airfoil_contact_deg"]
    th_air = min((abs(v["deg"]) for v in pf.values() if v.get("deg") is not None), default=None)     # None: no contact within the swept range
    ax_b, ax_a = bef["axis_covers_mm"], m["axis_covers_mm"]
    k_col = next(k for k in ax_a if k.startswith("y=5.25"))
    before = {
        "what": "the archived R13 hub (full_rotor_13in_20261209, unchanged): 33 x 12 mm, halves meeting at the split, bores +0.15 mm on radius, "
                "4 x M3 through holes, 7 mm washers on the 27 mm circle; probed on its STEP with the same tools as the revision",
        "lower_cover_under_collar_mm": round(ax_b["y=5.25"]["lower_cover_mm"], 3), "upper_cover_over_flat_mm": round(ax_b["y=5.25"]["upper_cover_mm"], 3),
        "covers_over_shank_mm": [round(ax_b["y=9"]["lower_cover_mm"], 3), round(ax_b["y=9"]["upper_cover_mm"], 3)],
        "root_socket_gap_on_radius_mm": round(ax_b["y=5.25"]["gap_below_root_mm"], 3),
        "rim_ligament_through_hole_centres_mm": min(min(v) for v in bef["rim_ligament_through_hole_centres_mm"].values()),
        "washer_overhang_beyond_rim_mm": 0.5 * 27.0 + 3.5 - 16.5,
        "smallest_cover_by_feature_mm": _mins(bef, "vertical_grid", "smallest_cover_by_feature"),
        "smallest_rim_wall_by_feature_mm": _mins(bef, "radial_grid", "smallest_rim_wall_by_feature"),
        "smallest_wall_by_feature_mm": _mins(bef, "normal_rays", "smallest_by_feature"),
        "pitch_rotation_overlap_mm3": {k: round(sum(h["volume_mm3"] for h in v.values()), 4) for k, v in bef["pitch_rotation"].items()},
        "pitch_contact_surfaces": "the airfoil root between its inboard end and the rim (lower half) and its other face where it leaves the rim (upper "
                                  "half): the hub was cut by the blade's root piece with zero clearance, so these, not the flat (0.15 mm clearance, "
                                  "about 3 deg of free play), stopped a pitch turn",
        "audit_values": "0.35 / 1.10 / 0.15 mm and the +-0.1 deg overlaps (0.065 / 0.075 mm3) reproduced",
    }
    after = {
        "lower_cover_under_collar_mm": round(ax_a[k_col]["lower_cover_mm"], 3), "upper_cover_over_flat_mm": round(ax_a[k_col]["upper_cover_mm"], 3),
        "covers_over_shank_mm": [round(ax_a["y=9"]["lower_cover_mm"], 3), round(ax_a["y=9"]["upper_cover_mm"], 3)],
        "root_socket_gap_on_radius_mm": round(ax_a[k_col]["gap_below_root_mm"], 4),
        "rim_wall_through_hole_centres_mm": {k: min(v) for k, v in m["hole_lines_rim_wall_mm"].items()},
        "smallest_cover_by_feature_mm": _mins(m["probes"], "vertical_grid", "smallest_cover_by_feature"),
        "smallest_rim_wall_by_feature_mm": _mins(m["probes"], "radial_grid", "smallest_rim_wall_by_feature"),
        "smallest_wall_by_feature_mm": _mins(m["probes"], "normal_rays", "smallest_by_feature"),
        "below_0.45_mm_only_at": sorted({k for h in ("gobek_alt", "gobek_ust") for t in (m["probes"][h]["radial_grid"]["rim_lines_below_0.45_mm_by_feature"],
                                                                                       m["probes"][h]["normal_rays"]["points_below_0.45_mm_by_feature"])
                                         for k, n in t.items() if n}),
        "section_gate": gate_sections(m),
        "hardware_to_root_cavities_mm": _wall_band(pat["wall_mm"]),
        "hardware_to_opened_root_cavity_mm": {k: _wall_band(v["wall_mm"]) for k, v in m["opened_cavity_hardware_wall"].items()},
        "smallest_clearance_of_the_other_root_surfaces_mm": round(min(m["clearance_mm"].values()), 2),
        "bore_contact_distance_mm": {k: round(v, 6) for k, v in m["grip_distance_mm"].items()},
        "overlap_mm3": {"largest": max(v for v in m["overlap_mm3"].values() if v is not None), "unresolved": [k for k, v in m["overlap_mm3"].items() if v is None]},
        "feather_edges": "the smallest values (to a few hundredths) are knife edges, not walls: where the root cavity leaves the rim at a shallow "
                         "angle (as in the archived hub) and where its rounded edge meets a relieved split face; they carry no load, are thinner than "
                         "one extrusion line and are dropped by the slicer. Every load-bearing section is listed by feature beside them",
        "method": "exact kernel line/face intersections: vertical lines on a 0.25 mm grid, radial lines every 1 deg and 0.1 mm of height, and "
                  "inward-normal rays from points spread over the whole surface (one per 0.1 mm2); minimum distances by BRepExtrema",
    }
    jp = priv["loads"].get("joint_with_pivot")                          # None: the joint's private record was not found
    rows = {}
    for rpm, r in priv["loads"]["rows"].items():
        h = H["rows"][rpm]
        arch = (priv["loads"].get("archived") or {}).get(rpm, {})
        ratio = r["collar_shoulder"]["pull_out_n"] / arch["archived_scalar_n"] if arch else None
        rows[f"{rpm} rpm, exploratory"] = {
            # one section only: two sections' ranges meeting at a boundary would narrow the shoulder's value
            "pull_out_at_collar_shoulder_n": _force_band(r["collar_shoulder"]["pull_out_n"]),
            "pull_out_over_archived": ("no archived row" if ratio is None else "above the archived row by less than 10 %" if 1.0 < ratio < 1.1
                                       else "not within 10 % above the archived row"),
            "collar_shoulder_bearing_utilisation": _band(h["collar_shoulder_bearing_utilisation"]),
            "shank_tension_only_utilisation_in_plane": _band(h["shank_tension_only_utilisation_xy"]),
            "shank_tension_bending_torsion_utilisation_in_plane": _band(h["shank_combined_utilisation_xy"]),
            "shank_tension_bending_torsion_utilisation_across_layers": _band(h["shank_combined_utilisation_across_layers"]),
            "bore_bearing_peak_utilisation": _band(h["bore_bearing_peak_utilisation"]),
            "preload_per_bolt_to_keep_both_halves_bearing_under_the_flap_couple": _band(h["preload_per_bolt_to_keep_the_halves_bearing_under_flap_n"] / 100.0) + " x 100 N",
            "preload_per_bolt_for_friction_alone_to_hold_the_centrifugal_torsion": _band(h["preload_per_bolt_for_friction_alone_to_hold_the_torsion_n"] / 100.0) + " x 100 N"}
    doc = {
        "schema": "pyfoldable.prototype.hub_root/2", "physical_qualification": False, "key": key, "record": "r13_closure_20261210",
        "supersedes": "full_rotor_13in_20261209/hub_R13.json for the hub and root connection (the archived record is unchanged)",
        "design": "S95R's collared round root shank on each inner blade (unchanged), clamped in a split hub; the hub revised",
        "shank": {"diameter_mm": z["SHANK_D"], "collar_diameter_mm": z["COLLAR_D"], "collar_length_mm": z["COLLAR_L"], "flat_depth_mm": z["FLAT"], "root": "unchanged from R13"},
        "decisions": {
            "clamped_root": f"each half's split face relieved by {DELTA} mm, so the halves never meet when tightened and the preload goes into the root "
                            f"(coordinator start 0.30 mm; {DELTA} mm makes each half {0.5 * HUB_H - DELTA:g} mm = {round((0.5 * HUB_H - DELTA) / LAYER)} whole "
                            f"layers of {LAYER} mm, so the printed split face lands where drawn, and widens the margin against bottoming out)",
            "bores": "shank 8.0 and collar 11.0 with its flat at nominal size (zero radial clearance); the upper half's flat bears on the collar's flat: positive pitch index",
            "collar_pocket_axial_clearance_mm": AXIAL, "pull_out_restraint": "the collar's outboard shoulder on the pocket's outboard face",
            "other_root_surfaces_clearance_mm": CLEAR,
            "other_root_surfaces": "the airfoil from its inboard end to the rim, the spar cone and the shank beyond the grip are cut with this clearance "
                                   f"(the root piece's sections, offset {SHIFT} mm in their planes every {SECTION_STEP} mm from {CLEAR} + 0.05 mm "
                                   "before the airfoil's inboard end to beyond the rim: the shank beyond the grip, the spar cone and the airfoil; each "
                                   "section swept along the hub axis to its half's split face and lofted, one cut per half, open toward the split face "
                                   "for straight assembly), and measured: no zero-clearance pitch stop. They bear only if the collar sits "
                                   "loose enough at its flat that a pitch turn reaches the airfoil before the flat engages "
                                   "(see tolerance_and_contact_stack)",
            "hub_mm": {"diameter": HUB_D, "height": HUB_H, "was": [33.0, 12.0]},
            "motor_interface": "UNRESOLVED: no shaft bore, no motor bolt pattern (the motor is not known)",
        },
        "hardware": {
            "bill_of_materials": [
                {"item": f"socket head cap screw M3 x {st['length_mm']}", "standard": HW["screw"]["standard"], "quantity": 4, "head_mm": [HW["screw"]["head_diameter_mm"], HW["screw"]["head_height_mm"]["max"]],
                 "socket_mm": HW["screw"]["socket_mm"], "length_limits_mm": HW["screw"]["length_limits_mm"][st["length_mm"]] if st["length_mm"] in HW["screw"]["length_limits_mm"] else HW["screw"]["length_limits_mm"][int(st["length_mm"])],
                 "material": HW["screw"]["material"]},
                {"item": "plain washer M3, small series", "standard": HW["washer"]["standard"], "quantity": 4, "mm": [HW["washer"]["inner_diameter_mm"], HW["washer"]["outer_diameter_mm"], HW["washer"]["thickness_mm"]["nominal"]],
                 "place": "under each screw head"},
                {"item": "hexagon nut M3", "standard": HW["nut"]["standard"], "quantity": 4, "across_flats_mm": HW["nut"]["across_flats_mm"], "height_mm": HW["nut"]["height_mm"]["max"],
                 "place": "captive in a hex trap of the lower half, a flat facing the rim"}],
            "source": HW["source"], "clearance_hole_mm": HW["clearance_hole_mm"], "counterbore_diameter_mm": HW["counterbore_diameter_mm"],
            "counterbore_depth_mm": st["counterbore_depth_mm"], "trap_across_flats_mm": HW["trap_across_flats_mm"], "trap_depth_mm": st["trap_depth_mm"],
            "notes": [HW["counterbore_note"], HW["trap_note"], HW["clearance_hole_note"]],
            "bolt_circle_mm": CIRCLE, "pattern_pair_angles_deg": pat["angle_deg"], "pair_separation_deg": pat["separation_deg"],
            "pattern": "symmetric under the 180 deg turn that maps one blade on the other (bolts at a, b, a + 180, b + 180), so both roots are clamped alike; "
                       + pat["square_pattern_note"],
            "pattern_scan_result": "the chosen pair lies inside a run of pair angles that keep the wall (1 deg scan); the run's ends are "
                                   "private (they depend on the root's place)" if any(abs(a - pat["angle_deg"][0]) < 1e-6 for a in pat["pairs_clear_deg"])
                                   else "the chosen pair is not in the scan's clear set",
            "pattern_scan": f"1 deg scan of a bolt pair's angle: exact distance from its complete hardware (hole, counterbore with washer and head, trap) to "
                            f"every root cavity of both blades (to the airfoil piece less {SHIFT}, the most its cutter reaches); the chosen pattern checked "
                            f"again with the envelopes grown by {WALL} mm against the cavities as cut "
                            f"by checked Booleans, and a {HW['access_diameter_mm']} mm vertical key-access cylinder "
                            f"{HW['key_free_length_mm'] + 5:g} mm above the upper face against both inner blades: all zero",
            "stack": {"screw_length_mm": st["length_mm"], "head_below_upper_face_mm": st["head_below_upper_face_mm"], "tip_below_lower_face_mm": st["tip_below_lower_face_mm"],
                      "tip_beyond_nut_mm": st["tip_beyond_nut_mm"], "thread_engaged_mm": st["thread_engaged_mm"], "engagement": st["engagement"],
                      "upper_floor_mm": st["upper_floor_mm"], "lower_floor_mm": st["lower_floor_mm"],
                      "why_this_length": "of 8, 10, 12, 16 and 20 mm the feasible length (head never proud, tip never beyond the lower face, whole nut "
                                         "engaged with a pitch beyond it, over the gap window and the screw's length limits) with the thickest floors",
                      "other_lengths": {str(k): ("feasible" if v.get("feasible") else "not feasible") for k, v in bs["rows"].items()}},
            "overhang": (lambda r: f"none: the counterbore stays {r['counterbore_to_rim_mm']} mm and the trap's nearest corner "
                                   f"{r['trap_corner_to_rim_mm']} mm inside the {HUB_D:g} mm disc; the {HW['washer']['outer_diameter_mm']} mm washer "
                                   f"sits {r['washer_inside_counterbore_on_radius_mm']} mm inside its counterbore on radius, the nut "
                                   f"{r['nut_inside_trap_on_each_flat_mm']} mm inside its trap on each flat")(rim_margins()),
            "rim_margins_mm": rim_margins(),
            "tool": f"{HW['key']}, vertically from above; the nut is captive (no tool)", "tightening": "snug until the root cannot be turned by hand, then check the split "
                    f"gap with feelers: expected {round(g['min'], 2)} to {round(g['max'], 2)} mm (nominal {round(g['nominal'], 2)}); no numeric torque for printed bodies",
        },
        "tolerance_and_contact_stack": {
            "assumption": f"printed diameters of the bores and the root within +-{TOL_D} mm (not measured); the root's lower side in its print "
                          "is support-printed (the inner blade stands on its leading edge with the root axis on the bed), so that side's diameter is the least certain",
            "split_gap_after_seating_mm": {k: round(v, 3) for k, v in g.items()},
            "gap_rule": "gap = 2 x relief + (root diameter - bore diameter) of the tighter of shank and collar (the collar's height including its flat)",
            "bottoming_out": f"the halves meet before gripping the root only if both shank and collar bores exceed the root by more than {2 * DELTA:g} mm on "
                             f"diameter: outside the assumption (worst case within it: {2 * TOL_D:g} mm)",
            "seat": "the tighter of shank and collar seats top and bottom; the collar's flat bears on the upper half's flat when the collar is the tighter",
            "stay_apart": [f"the two halves' split faces ({round(g['min'], 2)} to {round(g['max'], 2)} mm)", f"the collar's two end faces and the pocket ({AXIAL} mm each side, nominal)",
                           f"every airfoil, spar and shank-beyond-grip surface ({CLEAR} mm, measured)", "screw shank in the clearance holes",
                           "head and washer in the counterbore (0.2 mm on radius)"],
            "looser_element": f"the other element is left with up to {round(4 * TOL_D, 2)} mm diametral clearance; pitch is then held by friction until the "
                              f"collar's flat edge meets the pocket flat after {round(math.degrees(0.1 / w_flat), 2)} deg per 0.1 mm of clearance at the flat",
            "airfoil_first_contact_deg": {k: _pitch_band(v) for k, v in pf.items()},
            "flat_stops_pitch_before_the_airfoil_while_clearance_at_the_flat_below_mm": round(w_flat * math.radians(math.floor(th_air)), 2) if th_air else None,
            "flat_stops_note": "from the lower end of the first-contact band (a whole degree), so the published limit is on the safe side",
            "assembly": "straight along the hub axis: each root drops into the lower half, the upper half closes over both; the bores are less than "
                        "half cylinders (relief) and the airfoil/spar cavity of each half is open toward its split face (its sections swept along the "
                        "axis), so nothing of a half lies over or under the airfoil's edges; pull-out is held by the collar shoulder, not by friction",
            "straight_assembly_check": {k: {"lifts": v["lifts"], "largest_common_mm3": v["largest_mm3"], "blocked_or_unresolved": len(v["blocked_or_unresolved"])}
                                        for k, v in m["straight_assembly"].items()},
            "straight_assembly_method": f"each root (the inner blade within the hub circle) lifted out of the lower half and the upper half lifted off "
                                        f"each root every {LIFT_STEP} mm up to {LIFT_TOP} mm: common volume by clevis.contact (two operations must agree; "
                                        f"blocked above {clevis.OVERLAP_MM3} mm3)",
            "straight_assembly_first_revision": "the first R13B halves (offset-loft cavity only) were blocked: the native assembly's straight moves met "
                                                "material over or under the airfoil's edges near the rim (largest common volume 3.48 mm3 for the root "
                                                "out of the lower half, 1.22 mm3 for the upper half off the root); never issued",
            "straight_assembly_second_revision": "the second R13B halves (the swept cutter cut on top of the loft) lifted straight with no common "
                                                 "volume, but where the two cutters' surfaces nearly coincide (the grip end, the rim) sliver faces "
                                                 "remained and no closed mesh was made of either half; never issued. The cavity is now cut once per "
                                                 f"half by its swept cutter, its envelope read from the offset section at {SHADOW_DENSE} points",
            "measure_on_the_print": ["shank and collar diameters, the collar's flat height, on the root and in both halves' bores", "the split gap at four places after snugging",
                                     "pitch play by hand before and after snugging", "the collar's axial play"],
        },
        "load_path": [
            {"load": "clamp (bolt preload)", "path": "head, washer, counterbore floor; upper half around the bores; root (shank and collar, flat); lower half; trap ceiling; nut",
             "covers": "bores' crowns in compression, the thin covers as short panels over the pocket; the split faces carry nothing"},
            {"load": "pull-out (centrifugal)", "path": "collar shoulder on the pocket's outboard face (both halves); hub core between the two root ends in tension",
             "covers": "none directly: the pocket face is backed by the core and the walls beside the bore"},
            {"load": "flap bending", "path": "contact couple at the two ends of the shank grip: upward on one half, downward on the other; the bolts hold the halves on the root",
             "covers": "the covers over the shank and the collar take the end pressures; preload must exceed the couple's end force"},
            {"load": "lead-lag bending (eccentric root axis: the centrifugal line does not pass through the shank axis)",
             "path": "side pressure on the bore walls beside the split, both halves", "covers": "the thick walls between the bores and the bolts, not the covers"},
            {"load": "torsion about the shank (products of inertia, centrifugal)", "path": "the collar's flat on the upper half's flat when seated; otherwise friction on the clamped root",
             "covers": "the upper cover over the flat"},
        ],
        "print": {"hub_halves": "each half printed with its outer face on the bed: sockets and split face open upward with no support in the sockets; "
                                "the upper half turned over. Counterbores and traps open on the bed face: their floor/ceiling bridges are the slicer's (the slicer agent's) job",
                  "cover_layers": f"the lower cover under the collar {after['lower_cover_under_collar_mm']} mm = "
                                  f"{after['lower_cover_under_collar_mm'] / LAYER:g} layers of {LAYER} mm (100 % infill print model: fully solid)"},
        "loads": {"method": "mass.centrifugal_resultant: each body (inner blade with root, outer blade trimmed as printed, the pivot hardware as its real "
                            "parts, installed) at its own CG with its own products of inertia, about root points on the shank axis; centrifugal only, "
                            "exploratory speeds, no aerodynamic load",
                  "rows": rows,
                  "correction": "the archived scalar put the outer blade's mass at the hinge radius and summed radii as scalars; the vector resultant at the "
                                "real CGs, and the eccentric root axis add a lead-lag moment the archived row did not have",
                  "withheld": "every exact load row, the moments, the in-plane force and CG coordinates (the owner's decision of 2026-12-11): "
                              "pull-outs are 50 N ranges and utilisations bands. Beside the archived row and the masses an exact pull-out gives "
                              "the outer blade's centre-of-mass lever; with it, the moments give the root axis's offset. The exact rows are in the "
                              "private record. The ranges add no new exact row but do not make the lever private: R13's archived record, "
                              "left unchanged as issued, still contains values that give it, and commit 6db3e33 holds the exact rows "
                              "published on 2026-12-11; this record does not remove them",
                  "per_newton_of_preload_per_bolt_mpa": {k: round(v, 4) for k, v in H["per_newton_of_preload_per_bolt"].items()},
                  "friction_torque_per_newton_of_preload_per_bolt_nmm": round(H["friction_torque_per_newton_preload_per_bolt_nmm"], 3),
                  "assumed_friction": MU, "pla_allowables_mpa": H["pla"], "safety_factor": H["safety_factor"],
                  "asa": "no ASA allowable in the repository: no ASA row; PLA values are not transferred",
                  "joint_cheeks_with_the_pivot_hardware": (
                      {"rows": {f"{rpm} rpm, exploratory": {"bearing_on_the_cheeks": _band(v["bearing_cheeks"]), "net_section_of_the_cheeks": _band(v["net_cheeks"]),
                                                            "cheek_root_upper_bound": _band(v["cheek_root_upper_bound"])}
                                for rpm, v in jp.items()},
                       "why": "the joint's hand rows (R13B's joint record: the same joint as R13) carry the outer blade's force on the pin and "
                              "its couple. The pivot hardware is clamped on the sleeve and bears on the two cheek holes through it, so its own "
                              "centrifugal force adds to the cheeks' pin-force terms (not to the couple term, not to the tongue); the cheek "
                              "nearer the hardware's centre of mass takes the larger share. The cheek root's row is scaled in full, an upper "
                              "bound. Centrifugal only, PLA allowables, SF 2; the screen's couple path and the pin's shear and bending were "
                              "not recomputed. Exact rows owner-private"}
                      if jp else "not computed: the joint's owner-private record was not found")},
        "mass": {"parts_g": {k: round(v, 3) for k, v in M["parts_g"].items()}, "pivot_steel_per_blade_g": round(M["pivot_steel_per_blade_g"], 3),
                 "hub_hardware_total_g": round(M["hub_hardware_total_g"], 3), "rotor_g": round(M["rotor_g"], 2), "rotor_without_hub_hardware_g": round(M["rotor_without_hub_hardware_g"], 2),
                 "rotor_inertia_about_axis_kg_m2": M["rotor_inertia_about_axis_kg_m2"], "archived_rotor_g": 39.84,
                 "method": "CAD mass: PLA 1.24 g/cm3 100 % infill print model; steel 7.85 g/cm3 on the drawn hardware (the pivot as its real parts, "
                           "the screw's thread drawn at its major diameter; the stainless sleeve taken as steel); no catalogue or weighed mass here"},
        "before": before, "after": after,
        "files": {k: {a: b for a, b in v.items() if a in ("sha256", "solids", "closed", "read_back_closed", "components", "mesh_tolerance_mm", "refused")}
                  for k, v in priv["files"].items() if k != "ic_kanat_kok.stl"},      # an earlier build's coarse blade mesh: not a print file
        "unresolved": ["printed fits: all diameters, the split gap and the pitch play are to be measured on the print (assumed +-0.15 mm)",
                       "the motor interface", "no contact/structural solver run: the hand rows are plain-section estimates, centrifugal only",
                       "ASA strength (no allowable)", "the nut trap and counterbore print fit (bridging, hex size) until sliced and printed"],
    }
    (HERE / f"hub_{key}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8", newline="\n")
    log("written", HERE / f"hub_{key}.json")
    return doc


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "before":
        before()
    elif a and a[0] == "lift":
        lift(a[1], a[2:])
    elif a and a[0] == "pitch":
        pitch(a[1], a[2:])
    elif a and a[0] == "loads":
        loads(a[1], a[2:])
    elif a and a[0] == "publish":
        publish(a[1])
    elif a:
        build(a[0], a[1:])
    else:
        raise SystemExit(__doc__)
