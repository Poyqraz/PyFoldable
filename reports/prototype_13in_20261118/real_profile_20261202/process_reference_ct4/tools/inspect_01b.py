"""Plate 01B (clevis + tongue) of the CT4 process reference: named faces in the real toolpaths, hinge frame.
Run (WSL, repo venv): python -I tools/inspect_toolpaths.py     (this module is imported by it)
Every number is a CAD statement (issued mesh) or a slicing statement (G-code inside the delivered project).
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).parent))   # python -I does not add the script directory
import pr_common as pc  # noqa: E402

cc, PX = pc.cc, pc.PX
SPEC = json.loads((pc.ISSUED / "spec.json").read_text())["clevis"]
HOLE_R = (SPEC["pin_diameter_mm"] + SPEC["hole_clearance_mm"]) / 2          # 2.6
FACE = SPEC["tongue_mm"] / 2 + SPEC["axial_gap_mm"]                         # cheek inner faces at |w| = 1.45
HALF_T = SPEC["tongue_mm"] / 2                                              # tongue faces at |w| = 1.2
TAB, LAP = SPEC["tab_radius_mm"], SPEC["lap_radius_mm"]
BAND = (LAP + SPEC["radial_gap_mm"], LAP + SPEC["tail_reach_mm"])           # stop bearing band 18.8 .. 20.5 mm
FLANK = 270.0 - SPEC["tail_half_angle_deg"]                                 # 248 deg, polar angle atan2(v, u)
FOLD_MAX = 100.0   # deg forward; kit documentation (00_ONCE_BENI_OKU.md): 99.8 deg free fold of this short specimen
LEVER = 19.5       # mm, stop lever given in the task
Z_PIN = {r: cc.ISSUED[r]["z_pin"] for r in ("clevis", "tongue")}            # print z of the pin axis (rotation 0)
KIND = {2: "interface_bead_in_layer_below", 3: "interface_bead_two_layers_below_gap_0.2mm", 4: "support_base_bead_in_layer_below",
        1: "support_base_bead_two_layers_below_gap_0.2mm", 0: "no_support_bead_directly_beneath_within_2_layers"}
OA = ("centreline_over_air_mm", "of_which_on_interface_in_layer_below_mm", "of_which_on_interface_two_layers_below_mm",
      "of_which_on_support_base_mm", "of_which_over_nothing_mm")
E_FL = np.array([math.cos(math.radians(FLANK)), math.sin(math.radians(FLANK))])      # along the flank, outward
N_FL = np.array([-E_FL[1], E_FL[0]])                                                 # into the tail (increasing polar angle)


def polar(h):
    return np.hypot(h[:, 0], h[:, 1]), np.degrees(np.arctan2(h[:, 1], h[:, 0])) % 360


def feat_table(s, k, oa=None):
    out = {}
    for f in np.unique(s["fname"][k]):
        m = k & (s["fname"] == f)
        row = {"path_mm": s["len"][m].sum(), "filament_mm": s["e"][m].sum()}
        if oa is not None:
            row.update({name: oa[m, c].sum() for c, name in enumerate(OA)})
        out[str(f)] = row
    return pc.rnd(out)


def pixel_table(px, s):
    """Plan area [mm2] of down-facing model pixels by what is beneath and by the model feature printed there."""
    out = {"plan_area_mm2": len(px) * PX * PX, "by_beneath": {}, "by_model_feature": {}, "cross": {}}
    for k, name in KIND.items():
        out["by_beneath"][name] = float((px[:, 4] == k).sum()) * PX * PX
    for f in np.unique(px[:, 5]).astype(int):
        m = px[:, 5] == f
        out["by_model_feature"][s["features"][f]] = float(m.sum()) * PX * PX
        out["cross"][s["features"][f]] = {name: float((m & (px[:, 4] == k)).sum()) * PX * PX for k, name in KIND.items()}
    return pc.rnd(out, 3)


def down_pixels(s, st, role, zmax):
    """Rows [layer, u, v, w, beneath kind, feature index, distance to the nearest model pixel of the layer below]
    of model pixels with no model bead in the layer below."""
    R, t = s["xf"][role]
    out = [np.zeros((0, 7))]
    for L in range(1, len(s["zl"])):
        if s["zl"][L] > zmax:
            break
        down, kind = st.beneath(L)
        i, j = np.nonzero(down)
        dist = ndimage.distance_transform_edt(st.M[L - 1] == 0) * PX if st.M[L - 1].any() else np.full(down.shape, 99.0)
        p = np.c_[st.lo[0] + (j + 0.5) * PX, st.lo[1] + (i + 0.5) * PX, np.full(len(i), s["zl"][L] - 0.1)]
        out.append(np.c_[np.full(len(i), L), cc.to_hinge(role, cc.to_issued(R, t, p)), kind[i, j], st.M[L, i, j] - 1, dist[i, j]])
    return np.vstack(out)


_CHEEK = {}


def regions(role, h):
    """Named region of hinge-frame points (u, v, w); on-edge pose, bed normal +u. After ct4_analyze.regions."""
    u, v, w = h[:, 0], h[:, 1], h[:, 2]
    r = np.hypot(u, v)
    out = np.full(len(h), "other", dtype=object)
    if role == "clevis":
        if not _CHEEK:
            tri = cc.mesh_hinge("clevis")
            _CHEEK.update({sg: cc.section(tri, 2, 1.6 * sg)[:, :, :2] for sg in (1, -1)})
        out[np.abs(w) >= 2.1] = "cheek_outer_skin"
        out[(np.abs(w) >= FACE) & (np.abs(w) < 2.1) & (v > -21) & (v < 18.6)] = "cheek_inner_running_face_side"
        out[(np.abs(w) < FACE) & (v > -24) & (v <= -14)] = "slot_root_and_stop_wall"
        slot = np.where((np.abs(w) < FACE) & (v > -14) & (v < 18.6))[0]
        both = pc.inside(_CHEEK[1], h[slot, :2]) & pc.inside(_CHEEK[-1], h[slot, :2]) if len(slot) else np.zeros(0, bool)
        out[slot[both]] = "inside_slot_between_cheeks"
        out[slot[~both]] = "slot_plane_outside_cheek_overlap"
        out[v <= -24] = "root_stub_and_clamp_tab"
        out[(np.abs(w) >= FACE) & (u < -8.5) & (v > -7)] = "cheek_lower_edge"
    else:
        out[np.abs(w) >= 0.75] = "tongue_running_face_side"
        out[np.abs(w) < 0.75] = "tongue_core"
        out[(r > TAB + 0.3) & (v < -8)] = "stop_tail"
        out[(r <= TAB + 0.3) & (u < -9.0)] = "knuckle_tab_underside"
        out[v > LAP + 0.3] = "blade_root_and_clamp_tab"
    wall = (r >= 2.5) & (r < 3.6)
    out[wall] = "pin_hole_wall_side_or_floor"
    out[wall & (u / np.maximum(r, 1e-9) > math.cos(math.radians(45)))] = "pin_hole_roof"
    out[r < 2.5] = "inside_pin_hole"
    return out


def by_region(s, oa, role, sel, col):
    """Centreline length [mm] of column `col` of the over-air table by named region and feature."""
    reg = regions(role, s["hinge"][sel])
    out = {}
    for name in np.unique(reg):
        k = np.where(sel)[0][reg == name]
        row = {str(f): float(oa[k[s["fname"][k] == f], col].sum()) for f in np.unique(s["fname"][k])}
        row = {f: v for f, v in row.items() if v > 0.05}
        if row:
            out[str(name)] = row
    return pc.rnd(out)


def cad_checks():
    """CAD statements from the issued meshes at the knuckle mid-plane (w = 0)."""
    tg, cl = cc.mesh_hinge("tongue"), cc.mesh_hinge("clevis")
    st, sc = cc.section(tg, 2, 0.0)[:, :, :2], cc.section(cl, 2, 0.0)[:, :, :2]
    out = {}
    for name, sec, lo in (("tongue_tail", st, 11.3), ("clevis_stop_wall", sc, 18.0)):
        p = sec.reshape(-1, 2)
        r, a = polar(p)
        for side, ang in (("flank_at_248deg", FLANK), ("flank_at_292deg", 540.0 - FLANK)):
            k = (np.abs(a - ang) < 0.3) & (r > lo) & (r < 22)
            if k.any():
                i0, i1 = np.argmin(np.where(k, r, 1e9)), np.argmax(np.where(k, r, -1e9))
                out[f"{name}_{side}"] = {"points": int(k.sum()), "radius_mm": [r[k].min(), r[k].max()],
                                         "polar_angle_deg": [a[k].min(), a[k].max()],
                                         "angle_from_bed_plane_deg": math.degrees(math.atan2(abs(p[i1, 0] - p[i0, 0]), abs(p[i1, 1] - p[i0, 1]))),
                                         "print_z_mm": [Z_PIN["tongue"] + p[k, 0].min(), Z_PIN["tongue"] + p[k, 0].max()]}

    def gap(ang):   # distance from the tongue flank line inside the bearing band to the nearest clevis boundary segment
        q = np.outer(np.linspace(BAND[0], BAND[1], 18), [math.cos(math.radians(ang)), math.sin(math.radians(ang))])
        a, b = sc[:, 0][None], sc[:, 1][None]
        f = np.clip(((q[:, None] - a) * (b - a)).sum(2) / np.maximum(((b - a) ** 2).sum(2), 1e-12), 0, 1)
        return np.linalg.norm(q[:, None] - (a + f[..., None] * (b - a)), axis=2).min(1)
    out["distance_tongue_flank_to_clevis_boundary_in_bearing_band_mm"] = {
        "flank_at_248deg": [gap(FLANK).min(), gap(FLANK).max()], "flank_at_292deg": [gap(540 - FLANK).min(), gap(540 - FLANK).max()]}
    out["bed_plane"] = "u = -z_pin; the bed normal is +u, so the flank at 248 deg faces the bed (its outward normal has a -u component)"
    g = np.mgrid[-24:24.01:0.25, -24:24.01:0.25].reshape(2, -1).T
    g = g[pc.inside(st, g)]
    free = {}
    for th in range(-6, 111):
        free[th] = float(pc.inside(sc, pc.rot(g, th)).sum()) * 0.0625
    ok = [th for th, a in free.items() if a < 0.05]
    out["fold_sweep_mid_plane"] = {
        "method": "tongue w = 0 section (0.25 mm grid, |u| and |v| <= 24) rotated about the pin axis; overlap area with the clevis w = 0 section",
        "free_angles_deg": [min(ok), max(ok)], "overlap_mm2_at": {str(th): free[th] for th in (-5, -2, -1, 0, 1, 50, 99, 100, 101, 105)},
        "reading": "positive = forward fold; the first negative angle with overlap is the open stop, so the flank at 248 deg is the bearing one"}
    return pc.rnd(out, 3), st, sc


def thin_regions(s, stacks, flat):
    """D1. Every mesh-material interval through the knuckle thickness (print X = w) under 0.4 mm that is less than
    half covered by extrusion: where, how much, which class."""
    tg = cc.mesh_hinge("tongue")
    cl = cc.mesh_hinge("clevis")
    tongue_face = {1: cc.section(tg, 2, HALF_T - 0.1)[:, :, :2], -1: cc.section(tg, 2, -HALF_T + 0.1)[:, :, :2]}
    cheek_face = {1: cc.section(cl, 2, FACE + 0.15)[:, :, :2], -1: cc.section(cl, 2, -FACE - 0.15)[:, :, :2]}
    edges = (0.0, 0.2, 0.4, 0.6, 0.9, 1.5, 1e9)
    bands, recs, thick = {}, [], []
    for role in ("clevis", "tongue"):
        tri, st, fl = s["mesh"][role], stacks[role], flat[role]
        R, t = s["xf"][role]
        acc = [[0, 0.0, 0, 0] for _ in edges[:-1]]
        for L, z in enumerate(s["zl"]):
            ras, dist = fl.M[L], None
            for y, xa, xb in pc.rows(tri, z - 0.1, 0):
                i = min(max(int((y - st.lo[1]) / PX), 0), st.H - 1)
                ja = int((xa - st.lo[0]) / PX)
                sl = slice(max(ja, 0), max(int((xb - st.lo[0]) / PX), ja + 1))
                cov = float((ras[i, sl] > 0).mean()) if ras[i, sl].size else 0.0
                cov_round = float((st.M[L, i, sl] > 0).mean()) if ras[i, sl].size else 0.0
                b = int(np.searchsorted(edges, xb - xa, side="right") - 1)
                acc[b][0] += 1
                acc[b][1] += cov
                acc[b][2] += cov < 0.5
                acc[b][3] += cov_round < 0.5
                if cov < 0.5:
                    if dist is None:
                        dist = ndimage.distance_transform_edt(ras == 0) * PX
                    h = cc.to_hinge(role, cc.to_issued(R, t, np.array([[xa, y, z - 0.1], [xb, y, z - 0.1], [(xa + xb) / 2, y, z - 0.1]])))
                    (recs if xb - xa < 0.4 else thick).append({
                        "body": role, "layer": L, "print_z_mm": float(z), "row_y_mm": y, "thickness_mm": xb - xa,
                        "covered_fraction": cov, "covered_fraction_round_bead_ends": cov_round,
                        "u": h[2, 0], "v": h[2, 1], "w_range": sorted([h[0, 2], h[1, 2]]),
                        "nearest_model_bead_mm": float(dist[i, min(max(int(((xa + xb) / 2 - st.lo[0]) / PX), 0), st.W - 1)])})
        bands[role] = {(f"{edges[i]:.1f}-{edges[i + 1]:.1f} mm" if edges[i + 1] < 1e8 else f">= {edges[i]:.1f} mm"):
                       {"mesh_intervals": a[0], "mean_covered_fraction": round(a[1] / a[0], 3) if a[0] else None,
                        "intervals_less_than_half_covered": int(a[2]),
                        "intervals_less_than_half_covered_round_bead_ends": int(a[3])} for i, a in enumerate(acc)}
    # classification
    for r in recs:
        q = np.array([[r["u"], r["v"]]])
        rad = float(np.hypot(r["u"], r["v"]))
        wlo, whi = r["w_range"]
        wmid = (wlo + whi) / 2
        side = 1 if wmid > 0 else -1
        f = {}
        if r["body"] == "clevis":
            cheek = abs(wmid) >= FACE - 0.06
            touches_inner = cheek and min(abs(wlo), abs(whi)) <= FACE + 0.06
            f["pin_hole_wall"] = rad <= HOLE_R + 0.4
            f["stop_face_or_slot_root"] = (not cheek) and -24 < r["v"] <= -14
            f["cheek_inner_face_under_tongue_at_some_fold_angle"] = bool(touches_inner and any(
                pc.inside(tongue_face[side], pc.rot(q, -th))[0] for th in np.arange(0, FOLD_MAX + 0.1, 2.0)))
            f["cheek_net_section_around_pin_hole"] = cheek and (rad <= TAB or abs(r["v"]) <= 2 * HOLE_R)
            f["cheek_root_band"] = cheek and -24 <= r["v"] <= -14
            f["touches_cheek_inner_face"] = bool(touches_inner)
            i_keys = ("pin_hole_wall", "stop_face_or_slot_root", "cheek_inner_face_under_tongue_at_some_fold_angle")
            ii_keys = ("cheek_net_section_around_pin_hole", "cheek_root_band")
        else:
            face = max(abs(wlo), abs(whi)) >= HALF_T - 0.06
            f["pin_hole_wall"] = rad <= HOLE_R + 0.4
            f["stop_flank_bearing_band"] = BAND[0] - 0.4 <= rad <= BAND[1] + 0.2 and abs(float(q[0] @ N_FL)) <= 0.4 and r["u"] < 0
            f["tongue_face_under_a_cheek_at_some_fold_angle"] = bool(face and any(
                pc.inside(cheek_face[side], pc.rot(q, th))[0] for th in np.arange(0, FOLD_MAX + 0.1, 2.0)))
            f["tongue_net_section_around_pin_hole"] = rad <= TAB
            i_keys = ("pin_hole_wall", "stop_flank_bearing_band", "tongue_face_under_a_cheek_at_some_fold_angle")
            ii_keys = ("tongue_net_section_around_pin_hole",)
        r["flags"] = {k: bool(v) for k, v in f.items()}
        r["class"] = "i_running_or_contact_face" if any(f[k] for k in i_keys) else (
            "ii_load_bearing_section" if any(f[k] for k in ii_keys) else "iii_free_edge_only")
        r["side"] = "+w" if side > 0 else "-w"
        r["radius_mm"] = rad
        r["missing_section_mm2"] = r["thickness_mm"] * 0.25          # thickness x the 0.25 mm of span one scan line stands for
    # runs along the span inside one layer, and stacks through the layers at one span position
    key = lambda r: (r["body"], r["side"], r["layer"], r["row_y_mm"])   # noqa: E731
    recs.sort(key=key)
    runs = []
    for r in recs:
        last = runs[-1][-1] if runs else None
        if last and key(last)[:3] == key(r)[:3] and r["row_y_mm"] - last["row_y_mm"] < 0.26:
            runs[-1].append(r)
        else:
            runs.append([r])
    stack = defaultdict(list)
    for r in recs:
        stack[(r["body"], r["side"], r["row_y_mm"])].append(r["layer"])
    for r in recs:
        ls = sorted(stack[(r["body"], r["side"], r["row_y_mm"])])
        n = 1
        for d in (1, -1):
            k = r["layer"] + d
            while k in ls:
                n, k = n + 1, k + d
        r["consecutive_layers_missing_here"] = n
    order = ("i_running_or_contact_face", "ii_load_bearing_section", "iii_free_edge_only")
    run_rows = []
    for g in runs:
        th = [x["thickness_mm"] for x in g]
        run_rows.append({"body": g[0]["body"], "side": g[0]["side"], "print_z_mm": g[0]["print_z_mm"],
                         "class": min((x["class"] for x in g), key=order.index),
                         "span_length_mm": 0.25 * len(g), "v_range": [g[0]["v"], g[-1]["v"]], "u": g[0]["u"],
                         "thickness_mm_min_max": [min(th), max(th)], "missing_section_mm2": sum(th) * 0.25,
                         "missing_volume_mm3": sum(th) * 0.25 * 0.2,
                         "nearest_model_bead_mm_max": max(x["nearest_model_bead_mm"] for x in g),
                         "consecutive_layers_missing_max": max(x["consecutive_layers_missing_here"] for x in g)})
    run_rows.sort(key=lambda x: -x["missing_section_mm2"])
    summary = {}
    for body in ("clevis", "tongue"):
        for cls in order:
            g = [x for x in recs if x["body"] == body and x["class"] == cls]
            if not g:
                summary[f"{body}:{cls}"] = {"intervals": 0}
                continue
            rr = [x for x in run_rows if x["body"] == body and x["class"] == cls]
            flags = defaultdict(int)
            for x in g:
                for k, v in x["flags"].items():
                    flags[k] += v
            summary[f"{body}:{cls}"] = {
                "intervals": len(g), "under_0.2_mm": sum(x["thickness_mm"] < 0.2 for x in g),
                "0.2_to_0.4_mm": sum(x["thickness_mm"] >= 0.2 for x in g),
                "u_range": [min(x["u"] for x in g), max(x["u"] for x in g)], "v_range": [min(x["v"] for x in g), max(x["v"] for x in g)],
                "print_z_range_mm": [min(x["print_z_mm"] for x in g), max(x["print_z_mm"] for x in g)],
                "missing_section_mm2_total": sum(x["missing_section_mm2"] for x in g),
                "missing_volume_mm3_total": sum(x["missing_section_mm2"] for x in g) * 0.2,
                "max_thickness_mm": max(x["thickness_mm"] for x in g),
                "max_consecutive_layers_missing": max(x["consecutive_layers_missing_here"] for x in g),
                "max_distance_to_nearest_model_bead_mm": max(x["nearest_model_bead_mm"] for x in g),
                "flag_counts": dict(flags), "worst_run": rr[0] if rr else None}
    rule = {
        "interval": "mesh section of each layer (bead mid-height) cut along print X (= w, knuckle thickness) every 0.25 mm of span; "
                    "'not covered' = less than half of the interval lies under a model bead rasterised at its real line width (0.05 mm pixels)",
        "i_running_or_contact_face": "clevis: within 0.4 mm of the pin-hole wall, OR in the slot plane (|w| < 1.45) at the slot root "
                                     "(-24 < v <= -14, where the stop wall is), OR the interval reaches a cheek inner face (|w| = 1.45) at a (u, v) "
                                     f"that lies under the tongue face outline (mesh section at |w| = 1.1) for some fold angle 0..{FOLD_MAX:.0f} deg. "
                                     "tongue: within 0.4 mm of the pin-hole wall, OR on the 248 deg flank inside the bearing band, OR on a tongue "
                                     "face under a cheek outline (mesh section at |w| = 1.6) for some fold angle",
        "ii_load_bearing_section": "not (i) and: clevis cheek within the tab radius 11 mm of the pin axis or within one hole diameter of the "
                                   "net-section line (|v| <= 5.2), OR cheek root band -24 <= v <= -14; tongue: within 11 mm of the pin axis. "
                                   "These limits are the analyst's choice, not a kit definition",
        "iii_free_edge_only": "everything else",
        "missing_material": "thickness x 0.25 mm per interval (section in the layer plane); x 0.2 mm layer for volume",
    }
    return {"rule": rule, "coverage_by_mesh_thickness": bands, "summary_by_body_and_class": pc.rnd(summary, 3),
            "runs_largest_first": pc.rnd(run_rows, 3), "intervals": pc.rnd(recs, 3),
            "not_covered_intervals_0.4_mm_and_thicker": pc.rnd(thick, 3)}


def hole_roofs(s, stacks, oa):
    """D2. Roof of the horizontal pin hole in each cheek and in the tongue."""
    out = {"cad": {"hole_radius_mm": HOLE_R, "note": "hole axis is print X; roof = u > 0; chord of the hole at height u is 2*sqrt(2.6^2 - u^2)"}}
    model = ~np.isin(s["fname"], pc.SUPPORT + ("Brim",))
    r, _ = polar(s["hinge"])
    for name, role, wlo, whi, wcol in (("clevis_cheek_+w", "clevis", FACE, 4.5, (FACE, 3.25)), ("clevis_cheek_-w", "clevis", -4.5, -FACE, (-3.25, -FACE)),
                                       ("tongue", "tongue", -HALF_T, HALF_T, (-HALF_T, HALF_T))):
        st = stacks[role]
        R, t = s["xf"][role]
        k = model & (s["role"] == role) & (s["hinge"][:, 2] >= wlo) & (s["hinge"][:, 2] <= whi)
        zone = k & (r <= HOLE_R + 1.1) & (s["hinge"][:, 0] > 0) & (np.abs(s["hinge"][:, 1]) < 3.0)
        # print x of the flat-faced w range (inset 0.3 mm from the faces) and print y of the hole centre
        c = cc.ISSUED[role]
        xs = np.sort(t[0] + c["x_mid"] - np.array(wcol))
        cols = np.arange(int((xs[0] + 0.3 - st.lo[0]) / PX), int((xs[1] - 0.3 - st.lo[0]) / PX))
        ic = int((t[1] + c["y_pin"] - st.lo[1]) / PX)
        layers, closing = [], None
        for L in range(len(s["zl"])):
            u = s["zl"][L] - 0.1 - Z_PIN[role]
            if not -0.2 < u < HOLE_R + 0.8:
                continue
            gaps = []
            for j in cols:
                col = st.M[L, :, j] == 0
                if not col[ic]:
                    gaps.append(0.0)
                    continue
                a = ic - np.argmax(~col[ic::-1]) + 1
                b = ic + np.argmax(~col[ic:])
                gaps.append((b - a) * PX)
            g = float(np.median(gaps))
            cad = 2 * math.sqrt(max(HOLE_R ** 2 - u ** 2, 0.0))
            kz = zone & (s["layer"] == L)
            layers.append({"layer": L, "print_z_mm": float(s["zl"][L]), "u_mid_mm": u, "cad_chord_mm": cad, "printed_gap_mm_median": g,
                           "centreline_over_air_mm_by_feature": {str(f): float(oa[kz & (s["fname"] == f), 0].sum())
                                                                  for f in np.unique(s["fname"][kz]) if oa[kz & (s["fname"] == f), 0].sum() > 0.005}})
            if closing is None and len(layers) > 1 and g == 0.0 and layers[-2]["printed_gap_mm_median"] > 0:
                closing = len(layers) - 1
        steps = [(a["printed_gap_mm_median"] - b["printed_gap_mm_median"]) / 2 for a, b in zip(layers, layers[1:closing or len(layers)])
                 if b["u_mid_mm"] > 0]
        out[name] = {
            "roof_zone": "model beads with centreline within 1.1 mm of the hole wall, u > 0, |v| < 3",
            "by_feature": feat_table(s, zone, oa),
            "support_beads_in_hole": int((np.isin(s["fname"], pc.SUPPORT) & (s["role"] == role) & (r < HOLE_R)
                                          & (s["hinge"][:, 2] >= wlo - 0.3) & (s["hinge"][:, 2] <= whi + 0.3)).sum()),
            "closing_layer": layers[closing] if closing is not None else None,
            "unsupported_span_of_closing_layer_mm": layers[closing - 1]["printed_gap_mm_median"] if closing else None,
            "largest_one_sided_step_below_closing_mm": max(steps) if steps else None,
            "layers": layers}
    return pc.rnd(out, 3)


def stop_flank(s, stacks, oa, ps):
    """D3. The tongue stop tail's bearing flank (polar 248 deg) in the on-edge pose."""
    role, st = "tongue", stacks["tongue"]
    m = s["role"] == role
    h = s["hinge"]
    r, _ = polar(h)
    tail = m & (h[:, 1] < -8) & (r > TAB + 0.3)
    model = ~np.isin(s["fname"], pc.SUPPORT + ("Brim",))
    d = h[:, :2] @ N_FL
    lower = tail & model & (d < 1.2) & (h[:, 0] < 0)                 # beads within 1.2 mm of the flank plane
    px = down_pixels(s, st, role, 10.0)
    pr = np.hypot(px[:, 1], px[:, 2])
    pd = px[:, 1:3] @ N_FL
    onflank = (px[:, 2] < -8) & (px[:, 1] < 0) & (pd > -0.35) & (pd < 0.45) & (np.abs(px[:, 3]) <= HALF_T + 0.1)
    band = onflank & (pr >= BAND[0]) & (pr <= BAND[1])
    whole = onflank & (pr >= TAB + 0.3) & (pr <= BAND[1])
    sup = m & np.isin(s["fname"], pc.SUPPORT)
    zgap = float(ps["support_top_z_distance"])
    ang = 270.0 - FLANK
    first = s["layer"][tail & model].min()
    zsplit = 3.0                       # interface below z = 3 belongs to the knuckle tab underside, above it to the tail
    Lsplit = int(np.searchsorted(s["zl"], zsplit))

    def interface(sel, plan):
        itf = sel & (s["fname"] == "Support interface")
        return {"interface_path_mm": s["len"][itf].sum(), "interface_bead_area_mm2_sum_len_x_width": (s["len"][itf] * s["width"][itf]).sum(),
                "interface_layers_print_z_mm": sorted(set(np.round(s["z"][itf], 2).tolist())),
                "interface_plan_footprint_mm2": float(plan.sum()) * PX * PX,
                "interface_v_range": [h[itf, 1].min(), h[itf, 1].max()] if itf.any() else None,
                "interface_w_range": [h[itf, 2].min(), h[itf, 2].max()] if itf.any() else None,
                "interface_line_width_mm": sorted(set(np.round(s["width"][itf], 3).tolist())),
                "support_base_path_mm": s["len"][sel & ~itf].sum()}
    tab = m & model & (r <= TAB + 0.3) & (h[:, 0] < -9.0) & (np.abs(h[:, 1]) < 4.0)
    tab_first = s["layer"][tab].min()
    low = {}                                                              # lower outline of the tongue at w = 0 (CAD)
    for v, a, _ in pc.rows(cc.mesh_hinge("tongue"), 0.0, 0, grid=np.arange(-6.0, 6.01, 1.0)):
        low[f"{v:+.0f}"] = min(low.get(f"{v:+.0f}", 99.0), float(Z_PIN["tongue"] + a))
    return pc.rnd({
        "settings_in_project": {k: ps.get(k) for k in (
            "enable_support", "support_type", "support_style", "support_on_build_plate_only", "support_threshold_angle",
            "support_top_z_distance", "support_bottom_z_distance", "support_interface_top_layers", "support_interface_spacing",
            "support_interface_pattern", "support_object_xy_distance", "support_base_pattern_spacing", "independent_support_layer_height",
            "tree_support_branch_diameter", "tree_support_tip_diameter", "tree_support_wall_count", "support_line_width")},
        "tail_first_model_layer": {"layer": int(first), "print_z_mm": float(s["zl"][first]),
                                   "features_path_mm": feat_table(s, tail & model & (s["layer"] == first), oa)},
        "support_under_tongue": {
            "all_support_v_range": [h[sup, 1].min(), h[sup, 1].max()], "print_z_range_mm": [s["z"][sup].min(), s["z"][sup].max()],
            "by_feature": feat_table(s, sup),
            "under_stop_tail": interface(sup & (s["z"] > zsplit), (st.S[Lsplit:] == 2).any(0)),
            "under_knuckle_tab": dict(interface(sup & (s["z"] <= zsplit), (st.S[:Lsplit] == 2).any(0)),
                                      note="second supported place on the tongue: its lower edge leaves the bed and rises inboard under "
                                           "the knuckle; this is the edge of the 2.4 mm plate, not a running face",
                                      cad_lower_outline_print_z_mm_by_v_at_mid_plane=low,
                                      lowest_model_layer_within_4mm_of_pin_station={"print_z_mm": float(s["zl"][tab_first]),
                                                                                    "features": feat_table(s, tab & (s["layer"] == tab_first), oa)})},
        "bearing_band": {
            "definition": f"down-facing model pixels (no model bead in the layer below) of the tail, radius {BAND[0]} to {BAND[1]} mm, "
                          "within -0.35/+0.45 mm of the 248 deg flank plane, |w| <= 1.3",
            "cad_plan_area_mm2": (BAND[1] - BAND[0]) * abs(E_FL[1]) * SPEC["tongue_mm"],
            "cad_face_area_mm2": (BAND[1] - BAND[0]) * SPEC["tongue_mm"],
            "print_z_range_mm": [float(s["zl"][int(px[band, 0].min())]), float(s["zl"][int(px[band, 0].max())])] if band.any() else None,
            "pixels": pixel_table(px[band], s)},
        "whole_lower_flank": {"definition": "same, radius 11.3 to 20.5 mm", "cad_plan_area_mm2": (BAND[1] - TAB - 0.3) * abs(E_FL[1]) * SPEC["tongue_mm"],
                              "pixels": pixel_table(px[whole], s)},
        "beads_within_1.2mm_of_flank_by_feature": feat_table(s, lower, oa),
        "z_gap_as_angle_hypothesis": {
            "support_top_z_distance_mm": zgap, "flank_angle_from_bed_plane_deg": ang, "lever_mm": LEVER,
            "offset_normal_to_flank_if_gap_is_along_print_z_mm": zgap * math.cos(math.radians(ang)),
            "angle_deg_if_gap_is_along_print_z": math.degrees(math.atan(zgap * math.cos(math.radians(ang)) / LEVER)),
            "angle_deg_if_offset_equals_gap_normal_to_face": math.degrees(math.atan(zgap / LEVER)),
            "status": "hypothesis for the print to check, not a prediction: IF the bearing band ends up displaced by the support Z gap "
                      "(sag into the gap or a residual interface skin), the open-stop angle would move by about this much; sign and size unknown"},
    }, 3)


