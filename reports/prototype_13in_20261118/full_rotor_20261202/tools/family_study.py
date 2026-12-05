"""Four dimensional families of the folding rotor: baselines, matched nonfolding references, equal-thrust speeds and
the solid-free screening of every candidate.

    ./venv/bin/python reports/prototype_13in_20261118/full_rotor_20261202/tools/family_study.py [path/to/source.PE0]

Writes ``families.json`` beside this folder. Everything in it comes from the project template (public) and the
stored polar record. When the owner's PE0 file is given, the genuine source is parsed with the current importer and
only ratios against the project blade are written (``source_summary``); the vendor table and anything that would
reproduce it stay out of the repository.

Ranges and conditions are fixed here, before any outcome:
- hinge fractions ``rotor_family.HINGE_FRACTIONS`` for every family; joint variants ``rotor_family.HARDWARE``;
- thrust and forward speed of the comparison: what the 13-inch reference blade gives at ``CONDITIONS`` (what-if
  speeds of the earlier study), so every larger rotor is asked for the same thrust at the same forward speed;
- equal-thrust search over advance ratios ``J_RANGE``; a rotor with no usable bracket is "not covered".
No speed here is an approved operating speed. Physical qualification is false.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

from pyfoldable.core.apc_pe0 import parse_apc_pe0
from pyfoldable.prototype import aero, clevis, rotor_family as rf

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parents[1]
P13 = ROOT / "reports/prototype_13in_20261118"
CONDITIONS = ((4.0, 3000.0), (6.0, 4000.0), (8.0, 5000.0), (8.0, 6000.0), (10.0, 6000.0))   # (V m/s, reference RPM)
SCREEN_AT = (8.0, 6000.0)                                   # the condition whose equal-thrust speed loads the joints
J_RANGE = (0.10, 0.90)
GRID = 33

ct4 = clevis.ClevisSpec(**json.loads((P13 / "CT4_clevis_specimen/spec.json").read_text(encoding="utf-8"))["clevis"])
record = json.loads((P13 / "aero/polars_printable_section.json").read_text(encoding="utf-8"))
aero.check_record(ROOT, record)
ref = clevis.reference_design(ROOT)
ref_polars = aero.schedule(ref, aero.families_from_record(ref, record))


def point(d, polars, rpm, speed):
    D = d.planform.diameter_mm / 1000.0
    r = aero.run_point(d, polars, rpm, speed / (rpm / 60.0 * D))
    if not aero.usable(r):
        return {"status": "not covered", "reason": r.get("reason") or "a converged annulus state lies outside the polar data"}
    return {"status": "ok", **{k: r[k] for k in ("rpm", "J", "thrust_n", "torque_nm", "power_w", "eta", "reynolds_query", "mach_query")},
            "tip_speed_m_s": rpm * 2 * math.pi / 60.0 * D / 2.0, "elements": r["elements"]}


# ---- 1. baselines: the stored CT4 numbers from the current code
stored = json.loads((P13 / "ct4_test_readiness_20261127/aero/rotor_comparison.json").read_text(encoding="utf-8"))
old = {(r["design"], r["bounds"], r["rpm"], r["J"]): r for r in stored["rows"]}
base_rows = []
for rpm, J in ((6000.0, 0.2), (6000.0, 0.4), (7000.0, 0.3)):
    now = aero.run_point(ref, ref_polars, rpm, J)
    was = old[("reference", "error", rpm, J)]
    base_rows.append({"rpm": rpm, "J": J, "thrust_n": now.get("thrust_n"), "power_w": now.get("power_w"), "stored_thrust_n": was["thrust_n"],
                      "stored_power_w": was["power_w"], "thrust_difference": now["thrust_n"] / was["thrust_n"] - 1.0,
                      "power_difference": now["power_w"] / was["power_w"] - 1.0})
a99 = rf.dimensions("A", hub_radius_mm=ref.hub_radius_mm, hinge_radius_mm=ct4.hinge_radius_mm)
issued = json.loads((P13 / "CT4_clevis_specimen/predictions.json").read_text(encoding="utf-8"))
strip = rf.screen(rf.parent_design(ROOT, a99), rf.joint_spec(ct4, a99, "ct4"), a99, 6000.0)
baseline = {
    "joint_identity_reproduced": clevis.identity(rf.parent_design(ROOT, a99), ct4) == issued["joint_sha256"],
    "issued_joint_sha256": issued["joint_sha256"],
    "reference_bem_against_stored": base_rows,
    "bem_note": "the stored comparison used the route's five-anchor schedule with regenerated zone-end families; this run uses the stored "
                "five-anchor record only. Differences are the schedule's, not a changed blade.",
    "centrifugal_force_6000": {"issued_solids_n": issued["reference_case"]["cf_force_n"], "strip_n": strip["cf_force_n"],
                               "outer_mass_solids_g": issued["reference_case"]["outer_blade_mass_g"], "outer_mass_strip_g": strip["outer_mass_g"],
                               "note": "a strip value has no knuckle, stop tail or thickened zone: it is a screening number; a changed "
                                       "assumption, not a numerical mismatch. Retained candidates are rebuilt as solids."}}

# ---- 2. matched nonfolding references at common thrust and forward speed
targets = []
for speed, rpm in CONDITIONS:
    r = point(ref, ref_polars, rpm, speed)
    targets.append({"speed_m_s": speed, "reference_rpm": rpm, **{k: v for k, v in r.items() if k != "elements"}})
grids = {("A", None): rf.search_grid("A"), ("B", None): rf.search_grid("B"), ("C", None): rf.search_grid("C"),
         ("D", "shaft"): rf.search_grid("D", "shaft"), ("D", "hub_edge"): rf.search_grid("D", "hub_edge")}
parents, by_radius = [], {}
for dims in sorted({round(g.tip_radius_mm, 6): g for gs in grids.values() for g in gs}.values(), key=lambda g: g.tip_radius_mm):
    d = rf.parent_design(ROOT, dims)
    polars = rf.similar_polars(d, ref, record)
    rows = []
    for t in targets:
        if t["status"] != "ok":
            rows.append({"speed_m_s": t["speed_m_s"], "status": "not covered", "reason": "the reference point itself is not covered"})
            continue
        r = aero.rpm_for_thrust(d, polars, t["thrust_n"], t["speed_m_s"], j_range=J_RANGE, grid=GRID, tol_n=1e-4)
        if r["status"] == "ok":
            full = point(d, polars, r["rpm"], t["speed_m_s"])
            r = {**r, "torque_nm": r["power_w"] / (r["rpm"] * 2 * math.pi / 60.0), "tip_speed_m_s": full.get("tip_speed_m_s"),
                 "reynolds_query": full.get("reynolds_query"), "mach_query": full.get("mach_query"),
                 "power_ratio_to_13in": r["power_w"] / t["power_w"], "rpm_ratio_to_13in": r["rpm"] / t["reference_rpm"]}
        rows.append({"reference_rpm": t["reference_rpm"], **r})
    by_radius[round(dims.tip_radius_mm, 6)] = (d, polars, rows)
    parents.append({"tip_radius_mm": dims.tip_radius_mm, "diameter_mm": dims.diameter_mm, "scale": dims.scale, "name": d.name,
                    "blade_mass_strip_g": clevis.strip_mass(d, d.planform.stations[0][0], dims.tip_radius_mm)["mass_kg"] * 1000.0,
                    "equal_thrust": rows})
    print(f"R {dims.tip_radius_mm:7.1f}  " + "  ".join("n/c" if r["status"] != "ok" else f"{r['rpm']:.0f} rpm {r['power_w']:.1f} W" for r in rows), flush=True)

# ---- 3. every candidate, at the speed that gives the screening condition's thrust with its own rotor
k_screen = CONDITIONS.index(SCREEN_AT)
candidates = []
for (family, origin), dims_list in grids.items():
    for dims in dims_list:
        d, polars, rows = by_radius[round(dims.tip_radius_mm, 6)]
        eq = rows[k_screen]
        for hardware in rf.HARDWARE:
            spec = rf.joint_spec(ct4, dims, hardware)
            if eq["status"] != "ok":
                row = rf.screen(d, spec, dims, None)           # no speed, no load: never a zero
            else:
                row = rf.screen(d, spec, dims, eq["rpm"])
                row.update(equal_thrust_power_w=eq["power_w"], equal_thrust_torque_nm=eq["torque_nm"], power_ratio_to_13in=eq["power_ratio_to_13in"])
            # a second basis that needs no polar: the reference's tip speed and advance ratio (RPM / scale at the same
            # forward speed; thrust then grows with the scale squared). Loads only; aero coverage is stated separately.
            tip = rf.screen(d, spec, dims, SCREEN_AT[1] / dims.scale)
            sim = point(d, polars, SCREEN_AT[1] / dims.scale, SCREEN_AT[0])
            row["tip_speed_matched"] = {"rpm": SCREEN_AT[1] / dims.scale, "aero_status": sim["status"],
                                        **({} if sim["status"] != "ok" else {k: sim[k] for k in ("thrust_n", "power_w", "torque_nm", "reynolds_query")}),
                                        **{k: tip[k] for k in ("cf_force_n", "seating_lever_mm", "bearing_tongue_mpa", "bearing_cheeks_mpa", "pin_bending_mpa",
                                                               "printed_pin_bending_ratio", "steel_pin_bending_ratio") if k in tip}}
            row["name_origin"] = origin
            candidates.append(row)

# ---- 4. the genuine source against the project blade (ratios only)
source = None
if len(sys.argv) > 1:
    raw = Path(sys.argv[1]).read_bytes()
    geo = parse_apc_pe0(raw, source_url="owner upload (local file)", expected_sha256=hashlib.sha256(raw).hexdigest())
    R = 0.5 * 13.0 * 0.0254
    t13, chord_ratios = [], []
    for x in rf.HINGE_FRACTIONS:
        s = min(geo.stations, key=lambda s: abs(s.station_m - x * R))
        chord_ref, _ = ref.section(s.station_m * 1000.0)
        chord_ratios.append(s.chord_m * 1000.0 / chord_ref)
        t13.append(ct4.thickness_mm / (s.thickness_ratio * s.chord_m * 1000.0))
    band = lambda v, k=1.0: [round(min(v) * k, 1), round(max(v) * k, 1)]          # noqa: E731
    # bands over the seven hinge fractions on purpose: enough for the design argument, not enough to rebuild the vendor's table
    source = {"sha256": geo.source_sha256, "version": geo.version, "simulation_date": str(geo.simulation_date), "stations": len(geo.stations),
              "airfoil_declarations": sorted({t.airfoil_id for t in geo.airfoil_transitions}),
              "importer": "pyfoldable.core.apc_pe0.parse_apc_pe0 (current tree)",
              "over_hinge_fractions": {"hinge_fractions": [rf.HINGE_FRACTIONS[0], rf.HINGE_FRACTIONS[-1]],
                                       "thickness_ratio_source": round(sum(s.thickness_ratio for s in geo.stations if 0.5 * R <= s.station_m <= 0.8 * R)
                                                                       / sum(1 for s in geo.stations if 0.5 * R <= s.station_m <= 0.8 * R), 2),
                                       "thickness_ratio_project": 0.12,       # NACA2412 template
                                       "knuckle_over_source_thickness_13in": band(t13), "knuckle_over_source_thickness_26in": band(t13, 0.5),
                                       "chord_ratio_source_to_project": [round(min(chord_ratios), 2), round(max(chord_ratios), 2)]},
              "note": "bands against the project blade only; the station table is the vendor's and is not reproduced here. The source "
                      "declares E63 and APC12 sections with thickness scaling; no coordinate set of either is in the repository, so the "
                      "source blade is not reconstructed as a solid and no polar is computed for it."}

doc = {"schema": "pyfoldable.prototype.rotor_family_study/1", "physical_qualification": False, "evidence": "numerical screening: strip theory BEM "
       "on 2-D XFOIL polars of similar sections, strip mass properties, hand stresses; exploratory material values; what-if speeds",
       "ranges": {"hinge_fractions": list(rf.HINGE_FRACTIONS), "hardware": list(rf.HARDWARE), "conditions_v_m_s_reference_rpm": [list(c) for c in CONDITIONS],
                  "screen_at": list(SCREEN_AT), "j_range": list(J_RANGE), "grid": GRID, "pin_friction": rf.PIN_FRICTION,
                  "exclusions": ["no fold (lap disc inside the edge distance)", "centrifugal moment unseats the blade", "seating lever below the pin "
                                 "friction lever", "thickness ratio above 25 % in the joint zone", "a blade part longer than the bed diagonal", "not a "
                                 "valid joint in the blade (clevis.validate)"]},
       "baseline": baseline, "targets": targets, "parents": parents, "candidates": candidates, "source_summary": source}
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "families.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
kept = [c for c in candidates if not c["reasons"] and not c.get("reasons_load")]
print("candidates", len(candidates), "kept", len(kept), "| baseline joint identity", baseline["joint_identity_reproduced"],
      "| BEM vs stored", [f"{100 * r['thrust_difference']:+.2f}%/{100 * r['power_difference']:+.2f}%" for r in base_rows])
