"""A short three-dimensional flow comparison of the deployed joint region: geometry export, flow conditions, OpenFOAM cases.

    ./venv/bin/python reports/prototype_13in_20261118/joint_continuity_20261208/tools/flow_case.py conditions
    ./venv/bin/python .../flow_case.py export REF C1 S2
    ./venv/bin/python .../flow_case.py case C1 M1 [advance|static] [--hardware built|plug|none] [--layers N] [--model kOmegaSST|laminar] [--mesh-from NAME]
    bash outputs/private/joint_continuity_20261208/flow/cases/<name>/run.sh mesh 5 ; bash .../run.sh solve 5 800 ; bash .../run.sh sample 5
    ./venv/bin/python .../flow_case.py collect

Geometries in the hinge frame of ``openings.py`` (x = u chord toward the trailing edge, y = v span outboard, z = w pin
axis, +z the suction side): ``REF`` the continuous envelope the bodies are cut from (no joint, no hardware), and any key of
``jc.py`` (``C1``, ``S2``, ``S3``): the built deployed joint with the pivot hardware. ``--hardware`` takes the stack off (``plug``:
the sleeve alone stays and closes the pin bore flush with the washer seats; ``none``: the bore as built) or puts C1's stack on
``REF`` (``built``): what the hardware costs and what the openings cost, apart. Lengths are divided by the chord at the hinge
radius, the speed is 1, so the viscosity is 1/Re and forces are coefficients after division by half the slab's span.
``--layers``, ``--model laminar``, ``static`` and ``--mesh-from`` are written but were not run for this record.

Set-up: a rectilinear slab of fixed span around the joint window; the blade passes through both span-side planes, which are
slip (symmetry) planes: the two end sections differ in chord and twist, so the slab is not periodic. Uniform inflow with the
relative speed and incidence of the blade-element solution at the hinge radius (the candidate's stored load point; a static
point as an incidence sensitivity). Steady RANS, kOmegaSST with an all-y+ wall function.

Not in this model: rotation (Coriolis, centrifugal pumping through the openings, the radial speed gradient), spanwise flow,
the induced-velocity field of the rotor other than through the incidence, blade deflection, surface roughness of a print.
Nothing here is a rotor thrust, power or efficiency, and ``physical_qualification`` stays false. Geometry, meshes, results
and every length are private (``outputs/private/joint_continuity_20261208/flow/``); the public ``flow.json`` holds
coefficients, ratios, counts and limits.
"""
import hashlib
import json
import math
import re
import shutil
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jc  # noqa: E402
import openings  # noqa: E402
from pyfoldable.prototype import aero, cad, clevis, clevis_kit  # noqa: E402

# What-if keys: not keys of this record. They are added to ``jc`` in this process only, as ``outputs/review/jc/whatif_cheek.py``
# does; ``jc.py`` is not edited. Their cases go into the ``what_if`` block of ``flow.json``, never into its main tables.
WHATIF = {"X4": {"base": "S3", "suffix": "-tip4-fs100-cf4-tf8-fl", "changes": {"cheek_fill_mm": 0.4},
                 "what": "not a key of this record; cheek threshold what-if: S3 with each cheek kept wherever it alone is at least 0.4 mm thick instead of 0.8 mm"}}
for _key, _w in WHATIF.items():
    if _key not in jc.REVISIONS:
        jc.REVISIONS[_key] = {"suffix": _w["suffix"], "changes": {**jc.REVISIONS[_w["base"]]["changes"], **_w["changes"]}, "what": _w["what"]}
        jc.alt.ALTERNATIVES = {**jc.alt.ALTERNATIVES, _key: jc.REVISIONS[_key]}

OUT = jc.PRIVATE / "flow"
TEMPLATE = Path(__file__).resolve().parent / "flow_template"
LOAD_POINT = "candidate's own speed"
SLAB_MARGIN_MM = (14.0, 15.0)          # slab beyond the joint window, inboard and outboard; the stubs (30, 40) reach past it
DOMAIN = {"xMin": -8.0, "xMax": 12.0, "zMin": -8.0, "zMax": 8.0}      # chords, from the pin
LEVELS = {"M1": 5, "M2": 7, "M3": 10}   # background cells across the slab's span; every refinement level follows them
INFLOW_TU, INFLOW_NUT_RATIO = 0.005, 2.0


# ------------------------------------------------------------------------------------------------ flow conditions
def conditions():
    """Relative flow at the hinge radius from the candidate's own blade-element solution (rotor frame: thrust +z)."""
    cd = jc.alt.cd
    c = cd.setup(jc.alt.BASE)                                   # the stored load point belongs to the base candidate
    d, s = c["d"], c["spec"]
    full = json.loads((c["priv"] / "candidate_full.json").read_text(encoding="utf-8"))
    rpm = full["loads"][LOAD_POINT]["rpm"]
    speed = cd.fs.SCREEN_AT[0]
    _, cand, _, _, _ = cd.schedules(c)
    if isinstance(cand, str):
        raise SystemExit(f"the candidate's sections have no polars: {cand}")
    dv, D = cd.cm.aero_view(d), d.planform.diameter_mm / 1000.0
    fr = clevis.frame(d, s)
    nu = aero.ATMOSPHERE["dynamic_viscosity_pa_s"] / aero.ATMOSPHERE["air_density_kg_m3"]
    out = {"load_point": LOAD_POINT, "rpm": rpm, "hinge_radius_mm": s.hinge_radius_mm, "chord_mm": fr["chord_mm"], "twist_deg": fr["twist_deg"],
           "kinematic_viscosity_m2_s": nu, "atmosphere": aero.ATMOSPHERE, "points": {}}
    for name, J, bounds in (("advance", speed / (rpm / 60.0 * D), "error"), ("static", 0.0, "clamp")):
        row = aero.run_point(dv, cand, rpm, J, bounds=bounds)
        if row["status"] != "ok":
            out["points"][name] = {"status": row["status"], "reason": row["reason"]}
            continue
        el = sorted(row["elements"], key=lambda e: e["r_mm"])
        at = lambda k: float(np.interp(s.hinge_radius_mm, [e["r_mm"] for e in el], [e[k] for e in el]))    # noqa: E731
        alpha, re_, twist = at("alpha_deg"), at("reynolds"), at("twist_deg")
        phi = math.radians(twist - alpha)
        W = re_ * nu / (at("chord_mm") / 1000.0)
        w_rotor = np.array([math.cos(phi), 0.0, -math.sin(phi)])            # blade moves toward -x, air leaves toward -z
        comp = [float(w_rotor @ np.asarray(fr[k], dtype=float)) for k in ("e1", "e2", "n")]
        out["points"][name] = {
            "status": "ok", "J": J, "forward_speed_m_s": row["forward_speed_m_s"], "polar_bounds": bounds,
            "note": "the candidate's stored load point" if bounds == "error" else
                    "same speed, no forward speed; the blade-element row clamps polar data on inboard annuli: an incidence sensitivity only",
            "alpha_deg": alpha, "inflow_angle_deg": math.degrees(phi), "reynolds": re_, "mach": at("mach"), "relative_speed_m_s": W,
            "section_cl_of_the_strip_model": at("cl"), "section_cd_of_the_strip_model": at("cd"),
            "direction_in_the_hinge_frame_u_v_w": comp, "alpha_in_the_hinge_frame_deg": math.degrees(math.atan2(comp[2], comp[0])),
            "spanwise_share_dropped": comp[1],
            # by the sign of the strip model's lift, not of the chord line's incidence: the section is cambered
            "suction_side": "+w" if at("cl") > 0 else "-w", "pressure_side": "-w" if at("cl") > 0 else "+w",
            "chord_line_incidence": "positive: the flow has a +w component" if comp[2] > 0 else
                                    "negative: the flow has a -w component and meets the nose from the +w side, the lift still points to +w"}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "flow_conditions.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    for k, p in out["points"].items():
        print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in p.items() if a != "note"}, flush=True)
    return out


# ------------------------------------------------------------------------------------------------ geometry
def _stl(path, v, f):
    tri = v[f].astype("<f4")
    rec = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["v"] = tri
    with open(path, "wb") as h:
        h.write(b"flow_case".ljust(80, b" "))
        h.write(np.uint32(len(tri)).tobytes())
        h.write(rec.tobytes())


def _open_edges(v, f, weld=1e-4):
    """(edges used once, edges used more than twice) of a triangle mesh after welding vertices closer than ``weld`` mm:
    (0, 0) for a closed manifold body. The mesher returns every face with its own vertices, so the weld comes first."""
    _, idx = np.unique(np.round(v / weld).astype(np.int64), axis=0, return_inverse=True)
    f = idx.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    _, n = np.unique(e, axis=0, return_counts=True)
    return int((n == 1).sum()), int((n > 2).sum())


