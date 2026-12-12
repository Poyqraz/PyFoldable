"""Path-free public summary of the private SolidWorks record of R13 (``outputs/private/full_rotor_13in_20261209/solidworks/SW_R13.json``,
written by the private script ``outputs/review/r13/sw/sw_r13.py``): ratios, counts, verdicts and the public target size only; no
coordinates, contact places, part extents or machine paths.

    ./venv/bin/python reports/prototype_13in_20261118/full_rotor_13in_20261209/tools/sw_public.py
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SRC = HERE.parents[2] / "outputs/private/full_rotor_13in_20261209/solidworks/SW_R13.json"


def pairs(entry):
    return sorted({" / ".join(sorted(p["pair"])) for p in entry})


def main():
    d = json.loads(SRC.read_text(encoding="utf-8"))
    i = d["interference"]
    folded = i["folded"]
    out = {
        "schema": "pyfoldable.prototype.solidworks_assembly_public/1", "physical_qualification": False, "key": d["key"], "design": d["design"],
        "solidworks": f'{d["solidworks"]["version"]} (revision {d["solidworks"]["revision"]})',
        "assembly": {"components": len(d["assembly"]["components"]), "mates": "none: every component fixed at its transform from the deployed rotor frame",
                     "blade_2": d["frames"]["blade_2"], "not_modelled": d["not_modelled"]},
        "parts": {k: {"solid_bodies": p["solid_bodies"], "sheet_bodies": p["sheet_bodies"], "step_sha256_matches_manifest": p["step_sha256_matches_manifest"],
                      "volume_ratio_to_the_generator_solid": round(p["volume_mm3"] / p["manifest_volume_mm3"], 6)} for k, p in d["parts"].items()},
        "tip": {"outer_blade_1_radius_mm": round(d["tip"]["outer_blade_1_radius_mm"], 4), "outer_blade_2_radius_mm": round(d["tip"]["outer_blade_2_radius_mm"], 4),
                "tip_to_tip_mm": round(d["tip"]["tip_to_tip_mm"], 4), "target_tip_to_tip_mm": d["tip"]["expected_tip_to_tip_mm"]},
        "interference": {
            "deployed": {"overlapping_pairs": len(i["deployed"]["overlaps"]), "touching_pairs_0_mm3": pairs(i["deployed"]["touching_counted"])},
            "folded_95_deg_one_blade": {"sign_used": folded["sign_used"], "design_fold_sign": folded["design_fold_sign"],
                                        "overlapping_pairs": len(folded["at_+95"]["overlaps"]),
                                        "touching_pairs_0_mm3": pairs(folded["at_+95"]["touching_counted"]),
                                        "outer_vs_inner_overlap_mm3": {k: round(v, 3) for k, v in folded["outer_vs_inner_blade_overlap_mm3"].items()},
                                        "note": "+95 deg is the design fold direction (the pad meets the facet: touching, 0 mm3); -95 deg drives the outer "
                                                "blade into the inner one"},
            "after_save_close_reopen": {"overlapping_pairs": len(i["after_reopen"]["overlaps"]), "touching_pairs_0_mm3": pairs(i["after_reopen"]["touching_counted"]),
                                        "open_errors": d["reopen"]["open_errors"], "rebuild_errors": d["reopen"]["whats_wrong_count"]}},
        "step_export_reimport": {"schema": d["step_export"]["schema"], "components_with_one_solid": d["step_reimport"]["components_with_a_solid"],
                                 "largest_volume_deviation_from_native": d["step_reimport"]["largest_deviation_from_native_volume"],
                                 "own_bound": d["step_reimport"]["tolerance"], "within_own_bound": d["step_reimport"]["ok"],
                                 "note": "the bound was set before the run and not loosened; the deviation is 0.10 mm3 on one hub half"},
        "pictures": [Path(p).name for p in d["pictures"]["files"]],
        "pictures_note": "to scale, kept in the owner-private package",
        "sides": {"suction": d["frames"]["sides"]["suction"], "pressure": d["frames"]["sides"]["pressure"],
                  "why": "the outer blade's camber is convex toward +z, the side the pin axis points to"},
    }
    text = json.dumps(out, indent=1) + "\n"
    assert not re.search(r"[A-Za-z]:\\\\|/home/|Users", text), "a machine path would be published"
    (HERE / "solidworks_R13.json").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
