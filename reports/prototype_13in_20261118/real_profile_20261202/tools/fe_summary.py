"""What a candidate's own contact solution says, and what it leaves open: runs, pins, mesh study, sensitivities.

    ./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/fe_summary.py B 0.70 p6-t20-c18 back40-r73
    ./venv/bin/python .../fe_summary.py B 0.70 interface --control

Reads ``fe_cases.json`` written by ``fe_candidate.py`` for this candidate's specimen and writes
``candidates/<name>/fe_summary.json``. Every number is read from a run record; a run that failed or did not converge
is listed as unresolved, never replaced. Stiffness is isotropic unless the run's label says ``_ortho``: the stresses
are reported in the print-derived material axes, which is a material-axis **screening**, not an orthotropic print
model. Allowables are the exploratory values the solution file declares. Physical qualification is false.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate as cd  # noqa: E402
from pyfoldable.prototype import clevis_kit  # noqa: E402

CONVERGED_PERCENT = 5.0            # a quantity that changes less than this between the two finest meshes is called mesh-converged
QUANTITIES = ("tab_along_load_mm", "pin_tongue_pressure_max_mpa", "pin_cheek_pressure_max_mpa", "stop_pressure_max_mpa", "tongue_hole_seqv_mpa",
              "tongue_hole_side_s1_mpa", "cheek_hole_seqv_mpa", "cheek_root_s1_mpa", "tail_root_s1_mpa", "pin_bending_szz_max_mpa", "stop_force_n",
              "tilt_about_x_deg", "rotation_about_z_deg")
DEMANDS = ("in_plane_tension", "across_layer_tension", "interlayer_shear")


WITHHELD = {"keys": ["runs[].governing.at_mm"],
            "reason": "the place of a governing peak at the tail root or the stop wall lies on the joint's tab or wall circle, a chord-scaled radius: it gives "
                      "the source blade's chord at the hinge back. A printed pin's peak on the pin axis is hardware and stays",
            "full_record": "fe_cases.json and fe_geometry.json beside the private run files (not committed)"}


def scrub(text: str) -> str:
    """A solver message without the machine's paths (they name a local user)."""
    import re
    return re.sub(r"(?<![A-Za-z])[A-Za-z]:[\\/][^\s'\"]+", "<path>", text or "")


def change(a, b):
    return None if a is None or b is None or not a else 100.0 * (b - a) / abs(a)


