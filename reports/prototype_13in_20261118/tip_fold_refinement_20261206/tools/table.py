"""The comparison table of this record, written from its JSON files: B3, the tip alone, the stop alone, both.

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/table.py

Reads ``tip_check.json``, ``fold_end_<KEY>.json``, ``sections.json``, ``dynamics_C1.json``, ``envelope_C1.json`` and
``reimport_C1.json`` beside this folder and writes ``COMPARISON.md`` and ``comparison.json``. Nothing is computed here but
differences and ratios of what those files hold; a value a file does not hold is written "not evaluated". No kernel.
The packed size of C1 against B3 needs both designs' extents: those are read from the private envelope records
(``outputs/private/<record>/envelope_<KEY>_private.json``) and only their change in per cent is written.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PRIVATE = HERE.parents[2] / "outputs/private"
NE = "not evaluated"
COLUMNS = ("B3", "T1", "T2", "F100", "C1")
WHAT = {"B3": "baseline (issued record)", "T1": "tip: numerical correction", "T2": "tip: printable finish", "F100": "fold stop at 100 deg", "C1": "T2 + F100 (selected)"}


def load(name):
    p = HERE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def f(x, digits=3, unit=""):
    return NE if x is None else (("yes" if x else "no") if isinstance(x, bool) else f"{x:.{digits}f}{unit}")


def main():
    tip, sec, dyn, env, back = load("tip_check.json"), load("sections.json"), load("dynamics_C1.json"), load("envelope_C1.json"), load("reimport_C1.json")
    ends = {k: load(f"fold_end_{k}.json") for k in COLUMNS}
    t = (tip or {}).get("designs", {})
    rows = []

    def row(name, values, note=""):
        rows.append({"quantity": name, **{k: values.get(k, NE) for k in COLUMNS}, "note": note})
    tipped = {"T1": "T1", "T2": "T2", "C1": "C1", "B3": "B3"}                       # F100 carries B3's tip
    of = lambda k: t.get(tipped.get(k, "B3"))                                        # noqa: E731
    vs = lambda k, key, d=4, same="1 (reference)": same if tipped.get(k, "B3") == "B3" else f(((of(k) or {}).get("against_B3") or {}).get(key), d)     # noqa: E731
    row("leading edge runs one way to the tip", {k: f((of(k) or {}).get("leading_edge_runs_one_way")) for k in COLUMNS}, "a reversal is the hook")
    row("largest step back of the leading edge [mm]", {k: f((of(k) or {}).get("largest_step_back_of_the_leading_edge_mm")) for k in COLUMNS})
    row("leading edge off the defined section at the planform's stations [mm]",
        {k: f(((of(k) or {}).get("leading_edge_against_defined_mm") or {}).get("at_the_stations")) for k in COLUMNS})
    row("leading edge off the held section outboard of the last station [mm]",
        {k: f(((of(k) or {}).get("leading_edge_against_defined_mm") or {}).get("outboard_of_last_station")) if (of(k) or {}).get("last_station_over_tip_radius", 1.0) < 0.999
         else "no held section" for k in COLUMNS}, "B3 and T1 hold the 0.98 R section to the tip; T2 and C1 follow the table to the tip radius")
    row("span whose edges differ from B3 by more than 0.10 mm [share of R]", {k: vs(k, "span_share_with_more_than_0.10_mm", 4, "0 (B3's tip)") for k in COLUMNS})
    row("plan area of the outer 10 % of R / B3", {k: vs(k, "plan_area_of_the_zone_ratio") for k in COLUMNS})
    row("outer blade mass - B3 [g]", {k: ("0 (reference)" if k == "B3" else NE if k == "F100" else vs(k, "outer_mass_difference_g", 3)) for k in COLUMNS},
        "F100's outer blade was not exported: its difference is the bite's volume below at the print density")
    row("outer blade centre of mass from the pin axis / B3", {k: (NE if k == "F100" else vs(k, "outer_centre_of_mass_from_pin_axis_ratio")) for k in COLUMNS})
    row("outer blade inertia about the pin axis / B3", {k: (NE if k == "F100" else vs(k, "outer_inertia_about_pin_axis_ratio")) for k in COLUMNS})
    row("rotor polar inertia / B3", {k: (NE if k == "F100" else vs(k, "rotor_polar_inertia_ratio")) for k in COLUMNS})

    def end_of(k):
        e = ends.get(k) or (ends["B3"] if k in ("T1", "T2") else None)
        return None if e is None else (e.get("deliberate_stop") or e["incidental_contact"])
    first = end_of("B3")
    row("fold end on the nominal solids [deg]", {k: f((end_of(k) or {}).get("first_contact_deg"), 2) for k in COLUMNS},
        "T1 and T2 carry B3's joint (B3's values in every joint row); F100 carries B3's tip (B3's values in every tip row)")
    row("what ends the fold", {k: ("designed stop: pad on facet" if (ends.get(k) or {}).get("deliberate_stop") else "first contact of the two fold-side corners (no stop)") for k in COLUMNS})
    row("fold gained over B3's first contact [deg]", {k: (NE if end_of(k) is None or first is None else f(end_of(k)["first_contact_deg"] - first["first_contact_deg"], 2)) for k in COLUMNS})
    row("anything else touching before the stop", {k: (f(not e["incidental_contact"]["later_than_the_stop"]) if (e := ends.get(k)) and e.get("deliberate_stop") else "no stop") for k in COLUMNS},
        "the joint built without pad and facet touches later than the stop; that angle is in the private record")
    row("assumed clearance elsewhere at the fold end [mm]", {k: (f(e["required_clearance_mm"], 1) + " normal distance (designed)" if (e := ends.get(k)) and e.get("deliberate_stop") else "0 (contact)") for k in COLUMNS})
    v = (sec or {}).get("variants", {})
    stop = lambda k: v.get("F100") if k in ("F100", "C1") else None                  # noqa: E731
    row("removed from the outer blade [mm3]", {k: (f(stop(k)["removed_outer_mm3"], 1) if stop(k) else "0") for k in COLUMNS}, "the bite; C1 carries F100's joint")
    row("removed from the inner blade [mm3]", {k: (f(stop(k)["removed_inner_mm3"], 2) if stop(k) else "0") for k in COLUMNS}, "the facet")
    row("outer blade's section on the shell outside the wall radius / B3", {k: (f(stop(k)["outer_shell_section_left"]) if stop(k) else "1") for k in COLUMNS},
        "the load path into the knuckle (a cylindrical cut)")
    knuckle = lambda k, name: f(stop(k)["cuts_through_the_knuckle"]["smallest_ratio_to_B3_at_the_same_cut"][name]) if stop(k) else "1"      # noqa: E731
    row("plane cuts through the bitten corner, smallest / B3: area, in-plane modulus, out-of-plane modulus",
        {k: ", ".join(knuckle(k, n) for n in ("area", "lag_modulus", "flap_modulus")) for k in COLUMNS},
        "the smallest affected sections; a plane there cuts tongue and corner apart, so they are not a beam's sections, but they are what the bite takes most of")
    row("inner blade's section on that shell / B3", {k: (f(stop(k)["inner_shell_section_left"]) if stop(k) else "1") for k in COLUMNS})
    row("plane cuts wholly outside the knuckle's wall circle changed by the bite", {k: (f(stop(k)["blade_cuts_outside_the_knuckle"]["any_changed"]) if stop(k) else "no") for k in COLUMNS})
    if dyn:
        r, cmp_ = dyn["ratios"], dyn["comparison"]
        worst = max((c["peak_impact_energy_ratio"] for c in cmp_ if c.get("peak_impact_energy_ratio")), default=None)
        row("opening torque at the fold end / B3 (reference speed)", {"B3": "1", "C1": f(r["opening_torque_at_the_fold_end"])}, "cycle model, representative cases only")
        row("work of the opening torque over the fold / B3", {"B3": "1", "C1": f(r["work_of_the_opening_torque_over_the_fold"])})
        row("largest opening-impact energy / B3 over the cases run", {"B3": "1", "C1": f(worst)}, "the deployed stop takes it; impact stress unresolved")
        row("opens and seats in every case run", {"B3": f(all(c["deployed_and_seated"][0] for c in cmp_)), "C1": f(all(c["deployed_and_seated"][1] for c in cmp_))})
    if env:
        # sizes in mm stay in the private records (they give the source blade's chord at the joint back): changes in per cent only
        b = {x["fold_deg"]: x for x in env["rows"]}.get(100.0, {}).get("against_87deg_percent")
        full = [PRIVATE / "tip_fold_refinement_20261206/envelope_C1_private.json", PRIVATE / "fold_dynamics_20261205/envelope_B3_private.json"]
        at = lambda p, deg: next(x for x in json.loads(p.read_text(encoding="utf-8"))["rows"] if x["fold_deg"] == deg)["box_xyz_mm"]      # noqa: E731
        pc = lambda v: ", ".join(f"{x:+.2f}" for x in v)                                 # noqa: E731
        if b:
            row("packed size, C1 at 100 deg against B3 at 87 deg [%]: length, width, height",
                {"B3": "reference", "C1": pc(100.0 * (at(full[0], 100.0)[i] / at(full[1], 87.0)[i] - 1.0) for i in (1, 0, 2)) if all(p.exists() for p in full)
                 else "not evaluated here (the private records are not on this machine)"},
                "a separate outcome from the angle gained: the inner blades set the length. B3's row is the earlier record's; the two also differ by the tip. "
                "Sizes in millimetres are in the private package")
            row("the same bodies (C1's) at 100 deg against 87 deg [%]: length, width, height", {"C1": pc(b[k] for k in ("length", "width", "height"))},
                "what the angle alone changes: against the row above")
            row("smallest plan box area, the same bodies at 100 deg against 87 deg [%]", {"B3": "reference", "C1": pc([b["plan_area"]])})
    if back:
        p = back["pairs"].get("dis_kanat.step", {})
        row("outer blade after SolidWorks re-export: volume ratio, leading edge one way", {"C1": f"{f(p.get('volume_ratio'), 6)}, {f((p.get('tip') or {}).get('re_exported_leading_edge_runs_one_way'))}"})
    row("aerodynamic effect of the tip", {k: ("reference" if k == "B3" else NE) for k in COLUMNS}, "the rotor route's stations end at 0.98 R; the changed region lies outside it")
    row("structural evidence", {k: ("no counted contact solution" if k == "B3" else "geometric candidate: no solution") for k in COLUMNS}, "the load-balance gate of the contact model is not repaired; nothing was solved for this record")
    doc = {"schema": "pyfoldable.prototype.tip_fold_comparison/1", "physical_qualification": False, "columns": {k: WHAT[k] for k in COLUMNS}, "rows": rows,
           "sources": [n for n in ("tip_check.json", "sections.json", "dynamics_C1.json", "envelope_C1.json", "reimport_C1.json", *(f"fold_end_{k}.json" for k in COLUMNS)) if (HERE / n).exists()]}
    (HERE / "comparison.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    lines = ["# Comparison table (written by `tools/table.py` from the JSON files of this record)", "",
             "`physical_qualification` is false: CAD and calculation only. \"not evaluated\" means exactly that.", "",
             "| Quantity | " + " | ".join(f"{k}: {WHAT[k]}" for k in COLUMNS) + " | Note |", "|---|" + "---|" * (len(COLUMNS) + 1)]
    lines += ["| " + " | ".join([r["quantity"], *(str(r[k]) for k in COLUMNS), r["note"]]) + " |" for r in rows]
    (HERE / "COMPARISON.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(len(rows), "rows")


if __name__ == "__main__":
    main()
