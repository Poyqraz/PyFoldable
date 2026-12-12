"""Rotor families on the source-derived blade: matched nonfolding parents and the solid-free screening of joints.

    ./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/family_study.py

Needs the private designs and polars (``source_build.py``, ``section_polars.py``). Writes the full table privately
(``outputs/private/source/families_source.json``) and ``families_source.json`` here with the station-level columns
left out and the rest rounded (the vendor's table is not rebuilt from it).

Scope of every aerodynamic number here: the **nonfolding printable parent** of each size (the source-derived blade,
its own sections, its own Reynolds and Mach numbers). A joint's thickened zone, gaps and hardware are not in it; the
built candidates get their own sections and their own speed in ``candidate.py``. Loads in this table are therefore
"parent-reference speed" loads, named as such.

Fixed before any outcome:
- sizes: the dimensional families of ``rotor_family`` (A, B, C, D from the shaft and from the hub edge) over
  ``rotor_family.HINGE_FRACTIONS``;
- comparison points: the thrust the 13-inch template reference gives at each (forward speed, speed) of the earlier
  study, kept as provisional comparison points (not an aircraft requirement), every rotor asked for that thrust at
  that forward speed; hover at the same thrusts, reported separately with its own metrics;
- joint stacks ``STACKS`` (pin, tongue, cheek; gaps as issued) and the arrangements ``VARIANTS`` (fold direction,
  pin place on the chord, lap radius); the joint's in-plane dimensions scale with the **local chord at the hinge**
  against the issued joint's chord (the source blade is narrower than the template, so scaling with the diameter
  would give a lap disc wider than the blade);
- the hinge couple from the blade's droop (centrifugal force times the outer blade's offset from the hinge plane) is
  charged to its two possible paths. A joint shares it or sends it to the stiffer path, which the hand rows cannot
  tell: the screen excludes a candidate only when **both** paths fail (the lower of the two), reports both, and ranks
  on the higher one as an objective of its own. Passing this screen is therefore necessary, not sufficient;
- the screen is **centrifugal only** (no thrust bending, no drag): the built candidates add the aerodynamic resultant;
- necessary conditions, not weights: a fold exists; the centrifugal moment seats the blade and its lever exceeds the pin friction
  lever; the thickened section stays at or below 25 % (beyond it the section polars are not attached-flow data);
  cheeks and tongue at least three and five extrusion widths of the declared 0.4 mm nozzle; hand stresses at the
  parent-reference speed within the exploratory allowables with the design's safety factor; each blade part fits
  the declared bed with a brim margin.
No speed here is an approved operating speed. Physical qualification is false.
"""
import json
import math
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402
from pyfoldable.prototype import aero, clevis, rotor_family as rf, source_blade as sb  # noqa: E402
from pyfoldable.prototype.design import MATERIALS, STEEL  # noqa: E402

J_RANGE, GRID = (0.20, 0.55), 71          # the attached-flow window of this fixed-pitch blade is narrow: a fine grid inside it
SCREEN_AT = (8.0, 6000.0)
# pin diameter, tongue, cheek [mm]. "ct4" is the issued stack; the others trade knuckle thickness (surface) against
# bearing area with a larger pin, or add bearing area at the issued thickness. Gaps and clearances as issued.
STACKS = {"ct4": (5.0, 2.4, 1.8), "p6-t20-c14": (6.0, 2.0, 1.4), "p6-t20-c18": (6.0, 2.0, 1.8), "p6-t24-c18": (6.0, 2.4, 1.8),
          "p6-t20-c22": (6.0, 2.0, 2.2), "p6-t30-c18": (6.0, 3.0, 1.8), "p8-t20-c12": (8.0, 2.0, 1.2), "p8-t20-c14": (8.0, 2.0, 1.4),
          "p8-t20-c18": (8.0, 2.0, 1.8), "p8-t24-c14": (8.0, 2.4, 1.4)}
