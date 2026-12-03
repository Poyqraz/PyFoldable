"""Plate 01A (three printed pins, two clips) of the CT4 process reference: features in the real toolpaths.
Run (WSL, repo venv): python -I tools/inspect_toolpaths.py     (this module is imported by it)
Each object is analysed in its own frame (x, y of the mesh stored in the delivered project, print Z).
"""
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))   # python -I does not add the script directory
import pr_common as pc  # noqa: E402
from inspect_01b import OA, feat_table  # noqa: E402

PX = pc.PX
WALLS = ("Outer wall", "Inner wall", "Overhang wall")


def load():
    """Segments plus, per object name: label id, placement (3MF row-vector transform), mesh in the object frame."""
    s, ps, z = pc.project("CT4_01A_process_reference.3mf")
    label = {n: int(i) for i, n in re.findall(r'<object identify_id="(\d+)" name="([^"]+)"', z.read("Metadata/slice_info.config").decode())}
    names = dict(re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]+)"', z.read("Metadata/model_settings.config").decode()))
    model = z.read("3D/3dmodel.model").decode()
    comp = dict(re.findall(r'<object id="(\d+)"[^>]*>\s*<components>\s*<component p:path="/([^"]+)"', model))
    objs = {}
    for oid, tr in re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"', model):
        m = np.array(tr.split(), float).reshape(4, 3)
        xml = z.read(comp[oid]).decode()
        V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', xml), float)
        T = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', xml), int)
        tri = V[T] + [0.0, 0.0, m[3, 2]]                        # object frame in x, y; print Z
        k = s["obj"] == label[names[oid]]
        inv = np.linalg.inv(m[:3, :2][:2])                       # rotation about Z only (checked below)
        assert np.allclose(m[2], [0, 0, 1]) and np.allclose(m[:2, 2], 0)
        loc = dict(s)
        for a, b in (("x0", "y0"), ("x1", "y1")):
            q = (np.c_[s[a], s[b]] - m[3, :2]) @ inv
            loc[a], loc[b] = np.where(k, q[:, 0], np.nan), np.where(k, q[:, 1], np.nan)
        objs[names[oid]] = {"label_id": label[names[oid]], "transform": m, "tri": tri, "mask": k, "s": loc}
    return s, ps, objs


def loops(sl, k, c):
    """Concentric wall loops of one layer: [{feature, radius, line width, path}] from the inside out."""
    k = k & np.isin(sl["fname"], WALLS)
    r = np.hypot((sl["x0"][k] + sl["x1"][k]) / 2 - c[0], (sl["y0"][k] + sl["y1"][k]) / 2 - c[1])
    o = np.argsort(r)
    r, f, w, ln = r[o], sl["fname"][k][o], sl["width"][k][o], sl["len"][k][o]
    out, start = [], 0
    for i in range(1, len(r) + 1):
        if i == len(r) or r[i] - r[i - 1] > 0.15:
            sel = slice(start, i)
            out.append({"feature": "+".join(sorted(set(f[sel]))), "radius_mm": float(np.average(r[sel], weights=ln[sel])),
                        "line_width_mm": float(np.average(w[sel], weights=ln[sel])), "path_mm": float(ln[sel].sum())})
            start = i
    return out


