"""What the tensile-coverage correction of 2026-12-05 changes in the stored contact solutions: one table, old figure beside new.

    ./venv/bin/python reports/prototype_13in_20261118/profile_assembly_20261205/tools/coverage.py

Until 2026-12-04 the governing tensile figure of a run came from ``clevis_kit.fe_demands``, which reads a fixed list of
zones (``clevis_kit.FE_ZONES``). That list leaves out ``tongue_hole`` (the tongue's hole wall inside the pin's bearing
zone), ``tail_at_wall``, the cheek roots' outer fibre and the two whole-body zones: a positive tension there never
reached the governing figure. ``rotor_fe.demands`` counts every zone of a run's stress record except the ones named
artificial, with the reason. This tool reads every stored solution again with both rules and writes the difference:

* the specimen models of the kits and of the first real-profile interface (``fe_cases.json``, committed): read here;
* the rotor-load runs of 2026-12-03 and 2026-12-04 (``fe_summary.json``, written again by ``summary.py``): each row
  carries the new figure and, as ``earlier_zone_list``, the one the dated records published.

Nothing stored is changed: issued kits, their predictions and the dated records keep their bytes. The table is the
correction. A peak at a pin hole is a contact peak at a sharp rim; where a mesh series exists it has not converged,
so a ratio from it is neither a failure prediction nor a margin.
"""
import json
from pathlib import Path

from pyfoldable.prototype import clevis_kit, rotor_fe

HERE = Path(__file__).resolve().parents[1]
P13 = HERE.parent
SF = 2.0
KIT_NOTE = ("specimen model: the whole-body zones hold the clamp and the load tab as well, so a whole-body peak that no local zone "
            "shares may be a fixture stress")


def kit_rows(path: Path) -> list:
    fe = json.loads(path.read_text(encoding="utf-8"))
    allow = clevis_kit._fe_allowables(fe)
    rows = []
    for name, r in (fe.get("runs") or {}).items():
        if not clevis_kit.fe_run_ok(r) or allow is None:
            continue
        old = clevis_kit.fe_demands(r, allow)
        if old is None:                                        # the first contact model: not judged by direction, then or now
            continue
        cov = rotor_fe.demands(r)
        if not cov["assessed"]:
            rows.append({"run": name, "old": old["governing"]["ratio_to_allowable"] * SF, "new": None, "why": cov["why"], "counted": True})
            continue
        new = rotor_fe.utilisation(cov["criteria"], {"in_plane_mpa": allow[0], "interlayer_mpa": allow[1]}, SF)["governing"]
        # a printed pin is a criterion of its own in ``rotor_fe.demands`` (as it was in the earlier rule): it governs when it is the largest
        local = ["pin"] if new["zone"] == "pin" else [z for z, v in cov["by_zone"].items() if not z.endswith("_part") and v[new["criterion"]] == new["mpa"]]
        pin = old.get("pin_across_layer_tension")
        rows.append({"run": name, "old": old["governing"]["ratio_to_allowable"] * SF, "old_zone": old["governing"]["zone"],
                     "old_criterion": old["governing"]["criterion"], "old_mpa": old["governing"]["mpa"],
                     "new": new["utilisation_with_safety_factor"], "new_zone": new["zone"], "new_criterion": new["criterion"], "new_mpa": new["mpa"],
                     "contact_zone": new["contact_zone"], "whole_body_only": not local, "counted": True,
                     "printed_pin_row": None if not pin or new["zone"] == "pin" else pin["mpa"]})
    return rows


def summary_rows(path: Path) -> list:
    s = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for r in s.get("runs") or []:
        u = r.get("utilisation") or {}
        g, e = u.get("governing"), u.get("earlier_zone_list")
        if not g or not e:                                     # a run without a governing figure stays in the table, as that
            if e or r.get("demand") is not None or any("tensile demand not assessed" in x for x in r.get("reasons") or []):
                rows.append({"run": r["label"], "counted": bool(r.get("usable")), "old": (e or {}).get("utilisation_with_safety_factor"), "new": None,
                             "why": "; ".join(x for x in (r.get("reasons") or []) if "not assessed" in x) or "no governing figure in the summary"})
            continue
        rows.append({"run": r["label"], "counted": bool(r.get("usable")), "old": e["utilisation_with_safety_factor"], "old_zone": e["zone"],
                     "old_criterion": e["criterion"], "old_mpa": e["mpa"], "new": g["utilisation_with_safety_factor"], "new_zone": g["zone"],
                     "new_criterion": g["criterion"], "new_mpa": g["mpa"], "contact_zone": bool(g.get("contact_zone")), "whole_body_only": False})
    return rows