def cheek_edges(s, stacks, oa):
    """D4. Lower edges of the two clevis cheeks (they leave the bed and rise outboard)."""
    role, st = "clevis", stacks["clevis"]
    m = s["role"] == role
    h = s["hinge"]
    model = ~np.isin(s["fname"], pc.SUPPORT + ("Brim",))
    px = down_pixels(s, st, role, 4.0)
    out = {"cad": "see MANUFACTURING_NOTES.md: both cheeks rise at 9.3 deg from the bed plane to 2.9 mm above the bed at v = 16 "
                  "(0.2 mm layer -> 1.22 mm of new edge per layer)"}
    for name, sg in (("cheek_+w", 1), ("cheek_-w", -1)):
        side = m & (sg * h[:, 2] >= FACE)
        k = side & model
        reach = []
        for L in range(len(s["zl"])):
            if s["zl"][L] > 3.61:
                break
            kl = k & (s["layer"] == L)
            if kl.any():
                vmax = float(np.maximum(s["h0"][kl, 1], s["h1"][kl, 1]).max())
                tip = kl & (np.maximum(s["h0"][:, 1], s["h1"][:, 1]) > vmax - 3.0)       # beads of the outboard 3 mm of this layer
                ww = np.r_[sg * s["h0"][tip, 2] - s["width"][tip] / 2, sg * s["h0"][tip, 2] + s["width"][tip] / 2,
                           sg * s["h1"][tip, 2] - s["width"][tip] / 2, sg * s["h1"][tip, 2] + s["width"][tip] / 2]
                reach.append({"layer": L, "print_z_mm": float(s["zl"][L]), "outboard_reach_v_mm": vmax,
                              "cheek_thickness_over_outboard_3mm_mm": float(ww.max() - max(ww.min(), FACE))})
        for a, b in zip(reach, reach[1:]):
            b["advance_over_layer_below_mm"] = b["outboard_reach_v_mm"] - a["outboard_reach_v_mm"]
        v0 = reach[0]["outboard_reach_v_mm"]
        edge = k & (h[:, 1] > v0 - 1.0) & (s["z"] <= 3.61) & (s["layer"] > 0)
        sup_any = m & np.isin(s["fname"], pc.SUPPORT) & (sg * h[:, 2] > 0)
        itf = sup_any & (s["fname"] == "Support interface")
        pk = (sg * px[:, 3] >= FACE - 0.1) & (px[:, 2] > v0 - 1.0)
        adv = [r["advance_over_layer_below_mm"] for r in reach[1:]]
        out[name] = {
            "bed_contact_ends_at_v_mm": v0,
            "first_layer_beyond_the_bed_footprint": reach[1],
            "advance_per_layer_mm_median_max": [float(np.median(adv)), max(adv)] if adv else None,
            "cheek_thickness_over_outboard_3mm_mm_median_of_layers": float(np.median([r["cheek_thickness_over_outboard_3mm_mm"] for r in reach[1:]])),
            "lower_edge_beads_by_feature": feat_table(s, edge, oa),
            "support_by_feature_this_side_of_mid_plane": feat_table(s, sup_any),
            "support_beads_under_cheek_thickness": int((sup_any & (sg * h[:, 2] >= FACE)).sum()),
            "interface_path_mm": s["len"][itf].sum(), "interface_bead_area_mm2_sum_len_x_width": (s["len"][itf] * s["width"][itf]).sum(),
            "interface_print_z_mm": sorted(set(np.round(s["z"][itf], 2).tolist())),
            "interface_v_range": [h[itf, 1].min(), h[itf, 1].max()] if itf.any() else None,
            "interface_w_range": [h[itf, 2].min(), h[itf, 2].max()] if itf.any() else None,
            "down_facing_pixels_more_than_0.2mm_beyond_layer_below": pixel_table(px[pk & (px[:, 6] > 0.2)], s),
            "down_facing_pixels_all_including_side_slope_strips": pixel_table(px[pk], s),
            "outboard_reach_by_layer": reach}
    return pc.rnd(out, 3)