def pin(s, ps, o, name):
    sl, k, tri = o["s"], o["mask"], o["tri"]
    p = np.unique(tri.reshape(-1, 3).round(4), axis=0)
    zu = np.unique(p[:, 2].round(3))
    c = p[np.abs(p[:, 2] - zu[4]) < 2e-3, :2].mean(0)                         # shank axis: centroid of the ring where the chamfer starts
    rr = np.hypot(p[:, 0] - c[0], p[:, 1] - c[1])
    lev = [(float(z), float(rr[np.abs(p[:, 2] - z) < 2e-3].min()), float(rr[np.abs(p[:, 2] - z) < 2e-3].max())) for z in np.unique(p[:, 2].round(3))]
    zs = [l[0] for l in lev]
    head_top, groove_lo, groove_hi, chamfer_lo, top = zs[1], zs[2], zs[3], zs[4], zs[-1]
    R = (lev[4][1] + lev[4][2]) / 2            # shank radius (mean of inscribed and circumscribed polygon radius)
    Rg = (lev[2][1] + lev[3][1]) / 2           # groove root radius
    cad = {"z_levels_mm_rmin_rmax": lev, "head_diameter_mm": 2 * lev[0][2], "head_height_mm": head_top, "shank_diameter_mm": 2 * R,
           "groove_z_mm": [groove_lo, groove_hi], "groove_width_mm": groove_hi - groove_lo, "groove_root_diameter_mm": 2 * Rg,
           "groove_upper_flank": {"z_mm": groove_hi, "radial_overhang_mm": R - Rg,
                                  "shape": "flat annulus normal to the axis: a 90 deg overhang when the pin is printed head down"},
           "tip_chamfer_z_mm": [chamfer_lo, top], "tip_end_diameter_mm": 2 * lev[-1][2], "height_mm": top,
           "head_notches": "none" if lev[0][1] > lev[0][2] - 0.05 else f"head radius drops to {lev[0][1]:.2f} mm locally (identification notches)"}
    st = pc.Stack(sl, k)
    oa = pc.over_air(sl, st, k)
    zl = s["zl"]
    mid = zl - 0.1
    L_of = lambda z: int(np.argmin(np.abs(zl - z)))                           # noqa: E731

    def layer(L, with_loops=True):
        kl = k & (s["layer"] == L)
        row = {"layer": L, "print_z_mm": float(zl[L]), "features": feat_table(s, kl, oa)}
        if with_loops:
            lp = loops(sl, kl, c)
            row["wall_loops_inside_out"] = lp
            if lp:
                row["printed_outer_diameter_nominal_mm"] = 2 * (lp[-1]["radius_mm"] + lp[-1]["line_width_mm"] / 2)
        return row

    def zone(lo, hi):
        Ls = [L for L in range(len(zl)) if lo < mid[L] < hi and (k & (s["layer"] == L)).any()]
        sig = Counter()
        for L in Ls:
            lp = loops(sl, k & (s["layer"] == L), c)
            other = sorted(set(s["fname"][k & (s["layer"] == L)]) - set(WALLS))
            sig[f"{len(lp)} wall loops ({', '.join(x['feature'] for x in lp)}) + {', '.join(other) or 'nothing else'}"] += 1
        return {"layers": len(Ls), "print_z_mm": [float(zl[Ls[0]]), float(zl[Ls[-1]])], "layer_signatures": dict(sig),
                "by_feature": feat_table(s, k & np.isin(s["layer"], Ls), oa)}
    Lf = L_of(groove_hi + 0.15)               # first layer whose mid-height lies above the upper flank
    flank = layer(Lf)
    flank["cad_radial_overhang_mm"] = R - Rg
    flank["layer_below_printed_outer_radius_mm"] = (lambda lp: lp[-1]["radius_mm"] + lp[-1]["line_width_mm"] / 2)(loops(sl, k & (s["layer"] == Lf - 1), c))
    tip = []
    for L in range(Lf, len(zl)):
        if not (k & (s["layer"] == L)).any():
            continue
        row = layer(L)
        zc = mid[L]
        row["cad_radius_at_layer_mid_mm"] = float(R if zc <= chamfer_lo else R - (zc - chamfer_lo) * (R - lev[-1][2]) / (top - chamfer_lo))
        tip.append(row)
    return pc.rnd({
        "label_id": o["label_id"], "cad": cad,
        "head": zone(0.0, head_top), "shank": zone(head_top, groove_lo), "groove": zone(groove_lo, groove_hi),
        "land_and_tip_above_groove": zone(groove_hi, top + 1),
        "shank_representative_layer": layer(L_of(5.0)),
        "head_last_layer": layer(L_of(head_top), False), "head_to_shank_first_shank_layer": layer(L_of(head_top + 0.2)),
        "groove_lower_shoulder_last_shank_layer": layer(L_of(groove_lo - 0.05), False),
        "groove_representative_layer": layer(L_of((groove_lo + groove_hi) / 2)),
        "groove_upper_flank_first_layer_above": flank,
        "land_and_tip_layers": tip,
        "not_printed_top_mm": top - float(s["z"][k].max()),
    }, 3)


