"""Path-free public summary of R13's private slicing record (``outputs/private/full_rotor_13in_20261209/slicer/R13/slicing_record.json``,
written by the private pipeline ``slicer/tools/rotor_slice.py``): profiles, plate count, poses and their rules, slicer estimates,
the reopen comparison and the brim decision; no part extents, placements or machine paths.

    ./venv/bin/python reports/prototype_13in_20261118/full_rotor_13in_20261209/tools/slicer_public.py
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SRC = HERE.parents[2] / "outputs/private/full_rotor_13in_20261209/slicer/R13"


def main():
    d = json.loads((SRC / "slicing_record.json").read_text(encoding="utf-8"))
    mats = {}
    for m, md in d["materials"].items():
        p = md["plates"]["1"]
        e, r = p["estimates_by_the_slicer"], p["reopen"]
        mats[m] = {"filament_profile": md["filament_profile"], "brim_width_mm": float(md["process_overrides"]["brim_width"]),
                   "project": Path(p["project"]).name, "project_sha256": p["project_sha256"], "slicer_warning": p["slicer_warning"],
                   "estimate_time": e["time_text"], "estimate_filament_length_mm": e["filament_length_mm"], "estimate_filament_mass_g": e["filament_mass_g"],
                   "layers": e["layers"],
                   "reopen": {"fresh_slicer_process": r["fresh_slicer_process"], "settings_keys_that_differ": len(r["settings_keys_that_differ"]),
                              "filament_length_mm": r["filament_length_mm"], "same_toolpaths": r["reopens_and_slices_to_the_same_toolpaths"],
                              "reopened_project_sha256": r["reopened_project_sha256"]}}
    b = d["brim_change_2026_12_10"]
    out = {"schema": "pyfoldable.prototype.slicer_summary_public/1", "physical_qualification": False, "key": d["key"], "status": d["status"],
           "slicer": d["slicer"], "profiles": d["profiles"], "declared_strategy": d["declared_strategy"], "plate_count": d["plate_count"],
           "parts": {k: {"copies": v["copies"], "orientation": v["orientation_chosen"], "why": v["why"], "scale": v["scale"]} for k, v in d["parts"].items()},
           "materials": mats,
           "brim_change": {"change": b["change"], "adopted": b["adopted"],
                           "reason": "the brim stays on the bed, clear of the excluded corner and of every sliding face, slot, pad, facet and bore; "
                                     "each outer blade and the hubs become one first-layer region; the inner blades are unchanged",
                           "not_met": "the inner blades stay two small first-layer islands: the slicer lays brim only where the plate support's base "
                                      "leaves room"},
           "inspection_verdicts": {
               "tongue_1_6_mm": "4 wall lines across, no infill or gap fill; prints solid (below the old 2.0 mm rule)",
               "hub_wall_1_3_mm": "3 wall lines at the clamp hole's angle, 96.7 % of probes covered",
               "sliding_faces": "tongue and slot faces formed by wall lines on 99.4 to 99.96 % of samples, the cheeks' second level (bore rim) "
                                "98.3 %; no support on them",
               "bores": "no support in any bore; crowns close as overhang wall over air",
               "facet": "printed over support interface, about 0.1 mm deeper than drawn (open conflict)",
               "tip_last_10_mm": "97.27 % filled, 1.89 % intended closing, 0.67 % core gap, 0.17 % under-filled (end region 0.45-3 mm: 3.72 % core gap)",
               "two_copies": "model beads of the two copies of each blade within 0.12 mm",
               "first_layer": "outer blades and hubs one brim region each; inner blades two small islands the brim cannot reach (plate support around them)"},
           "limits": ["slicer estimates, not measurements", "build plate assumed (Textured PEI), filament grade unknown, generic profiles",
                      "the reopened projects slice to the same settings but not bit-identical toolpaths", "nothing printed or sent"]}
    text = json.dumps(out, indent=1) + "\n"
    assert not re.search(r"[A-Za-z]:\\\\|/home/|Users", text), "a machine path would be published"
    (HERE / "slicer_summary_R13.json").write_text(text, encoding="utf-8", newline="\n")
    print({m: (v["estimate_time"], v["estimate_filament_mass_g"]) for m, v in mats.items()})


if __name__ == "__main__":
    main()
