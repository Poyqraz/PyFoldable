"""What is open in the deployed joint: the built bodies against the continuous skin they were cut from, ray by ray.

    ./venv/bin/python reports/prototype_13in_20261118/joint_continuity_20261208/tools/openings.py C1 [S1 ...]

The short joint is built deployed (stubs of 30 and 40 mm) with its pivot hardware, and so is the *envelope*: the
thickened, continuous blade loft the two bodies are cut from (inner loft inboard of the split, outer loft outboard).
Everything is meshed in the hinge frame (u chord toward the trailing edge, v span outboard, w pin axis) and crossed by
rays along the pin axis on a square grid. On every ray the envelope gives one interval of w; the bodies give what is
left of it. From that, per ray and per side of the blade:

depth     how far below the envelope's skin the first printed material lies (0: the skin is there)
through   no printed material on the ray at all: a hole through the blade in this view
proud     how far material stands above the envelope (hardware apart, printed parts apart)

Regions are named from the generator's own construction (wall circle, pocket ring and its angles, cheek band, split
line, bite sector), not from the picture. Which w side is the suction side follows from the pin axis in the rotor frame.

A map of nominal CAD at one resolution: a seam narrower than the grid can be missed between two rays, vertical walls
are seen only by the rays beside them, and nothing here is a flow result. Public ``openings.json`` holds areas as
shares of the joint window's plan area and counts; millimetre values and the maps go to
``outputs/private/joint_continuity_20261208/``.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jc  # noqa: E402
from pyfoldable.prototype import cad, clevis, clevis_kit  # noqa: E402

STUBS = (30.0, 40.0)
GRID_MM = 0.2
OPEN_MM = 0.10                 # a ray counts as open on a side when the skin is missing by more than this
MESH_TOL = 0.02
PIVOT = "S5C"


def lofts(d, s, fr, stub_mm=STUBS):
    """The two lofts of ``clevis.build`` for the same stubs: the same sections at the same radii, so the same skins."""
    rj, Rw = s.hinge_radius_mm, s.wall_radius_mm
    r_in, r_out = rj - Rw - s.root_length_mm - stub_mm[0], rj + Rw + stub_mm[1]
    scale_of, _ = clevis.zone_scale(d, s, fr)
    blade_in = clevis._zone_loft(d, cad._radii(d, max(r_in - 2.0, d.hub_radius_mm - 1.5), rj + Rw + 6.0, 3.0), clevis._root_chord(d), scale_of)
    blade_out = clevis.span_loft(d, rj - Rw - 6.0, min(r_out + 2.0, d.planform.tip_radius_mm), 3.0, s.tip_loft, scale_of)
    return blade_in, blade_out, (r_in, r_out)


def envelope(b3d, joint, d, s):
    fr, loc = joint["meta"]["frame"], joint["meta"]["location"]
    _, box, _ = clevis._local(b3d)
    g = lambda shape: clevis._w(shape).Moved(loc.wrapped)          # noqa: E731
    blade_in, blade_out, (r_in, r_out) = lofts(d, s, fr)
    keep = cad._box(b3d, -clevis.BIG, clevis.BIG, r_in, r_out, -clevis.BIG, clevis.BIG)
    a = clevis._bool("&", clevis._bool("&", blade_in, g(box(-clevis.BIG, clevis.BIG, -clevis.BIG, 0.0, -clevis.BIG, clevis.BIG))), keep)
    b = clevis._bool("&", clevis._bool("&", blade_out, g(box(-clevis.BIG, clevis.BIG, 0.0, clevis.BIG, -clevis.BIG, clevis.BIG))), keep)
    return a, b


def mesh(b3d, joint, shape):
    v, f = cad.tessellate(joint["meta"]["location"].inverse() * b3d.Compound(clevis._w(shape)), MESH_TOL, 0.1)
    return v, f


def hits(v, f, u0, v0, nu, nv, h):
    """Where rays along w through the grid cross a triangle mesh: (flat grid index, w) of every crossing."""
    idx, ws = [], []
    tri = v[f]
    for a, b, c in tri:
        lo_u, hi_u = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        lo_v, hi_v = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        i0, i1 = max(0, int(math.ceil((lo_u - u0) / h))), min(nu - 1, int(math.floor((hi_u - u0) / h)))
        j0, j1 = max(0, int(math.ceil((lo_v - v0) / h))), min(nv - 1, int(math.floor((hi_v - v0) / h)))
        if i1 < i0 or j1 < j0:
            continue
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12:
            continue                                               # a wall along the rays
        uu = u0 + h * np.arange(i0, i1 + 1)[:, None]
        vv = v0 + h * np.arange(j0, j1 + 1)[None, :]
        l1 = ((b[1] - c[1]) * (uu - c[0]) + (c[0] - b[0]) * (vv - c[1])) / den
        l2 = ((c[1] - a[1]) * (uu - c[0]) + (a[0] - c[0]) * (vv - c[1])) / den
        l3 = 1.0 - l1 - l2
        inside = (l1 >= 0.0) & (l2 >= 0.0) & (l3 >= 0.0)
        if not inside.any():
            continue
        ii, jj = np.nonzero(inside)
        idx.append((i0 + ii) * nv + (j0 + jj))
        ws.append(l1[ii, jj] * a[2] + l2[ii, jj] * b[2] + l3[ii, jj] * c[2])
    if not idx:
        return np.zeros(0, dtype=int), np.zeros(0)
    return np.concatenate(idx), np.concatenate(ws)


def spans(index, w, n):
    """Per ray: lowest and highest crossing and the number of crossings (an even number for a closed body; a ray that grazes an
    edge is counted on both triangles, so near-equal crossings are merged first)."""
    order = np.lexsort((w, index))
    index, w = index[order], w[order]
    keep = np.ones(len(w), dtype=bool)
    keep[1:] = (index[1:] != index[:-1]) | (np.abs(w[1:] - w[:-1]) > 1e-6)
    index, w = index[keep], w[keep]
    lo, hi, count = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n, dtype=int)
    np.add.at(count, index, 1)
    first = np.ones(len(w), dtype=bool)
    first[1:] = index[1:] != index[:-1]
    last = np.ones(len(w), dtype=bool)
    last[:-1] = index[1:] != index[:-1]
    lo[index[first]], hi[index[last]] = w[first], w[last]
    return lo, hi, count, (index, w)


DEPTH_BINS_MM = (0.5, 1.0, 2.0)            # classes of an open side: a recess with a floor this far below the skin; beyond the last: deeper


def survey(key, shift=None):
    """``shift``: the outer blade moved by (du, dv, dw) mm in the hinge frame before the rays are cast: the sleeve's in-plane float
    or the stack's axial play taken up to one side (a rigid offset of the nominal body, not a pose solved under load)."""
    b3d = cad._b3d()
    c = jc.context(key)
    d, s = c["d"], c["spec"]
    joint = clevis.build(d, s, stub_mm=STUBS)
    fr = joint["meta"]["frame"]
    if shift is not None:
        move = sum(float(x) * np.array(fr[e], dtype=float) for x, e in zip(shift, ("e1", "e2", "n")))
        joint = {**joint, "outer": joint["outer"].translate(tuple(float(x) for x in move))}
    Rw, Rt = s.wall_radius_mm, s.lap_radius_mm
    a, b = fr["to_le_mm"], fr["to_te_mm"]
    env_in, env_out = envelope(b3d, joint, d, s)
    hardware = clevis_kit.pivot_solids(joint, PIVOT)
    span = Rw + 12.0
    u0, v0 = -(a + 4.0), -span
    nu, nv = int(round((a + b + 8.0) / GRID_MM)) + 1, int(round(2.0 * span / GRID_MM)) + 1
    n = nu * nv
    U, V = np.meshgrid(u0 + GRID_MM * np.arange(nu), v0 + GRID_MM * np.arange(nv), indexing="ij")
    U, V = U.ravel(), V.ravel()

    def cast(shapes):
        idx, ws = [], []
        for shape in shapes:
            vv, ff = mesh(b3d, joint, shape)
            i, w = hits(vv, ff, u0, v0, nu, nv, GRID_MM)
            idx.append(i)
            ws.append(w)
        return spans(np.concatenate(idx), np.concatenate(ws), n)
    e_lo, e_hi, e_n, _ = cast([env_in, env_out])
    m_lo, m_hi, m_n, (m_i, m_w) = cast([joint["inner"], joint["outer"]])
    h_lo, h_hi, h_n, _ = cast(list(hardware.values()))
    inside = e_n >= 2                                               # rays that cross the envelope
    thick = np.where(inside, e_hi - e_lo, np.nan)
    has = m_n >= 2
    # printed material inside the envelope: the highest and the lowest crossing of the two bodies
    d_top = np.where(inside, np.where(has, np.clip(e_hi - m_hi, 0.0, None), thick), np.nan)
    d_bot = np.where(inside, np.where(has, np.clip(m_lo - e_lo, 0.0, None), thick), np.nan)
    through = inside & ~has
    with_hw = through & ~(h_n >= 2)                                 # still nothing on the ray with the hardware in place
    proud_top = np.where(inside & has, np.clip(m_hi - e_hi, 0.0, None), 0.0)
    proud_bot = np.where(inside & has, np.clip(e_lo - m_lo, 0.0, None), 0.0)
    hw_top = np.where(h_n >= 2, np.where(inside, h_hi - e_hi, np.nan), np.nan)
    hw_bot = np.where(h_n >= 2, np.where(inside, e_lo - h_lo, np.nan), np.nan)
    # voids inside the section that no ray sees from outside: material on both skins, air between
    order = np.lexsort((m_w, m_i))
    mi, mw = m_i[order], m_w[order]
    pair = np.zeros(n)
    k = 0
    start = 0
    while start < len(mi):                                          # entry/exit pairs per ray
        end = start + 1
        while end < len(mi) and mi[end] == mi[start]:
            end += 1
        seg = mw[start:end]
        if len(seg) % 2 == 0:
            pair[mi[start]] = float((seg[1::2] - seg[0::2]).sum())
        else:
            k += 1                                                  # an odd count: a grazed edge; the ray's fill is not counted
        start = end
    fill = np.where(inside, np.clip(pair / np.where(thick > 0, thick, np.nan), 0.0, 1.5), np.nan)
    rr, psi = np.hypot(U, V), np.degrees(np.arctan2(V, U)) % 360.0
    dl, f = s.tail_half_angle_deg, s.fold
    travel = joint["meta"]["design_travel_deg"]
    ring = (rr >= Rt - 0.6) & (rr <= Rt + s.tail_reach_mm + s.radial_gap_mm)
    ang = (psi - (270.0 + f * dl)) * f % 360.0                      # angle from the tail's free flank, in the fold's sense
    regions = {
        "pocket channel beyond the tail (the tail's swept path, empty when deployed)": ring & (ang > 0.0) & (ang <= travel + 8.0),
        "tail and its two flanks": ring & ~((ang > 0.0) & (ang <= travel + 8.0)) & (np.abs((psi - 270.0 + 180.0) % 360.0 - 180.0) <= dl + 3.0),
        "inside the wall circle, inboard of the split (cheeks, slot, tab)": (rr < Rt - 0.6) & (V < -0.5 * s.face_gap_mm),
        "inside the wall circle, outboard of the split (the tongue's layer)": (rr < Rw) & (V >= -0.5 * s.face_gap_mm),
        "split line outside the wall circle": (rr >= Rw) & (np.abs(V) <= 0.5 * s.face_gap_mm + GRID_MM),
    }
    stop = joint["meta"].get("fold_stop")
    if stop:
        lo, hi = stop["sector_deg"]
        regions["bite, pad and facet at the fold-side corner"] = (rr >= Rt - 0.05) & (rr <= Rw + stop["max_reach_mm"] + 0.5) & (
            ((psi >= lo - 1.0) & (psi <= hi + 1.0)) | ((psi >= lo - 1.0 + 86.0) & (psi <= hi + 1.0 + f * stop["stop_deg"])))
    named = np.zeros(n, dtype=bool)
    for m in regions.values():
        named |= m
    regions["elsewhere"] = ~named
    cell = GRID_MM * GRID_MM
    window = float(inside.sum() * cell)
    n_axis = np.array(fr["n"], dtype=float)
    out = {"key": key, "design": s.name, "grid_mm": GRID_MM, "open_threshold_mm": OPEN_MM, "window_plan_area_mm2": window, "wall_radius_mm": Rw,
           "rays_with_an_odd_number_of_crossings": int(k), "pin_axis_in_the_rotor_frame": n_axis.tolist(),
           "plus_w_is": "the side the pin axis points to; with the rotor's thrust along +z it is the " + ("suction" if n_axis[2] > 0 else "pressure") + " side",
           "regions": {}, "hardware": {}}
    for name, m in regions.items():
        sel = m & inside
        row = {}
        for side, dd, pp in (("plus_w", d_top, proud_top), ("minus_w", d_bot, proud_bot)):
            op = sel & (dd > OPEN_MM)
            row[side] = {"open_area_mm2": float(op.sum() * cell), "largest_depth_mm": float(np.nanmax(dd[sel])) if sel.any() else 0.0,
                         "mean_depth_where_open_mm": float(dd[op].mean()) if op.any() else 0.0,
                         "open_extent_u_mm": [float(U[op].min()), float(U[op].max())] if op.any() else None,
                         "open_extent_v_mm": [float(V[op].min()), float(V[op].max())] if op.any() else None,
                         "printed_material_proud_mm": float(pp[sel].max()) if sel.any() else 0.0}
        row["through_area_mm2"] = float((sel & through).sum() * cell)
        row["through_area_with_hardware_mm2"] = float((sel & with_hw).sum() * cell)
        row["plan_area_mm2"] = float(sel.sum() * cell)
        row["mean_fill_of_the_section"] = float(np.nanmean(fill[sel])) if sel.any() else None
        out["regions"][name] = row
    total = {side: float((inside & (dd > OPEN_MM)).sum() * cell) for side, dd in (("plus_w", d_top), ("minus_w", d_bot))}
    classes = {}
    for side, dd in (("plus_w", d_top), ("minus_w", d_bot)):                 # each side's open plan area by what lies under the skin
        floor = inside & has & (dd > OPEN_MM)
        edges = (OPEN_MM,) + DEPTH_BINS_MM + (np.inf,)
        classes[side] = {**{(f"floor {lo:g} to {hi:g} mm below the skin" if np.isfinite(hi) else f"floor deeper than {lo:g} mm"): float((floor & (dd > lo) & (dd <= hi)).sum() * cell)
                            for lo, hi in zip(edges[:-1], edges[1:])}, "nothing on the ray (through)": float(through.sum() * cell)}
    out["open_area_by_class_mm2"] = classes
    out["shift_of_the_outer_blade_mm"] = None if shift is None else [float(x) for x in shift]
    out["total"] = {"open_area_mm2": total, "through_area_mm2": float(through.sum() * cell), "through_area_with_hardware_mm2": float(with_hw.sum() * cell),
                    "open_share_of_the_window": {k_: v_ / window for k_, v_ in total.items()}, "through_share_of_the_window": float(through.sum() * cell) / window}
    for name, body in hardware.items():
        vv, ff = mesh(b3d, joint, body)
        out["hardware"][name] = {"w_mm": [float(vv[:, 2].min()), float(vv[:, 2].max())], "radius_mm": float(np.hypot(vv[:, 0], vv[:, 1]).max())}
    out["hardware_proud_of_the_envelope_mm"] = {"plus_w": float(np.nanmax(hw_top)) if np.isfinite(hw_top).any() else None,
                                                "minus_w": float(np.nanmax(hw_bot)) if np.isfinite(hw_bot).any() else None}
    maps = {"U": U.reshape(nu, nv), "V": V.reshape(nu, nv), "d_top": d_top.reshape(nu, nv), "d_bot": d_bot.reshape(nu, nv), "through": through.reshape(nu, nv),
            "inside": inside.reshape(nu, nv), "fill": fill.reshape(nu, nv), "e_lo": e_lo.reshape(nu, nv), "e_hi": e_hi.reshape(nu, nv),
            "m_lo": m_lo.reshape(nu, nv), "m_hi": m_hi.reshape(nu, nv), "rays": (m_i, m_w), "nv": nv, "frame": (a, b, Rw, Rt), "spec": s}
    return out, maps