NOZZLE_MM, BRIM_MM = 0.4, 5.0
THICKNESS_LIMIT = 0.25
CT4_CHORD_MM = 30.3784              # the template's chord at the issued joint's hinge radius (99 mm): the in-plane reference
# Fold direction, the pin's place on the chord (x/c) and the lap radius over the chord. The outer blade of the source
# geometry is swept back: its centre of mass sits near 0.46 c of the hinge section, where the issued pin is (0.45 c).
# The centrifugal force seats the blade on its stop only when the pin is on the far side of that line from the fold:
# aft of it for a forward fold, forward of it for a backward one. Either way the pin moves away from the fold-side
# edge, which costs fold travel (180 deg - 2 asin(edge distance / wall radius)), and a larger lap radius buys it back.
# "fwd45-r61" is the issued arrangement (kept to show that it unseats on this blade); the lap disc may not exceed
# 1.5 chords across (``clevis.study_row``).
VARIANTS = {"fwd45-r61": (1, 0.45, 0.609), **{f"fwd{round(100 * x)}-r{round(100 * r)}": (1, x, r) for x in (0.50, 0.55, 0.60) for r in (0.61, 0.68, 0.73)},
            **{f"back{round(100 * x)}-r{round(100 * r)}": (-1, x, r) for x in (0.35, 0.40) for r in (0.68, 0.73)}}
_IN_PLANE = ("root_length_mm", "tab_radius_mm", "tail_reach_mm", "zone_in_mm", "zone_out_mm")


def joint(ct4, d, dims, stack: str, variant: str = "fwd55-r68") -> clevis.ClevisSpec:
    """The issued joint at this blade's hinge: in-plane dimensions scaled with the local chord, the stack's pin,
    tongue and cheek, the variant's fold direction, pin place and lap radius; the tab keeps 3 scaled mm of material
    around the hole."""
    pin, tongue, cheek = STACKS[stack]
    c = d.section(dims.hinge_radius_mm)[0]
    k = c / CT4_CHORD_MM
    sign, x_pin, rho = VARIANTS[variant]
    free = "" if dims.family in "AB" else f"-L{dims.outer_span_mm:.0f}"
    s = replace(ct4, name=f"S{dims.family}-h{dims.hinge_radius_mm:.0f}{free}-{stack}-{variant}", hinge_radius_mm=dims.hinge_radius_mm,
                fold=sign, pin_x_mm=(x_pin - 0.25) * c, lap_radius_mm=rho * c, pin_diameter_mm=pin, tongue_mm=tongue, cheek_mm=cheek,
                axis="blade_normal",       # the source blade's mid-surface droops 2 to 4 deg along the span at the hinge
                **{key: getattr(ct4, key) * k for key in _IN_PLANE})
    return replace(s, tab_radius_mm=max(s.tab_radius_mm, 0.5 * s.hole_diameter_mm + 3.0 * k))


NO_POLARS = "bu rotor boyu için polar seti üretilmedi (kapsam dışı; hesaplanmadı)"


def point(d, polars, rpm, speed):
    D = d.planform.diameter_mm / 1000.0
    J = speed / (rpm / 60.0 * D)
    r = aero.run_point(d, polars, rpm, J)
    if not aero.usable(r):
        return {"status": "not covered", "reason": (r.get("reason") or "a converged annulus state lies outside the polar data")[:160]}
    return {"status": "ok", **{k: r[k] for k in ("rpm", "J", "thrust_n", "torque_nm", "power_w", "eta", "reynolds_query", "mach_query")},
            "tip_speed_m_s": rpm * 2 * math.pi / 60.0 * D / 2.0}


def hover(d, polars, thrust, rpm0):
    """Static thrust: the speed that gives ``thrust`` (T ∝ n², corrected over a few steps), fail-closed."""
    rpm = rpm0
    for _ in range(8):
        r = aero.run_point(d, polars, rpm, 0.0)
        if not aero.usable(r) or not r["thrust_n"] > 0:
            return {"status": "not covered", "reason": (r.get("reason") or "outside the polar data")[:160], "rpm_tried": rpm}
        if abs(r["thrust_n"] - thrust) <= 1e-3 * thrust:
            D = d.planform.diameter_mm / 1000.0
            return {"status": "ok", "rpm": rpm, "thrust_n": r["thrust_n"], "power_w": r["power_w"], "torque_nm": r["torque_nm"],
                    "figure_of_merit": r["figure_of_merit"], "disk_loading_n_m2": r["thrust_n"] / (math.pi * D * D / 4.0),
                    "thrust_per_power_n_per_w": r["thrust_n"] / r["power_w"], "tip_speed_m_s": rpm * math.pi / 60.0 * D,
                    "reynolds_query": r["reynolds_query"], "mach_query": r["mach_query"]}
        rpm *= math.sqrt(thrust / r["thrust_n"])
    return {"status": "not covered", "reason": "no convergence on the thrust in 8 steps", "rpm_tried": rpm}


