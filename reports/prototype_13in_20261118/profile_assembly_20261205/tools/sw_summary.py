"""The public summary of the SolidWorks assembly record: what ``sw_assembly.py`` reported, without machine paths or geometry.

    python reports/prototype_13in_20261118/profile_assembly_20261205/tools/sw_summary.py A1 [R0]

Reads ``outputs/private/profile_assembly_20261205/solidworks_<KEY>/sw_report.json`` (a copy of the report written
beside the native files) and writes ``assembly/solidworks_<KEY>.json``: application and revision, components, the
fold check, interference per configuration, masses, the reopen check, file names with size and SHA-256. The rotor's
open and packed extents stay in the private report (``ENVELOPE_PRIVATE`` says why).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PRIVATE = HERE.parents[2] / "outputs/private/profile_assembly_20261205"
# the packed length is twice hinge radius plus wall radius, and the wall radius is a published fraction of the source blade's chord
ENVELOPE_PRIVATE = "private: the extents of the open and packed rotor give the source blade's chord at the joint back (sw_report.json, private package)"


def main(key: str):
    r = json.loads((PRIVATE / f"solidworks_{key}" / "sw_report.json").read_text(encoding="utf-8"))
    checks = {}
    for cfg, c in r["checks"].items():
        if not isinstance(c, dict) or "interference" not in c:
            continue
        checks[cfg] = {"interference": c["interference"], "rotor_mass_g": c["rotor_mass_solidworks"]["mass_g"], "rotor_centre_of_mass_mm": c["rotor_mass_solidworks"]["centre_of_mass_mm"],
                       "blade_half_mass_g": [c[f"blade_half_{i}_solidworks_selection"]["mass_g"] for i in (1, 2)],
                       "blade_half_centre_of_mass_mm": [c[f"blade_half_{i}_solidworks_selection"]["centre_of_mass_mm"] for i in (1, 2)],
                       "envelope_mm": {"size": ENVELOPE_PRIVATE, "method": c["bounding_box_mm"]["method"]}}
    out = {"schema": "pyfoldable.prototype.solidworks_assembly/1", "physical_qualification": False, "key": key,
           "application": "SOLIDWORKS", "revision": r["solidworks"]["revision"], "route": "COM automation from Windows Python (pywin32); tools/sw_assembly.py",
           "native_documents": "private: <home>/Documents/PyFoldable_CAD/profile_assembly_20261205/<KEY>/ with a copy under outputs/private/profile_assembly_20261205/solidworks_<KEY>/",
           "imported_geometry": "gobek, ic_kanat and dis_kanat are STEP imports saved as native part files: imported bodies with no feature history, labelled so in "
                                "each part (custom property Kaynak). The pivot parts are native features. The parametric source is the repository generator",
           "components": {k: {x: v[x] for x in ("component", "part", "role", "placement")} for k, v in r["components"].items()},
           "placement_method": r["placement_method"], "configurations": r["reopen_check"]["configurations"],
           "parts": {k: {**{x: v.get(x) for x in ("solid_bodies", "mass_g", "volume_mm3", "density_kg_m3") if v.get(x) is not None},
                             **({"against_generator": {x: v["compare_with_json"][x] for x in ("volume_difference_mm3", "volume_difference_percent", "bounds_difference_mm")}}
                                if "compare_with_json" in v else {})} for k, v in r["parts"].items()},
           "fold_check": r["fold_check"], "checks": checks, "withheld": {"keys": ["checks.*.envelope_mm.size"], "reason": ENVELOPE_PRIVATE},
           "interference_settings": r["interference_settings"], "screw": r["screw"],
           "exploded_view": {k: r["exploded_view"][k] for k in ("configuration", "components_that_must_not_move", "largest_difference_over_all_components_mm", "saved_state")},
           "motion": r["motion"], "reopen_check": r["reopen_check"], "failed_or_skipped": r["failed_or_skipped"],
           "documents_open_before_not_ours": len(r["documents_open_before_not_ours"]), "foreign_documents_untouched": r["foreign_documents_untouched"],
           "captures": sorted(r["captures"]) if isinstance(r["captures"], (list, dict)) else r["captures"],
           "files": {k: {x: v[x] for x in ("sha256", "bytes") if x in v} for k, v in r["files"].items()} if isinstance(r["files"], dict) else r["files"],
           "seconds": r["seconds"]}
    text = json.dumps(out, indent=1, ensure_ascii=False)
    for bad in ("Users", "wsl.localhost", "AppData", "Documents\\"):
        if bad in text:
            raise SystemExit(f"a machine path ({bad}) would be published: {text[max(0, text.index(bad) - 80): text.index(bad) + 60]}")
    (HERE / "assembly").mkdir(exist_ok=True)
    (HERE / "assembly" / f"solidworks_{key}.json").write_text(text + "\n", encoding="utf-8", newline="\n")
    print(key, "rotor", round(checks["Acik"]["rotor_mass_g"], 3), "g | interference", {c: [(x["components"], round(x["volume_mm3"], 4)) for x in v["interference"]["detected"]] for c, v in checks.items()})
    print("envelope (not published)", {c: r["checks"][c]["bounding_box_mm"]["size"] for c in checks})


if __name__ == "__main__":
    for k in sys.argv[1:]:
        main(k)