def clip(s, o):
    sl, k, tri = o["s"], o["mask"], o["tri"]
    st = pc.Stack(sl, k)
    p = tri.reshape(-1, 3)
    lo, hi = p.min(0), p.max(0)
    Ls = sorted(set(s["layer"][k].tolist()))
    zmid = float((lo[2] + hi[2]) / 2)
    # CAD: arms and opening from scan lines along y (the arms run along x in the object frame)
    xs = np.arange(lo[0] + 0.05, hi[0], 0.05)
    cad_rows = [(x, a, b) for x, a, b in pc.rows(tri, zmid, 1, grid=xs)]
    by_x = {}
    for x, a, b in cad_rows:
        by_x.setdefault(round(x, 3), []).append((a, b))
    two = {x: v for x, v in by_x.items() if len(v) == 2}
    opening = {x: v[1][0] - v[0][1] for x, v in two.items()}
    arm_w = [b - a for v in two.values() for a, b in v if 1.0 < b - a < 1.7]
    x_two = sorted(two)
    mouth_x = [x for x in x_two if x > x_two[-1] - 1.0]
    out = {"label_id": o["label_id"],
           "cad": {"bbox_mm": (hi - lo).tolist(), "thickness_mm": float(hi[2] - lo[2]),
                   "two_arm_region_x_mm": [x_two[0], x_two[-1]], "arm_width_mm_median_min_max": [float(np.median(arm_w)), min(arm_w), max(arm_w)],
                   "opening_between_arms_mm_max": max(opening.values()), "opening_at_max_x_mm": max(opening, key=opening.get),
                   "mouth_opening_mm_min_over_last_1mm": min(opening[x] for x in mouth_x)},
           "layers": {"count": len(Ls), "print_z_mm": [float(s["zl"][L]) for L in Ls],
                      "features_by_layer": {f"{s['zl'][L]:.1f}": sorted(set(s["fname"][k & (s["layer"] == L)])) for L in Ls}},
           "by_feature": feat_table(s, k), "line_widths_mm_by_feature": {f: sorted(set(np.round(s["width"][k & (s["fname"] == f)], 2).tolist()))
                                                                         for f in np.unique(s["fname"][k])}}
    arms, thin, thick, cov_len, tot_len, mouth, seat, sig = [], [], 0, 0.0, 0.0, [], [], Counter()
    for L in Ls:
        z = float(s["zl"][L]) - 0.1
        ras = st.M[L]
        for axis in (1, 0):
            grid = np.arange(lo[1 - axis] + 0.05, hi[1 - axis], 0.1)
            for c, a, b in pc.rows(tri, z, axis, grid=grid):
                fixed = min(max(int((c - st.lo[1 - axis]) / PX), 0), (st.W if axis else st.H) - 1)
                ja = max(int((a - st.lo[axis]) / PX), 0)
                sl_ = slice(ja, max(int((b - st.lo[axis]) / PX), ja + 1))
                cells = ras[sl_, fixed] if axis else ras[fixed, sl_]
                cov = float((cells > 0).mean()) if cells.size else 0.0
                if axis == 1:
                    cov_len, tot_len = cov_len + cov * (b - a), tot_len + (b - a)
                    if round(c, 3) in two or min(abs(c - x) for x in x_two) < 0.051:
                        if 1.0 < b - a < 1.7:
                            arms.append(cov)
                            cut = np.r_[0, np.nonzero(cells[1:] != cells[:-1])[0] + 1, len(cells)]
                            runs = [(s["features"][cells[i] - 1] if cells[i] else "uncovered", (j - i) * PX) for i, j in zip(cut, cut[1:])]
                            runs = [r for n, r in enumerate(runs) if not (r[0] == "uncovered" and r[1] < 0.11 and n in (0, len(runs) - 1))]
                            sig[" | ".join(r[0] for r in runs)] += 1
                if cov < 0.5:
                    if b - a < 0.4:
                        thin.append({"print_z_mm": z + 0.1, "scan_axis": "xy"[axis], "at_mm": c, "from_mm": a, "thickness_mm": b - a, "covered_fraction": cov})
                    else:
                        thick += 1
        # printed opening between the arms: empty run through the middle of the CAD opening, per x station
        gm, gs = [], []
        for x, v in two.items():
            j = int((x - st.lo[0]) / PX)
            i0 = int(((v[0][1] + v[1][0]) / 2 - st.lo[1]) / PX)
            col = ras[:, j] == 0
            if not col[i0] or col[i0:].all() or col[:i0].all():
                continue
            g = (i0 + np.argmax(~col[i0:]) - (i0 - np.argmax(~col[i0::-1]) + 1)) * PX
            (gm if x in mouth_x else gs).append(g)
        mouth.append(min(gm))
        seat.append(max(gs))
    out["as_printed"] = {
        "section_covered_fraction": cov_len / tot_len,
        "arm_crossings_sampled": len(arms), "arm_covered_fraction_mean_min": [float(np.mean(arms)), float(np.min(arms))],
        "arm_bead_stack_across_width_counts": dict(sig.most_common(6)),
        "opening_between_arms_mm_max_by_layer": seat, "mouth_opening_mm_min_over_last_1mm_by_layer": mouth,
        "opening_between_arms_mm_max_median_of_layers": float(np.median(seat)),
        "mouth_opening_mm_median_of_layers": float(np.median(mouth)),
        "opening_note": "bead edge to bead edge at nominal line width, 0.05 mm pixels; layer 1 is wider because of the profile's "
                        "elephant-foot compensation",
        "not_covered_intervals_under_0.4mm_count": len(thin),
        "not_covered_intervals_under_0.4mm_x_range": [min(t["at_mm"] if t["scan_axis"] == "y" else t["from_mm"] for t in thin),
                                                       max(t["at_mm"] if t["scan_axis"] == "y" else t["from_mm"] for t in thin)] if thin else None,
        "not_covered_intervals_under_0.4mm_max_thickness_mm": max(t["thickness_mm"] for t in thin) if thin else None,
        "not_covered_intervals_under_0.4mm": thin[:40], "not_covered_intervals_0.4mm_and_thicker": thick,
        "rule": "mesh section of each layer scanned along y and along x every 0.1 mm; 'not covered' = less than half of the interval lies under a bead (0.05 mm pixels)"}
    return pc.rnd(out, 3)