def screen(d, spec, dims, rpm):
    row = rf.screen(d, spec, dims, rpm)
    if "travel_deg" not in row:
        return row
    pin, tongue, cheek = spec.pin_diameter_mm, spec.tongue_mm, spec.cheek_mm
    mat, sf = MATERIALS[d.print_model.material], d.operating.safety_factor
    reasons = [r for r in row["reasons"] if "kalınlık oranı" not in r and "tablanın köşegeninden" not in r]
    if row["max_thickness_ratio"] > THICKNESS_LIMIT:
        reasons.append(f"mafsal bölgesinde kalınlık oranı sınırın (%{100 * THICKNESS_LIMIT:.0f}) üstünde: kesit polarları geçerli değil")      # the ratio itself is private
    if cheek < 3 * NOZZLE_MM - 1e-9 or tongue < 5 * NOZZLE_MM - 1e-9:
        reasons.append("yanak < 3 veya dil < 5 ekstrüzyon genişliği (0,4 mm nozul)")
    bed = d.print_model.bed_mm[0]
    longest = max(row["inner_part_length_mm"], row["outer_part_length_mm"])
    fit = "eksen" if longest + 2 * BRIM_MM <= bed else "köşegen" if longest + 2 * BRIM_MM <= bed * math.sqrt(2.0) - 30.0 else None
    if fit is None:
        reasons.append("kanat parçası etekle birlikte tablaya sığmıyor (köşegen dahil)")      # no length: a part's extent gives the chord at the hinge back
    row["print_fit"] = fit
    row["seating_ratio"] = row["seating_lever_mm"] / row["friction_lever_mm"]
    if rpm is not None and "cf_force_n" in row:
        P = row["cf_force_n"]
        # the couple the hinge must carry about the chord and span axes: the outer blade's centre of mass does not lie in
        # the hinge plane (the source blade's mid-surface droops along the span), so the centrifugal force has a lever to it.
        # Two paths, each charged in full as in ``clevis.strength``: through the pin (a force pair on the cheek holes) or by
        # face contact (the tongue tilts and bends a cheek from its root). Which one a joint takes is a contact question.
        fr = clevis.frame(d, spec)
        sm = clevis.strip_mass(d, spec.hinge_radius_mm, d.planform.tip_radius_mm)
        cf = clevis.centrifugal_moment(sm["S"], sm["Jzx"], sm["Jzy"], fr["P"], fr["n"], rpm)
        Mv = cf["moment_nmm"] - cf["about_axis_nmm"] * fr["n"]
        C = float(np.linalg.norm(Mv))
        scale_of, _ = clevis.zone_scale(d, spec, fr)
        r0, r1, mean_t = clevis._cheek_span(d, spec, fr, scale_of, -spec.wall_radius_mm)
        Rt, lever = spec.lap_radius_mm, spec.lap_radius_mm + 0.5 * spec.tail_reach_mm
        face = C / (Rt + lever)
        cheek_root = P / (2.0 * (r1 - r0) * mean_t) + 6.0 * face * (Rt + spec.wall_radius_mm) / ((r1 - r0) * mean_t ** 2)
        pair = C / (tongue + 2.0 * spec.axial_gap_mm + cheek)
        pin_path = sf * (row["bearing_cheeks_mpa"] + pair / (pin * cheek)) / mat["bearing_mpa"]
        face_path = sf * cheek_root / mat["tensile_xy_mpa"]
        # the pin rows with the couple, as ``clevis.strength`` charges it to the pin path (C/2 on the bending moment)
        row["pin_bending_mpa"] = 32.0 * ((P / 2.0) * (cheek / 2.0 + spec.axial_gap_mm + tongue / 4.0) + C / 2.0) / (math.pi * pin ** 3)
        row.update(hinge_couple_nmm=C, couple_pin_path_utilisation=pin_path, couple_face_path_utilisation=face_path,
                   couple_path_upper_utilisation=max(pin_path, face_path), cheek_root_mean_thickness_mm=mean_t)
        util = {"couple_path_lower": min(pin_path, face_path),"bearing_tongue": sf * row["bearing_tongue_mpa"] / mat["bearing_mpa"], "bearing_cheeks": sf * row["bearing_cheeks_mpa"] / mat["bearing_mpa"],
                "pin_bending_steel": sf * row["pin_bending_mpa"] / STEEL["bending_mpa"], "pin_bending_printed": sf * row["pin_bending_mpa"] / mat["tensile_z_mpa"],
                "tab_net": sf * P / (2.0 * (spec.tab_radius_mm - 0.5 * spec.hole_diameter_mm) * tongue) / mat["tensile_xy_mpa"],
                "tab_shear_out": sf * P / (2.0 * (spec.tab_radius_mm - 0.5 * spec.hole_diameter_mm) * tongue) / mat["shear_mpa"]}
        row["utilisation_parent_speed"] = util
        printed = {k: v for k, v in util.items() if k != "pin_bending_steel"}
        metal = {k: v for k, v in util.items() if k != "pin_bending_printed"}
        row["governing_metal_pin"] = max(metal, key=metal.get)
        row["max_utilisation_metal_pin"] = max(metal.values())
        row["max_utilisation_printed_pin"] = max(printed.values())
        if row["max_utilisation_metal_pin"] > 1.0:
            reasons.append(f"el hesabı kullanım oranı {row['max_utilisation_metal_pin']:.2f} > 1 ({row['governing_metal_pin']}, metal pim, SF {sf:g})")
    row["reasons"] = reasons
    return row