def figure(key, out, maps, folder):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    a, b, Rw, Rt = maps["frame"]
    U, V = maps["U"], maps["V"]
    fig, axes = plt.subplots(1, 3, figsize=(19, 7.5))
    for ax, name, title in ((axes[0], "d_top", "+w side: depth of the first printed material below the skin [mm]"),
                            (axes[1], "d_bot", "-w side: the same")):
        z = np.ma.masked_invalid(maps[name])
        im = ax.pcolormesh(U, V, np.clip(z, 0.0, 3.0), cmap="magma_r", shading="nearest", vmin=0.0, vmax=3.0)
        ax.contour(U, V, maps["through"].astype(float), levels=[0.5], colors="cyan", linewidths=1.0)
        fig.colorbar(im, ax=ax, shrink=0.8)
        ax.set_title(title, fontsize=9)
    z = np.ma.masked_invalid(maps["fill"])
    im = axes[2].pcolormesh(U, V, np.clip(z, 0.0, 1.0), cmap="viridis", shading="nearest", vmin=0.0, vmax=1.0)
    fig.colorbar(im, ax=axes[2], shrink=0.8)
    axes[2].set_title("share of the envelope's thickness that is printed material", fontsize=9)
    t = np.linspace(0.0, 2.0 * math.pi, 361)
    for ax in axes:
        ax.plot(Rw * np.cos(t), Rw * np.sin(t), "w--", lw=0.6)
        ax.plot(0.0, 0.0, "w+", ms=8)
        ax.set_aspect("equal")
        ax.set_xlabel("u [mm] (chord, trailing edge at +u)")
        ax.set_ylabel("v [mm] (span, outboard at +v)")
    fig.suptitle(f"{key}: deployed joint against its continuous envelope, rays along the pin axis on a {GRID_MM:g} mm grid. Cyan: no printed material on the ray. "
                 "Nominal CAD; not a flow result", fontsize=10)
    fig.tight_layout()
    fig.savefig(folder / f"fig_openings_{key}.png", dpi=130)
    plt.close(fig)
    # chordwise sections: envelope and printed material on lines of constant v
    nv = maps["nv"]
    m_i, m_w = maps["rays"]
    cuts = (-Rw - 4.0, -Rt - 1.5, -0.75 * Rw, -0.4 * Rw, -3.0, 3.0, 0.5 * Rw, Rw + 4.0)
    fig, axes = plt.subplots(len(cuts), 1, figsize=(14, 2.3 * len(cuts)), sharex=True)
    for ax, vc in zip(axes, cuts):
        j = int(round((vc - V[0, 0]) / GRID_MM))
        ax.plot(U[:, j], maps["e_hi"][:, j], "k-", lw=0.8)
        ax.plot(U[:, j], maps["e_lo"][:, j], "k-", lw=0.8)
        for i in range(U.shape[0]):
            w = np.sort(m_w[m_i == i * nv + j])
            for k in range(0, len(w) - 1, 2):
                ax.plot([U[i, j], U[i, j]], [w[k], w[k + 1]], color="#c7701a", lw=1.1)
        ax.set_aspect("equal")
        ax.set_ylabel(f"v = {vc:.1f}", fontsize=8)
        ax.grid(alpha=0.2)
    axes[-1].set_xlabel("u [mm]; black: the envelope's skin, orange: printed material on each ray (hardware not drawn)")
    fig.suptitle(f"{key}: chordwise sections of the deployed joint (w along the pin axis, equal scales)", fontsize=10)
    fig.tight_layout()
    fig.savefig(folder / f"fig_sections_{key}.png", dpi=130)
    plt.close(fig)