def main(argv):
    c = cd.setup(argv)
    spec = c["spec"]
    PLACE = ("at_mm",) if c["control"] else ()         # a source-derived joint: a peak at the tail root or the stop wall lies on its tab or wall circle
    root = c["pub"] if c["control"] else c["priv"]
    record = root / f"fe_{spec.name.lower()}" / "fe_cases.json"
    fe = json.loads(record.read_text(encoding="utf-8"))
    if c["control"]:                       # the control's run record is public: solver messages lose the machine's paths (idempotent)
        def clean(x):
            return scrub(x) if isinstance(x, str) else [clean(v) for v in x] if isinstance(x, list) else {k: clean(v) for k, v in x.items()} if isinstance(x, dict) else x
        fe = clean(fe)
        record.write_text(json.dumps(fe, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    allow = fe["materials"]["exploratory_allowables"]
    pair = (allow["in_plane_mpa"], allow["interlayer_mpa"])
    sf = c["d"].operating.safety_factor
    geo, runs = fe["geometry"], fe["runs"]

    def values(label):
        r = runs.get(label)
        if not r or not r.get("converged"):
            return None
        rk = fc_ranking(fe, label)
        dem = clevis_kit.fe_demands(r, pair) or {}
        g = dem.get("governing") or {}
        if g.get("zone") == "pin" and on_axis(g["at_mm"], r):
            # the model holds ONE pin end node along the axis; a tension peak there is that point support, not the pin's bending.
            # The printed bodies are judged without it and the pin gets no verdict from this run.
            allow_of = {"in_plane_tension": pair[0], "across_layer_tension": pair[1]}
            crit = max(allow_of, key=lambda k: dem[k]["mpa"] / allow_of[k])
            dem = {**dem, "governing": {"criterion": crit, "ratio_to_allowable": dem[crit]["mpa"] / allow_of[crit], "allowable_mpa": allow_of[crit], **dem[crit]},
                   "printed_pin": {"verdict": "none", "peak_mpa": g["mpa"], "at_mm": g["at_mm"],
                                   "axial_restraint_force_n": abs(r["axial_path"]["on_pin_from_axial_restraint_z_n"]),
                                   "why": "the pin's peak tension sits on its axis at the end face, at the single node that holds it along the axis: "
                                          "a point-support stress, not bending (bending is zero on the axis)"}}
        out = {k: rk.get(k) for k in QUANTITIES}
        out.update({f"demand_{k}_mpa": dem[k]["mpa"] for k in DEMANDS if k in dem})
        if "governing" in dem:
            out["governing_ratio_to_allowable"] = dem["governing"]["ratio_to_allowable"]
        return out, dem

    def on_axis(at, r):
        """A point within a quarter of the pin's diameter of the node that holds the pin along its axis (the first pin node, on the
        axis at an end face): bending stress is zero on the axis, so a tension peak there is the point support."""
        held = r["springs"]["pin_nodes_at_mm"][0]
        return math.dist(at[:3], held[:3]) < 0.25 * r["pin"]["diameter_mm"]

    table = []
    for label, r in runs.items():
        s = r.get("spec") or {}
        row = {"label": label, "note": r.get("note"), "converged": bool(r.get("converged")),
               "pin": None if "pin" not in r else {"material": r["pin"]["material"], "diameter_mm": r["pin"]["diameter_mm"],
                                                    "radial_clearance_mm": r["pin"]["radial_clearance_mm"]},
               "friction": (r.get("friction") or {}).get("mu") if isinstance(r.get("friction"), dict) else r.get("friction", s.get("mu")),
               "h_contact_mm": (r.get("mesh") or {}).get("h_contact_mm", s.get("h")), "nodes": sum(r["mesh"]["nodes"].values()) if r.get("mesh") else None,
               "seconds": r.get("seconds"), "error": scrub(r.get("error") or "")[:300] or None}
        force = (r.get("load") or {}).get("force_n") or s.get("force")     # what the tab really applied, as moments about the pin
        if force:
            row["applied"] = {"pin_force_n": force[1], "seating_moment_nmm": abs(force[0]) * geo["tab_lever_mm"],
                              "couple_about_chord_axis_nmm": abs(force[2]) * geo["tab_lever_mm"], "along_pin_n": force[2]}
        if r.get("converged"):
            e = r["equilibrium"]
            v, dem = values(label)
            if "printed_pin" in dem:
                row["printed_pin"] = dem["printed_pin"]
            row.update(residual_force_ratio=e["residual_force_ratio"], residual_moment_ratio=e["residual_moment_ratio"],
                       closed_contacts=sorted(k for k, x in r["contacts"].items() if (x["status_elements"]["sticking"] + x["status_elements"]["sliding"]) > 0),
                       quantities=v,
                       governing=None if "governing" not in dem else {k: dem["governing"][k] for k in ("criterion", "mpa", "allowable_mpa", "ratio_to_allowable", "zone") + PLACE},
                       utilisation_with_safety_factor=None if "governing" not in dem else sf * dem["governing"]["ratio_to_allowable"],
                       layer_axis=r.get("layer_axis"))
        table.append(row)

    mesh = {}
    for base in ("pull", "stop", "combined"):
        levels = [(lab, values(lab)) for lab in (base, f"{base}_fine", f"{base}_finer")]
        have = [(lab, v[0]) for lab, v in levels if v is not None]
        missing = [lab for lab, v in levels if v is None and lab in runs] + [lab for lab, v in levels if lab not in runs and lab != f"{base}_finer"]
        rows = {}
        complete = len(have) == 3                              # all three levels solved: only then is a verdict given
        if have:
            for k in have[0][1]:
                vals = [v.get(k) for _, v in have]
                step = change(vals[-2], vals[-1]) if len(vals) >= 2 else None
                rows[k] = {"values": vals, "last_step_percent": step,
                           "verdict": "not the pin's bending: the peak is at the node that holds the pin along its axis (a point support)"
                                      if k == "pin_bending_szz_max_mpa" and any(on_axis(runs[lab]["pin"]["bending_stress_szz_max_mpa"][1:4], runs[lab]) for lab, _ in have) else
                                      "one mesh only: no statement" if step is None else
                                      f"mesh study incomplete ({'a level failed' if any(lab in runs for lab in missing) else 'not every level was run'}): no verdict" if not complete else
                                      "mesh-converged" if abs(step) <= CONVERGED_PERCENT else "mesh-sensitive (a peak that still moves with the mesh)"}
        mesh[base] = {"complete": complete, "levels": [lab for lab, _ in have], "h_contact_mm": [runs[lab]["mesh"]["h_contact_mm"] for lab, _ in have],
                      "nodes": [sum(runs[lab]["mesh"]["nodes"].values()) for lab, _ in have], "unresolved_levels": missing, "quantities": rows}

    def versus(a, b):
        va, vb = values(a), values(b)
        if va is None or vb is None:
            return {"unresolved": [x for x, v in ((a, va), (b, vb)) if v is None]}
        return {k: {a: va[0].get(k), b: vb[0].get(k), "change_percent": change(va[0].get(k), vb[0].get(k))} for k in va[0] if va[0].get(k) is not None}
    printed = sorted(k for k in runs if k.startswith("pla"))
    doc = {"kind": "pyfoldable.prototype.candidate_contact_summary/1", "physical_qualification": False, "name": spec.name,
           "joint_sha256": geo.get("kit_sha256"), "specimen_sha256": geo.get("specimen_sha256"), "solver": fe["solver"],
           "model": "the specimen's own solids, pin at its real diameter (clearance kept), frictional contact between pin and holes, tongue "
                    "faces and cheeks, stop tail and wall; clamp block fixed; load on the tab hole. Second contact model of "
                    "ct4_test_readiness_20261127/tools/fe_cases.py, unchanged",
           "reference_loads": geo["reference_case"], "print_frames": geo.get("print"),
           "material": {"stiffness": "isotropic PLA and steel unless the run is labelled _ortho (across-layer E and G x 0.7, exploratory)",
                        "stress_axes": "print-derived material axes of each body (layer axis from the print transform)",
                        "reading": "material-axis stress screening on an isotropic solution; not a validated orthotropic print model",
                        "allowables_mpa": allow, "safety_factor": sf, "allowables_source": "exploratory screening values declared by the solution file"},
           "runs": table, "mesh_study": mesh, "converged_rule_percent": CONVERGED_PERCENT,
           "friction": {"pull": {"0.05": versus("pull", "pull_mu005"), "0.4": versus("pull", "pull_mu04")},
                        "combined": {"0.05": versus("combined", "combined_mu005"), "0.4": versus("combined", "combined_mu04")}},
           "load_stepping_x3": versus("combined", "combined_substeps3"), "orthotropic_stiffness": versus("combined", "combined_ortho"),
           "printed_pins_against_metal": {k: versus("combined", k) for k in printed},
           "unresolved": {"runs": sorted(k for k, r in runs.items() if not r.get("converged")),
                          "torsion_about_span_nmm_not_applied": geo["reference_case"].get("pin_couple_about_span_nmm_not_applied"),
                          "notes": ["a couple about the span axis cannot be applied by the specimen's single load tab: not in any case",
                                    "moments are realised by tab forces, which adds shear at the pin (stated in each case's note)",
                                    "no measured material property; no fatigue, creep or temperature",
                                    "sharp re-entrant edges of the design model: a mesh-sensitive peak there is a geometry statement, not a strength"]}}
    if not c["control"]:
        doc["withheld"] = WITHHELD
    (c["pub"] / "fe_summary.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    done = [r for r in table if r["converged"]]
    print(spec.name, "runs", len(table), "converged", len(done), "unresolved", doc["unresolved"]["runs"])
    for r in done:
        g = r["governing"]
        print(f"  {r['label']:22s} pin {r['pin']['material']} Ø{r['pin']['diameter_mm']:g} nodes {r['nodes']} governing {g['criterion']} {g['mpa']:.1f}/{g['allowable_mpa']:g} "
              f"util(SF) {r['utilisation_with_safety_factor']:.2f} at {g['zone']} | pin-tongue p {r['quantities']['pin_tongue_pressure_max_mpa']:.1f} MPa")
    for base, m in mesh.items():
        print("  mesh", base, m["levels"], {k: (round(v["last_step_percent"], 1) if v["last_step_percent"] is not None else None) for k, v in m["quantities"].items()
                                           if k in ("pin_tongue_pressure_max_mpa", "tongue_hole_seqv_mpa", "demand_across_layer_tension_mpa", "demand_in_plane_tension_mpa", "tab_along_load_mm")})


def fc_ranking(fe, label):
    return (fe.get("derived") or {}).get("ranking_quantities", {}).get(label, {})


if __name__ == "__main__":
    main(sys.argv[1:])