def support_position(s):
    """Where the support beads are relative to the functional faces (bead mid-height position, path length in mm)."""
    sup = np.isin(s["fname"], pc.SUPPORT)
    out = {"note": "a support bead whose (u, v) lies inside a part outline is at the height of that part's faces, i.e. beside or inside it; "
                   "beads below the lower edges are outside every outline"}
    for role in ("clevis", "tongue"):
        k = sup & (s["role"] == role)
        h, ln = s["hinge"][k], s["len"][k]
        rad = np.hypot(h[:, 0], h[:, 1])
        tri = cc.mesh_hinge(role)
        if role == "clevis":
            a, b = (pc.inside(cc.section(tri, 2, 1.6 * sg)[:, :, :2], h[:, :2]) for sg in (1, -1))
            out[role] = {"total": ln.sum(), "between_the_cheeks_inside_both_cheek_outlines": ln[(np.abs(h[:, 2]) < FACE) & a & b].sum(),
                         "inside_either_cheek_outline": ln[a | b].sum(), "inside_pin_hole_radius": ln[rad < HOLE_R].sum(),
                         "in_slot_plane_below_the_cheek_edges": ln[(np.abs(h[:, 2]) < FACE) & ~(a | b)].sum()}
        else:
            a = pc.inside(cc.section(tri, 2, 0.0)[:, :, :2], h[:, :2])
            out[role] = {"total": ln.sum(), "inside_the_tongue_outline": ln[a].sum(), "inside_pin_hole_radius": ln[rad < HOLE_R].sum()}
            if a.any():   # beads beside the tongue: where, and how far their edge is from the tongue face (|w| = 1.2)
                wd = s["width"][k][a]
                out[role]["beside_the_tongue_detail"] = {
                    "print_z_mm": [float(s["z"][k][a].min()), float(s["z"][k][a].max())], "v": [h[a, 1].min(), h[a, 1].max()],
                    "w": [h[a, 2].min(), h[a, 2].max()], "radius_mm": [rad[a].min(), rad[a].max()],
                    "bead_edge_to_tongue_face_mm_min": float((np.abs(h[a, 2]) - wd / 2 - HALF_T).min()),
                    "by_feature": {str(f): float(ln[a & (s["fname"][k] == f)].sum()) for f in np.unique(s["fname"][k][a])}}
    return pc.rnd(out)