def main(keys):
    jc.PRIVATE.mkdir(parents=True, exist_ok=True)
    path = jc.HERE / "openings.json"                                # a run adds its keys to the record: the others stay
    public = json.loads(path.read_text(encoding="utf-8")).get("designs", {}) if path.exists() else {}
    for arg in keys:
        key, _, sh = arg.partition("@")                             # S2@0.19,0,0: the outer blade moved by that much (hinge frame, mm)
        out, maps = survey(key, tuple(float(x) for x in sh.split(",")) if sh else None)
        key = arg.replace("@", "_at_").replace(",", "_")
        if not sh:
            figure(key, out, maps, jc.PRIVATE)
        np.savez_compressed(jc.PRIVATE / f"openings_{key}_maps.npz", **{k_: maps[k_] for k_ in ("U", "V", "d_top", "d_bot", "through", "inside", "fill", "e_lo", "e_hi", "m_lo", "m_hi")},
                            ray_index=maps["rays"][0], ray_w=maps["rays"][1])
        (jc.PRIVATE / f"openings_{key}_private.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
        w = out["window_plan_area_mm2"]
        public[arg] = {"design": out["design"], "outer_blade_moved": bool(sh), "open_share_by_class": {side: {k_: v_ / w for k_, v_ in cl.items()}
                                                                                                  for side, cl in out["open_area_by_class_mm2"].items()},
                       "grid_mm": GRID_MM, "open_threshold_mm": OPEN_MM, "plus_w_is": out["plus_w_is"],
                       "rays_with_an_odd_number_of_crossings": out["rays_with_an_odd_number_of_crossings"],
                       "open_share_of_the_window": out["total"]["open_share_of_the_window"], "through_share_of_the_window": out["total"]["through_share_of_the_window"],
                       "pivot_hardware_closes_part_of_the_through_area": out["total"]["through_area_with_hardware_mm2"] < out["total"]["through_area_mm2"],
                       "regions": {name: None if not r["plan_area_mm2"] else {
                                       "plus_w_open_share": r["plus_w"]["open_area_mm2"] / w, "minus_w_open_share": r["minus_w"]["open_area_mm2"] / w,
                                       "through_share": r["through_area_mm2"] / w, "mean_fill_of_the_section": r["mean_fill_of_the_section"]}
                                   for name, r in out["regions"].items()}}
        print(key, "window", round(w, 1), "mm2 | open +w", round(out["total"]["open_area_mm2"]["plus_w"], 1), "-w", round(out["total"]["open_area_mm2"]["minus_w"], 1),
              "| through", round(out["total"]["through_area_mm2"], 1), "with hardware", round(out["total"]["through_area_with_hardware_mm2"], 1),
              "| odd rays", out["rays_with_an_odd_number_of_crossings"], "|", out["plus_w_is"], flush=True)
        for name, r in out["regions"].items():
            print("   %-70s +w %6.1f (to %.2f)  -w %6.1f (to %.2f)  through %6.1f  fill %s" % (
                name[:70], r["plus_w"]["open_area_mm2"], r["plus_w"]["largest_depth_mm"], r["minus_w"]["open_area_mm2"], r["minus_w"]["largest_depth_mm"],
                r["through_area_mm2"], None if r["mean_fill_of_the_section"] is None else round(r["mean_fill_of_the_section"], 3)), flush=True)
        print("   hardware proud:", out["hardware_proud_of_the_envelope_mm"], flush=True)
        for side, cl in out["open_area_by_class_mm2"].items():
            print("   classes", side, {k_: round(v_, 1) for k_, v_ in cl.items()}, flush=True)
    doc = {"schema": "pyfoldable.prototype.joint_openings/1", "physical_qualification": False,
           "what": "the deployed short joint against the continuous loft it is cut from; rays along the pin axis on a square grid; a side is open where the first "
                   "printed material lies more than the threshold below the skin; shares are of the joint window's plan area",
           "designs": public,
           "limits": ["nominal CAD at one grid resolution: a seam narrower than the grid can fall between rays", "a view along the pin axis: walls along it are seen by "
                      "the neighbouring rays only", "no flow statement", "lengths, depths and maps are in the owner-private record",
                      "the named regions overlap where the tail's ring crosses the wall circle: their shares are not a partition and do not add up to the totals",
                      "a region without a ray in the window is null (on this joint the wall circle spans the chord, so there is no split line outside it)",
                      "a ray whose envelope is thinner than the open threshold and holds nothing counts as through; the mean fill counts material that stands proud",
                      "a key with '@' is the nominal outer blade moved rigidly by that offset (hinge frame, mm): a tolerance position, not a pose under load"]}
    path.write_text(json.dumps(doc, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:] or ["C1"])
