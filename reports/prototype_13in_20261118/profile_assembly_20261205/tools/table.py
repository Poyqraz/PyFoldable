"""The comparison of the reference joint and its alternatives, from their private records: ``alternatives.json`` (public values only).

    ./venv/bin/python reports/prototype_13in_20261118/profile_assembly_20261205/tools/table.py

Reads ``outputs/private/profile_assembly_20261205/<key>/alternative_full.json`` (``design.py solids``), ``aero_full.json``
(``design.py aero``; the reference's is its candidate's stored record), ``profile_stations.json`` (``design.py profile``)
and this record's ``candidates/<name>/fe_summary.json`` (``summary.py --out``). Station-level geometry of the source
blade stays private; what is written here follows from the joint, from masses and loads, or is a ratio to the reference.
A missing input is written as missing, never as a pass. No weighted score is formed.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alt  # noqa: E402

HERE, PRIVATE = alt.HERE, alt.PRIVATE
POINT = "candidate's own speed"
# the packed length is twice hinge radius plus wall radius, and the wall radius is a published fraction of the source blade's chord
ENVELOPE_PRIVATE = "private: the extents of the open and packed rotor give the source blade's chord at the joint back (alternative_full.json, private package)"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def rnd(x, n=3):
    if isinstance(x, float):
        return round(x, n)
    if isinstance(x, (list, tuple)):
        return [rnd(v, n) for v in x]
    if isinstance(x, dict):
        return {k: rnd(v, n) for k, v in x.items()}
    return x


def aero_row(key: str, c: dict):
    """Equal thrust at the screening point: the alternative's speed, power and torque against the nonfolding parent's."""
    rec = alt.base_record(c) if key == "R0" else load(c["out"] / "aero_full.json")
    if not rec or "aero" not in rec:
        return {"status": "not computed"}
    # the families' names carry station radius and thickness scale: only the counts are published
    out = {"zone_polar_cells_complete_of_planned": [None if v is None else [v["complete_cells"], v["planned_cells"]] for v in rec["aero"]["zone_polar_families"].values()], "points": []}
    for p in rec["aero"]["points"]:
        row = {"speed_m_s": p["speed_m_s"], "thrust_n": p["thrust_n"], "status": p["candidate"].get("status")}
        if p["candidate"].get("status") == "ok" and p["parent"].get("status") == "ok":
            row |= {"rpm": p["candidate"]["rpm"], "power_w": p["candidate"]["power_w"], "over_parent": p.get("candidate_over_parent")}
        else:
            row["reason"] = str(p["candidate"].get("reason") or p["parent"].get("reason") or p["parent"].get("status"))[:160]
        hp, hc = p.get("hover_parent") or {}, p.get("hover_candidate") or {}
        if hp.get("status") == "ok" and hc.get("status") == "ok":
            row["hover_over_parent"] = {k: hc[k] / hp[k] for k in ("rpm", "power_w") if k in hc and k in hp}
        out["points"].append(row)
    return out


def fe_rows(name: str):
    s = load(HERE / "candidates" / name / "fe_summary.json") or load(HERE.parent / "seat_retention_20261204" / "candidates" / name / "fe_summary.json")
    if not s:
        return {"status": "no contact solution"}
    rows = {}
    for r in s["runs"]:
        g = (r.get("utilisation") or {}).get("governing") or {}
        crit = (r.get("utilisation") or {}).get("criteria") or {}
        by = (r.get("utilisation") or {}).get("coverage")
        rows[r["label"]] = {"counted": bool(r.get("usable")), "why_not": r.get("reasons") if not r.get("usable") else None,
                            "governing_utilisation_with_safety_factor": g.get("utilisation_with_safety_factor"), "zone": g.get("zone"),
                            "criterion": g.get("criterion"), "mpa": g.get("mpa"), "contact_zone": g.get("contact_zone"),
                            "in_plane": {k: crit.get("in_plane_tension", {}).get(k) for k in ("mpa", "zone", "utilisation_with_safety_factor")},
                            "by_zone_across_layers_mpa": {z: v.get("across_layer_tension") for z, v in ((r.get("demand") or {}).get("by_zone") or {}).items()} or None,
                            "tongue_tilt_about_chord_deg": (r.get("tongue_rotation_deg") or {}).get("about_chord") if isinstance(r.get("tongue_rotation_deg"), dict) else None,
                            "coverage": by}
    solved = any(x["counted"] for x in rows.values())
    return {"status": "solved" if solved else "attempted: no run gave a result (see why_not of each run and solver_launch_failures.json)", "safety_factor": s["safety_factor"], "allowables": s["exploratory_allowables"], "runs": rows,
            "mesh_studies": {k: {"verdict": v.get("verdict"), "values": v.get("values"), "sizes_mm": v.get("sizes_mm")} for k, v in (s.get("mesh_studies") or {}).items()
                             if "governing" in k or "tongue_hole" in k or "cheek_hole" in k}}


def main():
    prof = load(PRIVATE / "profile_stations.json")
    out = {"schema": "pyfoldable.prototype.alternatives/1", "physical_qualification": False, "pivot": alt.PIVOT, "load_point": POINT,
           "matched_conditions": "one parent blade, one rotor size, one pin place and lap radius, one pivot, the reference candidate's speed and aerodynamic "
                                 "resultant for the loads (mass and its place are each alternative's own), one strip model and polar route, one fold check. The contact model "
                                 "could be run for none of the alternatives (licence server down on 2026-12-05): the reference's stored solutions are the only ones",
           "withheld": {"keys": ["alternatives.*.motion.envelope_mm.open_xyz", "alternatives.*.motion.envelope_mm.folded_xyz"], "reason": ENVELOPE_PRIVATE,
                        "instead": "alternatives.*.against_R0.folded_envelope_percent: the folded box against the reference's, in per cent (x, y, z)"},
           "alternatives": {}}
    ref = env0 = None
    for key in alt.ALTERNATIVES:
        c = alt.context(key)
        a = load(c["out"] / "alternative_full.json")
        if a is None:
            out["alternatives"][key] = {"name": c["spec"].name, "status": "not built"}
            continue
        env = a.get("envelope_mm") or {}
        p = prof["summary"][key] if prof else {}
        pub = ((load(HERE / "profile_summary.json") or {}).get("alternatives") or {}).get(key) or {}
        ld = a["loads"][POINT]
        hand = max(ld["hand_rows"], key=lambda r: r["utilisation_with_safety_factor"]) if ld["hand_rows"] else None
        row = {
            "name": a["name"], "what": a["what"], "joint_sha256": a["joint_sha256"],
            # ratios to R0 and joint values only: absolute scales, slopes and chord-scaled lengths are station-level (private summary)
            "profile": {"blend_law": pub.get("blend_law"), "transition_mm": pub.get("transition_mm"), "against_R0": pub.get("against_R0"),
                        "recess_beside_cheeks_mm": a["surface"]["recess_beside_cheeks_mm"],
                        "gaps_mm": {k: a["surface"][k] for k in ("axial_gap_mm", "radial_gap_mm", "face_gap_mm")},
                        "solid_against_defined_sections_mm": a["surface_check"]["largest_mm"], "solid_check_method": a["surface_check"].get("method"),
                        "camber_and_pitch": "unchanged by construction (thickness scaled about the camber line; checked: largest camber-line change "
                                            f"{p.get('camber_line_change_over_c_max', float('nan')):.1e} of the chord)"},
            "structure": {"tongue_mm": a["spec"]["tongue_mm"], "cheek_mm": a["spec"]["cheek_mm"], "knuckle_thickness_mm": a["spec"]["thickness_mm"],
                          "hole_relief_mm": a["spec"]["hole_relief_mm"], "straight_bearing_mm": {k: a["straight_bearing_mm"][k] for k in ("tongue", "cheek_each")},
                          "hand_rows_governing": None if hand is None else {k: hand[k] for k in ("key", "stress_mpa", "allowable_mpa", "utilisation_with_safety_factor")},
                          "contact_model": fe_rows(a["name"])},
            "hardware": {"pivot_mass_g": a["mass"]["pivot_total_g"],
                         "seat_support": {el: {side: {k: v[side].get(k) for k in ("supported_share", "proud_inside_ring_mm3", "mean_cheek_thinnest_wedge_mm") if isinstance(v.get(side), dict)}
                                               for side in ("plus_w", "minus_w")} for el, v in a["seat_support"].items()}},
            "motion": {"nominal_fold": a.get("nominal_fold"), "short_joint": a.get("short_joint_sweep"),
                       "rotor_reach_within": (a.get("rotor_reach") or {}).get("within_reach"), "design_travel_deg": a["placement"]["design_travel_deg"],
                       "envelope_mm": {k: (ENVELOPE_PRIVATE if isinstance(v, list) else v) for k, v in env.items()} or None},
            "rotor": {"rotor_g": a["mass"]["rotor_g"], "outer_g": a["mass"]["outer_g"], "inner_g": a["mass"]["inner_g"], "blade_half_g": a["mass"]["blade_half_g"],
                      "rotor_cg_mm": a["mass"]["rotor_cg_mm"], "polar_inertia_kg_m2": a["mass"]["rotor_polar_inertia_kg_m2"],
                      "at_load_point": {k: ld[k] for k in ("rpm", "cf_force_n", "pin_force_inplane_n", "pin_axial_force_n", "pin_couple_nmm", "seating_moment_nmm",
                                                           "seated", "stop_force_n")},
                      "aero": aero_row(key, c)},
        }
        if ref is None:
            ref, env0 = row, env                                   # the reference's own box, or none: never another design's
        row["against_R0"] = {"rotor_g": row["rotor"]["rotor_g"] - ref["rotor"]["rotor_g"], "outer_g": row["rotor"]["outer_g"] - ref["rotor"]["outer_g"],
                             "pin_force_ratio": row["rotor"]["at_load_point"]["pin_force_inplane_n"] / ref["rotor"]["at_load_point"]["pin_force_inplane_n"],
                             "folded_envelope_percent": [round(100.0 * (x / y - 1.0), 2) + 0.0 for x, y in zip(env["folded_xyz"], env0["folded_xyz"])] if env and env0 else None}
        out["alternatives"][key] = rnd(row, 4)
    (HERE / "alternatives.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    for key, r in out["alternatives"].items():
        if "rotor" not in r:
            print(key, r)
            continue
        base = (r["structure"]["contact_model"].get("runs") or {}).get("rotor") or {}
        print(key, "rotor", r["rotor"]["rotor_g"], "g | outer", r["rotor"]["outer_g"], "| against R0", r["profile"]["against_R0"], "| fold", (r["motion"]["nominal_fold"] or {}).get("clear_to_deg"), "| FE base",
              base.get("governing_utilisation_with_safety_factor"), base.get("zone"), "| hand", (r["structure"]["hand_rows_governing"] or {}).get("utilisation_with_safety_factor"))


if __name__ == "__main__":
    main()