PUBLIC = {"candidate": None, "family": None, "length_origin": None, "stack": None, "variant": None, "fold": None, "pin_chord_fraction": 2,
          "lap_radius_over_chord": 2, "seating_ratio": 2, "diameter_mm": 1, "hinge_radius_mm": 1, "hinge_fraction": 2,
          "outer_span_mm": 1, "scale": 3, "rpm": 0, "travel_deg": 0, "seating_lever_mm": 1, "friction_lever_mm": 2, "outer_mass_g": 1,
          "cf_force_n": 0, "knuckle_thickness_mm": 2, "thickness_order": None,
          "pin_diameter_mm": 1, "max_utilisation_metal_pin": 2, "max_utilisation_printed_pin": 2, "governing_metal_pin": None,
          "hinge_couple_nmm": 0, "couple_pin_path_utilisation": 2, "couple_face_path_utilisation": 2, "couple_path_upper_utilisation": 2,
          "print_fit": None, "equal_thrust_power_w": 1, "equal_thrust_torque_nm": 3, "reasons": None, "reasons_load": None,
          "nondominated": None, "identity": None}
# not in the public table since 2026-12-08: the folded length is twice hinge radius plus wall radius and a part's length ends on the lap
# radius, both published fractions of the chord at the hinge; rounding one row does not hide what three thousand rows give
WITHHELD = ("inner_part_length_mm", "outer_part_length_mm", "folded_length_mm", "folded_width_mm", "folded_length_fraction",
            # beside the published knuckle thickness the thickness ratio is the chord and the deviation each side is the source blade's own
            # thickness at the pin; the thickened span scales with the chord. ``thickness_order`` keeps what the tables sort on
            "max_thickness_ratio", "smooth_deviation_mm", "affected_span_fraction")