def run():
    s, ps, _ = pc.load_01b()
    stacks = {r: pc.Stack(s, s["role"] == r) for r in ("clevis", "tongue")}
    oa = np.zeros((len(s["e"]), 5))
    for r in ("clevis", "tongue"):
        oa += pc.over_air(s, stacks[r], (s["role"] == r) & ~np.isin(s["fname"], pc.SUPPORT + ("Brim",)))
    cad, _, _ = cad_checks()
    model = ~np.isin(s["fname"], pc.SUPPORT + ("Brim",))
    return {
        "project": "CT4_01B_process_reference.3mf",
        "gcode_header": {k: s["header"].get(k) for k in ("total layer number", "total filament length [mm]", "total filament weight [g]",
                                                         "model printing time", "total estimated time")},
        "method": {"raster_pixel_mm": PX, "centreline_sampling_mm": pc.STEP,
                   "over_air": "bead centreline with no model bead in the layer below at that point; split by what is beneath "
                               "(support interface one or two layers below, support base, nothing)",
                   "hinge_frame": "u chord toward trailing edge (= print Z - z_pin), v span outboard, w pin axis; origin on the pin axis at mid-knuckle"},
        "cad_checks": cad,
        "whole_plate_by_feature": {r: feat_table(s, s["role"] == r, oa) for r in ("clevis", "tongue")},
        "centreline_over_air_by_region_and_feature_mm": {
            "note": "every model bead of the plate; 'over nothing' = no model bead in the layer below and no support bead directly beneath "
                    "within two layers; 'over support' = interface or base bead beneath within two layers",
            "over_nothing": {r: by_region(s, oa, r, (s["role"] == r) & model, 4) for r in ("clevis", "tongue")},
            "over_support": {r: by_region(s, oa[:, 1:4].sum(1, keepdims=True), r, (s["role"] == r) & model, 0) for r in ("clevis", "tongue")}},
        "support_position_check_path_mm": support_position(s),
        "D1_omitted_thin_regions": thin_regions(s, stacks, {r: pc.Stack(s, s["role"] == r, caps=False) for r in ("clevis", "tongue")}),
        "D2_pin_hole_roofs": hole_roofs(s, stacks, oa),
        "D3_tongue_stop_flank": stop_flank(s, stacks, oa, ps),
        "D4_cheek_lower_edges": cheek_edges(s, stacks, oa),
    }


if __name__ == "__main__":
    import sys
    out = run()
    json.dump(out, open(sys.argv[1], "w"), indent=1)