def main():
    out = {"schema": "pyfoldable.prototype.tensile_coverage_correction/1", "physical_qualification": False, "date": "2026-12-05",
           "safety_factor": SF, "rule_before": "clevis_kit.fe_demands over clevis_kit.FE_ZONES", "rule_now": "rotor_fe.demands: every zone except rotor_fe.ARTIFICIAL_ZONES",
           "left_out_before": sorted({"tongue_hole", "tail_at_wall", "cheek_root_outer_fibre", "tongue_part", "clevis_part"}),
           "artificial_now": rotor_fe.ARTIFICIAL_ZONES, "kit_note": KIT_NOTE, "records": {}}
    for path in sorted(P13.glob("**/fe_cases.json")):
        rows = kit_rows(path)
        if rows:
            out["records"][path.parent.relative_to(P13).as_posix()] = {"kind": "specimen model (fe_cases.json)", "rows": rows}
    # the source-derived candidates' own specimen solutions of 2026-12-02 are private (their solids are source-derived); the figures are not
    for path in sorted((HERE.parents[2] / "outputs/private/source/candidates").glob("*/fe_*/fe_cases.json")):
        rows = kit_rows(path)
        if rows:
            out["records"][f"real_profile_20261202/candidates/{path.parents[1].name} (private solution file)"] = {"kind": "specimen model (fe_cases.json)", "rows": rows}
    for folder in ("seat_retention_20261204/audit_of_20261203", "seat_retention_20261204/candidates", "profile_assembly_20261205/candidates"):
        for path in sorted((P13 / folder).glob("*/fe_summary.json")):
            rows = summary_rows(path)
            if rows:
                out["records"][path.parent.relative_to(P13).as_posix()] = {"kind": "rotor-load model 3 (fe_summary.json, read again)", "rows": rows}
    changed = moved = over = c_changed = c_moved = c_over = 0
    md = ["# Tensile coverage: what the correction of 2026-12-05 changes", "",
          "Governing tensile utilisation with safety factor 2 against the exploratory allowables each file declares. **Old**: the fixed zone list "
          "(`clevis_kit.FE_ZONES`), as the dated records published it. **New**: every zone of the run's stress record except the artificial ones "
          "(`rotor_fe.ARTIFICIAL_ZONES`: the load-introduction region and the pin). A peak at a pin hole is a contact peak at a rim: where a mesh "
          "series exists it has not converged, so these ratios are neither failure predictions nor margins. Stored solutions, issued kits and dated "
          "records are unchanged; this table is the correction. Generated by `tools/coverage.py`.", ""]
    for rec, body in out["records"].items():
        md += [f"## {rec}", "", f"{body['kind']}", "", "| Run | Old (zone) | New (zone) | New stress [MPa], criterion | Note |", "|---|---|---|---|---|"]
        for r in body["rows"]:
            if r["new"] is None:
                md.append(f"| {r['run']} | {'—' if r['old'] is None else format(r['old'], '.2f')} | not assessed | | {r['why']} |")
                continue
            note = []
            if abs(r["new"] - r["old"]) > 5e-4:
                changed += 1
                moved += r["old"] <= 1.0 < r["new"]
                c_changed += r.get("counted") is not False
                c_moved += r.get("counted") is not False and r["old"] <= 1.0 < r["new"]
            over += r["new"] > 1.0
            c_over += r.get("counted") is not False and r["new"] > 1.0
            if r.get("counted") is False:
                note.append("run not counted (evidence contract)")
            if r["contact_zone"]:
                note.append("contact peak at a hole rim")
            if r["whole_body_only"]:
                note.append("whole-body zone only: may be a fixture stress")
            if r.get("printed_pin_row") is not None:
                note.append(f"printed pin judged on its own row ({r['printed_pin_row']:.1f} MPa across its layers)")
            md.append(f"| {r['run']} | {r['old']:.2f} ({r['old_zone']}) | **{r['new']:.2f}** ({r['new_zone']}) | {r['new_mpa']:.2f}, {r['new_criterion'].replace('_', ' ')} | {'; '.join(note)} |")
        md.append("")
    judged = [r for b in out["records"].values() for r in b["rows"] if r["new"] is not None]
    counted = [r for r in judged if r.get("counted") is not False]
    out["counts"] = {"runs_read": len(judged), "figure_changed": changed, "moved_from_at_most_1_to_above_1": moved, "above_1_now": over,
                     "not_assessed": sum(len(b["rows"]) for b in out["records"].values()) - len(judged),
                     "counted_runs": {"runs_read": len(counted), "figure_changed": c_changed, "moved_from_at_most_1_to_above_1": c_moved, "above_1_now": c_over},
                     "note": "a run of the rotor-load model appears once per record that reads it (the earlier record's runs are read in its audit folder only); "
                             "'counted' is the evidence contract's verdict on the run, which the tensile figure does not change"}
    md[4:4] = [f"Runs with a figure: {len(judged)} ({out['counts']['not_assessed']} more are not assessed). Governing figure changed in {changed}; {moved} moved from at most "
               f"1.00 to above 1.00; {over} are above 1.00 now. Of the {len(counted)} runs that the evidence contract counts: changed {c_changed}, moved above 1.00 {c_moved}, "
               f"above 1.00 now {c_over}.", ""]
    (HERE / "tensile_coverage_correction.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (HERE / "TENSILE_COVERAGE_CORRECTION.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(out["counts"])
    for rec, body in out["records"].items():
        rows = [r for r in body["rows"] if r["new"] is not None]
        if rows:
            print(f"{rec}: {len(rows)} runs, old max {max(r['old'] for r in rows):.2f}, new max {max(r['new'] for r in rows):.2f}")


if __name__ == "__main__":
    main()