def thickness_order(candidates):
    """``thickness_order`` of every row that has a thickness ratio: its place among the rows of its rotor size, thinnest first (ties by
    the metal-pin utilisation, both at the two decimals the public table used to carry). An order gives no ratio back."""
    for D in {round(c["diameter_mm"], 1) for c in candidates}:
        group = sorted((c for c in candidates if round(c["diameter_mm"], 1) == D and c.get("max_thickness_ratio") is not None),
                       key=lambda c: (round(c["max_thickness_ratio"], 2), round(c.get("max_utilisation_metal_pin", float("inf")), 2)))
        for i, c in enumerate(group):
            c["thickness_order"] = i


def public(row):
    out = {}
    for k, nd in PUBLIC.items():
        if k in row:
            v = row[k]
            out[k] = round(v, nd) if nd is not None and isinstance(v, (int, float)) and not isinstance(v, bool) else v
    return out


_CTX = {}


def _screen_job(job):
    family, origin, dims, stack, variant = job
    d, rows = _CTX["by_radius"][round(dims.tip_radius_mm, 6)]
    eq = rows[_CTX["k_screen"]]
    spec = joint(_CTX["ct4"], d, dims, stack, variant)
    row = screen(d, spec, dims, eq["rpm"] if eq["status"] == "ok" else None)
    if eq["status"] != "ok":
        row["reasons_load"] = [eq.get("reason") or rf.NO_SPEED]
    sign, x_pin, rho = VARIANTS[variant]
    row.update(stack=stack, variant=variant, fold="fwd" if sign > 0 else "back", pin_chord_fraction=x_pin, lap_radius_over_chord=rho, name_origin=origin)
    if eq["status"] == "ok":
        row.update(equal_thrust_power_w=eq["power_w"], equal_thrust_torque_nm=eq["torque_nm"])
    if "folded" in row:
        row.update(folded_length_mm=row["folded"]["length_mm"], folded_width_mm=row["folded"]["width_mm"],
                   folded_length_fraction=row["folded"]["length_mm"] / dims.diameter_mm)
    return row