def run():
    s, ps, objs = load()
    kin = s["kin"]
    pins = {n: pin(s, ps, o, n) for n, o in objs.items() if "pim" in n}
    clips = {n: clip(s, o) for n, o in objs.items() if "klips" in n}
    nl = len(s["zl"])
    objs_in_layer = [sorted(n for n, o in objs.items() if (o["mask"] & (s["layer"] == L)).any()) for L in range(nl)]
    pin_only = [L for L in range(nl) if objs_in_layer[L] and all("pim" in n for n in objs_in_layer[L])]
    t = np.array([kin["time_s"][L] for L in range(nl)])
    keys = ("slow_down_for_layer_cooling", "slow_down_layer_time", "slow_down_min_speed", "fan_cooling_layer_time", "fan_min_speed", "fan_max_speed",
            "outer_wall_speed", "inner_wall_speed", "internal_solid_infill_speed", "gap_infill_speed", "top_surface_speed", "initial_layer_speed",
            "overhang_fan_speed", "close_fan_the_first_x_layers", "cooling_slowdown_logic", "no_slow_down_for_cooling_on_outwalls")
    feeds = {}
    for L in pin_only:
        for f, (lo, hi) in kin["feed_mm_s"][L].items():
            a = feeds.setdefault(f, [lo, hi])
            a[0], a[1] = min(a[0], lo), max(a[1], hi)
    timing = {
        "slicer_per_layer_time": "not written by the CLI (the G-code and result.json carry plate totals only)",
        "settings_in_project": {k: ps.get(k) for k in keys},
        "layers_total": nl, "layers_with_pins_only": [pin_only[0], pin_only[-1]], "pins_printed_per_layer": 3,
        "move_time_without_acceleration_s": {"note": "sum of distance / commanded feed rate over all moves of the layer; a lower bound, not a slicer statement",
                                             "pins_only_layers_min_median_max": [t[pin_only].min(), float(np.median(t[pin_only])), t[pin_only].max()],
                                             "layers_with_clips_min_median_max": [t[:pin_only[0]].min(), float(np.median(t[:pin_only[0]])), t[:pin_only[0]].max()],
                                             "by_layer": [round(float(x), 1) for x in t]},
        "commanded_feed_mm_s_in_pins_only_layers_min_max": feeds,
        "commanded_feed_mm_s_first_layers": {str(L): kin["feed_mm_s"][L] for L in (0, 1, 7)},
    }
    return {"project": "CT4_01A_process_reference.3mf",
            "gcode_header": {k: s["header"].get(k) for k in ("total layer number", "total filament length [mm]", "total filament weight [g]",
                                                             "model printing time")},
            "placements_3mf_row_vector_transform": {n: pc.rnd(o["transform"].tolist(), 6) for n, o in objs.items()},
            "over_air_columns": OA, "pins": pins, "clips": clips, "layer_time_and_slowdown": pc.rnd(timing, 2)}


if __name__ == "__main__":
    import json
    json.dump(run(), open(sys.argv[1], "w"), indent=1)