def export(key):
    """STL of one geometry in chord units, in three files by where a triangle lies: ``skin_window`` (inside the joint window's
    span), ``skin_blade`` (outside it) and ``hardware``. The same window for every key, so the same refinement in the same place."""
    b3d = cad._b3d()
    c = jc.context("C1" if key == "REF" else key)
    d, s = c["d"], c["spec"]
    joint = clevis.build(d, s, stub_mm=openings.STUBS)
    fr = joint["meta"]["frame"]
    chord, Rw = fr["chord_mm"], s.wall_radius_mm
    window = (-(Rw + s.root_length_mm), Rw)
    slab = (window[0] - SLAB_MARGIN_MM[0], window[1] + SLAB_MARGIN_MM[1])
    if key == "REF":
        a, b = openings.envelope(b3d, joint, d, s)
        try:
            printed = [clevis._bool("+", a, b)]
        except Exception as exc:                                 # two bodies that share the split plane mesh as well
            print("REF: the two halves of the envelope are not fused:", exc, flush=True)
            printed = [a, b]
        hardware = {}
    else:
        printed, hardware = [joint["inner"], joint["outer"]], clevis_kit.pivot_solids(joint, openings.PIVOT)
    folder = OUT / "geometry"
    folder.mkdir(parents=True, exist_ok=True)
    facts = {"key": key, "design": s.name if key != "REF" else s.name + " (its continuous envelope)", "chord_mm": chord, "window_v_mm": window, "slab_v_mm": slab,
             "to_le_mm": fr["to_le_mm"], "to_te_mm": fr["to_te_mm"], "gaps_mm": {"axial": s.axial_gap_mm, "radial": s.radial_gap_mm, "face": s.face_gap_mm},
             "tessellation_mm": openings.MESH_TOL, "files": {}, "open_edges": 0, "extent_mm": None}
    # ``plug``: the sleeve alone, the pin bore closed flush with the washer seats when the rest of the hardware is left out
    parts = {"skin_window": [], "skin_blade": [], "hardware": [], "plug": []}
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for group, shapes in (("printed", [(None, x) for x in printed]), ("hardware", list(hardware.items()))):
        for part, shape in shapes:
            v, f = openings.mesh(b3d, joint, shape)
            once, many = _open_edges(v, f)
            facts["open_edges"] += once
            facts["edges_shared_by_more_than_two"] = facts.get("edges_shared_by_more_than_two", 0) + many
            lo, hi = np.minimum(lo, v.min(axis=0)), np.maximum(hi, v.max(axis=0))
            if group == "hardware":
                parts["hardware"].append(v[f])
                if part == "sleeve":
                    parts["plug"].append(v[f])
                continue
            mid = v[f][:, :, 1].mean(axis=1)
            inside = (mid >= window[0]) & (mid <= window[1])
            parts["skin_window"].append(v[f][inside])
            parts["skin_blade"].append(v[f][~inside])
    facts["extent_mm"] = [lo.tolist(), hi.tolist()]
    if not (lo[1] < slab[0] - 1.0 and hi[1] > slab[1] + 1.0):
        raise SystemExit(f"{key}: the bodies ({lo[1]:.1f} .. {hi[1]:.1f}) do not reach past the slab {slab}")
    for name, tris in parts.items():
        if not tris:
            continue
        t = np.concatenate(tris) / chord
        _stl(folder / f"{key}_{name}.stl", t.reshape(-1, 3), np.arange(3 * len(t)).reshape(-1, 3))
        facts["files"][name] = {"file": f"{key}_{name}.stl", "triangles": int(len(t)), "sha256": hashlib.sha256((folder / f"{key}_{name}.stl").read_bytes()).hexdigest()}
    # which generator made these surfaces: the joint's source changes while this record is being written
    facts["exported"] = time.strftime("%Y-%m-%d %H:%M:%S")
    facts["clevis_py_sha256"] = hashlib.sha256(Path(clevis.__file__).read_bytes()).hexdigest()
    (folder / f"{key}_geometry.json").write_text(json.dumps(facts, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    print(key, "chord", round(chord, 3), "slab", [round(x, 2) for x in slab], "extent", [[round(x, 2) for x in r] for r in facts["extent_mm"]],
          "open edges", facts["open_edges"], {k: v["triangles"] for k, v in facts["files"].items()}, flush=True)
    return facts


# Pivot hardware what-ifs (``export_hardware``, ``--hardware low|low_faired|discs``): the stack's parts as plain cylinders on
# the pin axis at the built stack's seats. Sizes are catalogue values of the hardware, not of the blade.
HARDWARE_VARIANTS = {
    "low": "the head on the suction side as an ultra low head screw: +w washer 12 x 1.0 then head 9.0 x 1.5; -w washer 12 x 1.0 then the thin nut as built "
           "(8 across flats x 2.7, a cylinder across corners); what catalogue parts allow without touching the printed parts",
    "low_faired": "low, and on both sides a fairing ring around the washer: a cone frustum flush with the washer's outer face at radius 6.2 mm (0.2 mm around "
                  "the washer) that falls to the skin at radius 17 mm, present only where it stands outside the printed surface. A device, not a generator "
                  "field: it spans the split between the two bodies, so the blade could not fold with it as drawn",
    "discs": "both sides the washer 12 x 1.0 alone, nothing above it: the limit a flush-headed stack could reach on these seats; not buildable as drawn "
             "(nothing holds the washers)",
}
LOW_HEAD_MM = (9.0, 1.5)               # diameter, height of the ultra low head (the coordinator's catalogue reading)
FAIRING_MM = {"inner_radius": 6.2, "outer_radius": 17.0, "overlap": 0.2, "least_height": 0.05}

SEALED_CHORD_NODES = 320               # per section, cosine spaced from the leading to the trailing edge
SEALED_MIN_DEPTH_MM = 0.03             # under the two tessellations' tolerance the skin counts as being there
SEALED_NARROW_RAYS = 3                 # a through-opening narrower than this many rays of the survey is closed


def export_sealed(key, zones=("",)):
    """One survey of ``key``, then ``_sealed`` for the whole surface ("") and for each zone variant asked for."""
    out, maps = openings.survey(key)
    return [_sealed(key, out, maps, zone) for zone in zones]


def _sealed(key, out, maps, zone=""):
    """``<key>sealed``: a numerical device, not a buildable joint. The wetted surface of ``key`` as two height fields over the
    continuous envelope, from the ray survey of ``openings.py`` (printed bodies only): upper surface = the envelope's skin less
    the depth of the first printed material seen from +w, lower surface = its skin plus the depth seen from -w, one closed
    solid between them. No undercut, no clearance between the bodies and no hardware survive this; the pin bore is closed at
    the sleeve's two ends (as in the ``plug`` cases), and through-openings narrower than ``SEALED_NARROW_RAYS`` rays are
    closed with their neighbours' heights; wider ones stay open. The envelope itself comes from the REF export, cut section
    by section so that both edges are the envelope's own; outside the survey's window the surface is the envelope.

    ``zone`` (``<key>sealed_<zone>``) puts the surface back on the envelope, on both sides and with any through-opening closed,
    in one part of the plan, to locate a loss; the rest is as in ``<key>sealed``. The parts are cut by the two edge lines of the
    cheek band of ``clevis.cheek_band`` (the polygon in which both cheeks exist), continued along the span: ``noLE`` everything
    ahead of the band's leading-edge side, ``noAFT`` everything aft of its trailing-edge side. What lies inside the band stays."""
    from scipy import ndimage
    s, h = maps["spec"], openings.GRID_MM
    src = json.loads((OUT / "geometry" / f"{key}_geometry.json").read_text(encoding="utf-8"))
    ref = json.loads((OUT / "geometry" / "REF_geometry.json").read_text(encoding="utf-8"))
    chord, slab, window = src["chord_mm"], src["slab_v_mm"], src["window_v_mm"]
    rec = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    env = np.concatenate([np.fromfile(OUT / "geometry" / f["file"], dtype=rec, offset=84)["v"].astype(float) for f in ref["files"].values()]) * chord
    U, V, inside, through = maps["U"], maps["V"], maps["inside"], maps["through"]
    mat = inside & ~through
    # heights on the survey's rays; a ray without material takes the heights of the nearest ray that has some
    top, bot = maps["e_hi"] - maps["d_top"], maps["e_lo"] + maps["d_bot"]
    near = ndimage.distance_transform_edt(~mat, return_distances=False, return_indices=True)
    top, bot = top[near[0], near[1]], bot[near[0], near[1]]
    bore = through & (np.hypot(U, V) <= 0.5 * s.hole_diameter_mm + h)
    sleeve = out["hardware"]["sleeve"]["w_mm"]
    top, bot = np.where(bore, sleeve[1], top), np.where(bore, sleeve[0], bot)
    kept = ndimage.binary_opening(through & ~bore, structure=np.ones((SEALED_NARROW_RAYS, SEALED_NARROW_RAYS), dtype=bool))
    d_top = np.where(inside, np.clip(maps["e_hi"] - top, 0.0, None), 0.0)
    d_bot = np.where(inside, np.clip(bot - maps["e_lo"], 0.0, None), 0.0)
    d_top[d_top < SEALED_MIN_DEPTH_MM] = 0.0
    d_bot[d_bot < SEALED_MIN_DEPTH_MM] = 0.0
    back = np.zeros(U.shape, dtype=bool)                         # rays whose surface goes back on the envelope
    closing = back                                               # rays whose through-openings close
    kept_all = kept
    if zone:
        design = jc.context(key)["d"]
        fr = clevis.frame(design, s)
        band = np.array(clevis.cheek_band(design, s, fr, clevis.zone_scale(design, s, fr)[0]))      # (u, v): inboard pair, outboard pair, split pair
        vs = np.unique(band[:, 1])
        fore, aft = (np.interp(V, vs, [f(band[band[:, 1] == v, 0]) for v in vs]) for f in (np.min, np.max))
        # (rays of the zone, recesses put back on the envelope?); through-openings of the zone are closed in every variant.
        # noAFTthrough closes them alone (their rays take the neighbours' heights, the recesses stay); out/in: the aft zone
        # outboard / inboard of the pin station only
        back, refill = {"noLE": (U < fore, True), "noAFT": (U > aft, True), "noAFTthrough": (U > aft, False),
                        "noAFTout": ((U > aft) & (V > 0.0), True), "noAFTin": ((U > aft) & (V < 0.0), True)}[zone]
        kept = kept & ~back
        closing = back
        if refill:
            d_top[back], d_bot[back] = 0.0, 0.0
        else:
            back = np.zeros(U.shape, dtype=bool)                 # no ray goes back on the envelope in this variant
    u_ray, v_ray = U[:, 0], V[0, :]
    # sections: every row of the survey, and the envelope alone every millimetre out to past the slab
    rows = np.concatenate([np.arange(slab[0] - 8.0, v_ray[0] - 0.5, 1.0), v_ray, np.arange(v_ray[-1] + 1.0, slab[1] + 8.0, 1.0)])
    ray_row = np.concatenate([np.full(int((rows < v_ray[0]).sum()), -1), np.arange(len(v_ray)), np.full(int((rows > v_ray[-1]).sum()), -1)])
    M, N = len(rows), SEALED_CHORD_NODES
    X, T, B, E_top, E_bot = (np.zeros((M, N)) for _ in range(5))
    lo_v, hi_v = env[:, :, 1].min(axis=1), env[:, :, 1].max(axis=1)
    cosine = 0.5 * (1.0 - np.cos(np.pi * np.arange(N) / (N - 1)))
    for j, v in enumerate(rows):
        v = v + 1e-7                                             # never exactly through a vertex
        t = env[(lo_v < v) & (hi_v > v)]
        d = t[:, :, 1] - v
        seg = []
        for a, b in ((0, 1), (1, 2), (2, 0)):                    # the two edges of each triangle that cross the section
            cross = d[:, a] * d[:, b] < 0.0
            with np.errstate(divide="ignore", invalid="ignore"):
                w = (d[:, a] / (d[:, a] - d[:, b]))[:, None]
                seg.append(np.where(cross[:, None], t[:, a, ::2] + w * (t[:, b, ::2] - t[:, a, ::2]), np.nan))
        seg = np.stack(seg, axis=1)                              # (triangles, 3 edges, (u, w)); one edge of each is nan
        order = np.argsort(np.isnan(seg[:, :, 0]), axis=1, kind="stable")[:, :2]
        seg = np.take_along_axis(seg, order[:, :, None], axis=1)
        u = seg[:, :, 0].min() + (seg[:, :, 0].max() - seg[:, :, 0].min()) * cosine
        u[-1] = seg[:, :, 0].max()
        hi, lo = np.full(N, -np.inf), np.full(N, np.inf)
        for (u1, w1), (u2, w2) in seg:
            if u1 > u2:
                u1, w1, u2, w2 = u2, w2, u1, w1
            i0, i1 = np.searchsorted(u, u1, "left"), np.searchsorted(u, u2, "right")
            if i1 > i0:
                w = (w1 + (w2 - w1) * (u[i0:i1] - u1) / (u2 - u1)) if u2 > u1 else np.array([w1, w2])
                hi[i0:i1], lo[i0:i1] = np.maximum(hi[i0:i1], w.max() if u2 == u1 else w), np.minimum(lo[i0:i1], w.min() if u2 == u1 else w)
        if not (np.isfinite(hi).all() and np.isfinite(lo).all()):
            raise SystemExit(f"{key}sealed: the envelope's section at v = {v:.2f} mm is not closed over its chord")
        X[j], E_top[j], E_bot[j] = u, hi, lo
        k = ray_row[j]
        T[j] = hi - (np.interp(u, u_ray, d_top[:, k], left=0.0, right=0.0) if k >= 0 else 0.0)
        B[j] = lo + (np.interp(u, u_ray, d_bot[:, k], left=0.0, right=0.0) if k >= 0 else 0.0)
    pinch = T < B                                                # the two fields crossed: the mid-surface
    T[pinch] = B[pinch] = 0.5 * (T[pinch] + B[pinch])
    Y = np.repeat(rows[:, None], N, axis=1)
    # a panel is open where the rays on both of its rows are a kept through-opening
    centre = 0.25 * (X[:-1, :-1] + X[:-1, 1:] + X[1:, :-1] + X[1:, 1:])
    ic = np.clip(np.rint((centre - u_ray[0]) / h).astype(int), 0, len(u_ray) - 1)
    both = (ray_row[:-1] >= 0) & (ray_row[1:] >= 0)
    in_u = (centre >= u_ray[0]) & (centre <= u_ray[-1])
    solid = ~(both[:, None] & in_u & kept[ic, np.clip(ray_row[:-1], 0, None)[:, None]] & kept[ic, np.clip(ray_row[1:], 0, None)[:, None]])
    # a panel whose four corners are pinched has no thickness: it is left out (a recess that reaches the blade's edge shortens
    # the planform there) instead of standing as a sheet on the mid-surface
    flat = pinch[:-1, :-1] & pinch[:-1, 1:] & pinch[1:, :-1] & pinch[1:, 1:] & solid
    through_panels = ~solid
    solid = solid & ~flat
    P, Q = np.stack([X, Y, T], axis=-1), np.stack([X, Y, B], axis=-1)
    tris = [np.stack([P[:-1, :-1][solid], P[:-1, 1:][solid], P[1:, 1:][solid]], axis=1), np.stack([P[:-1, :-1][solid], P[1:, 1:][solid], P[1:, :-1][solid]], axis=1),
            np.stack([Q[:-1, :-1][solid], Q[1:, 1:][solid], Q[:-1, 1:][solid]], axis=1), np.stack([Q[:-1, :-1][solid], Q[1:, :-1][solid], Q[1:, 1:][solid]], axis=1)]
    side = np.pad(solid, ((0, 0), (1, 1)))                       # walls where a solid panel ends: both edges, both ends, around openings
    w = side[:, :-1] != side[:, 1:]
    tris += [np.stack([P[:-1][w], P[1:][w], Q[1:][w]], axis=1), np.stack([P[:-1][w], Q[1:][w], Q[:-1][w]], axis=1)]
    side = np.pad(solid, ((1, 1), (0, 0)))
    w = side[:-1] != side[1:]
    tris += [np.stack([P[:, :-1][w], P[:, 1:][w], Q[:, 1:][w]], axis=1), np.stack([P[:, :-1][w], Q[:, 1:][w], Q[:, :-1][w]], axis=1)]
    tri = np.concatenate(tris)
    once, many = _open_edges(tri.reshape(-1, 3), np.arange(3 * len(tri)).reshape(-1, 3))
    # the check before any solve: what this surface shows open along the pin axis against what the survey's rays show
    cell = h * h
    area = 0.5 * np.abs((X[1:, 1:] - X[:-1, :-1]) * (Y[1:, :-1] - Y[:-1, 1:]) - (X[1:, :-1] - X[:-1, 1:]) * (Y[1:, 1:] - Y[:-1, :-1]))
    mean4 = lambda z: 0.25 * (z[:-1, :-1] + z[:-1, 1:] + z[1:, :-1] + z[1:, 1:])                       # noqa: E731
    # like with like: panels over rays that have printed material (the closed bore and the closed narrow openings are listed apart)
    printed = both[:, None] & in_u & mat[ic, np.clip(ray_row[:-1], 0, None)[:, None]] & mat[ic, np.clip(ray_row[1:], 0, None)[:, None]]
    shown = {"plus_w_open": float(area[printed & (mean4(E_top - T) > openings.OPEN_MM)].sum()),
             "minus_w_open": float(area[printed & (mean4(B - E_bot) > openings.OPEN_MM)].sum()), "through": float(area[through_panels].sum())}
    rays = {"plus_w_open": float((mat & ~back & (maps["d_top"] > openings.OPEN_MM)).sum() * cell),
            "minus_w_open": float((mat & ~back & (maps["d_bot"] > openings.OPEN_MM)).sum() * cell), "through": float(kept.sum() * cell)}
    closed = {"pin_bore": float(bore.sum() * cell), "narrow_through_openings": float((through & ~bore & ~kept_all).sum() * cell), "all_through_rays": float(through.sum() * cell),
              "panels_without_thickness_left_out": float(area[flat].sum()),
              "zone_put_back_on_the_envelope": {"plan": float((inside & closing).sum() * cell), "plus_w_recess": float((mat & back & (maps["d_top"] > openings.OPEN_MM)).sum() * cell),
                                                "minus_w_recess": float((mat & back & (maps["d_bot"] > openings.OPEN_MM)).sum() * cell),
                                                "through_openings_closed": float((kept_all & closing).sum() * cell), "window_plan": float(inside.sum() * cell)}}
    check = {k: {"surface_mm2": shown[k], "rays_mm2": rays[k], "ratio": shown[k] / rays[k] if rays[k] else None} for k in shown}
    name = f"{key}sealed" + (f"_{zone}" if zone else "")
    print(name, "open edges", once, "edges shared by more than two", many, "| panels", int(solid.sum()), "open panels", int((~solid).sum()), "pinched nodes", int(pinch.sum()), flush=True)
    for k, c in check.items():
        print("   %-13s surface %8.1f mm2  rays %8.1f mm2  ratio %s" % (k, c["surface_mm2"], c["rays_mm2"], None if c["ratio"] is None else round(c["ratio"], 3)), flush=True)
    print("   closed:", {k: (round(x, 1) if isinstance(x, float) else {q: round(z, 1) for q, z in x.items()}) for k, x in closed.items()}, flush=True)
    bad = [k for k, c in check.items() if abs(c["surface_mm2"] - c["rays_mm2"]) > max(0.10 * c["rays_mm2"], 5.0)]
    if once or bad:
        raise SystemExit(f"{name}: not written: open edges {once}, areas off the survey: {bad}")
    folder = OUT / "geometry"
    facts = {**{k: src[k] for k in ("chord_mm", "window_v_mm", "slab_v_mm", "to_le_mm", "to_te_mm", "gaps_mm")}, "key": name, "sealed": True, "zone": zone,
             "design": src["design"] + " (height fields over its envelope: a numerical device, not a buildable joint)",
             "survey": {"grid_mm": h, "open_threshold_mm": openings.OPEN_MM, "rays_with_an_odd_number_of_crossings": out["rays_with_an_odd_number_of_crossings"]},
             "check_against_the_survey": check, "closed_mm2": closed, "pinched_nodes": int(pinch.sum()), "open_edges": once, "edges_shared_by_more_than_two": many,
             "files": {}, "extent_mm": [tri.reshape(-1, 3).min(axis=0).tolist(), tri.reshape(-1, 3).max(axis=0).tolist()]}
    mid = tri[:, :, 1].mean(axis=1)
    win = (mid >= window[0]) & (mid <= window[1])
    for part, sel in (("skin_window", win), ("skin_blade", ~win)):
        t = tri[sel] / chord
        _stl(folder / f"{name}_{part}.stl", t.reshape(-1, 3), np.arange(3 * len(t)).reshape(-1, 3))
        facts["files"][part] = {"file": f"{name}_{part}.stl", "triangles": int(len(t)), "sha256": hashlib.sha256((folder / f"{name}_{part}.stl").read_bytes()).hexdigest()}
    facts["exported"] = time.strftime("%Y-%m-%d %H:%M:%S")
    facts["clevis_py_sha256"] = hashlib.sha256(Path(clevis.__file__).read_bytes()).hexdigest()
    (folder / f"{name}_geometry.json").write_text(json.dumps(facts, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    print(name, "written", {k: v["triangles"] for k, v in facts["files"].items()}, flush=True)
    return facts


def _cylinder(radius, w0, w1, n=96):
    """A closed cylinder on the pin axis (hinge frame, mm) as triangles."""
    t = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    ring = np.stack([radius * np.cos(t), radius * np.sin(t)], axis=1)
    a, b = np.c_[ring, np.full(n, w0)], np.c_[ring, np.full(n, w1)]
    a2, b2 = np.roll(a, -1, axis=0), np.roll(b, -1, axis=0)
    c0, c1 = np.tile([0.0, 0.0, w0], (n, 1)), np.tile([0.0, 0.0, w1], (n, 1))
    return np.concatenate([np.stack([a, a2, b2], axis=1), np.stack([a, b2, b], axis=1), np.stack([c0, a2, a], axis=1), np.stack([c1, b, b2], axis=1)])


def _fairing(u_ray, v_ray, skin, rim_skin, face, sign, nr=28, nt=256):
    """The fairing ring of one side (``sign`` +1: +w) as a closed solid: its outer face is the cone from the washer's outer
    face at the inner radius to the envelope's skin at the outer radius; it exists where that cone stands at least
    ``least_height`` outside ``skin`` (the first printed material the survey's rays see from that side) and reaches ``overlap``
    under it, so that the union with the printed bodies has no seam. Returns (triangles, facts)."""
    from scipy.interpolate import RegularGridInterpolator
    r0, r1 = FAIRING_MM["inner_radius"], FAIRING_MM["outer_radius"]
    R, TH = np.meshgrid(np.linspace(r0, r1, nr + 1), np.linspace(0.0, 2.0 * np.pi, nt + 1), indexing="ij")
    X, Y = R * np.cos(TH), R * np.sin(TH)
    X[:, -1], Y[:, -1] = X[:, 0], Y[:, 0]                        # the seam's two columns are the same nodes
    at = lambda z: RegularGridInterpolator((u_ray, v_ray), z)(np.stack([X, Y], axis=-1))       # noqa: E731
    S, rim = at(skin), at(rim_skin)[-1]
    if not (np.isfinite(S).all() and np.isfinite(rim).all()):
        raise SystemExit("fairing: the ring leaves the envelope's plan")
    cone = face + (rim[None, :] - face) * (R - r0) / (r1 - r0)
    proud = sign * (cone - S)                                    # how far the cone stands outside the printed surface
    mean4 = lambda z: 0.25 * (z[:-1, :-1] + z[:-1, 1:] + z[1:, :-1] + z[1:, 1:])               # noqa: E731
    solid = mean4(proud) > FAIRING_MM["least_height"]
    P, Q = np.stack([X, Y, cone], axis=-1), np.stack([X, Y, S - sign * FAIRING_MM["overlap"]], axis=-1)
    tris = [np.stack([P[:-1, :-1][solid], P[:-1, 1:][solid], P[1:, 1:][solid]], axis=1), np.stack([P[:-1, :-1][solid], P[1:, 1:][solid], P[1:, :-1][solid]], axis=1),
            np.stack([Q[:-1, :-1][solid], Q[1:, 1:][solid], Q[:-1, 1:][solid]], axis=1), np.stack([Q[:-1, :-1][solid], Q[1:, :-1][solid], Q[1:, 1:][solid]], axis=1)]
    w = solid != np.roll(solid, 1, axis=1)                       # walls between a panel and its neighbour around the ring (it closes on itself)
    tris += [np.stack([P[:-1, :-1][w], P[1:, :-1][w], Q[1:, :-1][w]], axis=1), np.stack([P[:-1, :-1][w], Q[1:, :-1][w], Q[:-1, :-1][w]], axis=1)]
    side = np.pad(solid, ((1, 1), (0, 0)))                       # and along the radius, the dish around the washer included
    w = side[:-1] != side[1:]
    tris += [np.stack([P[:, :-1][w], P[:, 1:][w], Q[:, 1:][w]], axis=1), np.stack([P[:, :-1][w], Q[:, 1:][w], Q[:, :-1][w]], axis=1)]
    area = 0.5 * (R[1:, :-1] ** 2 - R[:-1, :-1] ** 2) * (TH[:-1, 1:] - TH[:-1, :-1])
    facts = {"plan_mm2": float(area[solid].sum()), "ring_plan_mm2": float(area.sum()), "largest_height_over_the_printed_surface_mm": float(proud.max()),
             "mean_height_where_present_mm": float(mean4(proud)[solid].mean()) if solid.any() else 0.0,
             "height_at_the_washer_rim_mm": [float(proud[0].min()), float(proud[0].max())], "cone_under_the_surface_at_most_mm": float(-proud.min())}
    return np.concatenate(tris), facts


def export_hardware(key):
    """The what-if stacks of ``HARDWARE_VARIANTS`` for ``key`` and, from the same survey, for ``REF`` (the fairing then stands
    on the continuous skin): ``<key>_hw_low.stl``, ``<key>_hw_discs.stl``, ``<key>_fairing.stl`` in chord units, entered in the
    geometry records. One survey of ``key``; nothing of the printed bodies is rebuilt or changed."""
    from scipy import ndimage
    out, maps = openings.survey(key)
    s, hw = maps["spec"], clevis_kit.PIVOT_HARDWARE[openings.PIVOT]
    U, V = maps["U"], maps["V"]
    mat = maps["inside"] & ~maps["through"]
    near = ndimage.distance_transform_edt(~mat, return_distances=False, return_indices=True)       # a ray without material: its neighbour's heights
    top, bot = (maps["e_hi"] - maps["d_top"])[near[0], near[1]], (maps["e_lo"] + maps["d_bot"])[near[0], near[1]]
    z0, z1 = out["hardware"]["sleeve"]["w_mm"]                   # the sleeve's two ends: the washers' seats
    rs, rw, tw = out["hardware"]["sleeve"]["radius_mm"], 0.5 * hw["washer"]["outer_diameter_mm"], hw["washer"]["thickness_mm"]
    rn, hn = hw["nut"]["across_flats_mm"] / math.sqrt(3.0), hw["nut"]["height_mm"]
    discs = [_cylinder(rs, z0, z1), _cylinder(rw, z0 - tw, z0), _cylinder(rw, z1, z1 + tw)]
    stacks = {"hw_discs": np.concatenate(discs),
              "hw_low": np.concatenate(discs + [_cylinder(0.5 * LOW_HEAD_MM[0], z1 + tw, z1 + tw + LOW_HEAD_MM[1]), _cylinder(rn, z0 - tw - hn, z0 - tw)])}
    fr = clevis.frame(jc.context(key)["d"], s)
    room = {"lap_radius_over_fairing_radius": s.lap_radius_mm / FAIRING_MM["outer_radius"], "wall_radius_over_fairing_radius": s.wall_radius_mm / FAIRING_MM["outer_radius"],
            "nearest_blade_edge_over_fairing_radius": min(fr["to_le_mm"], fr["to_te_mm"]) / FAIRING_MM["outer_radius"]}
    folder = OUT / "geometry"
    for target, skins in ((key, (top, bot)), ("REF", (maps["e_hi"], maps["e_lo"]))):
        geo = json.loads((folder / f"{target}_geometry.json").read_text(encoding="utf-8"))
        chord, parts, notes = geo["chord_mm"], dict(stacks), {}
        up, f_up = _fairing(U[:, 0], V[0, :], skins[0], maps["e_hi"], z1 + tw, +1.0)
        dn, f_dn = _fairing(U[:, 0], V[0, :], skins[1], maps["e_lo"], z0 - tw, -1.0)
        parts["fairing"], notes = np.concatenate([up, dn]), {"plus_w": f_up, "minus_w": f_dn}
        for name, tri in parts.items():
            once, many = _open_edges(tri.reshape(-1, 3), np.arange(3 * len(tri)).reshape(-1, 3))
            if once:
                raise SystemExit(f"{target} {name}: {once} open edges; not written")
            t = tri / chord
            _stl(folder / f"{target}_{name}.stl", t.reshape(-1, 3), np.arange(3 * len(t)).reshape(-1, 3))
            geo["files"][name] = {"file": f"{target}_{name}.stl", "triangles": int(len(t)), "sha256": hashlib.sha256((folder / f"{target}_{name}.stl").read_bytes()).hexdigest(),
                                  "edges_shared_by_more_than_two": many}
        geo["hardware_what_ifs"] = {"seats_w_mm": [z0, z1], "fairing": notes, "room": room, "exported": time.strftime("%Y-%m-%d %H:%M:%S"),
                                    "clevis_py_sha256": hashlib.sha256(Path(clevis.__file__).read_bytes()).hexdigest()}
        (folder / f"{target}_geometry.json").write_text(json.dumps(geo, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
        print(target, "stacks and fairing written", {k: len(v) for k, v in parts.items()}, "| fairing +w", {k: (round(v, 2) if isinstance(v, float) else [round(x, 2) for x in v])
              for k, v in f_up.items()}, "| -w", {k: (round(v, 2) if isinstance(v, float) else [round(x, 2) for x in v]) for k, v in f_dn.items()}, flush=True)
    print("room for the fairing (ratios over its outer radius; under 1 would leave the wall circle or the blade):", {k: round(v, 3) for k, v in room.items()}, flush=True)


# ------------------------------------------------------------------------------------------------ OpenFOAM case
def case(key, level, point="advance", layers=0, model="kOmegaSST", tag="", mesh_from="", hardware=""):
    cond = json.loads((OUT / "flow_conditions.json").read_text(encoding="utf-8"))
    geo = json.loads((OUT / "geometry" / f"{key}_geometry.json").read_text(encoding="utf-8"))
    p = cond["points"][point]
    chord = geo["chord_mm"]
    y0, y1 = (x / chord for x in geo["slab_v_mm"])
    ny = LEVELS[level]
    h = (y1 - y0) / ny
    a = math.radians(p["alpha_in_the_hinge_frame_deg"])
    k_inf = 1.5 * INFLOW_TU ** 2
    par = {**DOMAIN, "yMin": y0, "yMax": y1, "ny": ny, "nx": round((DOMAIN["xMax"] - DOMAIN["xMin"]) / h), "nz": round((DOMAIN["zMax"] - DOMAIN["zMin"]) / h),
           "Ux": math.cos(a), "Uz": math.sin(a), "nu": 1.0 / p["reynolds"], "kInf": k_inf, "omegaInf": k_inf * p["reynolds"] / INFLOW_NUT_RATIO,
           "nLayers": layers, "addLayers": "true" if layers else "false", "simulationType": "laminar" if model == "laminar" else "RAS", "rasModel": model,
           "insidePoint": f"({DOMAIN['xMin'] + 1.0001:.4f} {0.5 * (y0 + y1) + 0.0123:.4f} {DOMAIN['zMax'] - 1.0001:.4f})"}
    # hardware: "built" (the whole pivot stack), "plug" (the sleeve alone: the bore closed flush with the washer seats),
    # "none" (the bore as built, open). REF has none unless asked; it then carries the stack of C1 on its continuous skin.
    default = "built" if "hardware" in geo["files"] else "none"      # REF and the sealed height fields carry none of their own
    hardware = hardware or default
    files = {k: geo["files"][k] for k in ("skin_window", "skin_blade")}
    if hardware != "none":
        donor = geo if key != "REF" else json.loads((OUT / "geometry" / "C1_geometry.json").read_text(encoding="utf-8"))
        files["hardware" if hardware == "built" else "hardware_plug"] = donor["files"]["hardware" if hardware == "built" else "plug"]
    if hardware in HARDWARE_VARIANTS:                            # a what-if stack of ``export_hardware`` in place of the built one
        files = {k: geo["files"][k] for k in ("skin_window", "skin_blade")}
        stack = "hw_discs" if hardware == "discs" else "hw_low"
        files["hardware_" + stack[3:]] = geo["files"][stack]
        if hardware == "low_faired":
            files["skin_window_fairing"] = geo["files"]["fairing"]
    name = "_".join(x for x in (key, level, point, f"L{layers}" if layers else "", "" if model == "kOmegaSST" else model,
                                "" if hardware == default else {"built": "hw", "none": "nohw"}.get(hardware, hardware), tag) if x)
    folder = OUT / "cases" / name
    if folder.exists():
        raise SystemExit(f"{folder} exists; remove it first")
    shutil.copytree(TEMPLATE, folder)
    (folder / "constant/geometry").mkdir(parents=True)
    geometry, refinement = [], []
    for part, f in files.items():
        shutil.copy(OUT / "geometry" / f["file"], folder / "constant/geometry" / f"{part}.stl")
        geometry.append(f'{part} {{ type triSurfaceMesh; file "{part}.stl"; }}')
        refinement.append(f"{part} {{ level {'($levelBlade $levelFine)' if part == 'skin_blade' else '($levelFine $levelFine)'}; patchInfo {{ type wall; inGroups (bladeGroup); }} }}")
    (folder / "system/caseGeometry").write_text("\n".join(geometry) + "\n", newline="\n")
    (folder / "system/caseRefinement").write_text("\n".join(refinement) + "\n", newline="\n")
    (folder / "system/caseParameters").write_text("".join(f"{k} {v if isinstance(v, (str, int)) else format(v, '.10g')};\n" for k, v in par.items()), newline="\n")
    cell = {"background_over_gap": {g: h * chord / v for g, v in geo["gaps_mm"].items()}}
    (folder / "case.json").write_text(json.dumps({"name": name, "key": key, "level": level, "point": point, "layers": layers, "model": model, "parameters": par,
                                                   "hardware": hardware, "geometry": key if hardware == default else f"{key}_{hardware}",
                                                   "surfaces": {k: {"sha256": v.get("sha256"), "triangles": v["triangles"]} for k, v in files.items()},
                                                   "geometry_exported": geo.get("exported"), "clevis_py_sha256": geo.get("clevis_py_sha256"),
                                                   "alpha_deg": math.degrees(a), "reynolds": p["reynolds"], "span_over_chord": y1 - y0,
                                                   "background_cell_mm": h * chord, **cell, "gaps_mm": geo["gaps_mm"]}, indent=1) + "\n", newline="\n")
    if mesh_from:                                                # the same decomposed mesh under another inflow or model
        src = OUT / "cases" / mesh_from
        if json.loads((src / "case.json").read_text())["background_cell_mm"] != h * chord or not mesh_from.startswith(key + "_"):
            raise SystemExit(f"{mesh_from} is not a mesh of {key} at {level}")
        for proc in sorted(src.glob("processor*")):
            shutil.copytree(proc / "constant", folder / proc.name / "constant")
        for f in ("log.checkMesh", "log.snappyHexMesh", "system/decomposeParDict"):
            shutil.copy(src / f, folder / f)
    print(folder, "background cell", round(h * chord, 3), "mm", "blocks", par["nx"], par["ny"], par["nz"], flush=True)
    return folder


# ------------------------------------------------------------------------------------------------ results
def _numbers(line):
    return [float(x) for x in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", line)]


def _table(path):
    rows = [_numbers(x) for x in path.read_text().splitlines() if x.strip() and not x.startswith("#")]
    n = min(len(r) for r in rows)
    return np.array([r[:n] for r in rows])


SPAN_BINS, CHORD_BINS = 12, 10


def _vtk(path):
    """(area vectors, p, wall shear stress, centres) per face of a legacy ASCII VTK polydata written by ``run.sh sample``."""
    tok = path.read_text().split()
    i = tok.index("POINTS")
    n = int(tok[i + 1])
    pts = np.array(tok[i + 3:i + 3 + 3 * n], dtype=float).reshape(n, 3)
    i = tok.index("POLYGONS", i + 3 + 3 * n)
    m, size = int(tok[i + 1]), int(tok[i + 2])
    poly = np.array(tok[i + 3:i + 3 + size], dtype=int)
    i = tok.index("p", i + 3 + size)
    p = np.array(tok[i + 4:i + 4 + m], dtype=float)
    i = tok.index("wallShearStress", i + 4 + m)
    tau = np.array(tok[i + 4:i + 4 + 3 * m], dtype=float).reshape(m, 3)
    area, mid, k = np.zeros((m, 3)), np.zeros((m, 3)), 0
    for j in range(m):
        c = poly[k]
        q = pts[poly[k + 1:k + 1 + c]]
        area[j], mid[j] = 0.5 * np.cross(q[1:-1] - q[0], q[2:] - q[0]).sum(axis=0), q.mean(axis=0)
        k += c + 1
    return area, p, tau, mid


def window_by_side(folder, drag, lift, span, geo):
    """The window's force at the last written iteration, split by the side a wall face looks to (a recess floor that looks
    to +w counts with the suction side; walls along the pin axis fall on either side by their small tilt). A snapshot, not
    the mean of the iterations: the solver's own window force at that iteration is given beside it."""
    files = sorted((folder / "postProcessing/bladeFaces").glob("*/window.vtk"), key=lambda q: float(q.parent.name))
    if not files:
        return None
    every = [_window_at(f, folder, drag, lift, span, geo) for f in files]
    out = every[-1]
    # how much the strips move between the written iterations of one run; with one written iteration the split is one snapshot
    out["written_iterations"] = [e["iteration"] for e in every]
    if len(every) > 1:
        rows = np.array([e["along_span"]["strip_cl"] for e in every])
        out["along_span_over_written_iterations"] = {"strip_cl_mean": rows.mean(axis=0).tolist(), "strip_cl_min": rows.min(axis=0).tolist(),
                                                     "strip_cl_max": rows.max(axis=0).tolist()}
    return out


def _window_at(file, folder, drag, lift, span, geo):
    area, p, tau, mid = _vtk(file)                    # a patch face's area vector points out of the fluid, into the body
    mag = np.linalg.norm(area, axis=1)
    fp, fv = p[:, None] * area, -tau * mag[:, None]
    up = area[:, 2] < 0.0
    out = {"iteration": int(float(file.parent.name)), "faces": int(len(p))}
    for name, sel in (("faces_looking_to_plus_w", up), ("faces_looking_to_minus_w", ~up), ("all_window_faces", np.ones(len(p), dtype=bool))):
        P, V = fp[sel].sum(axis=0), fv[sel].sum(axis=0)
        out[name] = {"cd": float((P + V) @ drag / (0.5 * span)), "cl": float((P + V) @ lift / (0.5 * span)), "cd_pressure_part": float(P @ drag / (0.5 * span)),
                     "cd_viscous_part": float(V @ drag / (0.5 * span)), "wall_area_over_chord_times_span": float(mag[sel].sum() / span)}
    # along the span of the window (0 its inboard edge, 1 its outboard edge): the strip's own section coefficients, and along
    # the chord (0 the foremost wall face of the window, 1 the rearmost): each band's share of the window's coefficients
    # The same bounds for every geometry: the window's span of the export and the chord's extent at the hinge radius;
    # faces beyond them (triangles that reach over the window's edge, the wider inboard chord) fall into the end bands.
    y0, y1 = (v / geo["chord_mm"] for v in geo["window_v_mm"])
    x0, x1 = -geo["to_le_mm"] / geo["chord_mm"], geo["to_te_mm"] / geo["chord_mm"]
    sb = np.clip(((mid[:, 1] - y0) / (y1 - y0) * SPAN_BINS).astype(int), 0, SPAN_BINS - 1)
    cb = np.clip(((mid[:, 0] - x0) / (x1 - x0) * CHORD_BINS).astype(int), 0, CHORD_BINS - 1)
    f = fp + fv
    strip = (y1 - y0) / SPAN_BINS
    out["pin_at_share_of_window_span"] = float(-y0 / (y1 - y0))
    out["along_span"] = {"strip_cl": [float(f[sb == i].sum(axis=0) @ lift / (0.5 * strip)) for i in range(SPAN_BINS)],
                         "strip_cd": [float(f[sb == i].sum(axis=0) @ drag / (0.5 * strip)) for i in range(SPAN_BINS)]}
    out["along_chord"] = {"cl_plus_w_faces": [float(f[(cb == i) & up].sum(axis=0) @ lift / (0.5 * span)) for i in range(CHORD_BINS)],
                          "cl_minus_w_faces": [float(f[(cb == i) & ~up].sum(axis=0) @ lift / (0.5 * span)) for i in range(CHORD_BINS)],
                          "cd": [float(f[cb == i].sum(axis=0) @ drag / (0.5 * span)) for i in range(CHORD_BINS)]}
    t = _table(sorted((folder / "postProcessing/forcesWindow").glob("*/forces.dat"))[-1])
    row = t[np.argmin(np.abs(t[:, 0] - out["iteration"]))]
    F = row[1:4] + row[4:7]
    out["solver_window_force_at_that_iteration"] = {"cd": float(F @ drag / (0.5 * span)), "cl": float(F @ lift / (0.5 * span))}
    return out


def read_case(folder, tail=0.3):
    """Coefficients of one solved case: the mean of the last ``tail`` share of the iterations and what it moved by in them."""
    info = json.loads((folder / "case.json").read_text())
    a, span = math.radians(info["alpha_deg"]), info["span_over_chord"]
    drag, lift = np.array([math.cos(a), 0.0, math.sin(a)]), np.array([-math.sin(a), 0.0, math.cos(a)])
    out = {**{k: info[k] for k in ("name", "key", "level", "point", "layers", "model", "alpha_deg", "reynolds", "background_cell_mm", "background_over_gap")},
           "geometry": info.get("geometry", info["key"]), "hardware": info.get("hardware", "none" if info["key"] == "REF" else "built"),
           "skin_window_sha256": hashlib.sha256((folder / "constant/geometry/skin_window.stl").read_bytes()).hexdigest(), "forces": {}}
    for sub in sorted((folder / "postProcessing").glob("forces*")):
        t = _table(sorted(sub.glob("*/forces.dat"))[-1])
        n = max(int(tail * len(t)), 1)
        fp, fv = t[:, 1:4], t[:, 4:7]
        row = {"iterations": int(t[-1, 0]), "averaged_over_last": n}
        for label, vec in (("cd", drag), ("cl", lift), ("cx_axial", np.array([1.0, 0, 0])), ("cz_normal", np.array([0, 0, 1.0])), ("cy_span", np.array([0, 1.0, 0]))):
            c = ((fp + fv) @ vec) / (0.5 * span)
            half = c[-n:-n // 2].mean() if n > 3 else c[-1]
            row[label] = {"mean": float(c[-n:].mean()), "min": float(c[-n:].min()), "max": float(c[-n:].max()), "std": float(c[-n:].std()),
                          "first_half_minus_second_half_of_the_window": float(half - c[-n // 2:].mean()) if n > 3 else 0.0,
                          "pressure_part": float(((fp @ vec) / (0.5 * span))[-n:].mean()), "viscous_part": float(((fv @ vec) / (0.5 * span))[-n:].mean())}
        row["history_every_50"] = {"iteration": t[::50, 0].tolist(), "cd": (((fp + fv) @ drag) / (0.5 * span))[::50].tolist(), "cl": (((fp + fv) @ lift) / (0.5 * span))[::50].tolist()}
        out["forces"][sub.name.replace("forces", "").lower() or "all"] = row
    geo = json.loads((OUT / "geometry" / f"{info['key']}_geometry.json").read_text(encoding="utf-8"))
    out["window_by_side"] = window_by_side(folder, drag, lift, span, geo)
    z = (geo.get("closed_mm2") or {}).get("zone_put_back_on_the_envelope")
    if z and z["plan"]:                                          # a zone variant of a sealed surface: what it changed, as shares of the window's plan
        out["zone_shares_of_the_window_plan"] = {k: z[k] / z["window_plan"] for k in ("plan", "plus_w_recess", "minus_w_recess", "through_openings_closed")}
    flux = {}
    for sub in sorted((folder / "postProcessing").glob("flux*")):
        flux[sub.name.replace("flux", "").lower()] = float(_table(sorted(sub.glob("*/surfaceFieldValue.dat"))[-1])[-1, 1])
    if flux:
        inflow = -sum(v for v in flux.values() if v < 0)
        out["flux"] = {"per_boundary": flux, "inflow": inflow, "net_over_inflow": sum(flux.values()) / inflow if inflow else None}
    log = (folder / "log.foamRun").read_text(errors="replace") if (folder / "log.foamRun").exists() else ""
    res = {}
    for m in re.finditer(r"Solving for (\w+), Initial residual = ([-+.\deE]+)", log):
        res[m.group(1)] = float(m.group(2))
    out["last_initial_residuals"] = res
    m = re.findall(r"time step continuity errors : sum local = ([-+.\deE]+), global = ([-+.\deE]+)", log)
    if m:
        out["continuity_last"] = {"sum_local": float(m[-1][0]), "global": float(m[-1][1])}
    yp = {}
    for sub in (folder / "postProcessing").glob("yPlus/*/yPlus.dat"):
        for line in sub.read_text().splitlines():
            q = line.split()
            if len(q) >= 5 and not line.startswith("#"):
                yp[q[1]] = {"min": float(q[2]), "max": float(q[3]), "average": float(q[4])}
    out["y_plus"] = yp
    chk = (folder / "log.checkMesh").read_text(errors="replace") if (folder / "log.checkMesh").exists() else ""
    mesh = {}
    for label, pat in (("cells", r"cells:\s+(\d+)"), ("max_non_orthogonality", r"Mesh non-orthogonality Max: ([\d.]+)"), ("max_skewness", r"Max skewness = ([\d.]+)"),
                       ("failed_checks", r"Failed (\d+) mesh checks")):
        m = re.search(pat, chk)
        if m:
            mesh[label] = float(m.group(1))
    if "Mesh OK" in chk:
        mesh["failed_checks"] = 0.0
    snap = (folder / "log.snappyHexMesh").read_text(errors="replace") if (folder / "log.snappyHexMesh").exists() else ""
    lay = re.findall(r"^(\w+)\s+(\d+)\s+([\d.]+)\s+([\d.e+-]+)\s+([\d.]+)\s*$", snap, flags=re.M)
    if lay:
        mesh["layers"] = {r[0]: {"faces": int(r[1]), "layers": float(r[2]), "thickness_share": float(r[4])} for r in lay[-3:]}
    out["mesh"] = mesh
    return out


def collect():
    rows = []
    for folder in sorted((OUT / "cases").iterdir()):
        if (folder / "postProcessing").exists() and list((folder / "postProcessing").glob("forces*/*/forces.dat")):
            rows.append(read_case(folder))
            a = rows[-1]["forces"].get("all", {})
            if a:
                print("%-34s cells %9.0f  it %5d  cd %.5f (%.5f..%.5f)  cl %.4f (%.4f..%.4f)  net flux %.1e" % (
                    rows[-1]["name"], rows[-1]["mesh"].get("cells", float("nan")), a["iterations"], a["cd"]["mean"], a["cd"]["min"], a["cd"]["max"],
                    a["cl"]["mean"], a["cl"]["min"], a["cl"]["max"], (rows[-1].get("flux") or {}).get("net_over_inflow") or float("nan")), flush=True)
    doc = {"schema": "pyfoldable.prototype.joint_flow_private/1", "physical_qualification": False, "conditions": json.loads((OUT / "flow_conditions.json").read_text()),
           "cases": rows}
    (OUT / "flow_results_private.json").write_text(json.dumps(doc, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    (jc.HERE / "flow.json").write_text(json.dumps(public(doc), indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    return doc


FINE_LEVEL = 6                         # levelFine of the template: the cells in the joint window are the background cell / 2^6
# geometry labels: KEY, or KEY_built / KEY_plug / KEY_none when the hardware is not the key's own default (see ``case``)
PAIRS = (("C1", "REF"), ("S2", "REF"), ("S2", "C1"), ("REF_built", "REF"), ("C1_plug", "REF"), ("S2_plug", "REF"), ("S2_plug", "C1_plug"),
         ("C1", "C1_plug"), ("S2", "S2_plug"), ("C1", "REF_built"), ("S2", "REF_built"), ("C1_none", "REF"), ("S2_none", "REF"), ("C1_none", "C1_plug"), ("S2_none", "S2_plug"),
         # S2_export2: the S2 surfaces of an earlier state of the generator (the fill rule changed slightly afterwards)
         ("S2_export2", "REF"), ("S2_export2", "C1"), ("S2", "S2_export2"),
         ("S3", "REF"), ("S3", "C1"), ("S3", "S2"), ("S3", "S2_export2"), ("S3_plug", "REF"), ("S3", "S3_plug"), ("S3_plug", "C1_plug"), ("S3_plug", "S2_plug"),
         ("S3", "REF_built"), ("S3_none", "REF"), ("S3_none", "S3_plug"),
         # S1 has the fixed cheek fill only: what the fills on the outer blade (S2, S3) add to it
         ("S1", "REF"), ("S1", "C1"), ("S2", "S1"), ("S3", "S1"), ("S1_plug", "REF"), ("S1_plug", "C1_plug"), ("S3_plug", "S1_plug"), ("S1", "S1_plug"),
         # S3sealed: S3's outer shape without undercuts, clearances and hardware (a numerical device): shape against leakage
         ("S3sealed", "S3_plug"), ("S3sealed", "REF"),
         # the sealed surface with one zone of recesses put back on the envelope: which zone carries the loss
         ("S3sealed_noLE", "S3sealed"), ("S3sealed_noLE", "REF"), ("S3sealed_noAFT", "S3sealed"), ("S3sealed_noAFT", "REF"), ("S3sealed_noAFT", "S3sealed_noLE"),
         ("S3sealed_noAFTthrough", "S3sealed"), ("S3sealed_noAFTthrough", "S3sealed_noAFT"), ("S3sealed_noAFTout", "S3sealed"), ("S3sealed_noAFTout", "S3sealed_noAFT"),
         ("S3sealed_noAFTin", "S3sealed"), ("S3sealed_noAFTin", "S3sealed_noAFT"),
         # what-if keys (``WHATIF``): reported apart
         ("X4_plug", "S3_plug"), ("X4_plug", "REF"), ("X4sealed", "S3sealed"), ("X4sealed", "REF"),
         # pivot hardware what-ifs (``HARDWARE_VARIANTS``): reported apart
         ("S3_low", "S3"), ("S3_low", "S3_plug"), ("S3_low_faired", "S3"), ("S3_low_faired", "S3_plug"), ("S3_low_faired", "S3_low"),
         ("S3_discs", "S3"), ("S3_discs", "S3_plug"), ("REF_low_faired", "REF"), ("REF_low_faired", "REF_built"))
LIMITS = [
    "a rectilinear slab in uniform inflow: no rotation, so no Coriolis or centrifugal force on the boundary layer, no centrifugal pumping through the openings "
    "and no radial gradient of the speed; the spanwise component of the relative flow is dropped",
    "the span-side planes are slip planes through a blade whose end sections differ: the slab is neither periodic nor a free blade, and the coefficients are "
    "averages over the slab's span, of which the joint window is a part",
    "steady RANS (kOmegaSST) with a wall function that is continuous in y+ and no prism layers: the boundary layers are a few cells thick, the flow is fully "
    "turbulent from the nose and laminar runs, transition and laminar separation bubbles at this Reynolds number are not modelled",
    "the clearances between the two bodies are narrower than about one cell at both mesh levels: the flow in them is neither resolved nor cleanly sealed; "
    "the through-openings and recesses of millimetre size are meshed",
    "a steady solver on a flow that sheds behind the hardware and the recesses: where the forces do not settle, the mean of the last iterations and its range are given",
    "nominal CAD: no print roughness, no layer steps, no deflection under load, the hardware in its nominal seat",
    "the far boundaries are 8 chords from the pin (12 downstream) with free-stream conditions: the lift level carries that confinement, the same for all geometries",
    "nothing here is a rotor thrust, torque, power or efficiency, and no value may be scaled to one; lengths, speeds and the Reynolds number's value are private",
]


HANDOFF = {
    "what_is_here": "flow_case.py (conditions, geometry export, case writer, collection), flow_template/ (OpenFOAM 12 case), flow_figure.py; "
                    "the exported surfaces, meshes and fields are in the owner-private record",
    "what_a_defensible_comparison_still_needs": [
        "the clearances between the bodies resolved or deliberately sealed: about 8 cells across them is some 10 times finer than the finer mesh here, "
        "locally; with the facing areas of this joint that is of the order of 1e7 to 1e8 cells (an estimate, not a mesh that was made)",
        "wall-resolved boundary layers (y+ about 1, prism layers on every surface) and a transition model or a scale-resolving run: the Reynolds "
        "number is of order 1e5, where laminar runs and bubbles decide the section drag of the smooth blade",
        "a time-accurate solution: the steady iterations do not settle on the jointed geometries",
        "rotation: a rotating-frame sector of the blade with the radial speed gradient, instead of a slab in uniform inflow",
        "a measurement: none of this is validated against a test of this blade",
    ],
    "cost_seen_here": "about 2 kB of memory per cell in the solver and 1e-5 to 2e-5 core-seconds per cell and iteration on this machine (5 processes, shared with "
                      "other jobs); 1e7 cells are then some 20 GB and of the order of 100 core-hours per steady case, several times that when time-accurate",
    "machine_limit_here": "under 8 GB of memory, of which about 2 GB and 6 cores were free for this study",
}


def _r(x, n=5):
    return None if x is None else float(f"{x:.{n}g}")


def public(doc):
    """Coefficients, their differences and the numerical facts: no length, no speed."""
    rows, by = [], {}
    for c in doc["cases"]:
        a = c["forces"].get("all")
        if not a:
            continue
        cell = None if "sealed" in c["key"] else {g: _r(2 ** FINE_LEVEL / v, 2) for g, v in c["background_over_gap"].items()}   # a sealed surface has none
        parts = {k: {"cd": _r(v["cd"]["mean"]), "cl": _r(v["cl"]["mean"])} for k, v in c["forces"].items() if k != "all"}
        row = {"name": c["name"], "geometry": c["geometry"], "hardware": c["hardware"], "skin_window_surface_sha256": c["skin_window_sha256"][:12],
               "mesh": c["level"], "point": c["point"], "model": c["model"], "prism_layers": c["layers"],
               "alpha_deg": _r(c["alpha_deg"], 3), "cells": int(c["mesh"].get("cells", 0)), "mesh_checks_failed": c["mesh"].get("failed_checks"),
               "max_non_orthogonality_deg": _r(c["mesh"].get("max_non_orthogonality"), 3), "cells_across_the_clearances": cell,
               "y_plus": {k: {m: _r(x, 3) for m, x in v.items()} for k, v in c["y_plus"].items()},
               "iterations": a["iterations"], "averaged_over_last": a["averaged_over_last"],
               "cd": {k: _r(a["cd"][k]) for k in ("mean", "min", "max")}, "cl": {k: _r(a["cl"][k]) for k in ("mean", "min", "max")},
               "cd_drift_inside_the_window": _r(a["cd"]["first_half_minus_second_half_of_the_window"], 3),
               "cd_pressure_part": _r(a["cd"]["pressure_part"]), "cd_viscous_part": _r(a["cd"]["viscous_part"]), "by_surface": parts,
               "window_by_side_at_the_last_iteration": c.get("window_by_side") and {
                   k: ({q: ([_r(z, 3) for z in x] if isinstance(x, list) else _r(x, 4)) for q, x in v.items()} if isinstance(v, dict) else
                       _r(v, 3) if isinstance(v, float) else v) for k, v in c["window_by_side"].items()},
               "zone_shares_of_the_window_plan": c.get("zone_shares_of_the_window_plan") and {k: _r(v, 3) for k, v in c["zone_shares_of_the_window_plan"].items()},
               "last_initial_residuals": {k: _r(v, 2) for k, v in c["last_initial_residuals"].items()},
               "net_flux_over_inflow": _r((c.get("flux") or {}).get("net_over_inflow"), 2),
               "continuity_error_global": _r((c.get("continuity_last") or {}).get("global"), 2)}
        rows.append(row)
        by[(c["point"], c["model"], c["layers"], c["level"], c["geometry"])] = a
    # what two exports of nearly the same surface differ by (S2 before and after a small change of its fill rule): the floor
    # under which no difference between two geometries is read, on any mesh
    floor = {q: max([abs(by[k]["cd" if q == "cd" else "cl"]["mean"] - by[k[:4] + ("S2_export2",)]["cd" if q == "cd" else "cl"]["mean"])
                     for k in by if k[4] == "S2" and k[:4] + ("S2_export2",) in by] or [0.0]) for q in ("cd", "cl")}
    diffs = []
    groups = sorted({k[:4] for k in by})
    for g in groups:
        for a, b in PAIRS:
            if g + (a,) in by and g + (b,) in by:
                x, y, ref = by[g + (a,)], by[g + (b,)], by.get(g + ("REF",))
                d = {q: x[q]["mean"] - y[q]["mean"] for q in ("cd", "cl")}
                it = {q: 0.5 * (x[q]["max"] - x[q]["min"]) + 0.5 * (y[q]["max"] - y[q]["min"]) for q in ("cd", "cl")}
                diffs.append({"point": g[0], "model": g[1], "prism_layers": g[2], "mesh": g[3], "pair": f"{a} minus {b}", "d_cd": _r(d["cd"]), "d_cl": _r(d["cl"]),
                              "d_cd_over_cd_of_REF": _r(d["cd"] / ref["cd"]["mean"]) if ref else None, "d_cl_over_cl_of_REF": _r(d["cl"] / ref["cl"]["mean"]) if ref else None,
                              "iteration_scatter_cd": _r(it["cd"], 3), "iteration_scatter_cl": _r(it["cl"], 3),
                              # a difference inside the range the two runs moved by in their last iterations, plus the floor, is not a difference
                              "cd_distinguishable": bool(abs(d["cd"]) > it["cd"] + floor["cd"]), "cl_distinguishable": bool(abs(d["cl"]) > it["cl"] + floor["cl"])})
    shares = []                                                       # of what the built stack costs (key minus its plug case), what a what-if stack removes
    for g in groups:
        for key in sorted({next(k[4][:-len(v) - 1] for v in sorted(HARDWARE_VARIANTS, key=len, reverse=True) if k[4].endswith("_" + v))
                           for k in by if k[:4] == g and _hwif(k[4])}):
            if g + (key,) in by and g + (key + "_plug",) in by:
                cost = {q: by[g + (key,)][q]["mean"] - by[g + (key + "_plug",)][q]["mean"] for q in ("cd", "cl")}
                for v in HARDWARE_VARIANTS:
                    if g + (f"{key}_{v}",) in by:
                        x = by[g + (f"{key}_{v}",)]
                        shares.append({"mesh": g[3], "geometry": f"{key}_{v}", "built_stack_cost": {q: _r(cost[q]) for q in cost},
                                       "share_removed": {q: _r((by[g + (key,)][q]["mean"] - x[q]["mean"]) / cost[q], 3) for q in cost}})
    checks = []
    for d in diffs:                                                   # the same pair on the next finer mesh, same point and model
        finer = [e for e in diffs if all(e[k] == d[k] for k in ("point", "model", "prism_layers", "pair")) and e["mesh"] > d["mesh"]]
        if finer:
            e = min(finer, key=lambda z: z["mesh"])
            mesh, itr = abs(e["d_cd"] - d["d_cd"]), max(e["iteration_scatter_cd"], d["iteration_scatter_cd"])
            checks.append({"point": d["point"], "model": d["model"], "pair": d["pair"], "meshes": [d["mesh"], e["mesh"]], "d_cd": [d["d_cd"], e["d_cd"]],
                           "d_cl": [d["d_cl"], e["d_cl"]], "mesh_scatter_cd": _r(mesh, 3), "iteration_scatter_cd": _r(itr, 3),
                           "same_sign_on_both_meshes": bool(d["d_cd"] * e["d_cd"] > 0),
                           "larger_than_twice_the_scatter": bool(min(abs(d["d_cd"]), abs(e["d_cd"])) > 2.0 * (mesh + itr))})
    cond = {k: {"alpha_deg": _r(p["alpha_in_the_hinge_frame_deg"], 3), "basis": p["note"], "reynolds_number": "of order 1e5 (the value is private)",
                "suction_side": p["suction_side"], "chord_line_incidence": p["chord_line_incidence"], "spanwise_share_of_the_relative_flow_dropped": _r(p["spanwise_share_dropped"], 2)}
            for k, p in doc["conditions"]["points"].items() if p.get("status") == "ok"}
    return {"schema": "pyfoldable.prototype.joint_flow/1", "physical_qualification": False, "aerodynamic_winner_confirmed": False,
            "what": "the deployed joint region as a short slab in uniform inflow, OpenFOAM 12, steady RANS: REF the continuous envelope without joint and hardware, "
                    "C1 and S2 the built joint with its pivot hardware. cd and cl are the slab's force along and across the inflow over dynamic pressure, chord "
                    "at the hinge radius and the slab's span: local section coefficients of this slab, not rotor quantities",
            "frame": "x chord toward the trailing edge, y span outboard, z pin axis; +z is the suction side",
            "inflow": {"turbulence_intensity": INFLOW_TU, "eddy_viscosity_ratio": INFLOW_NUT_RATIO, "points": cond},
            "geometries": {"REF": "the continuous envelope, no joint, no hardware", "REF_built": "the continuous envelope with the pivot stack of the joint on it",
                           "C1, S2, S3": "the built joint with its pivot stack (sleeve, washers, screw head, nut)",
                           "*_plug": "the joint without the stack, the pin bore closed by the sleeve alone, flush with the washer seats",
                           "S1": "C1 with the fixed cheek fill only; S2 adds the fill that turns with the outer blade, S3 raises it to the skin",
                           "*sealed_noLE, *sealed_noAFT": "numerical devices that locate the loss, not buildable geometries: the sealed surface with every "
                                                          "recess and through-opening ahead of the leading-edge side of the cheek band (noLE), or aft of its "
                                                          "trailing-edge side (noAFT), put back on the envelope on both sides over the whole joint span; the "
                                                          "band is the polygon in which both cheeks exist, and what lies inside it stays as in *sealed",
                           "*sealed": "a numerical device, not a buildable joint: the joint's outer shape as two height fields over the envelope (what "
                                      "rays along the pin axis see from either side), so without undercuts, without the clearances between the bodies and "
                                      "without hardware; the pin bore closed as in *_plug, through-openings narrower than three survey rays closed, wider "
                                      "ones open. Against *_plug it bounds what sealing every clearance could bring in this model",
                           "*sealed_noAFTthrough, *sealed_noAFTout, *sealed_noAFTin": "numerical devices as the two above, splitting the aft zone: only its "
                                                          "through-openings closed and every recess kept (noAFTthrough); the aft zone put back on the envelope "
                                                          "only outboard of the pin station (noAFTout) or only inboard of it (noAFTin)",
                           "S2_export2": "S2 from an earlier state of the generator; S2 is the generator's state when S3 was exported"},
            "repeatability_floor": {"cd": _r(floor["cd"], 3), "cl": _r(floor["cl"], 3), "from": "S2 against S2_export2 on the same mesh level"},
            "cases": [r for r in rows if not _whatif(r["geometry"])], "differences": [x for x in diffs if not _whatif(x["pair"])],
            "mesh_level_check": [x for x in checks if not _whatif(x["pair"])], "limits": LIMITS, "handoff": HANDOFF,
            "pivot_hardware_what_ifs": {
                "note": "pivot hardware what-ifs; variants 2 and 3 (low_faired, discs) are not buildable as drawn. Sizes are catalogue values of the hardware in mm",
                "built_stack": "from each knuckle face outward: washer 12 x 1.0; then on the -w side a button head 9.5 x 2.75, on the +w (suction) side a thin "
                               "nut 8 across flats x 2.7 drawn as a cylinder across corners; the sleeve stands 0.15 past the +w face under its washer",
                "variants": HARDWARE_VARIANTS, "fairing_inside_the_wall_circle_and_the_blade": _fairing_fits(),
                "limits": ["plain cylinders: no socket, no thread, no chamfer", "the 0.2 mm ring between washer and fairing and the 0.15 mm under the +w washer "
                           "are narrower than a cell: neither resolved nor sealed", "the fairing closes whatever opening of the printed surface lies under it"],
                "cases": [r for r in rows if _hwif(r["geometry"])], "differences": [x for x in diffs if _hwif(x["pair"])],
                "share_of_the_built_stack_cost_removed": shares},
            "what_if": {"note": "not keys of this record: geometries that exist only as a what-if of the generator's parameters, solved the same way; "
                                "nothing here is a design of the record or a candidate that passed its checks",
                        "keys": {k: w["what"] for k, w in WHATIF.items()},
                        "cases": [r for r in rows if _whatif(r["geometry"]) and not _hwif(r["geometry"])],
                        "differences": [x for x in diffs if _whatif(x["pair"]) and not _hwif(x["pair"])]}}


def _fairing_fits():
    """Whether the fairing's outer radius stays inside the lap circle, the wall circle and the blade's plan (None: not exported)."""
    f = OUT / "geometry" / "S3_geometry.json"
    room = ((json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}).get("hardware_what_ifs") or {}).get("room")
    return None if not room else bool(min(room.values()) > 1.0)


def _hwif(label):
    """A geometry label, or the first geometry of a pair, that carries a what-if stack."""
    return label.split(" minus ")[0].endswith(tuple("_" + k for k in HARDWARE_VARIANTS))


def _whatif(label):
    """Kept out of the main tables: the what-if keys and the what-if stacks."""
    return any(k in label for k in WHATIF) or _hwif(label)


def main(argv):
    cmd, args = argv[0], argv[1:]
    if cmd == "conditions":
        conditions()
    elif cmd == "export":
        for key in args or ["REF", "C1", "S2"]:
            export(key)
    elif cmd == "hardware":
        export_hardware(args[0])
    elif cmd == "sealed":
        export_sealed(args[0], args[1:] or ("",))                # sealed KEY [noLE] [noAFT]: the zone variants only when named
    elif cmd == "case":
        opt = {"layers": 0, "model": "kOmegaSST", "tag": "", "mesh-from": "", "hardware": ""}
        pos = []
        it = iter(args)
        for x in it:
            if x.startswith("--"):
                opt[x[2:]] = next(it)
            else:
                pos.append(x)
        case(pos[0], pos[1], pos[2] if len(pos) > 2 else "advance", int(opt["layers"]), opt["model"], opt["tag"], opt["mesh-from"], opt["hardware"])
    elif cmd == "collect":
        collect()
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