def main():
    src = cm.source()
    geo = src[0]
    tip = sb.source_tip_m(geo)
    ct4 = cm.ct4_spec()
    store = json.loads(cm.POLARS.read_text(encoding="utf-8"))
    families = sb.families_from_store(store)
    fractions = cm.anchor_fractions(geo)
    with_polars = {round(g.tip_radius_mm, 3) for g in cm.polar_sizes()}
    template = json.loads((cm.P13 / "full_rotor_20261202/families.json").read_text(encoding="utf-8"))
    targets = [{"speed_m_s": t["speed_m_s"], "reference_rpm": t["reference_rpm"], "thrust_n": t["thrust_n"],
                "template_power_w": t["power_w"], "template_torque_nm": t["torque_nm"]} for t in template["targets"]]
    k_screen = next(i for i, t in enumerate(targets) if (t["speed_m_s"], t["reference_rpm"]) == SCREEN_AT)

    # ---- the reconstruction as it is (no print change), at its own size: what the printable edge costs
    asis = cm.aero_view(cm.load_private("src-asis"))
    asis_polars = sb.schedule(asis, cm.baseline_anchors(asis, geo, aero=True), families, "src-asis")
    asis_rows = []
    for t in targets:
        r = aero.rpm_for_thrust(asis, asis_polars, t["thrust_n"], t["speed_m_s"], j_range=J_RANGE, grid=GRID, tol_n=1e-4)
        if r["status"] == "ok":
            full = point(asis, asis_polars, r["rpm"], t["speed_m_s"])
            r = {**{k: r[k] for k in ("status", "rpm", "J", "power_w", "eta")}, **{k: full[k] for k in ("torque_nm", "tip_speed_m_s", "reynolds_query", "mach_query")}}
        asis_rows.append({"speed_m_s": t["speed_m_s"], "thrust_n": t["thrust_n"], **r, "hover": hover(asis, asis_polars, t["thrust_n"], t["reference_rpm"])})
    print("as-is 13 in  " + "  ".join("n/c" if r["status"] != "ok" else f"{r['rpm']:.0f}rpm {r['power_w']:.0f}W {r['torque_nm']:.3f}Nm" for r in asis_rows), flush=True)

    grids = {("A", None): rf.search_grid("A"), ("B", None): rf.search_grid("B"), ("C", None): rf.search_grid("C"),
             ("D", "shaft"): rf.search_grid("D", "shaft"), ("D", "hub_edge"): rf.search_grid("D", "hub_edge")}
    parents, by_radius = [], {}
    for dims in sorted({round(g.tip_radius_mm, 6): g for gs in grids.values() for g in gs}.values(), key=lambda g: g.tip_radius_mm):
        d = cm.parent(dims, src=src)
        rows, hov = [], []
        if round(dims.tip_radius_mm, 3) not in with_polars:
            rows = [{"reference_rpm": t["reference_rpm"], "speed_m_s": t["speed_m_s"], "status": "not covered", "reason": NO_POLARS} for t in targets]
            by_radius[round(dims.tip_radius_mm, 6)] = (d, rows)
            parents.append({"tip_radius_mm": dims.tip_radius_mm, "diameter_mm": dims.diameter_mm, "scale": dims.scale, "name": d.name,
                            "design_sha256": d.identity, "equal_thrust": rows, "hover": [], "polar_set": False})
            print(f"R {dims.tip_radius_mm:7.1f}  no polar set", flush=True)
            continue
        da = cm.aero_view(d)
        polars = sb.schedule(da, cm.baseline_anchors(d, geo, aero=True), families, f"{d.name}:baseline")
        for t in targets:
            r = aero.rpm_for_thrust(da, polars, t["thrust_n"], t["speed_m_s"], j_range=J_RANGE, grid=GRID, tol_n=1e-4)
            if r["status"] == "ok":
                full = point(da, polars, r["rpm"], t["speed_m_s"])
                # no ratio to the template study is formed: that rotor was solved on its full station span, this one from
                # the root cutout outward, so the two are not the same model
                r = {**r, "torque_nm": full["torque_nm"], "tip_speed_m_s": full["tip_speed_m_s"], "reynolds_query": full["reynolds_query"],
                     "mach_query": full["mach_query"]}
            rows.append({"reference_rpm": t["reference_rpm"], **r})
            guess = r["rpm"] if r["status"] == "ok" else t["reference_rpm"] / dims.scale
            hov.append({"thrust_n": t["thrust_n"], **hover(da, polars, t["thrust_n"], guess)})
        mass = clevis.strip_mass(d, d.planform.stations[0][0], dims.tip_radius_mm)
        by_radius[round(dims.tip_radius_mm, 6)] = (d, rows)
        parents.append({"tip_radius_mm": dims.tip_radius_mm, "diameter_mm": dims.diameter_mm, "scale": dims.scale, "name": d.name,
                        "design_sha256": d.identity, "blade_mass_strip_g": mass["mass_kg"] * 1000.0, "polar_set": True,
                        "equal_thrust": rows, "hover": hov})
        print(f"R {dims.tip_radius_mm:7.1f}  " + "  ".join("n/c" if r["status"] != "ok" else f"{r['rpm']:.0f}rpm {r['power_w']:.0f}W {r['torque_nm']:.3f}Nm"
                                                         for r in rows), flush=True)

    jobs = []
    for (family, origin), dims_list in grids.items():
        for dims in dims_list:
            covered = round(dims.tip_radius_mm, 3) in with_polars
            for stack in (STACKS if covered else ("ct4",)):          # a size without a polar set: one row, for its dimensions and fit
                for variant in (VARIANTS if covered else ("fwd55-r68",)):
                    jobs.append((family, origin, dims, stack, variant))
    _CTX.update(by_radius=by_radius, ct4=ct4, k_screen=k_screen)
    with Pool(20) as pool:
        candidates = pool.map(_screen_job, jobs, chunksize=8)

    # ---- nondominated among the candidates inside every bound, per rotor size: nothing is weighted
    keys = ("max_thickness_ratio", "max_utilisation_metal_pin", "couple_path_upper_utilisation", "folded_length_fraction", "unseating_ratio")
    for c in candidates:
        if "seating_ratio" in c:
            c["unseating_ratio"] = 1.0 / c["seating_ratio"] if c["seating_ratio"] > 0 else float("inf")
    ok = [c for c in candidates if not c["reasons"] and not c.get("reasons_load")]
    for c in candidates:
        c["nondominated"] = None
    for R in {round(c["tip_radius_mm"], 3) for c in ok}:
        group = [c for c in ok if round(c["tip_radius_mm"], 3) == R]
        for c in group:
            c["nondominated"] = not any(all(o[k] <= c[k] + 1e-12 for k in keys) and any(o[k] < c[k] - 1e-12 for k in keys) for o in group)
    thickness_order(candidates)

    doc = {"schema": "pyfoldable.prototype.rotor_family_source_study/1", "physical_qualification": False,
           "scope": "nonfolding printable parent of each size (source-derived blade); joints screened from sections and laws at the "
                    "parent's equal-thrust speed, centrifugal load only. No aerodynamic number here is a solution of a folding rotor.",
           "screen_meaning": "necessary conditions from sections and hand rows. A candidate without reasons has passed this screen; it is "
                             "not thereby feasible: thrust bending is not in it, the hinge couple is admitted on the lower of its two "
                             "paths, and no contact solution exists at this level",
           "aero_span_r_over_R": [cm.AERO_ROOT, sb.OUTER_FRACTION],
           "aero_root_cutout": "the strip model starts at the given r/R: inboard of it the source sections work outside the attached-flow "
                               "polars (stalled or at negative angles) and are left out, with no thrust and no torque",
           "evidence": "strip-theory BEM on 2-D XFOIL polars of the reconstructed sections at their own Reynolds and Mach numbers; "
                       "strip mass; hand stresses with exploratory allowables",
           "source_sha256": geo.source_sha256, "polars": {"file_sha256": cm.sha(cm.POLARS), "settings": store["settings"],
                                                         "anchors_r_over_R": [round(x, 4) for x in fractions],
                                                         "families": len(store["families"]),
                                                         "complete_cells": sum(f["complete_cells"] for f in store["families"].values()),
                                                         "planned_cells": sum(f["planned_cells"] for f in store["families"].values())},
           "ranges": {"hinge_fractions": list(rf.HINGE_FRACTIONS), "stacks_pin_tongue_cheek_mm": STACKS, "j_range": list(J_RANGE), "grid": GRID,
                      "variants_fold_pin_fraction_lap_over_chord": VARIANTS, "in_plane_scale": "local chord at the hinge / 30.3784 mm",
                      "screen_at": list(SCREEN_AT), "pin_friction": rf.PIN_FRICTION, "thickness_limit": THICKNESS_LIMIT,
                      "nozzle_mm": NOZZLE_MM, "brim_mm": BRIM_MM, "nondominated_on": list(keys)},
           "targets": targets, "source_as_is_13in": asis_rows, "parents": parents, "candidates": candidates}
    (cm.PRIVATE / "families_source.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    pub = {**doc, "candidates": [public(c) for c in candidates],
           "note": "station-level columns (chord, twist, thickness at the hinge) are left out and values are rounded: the full table is private",
           "withheld": {"keys": [f"candidates[].{k}" for k in WITHHELD] + ["the part length inside a print-fit reason", "the thickness ratio inside a reason"],
                        "reason": "folded size and part lengths give the source blade's chord at the hinge back (folded length = twice hinge radius plus wall "
                                  "radius; lap and wall radius are published fractions of the chord); beside the published knuckle thickness the thickness "
                                  "ratio is the chord and the deviation each side is the blade's own thickness. `nondominated` was formed with the folded "
                                  "length and the thickness ratio as before; `thickness_order` is the row's place by thickness ratio within its rotor size",
                        "full_record": "families_source.json in the owner's private engineering package (not committed)"}}
    (cm.HERE / "families_source.json").write_text(json.dumps(pub, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    kept = [c for c in candidates if not c["reasons"] and not c.get("reasons_load")]
    print("candidates", len(candidates), "inside every bound", len(kept), "nondominated", sum(bool(c["nondominated"]) for c in candidates))
    why = {}
    for c in candidates:
        for r in c["reasons"] + c.get("reasons_load", []):
            why[r.split(" (")[0].split(":")[0][:50]] = why.get(r.split(" (")[0].split(":")[0][:50], 0) + 1
    print(json.dumps(why, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
