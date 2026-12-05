"""Pivot hardware of the selected design: the stack's dimensions that decide whether it can be assembled, and the washer options.

    ./venv/bin/python reports/prototype_13in_20261118/profile_assembly_20261205/tools/hardware.py A1

Arithmetic on nominal sizes and on the seat support measured on the built clevis (``design.py solids``): no part is
purchased or measured, and a size is "verified" only where a source read on 2026-12-05 is named. Writes ``hardware.json``.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alt  # noqa: E402
from pyfoldable.prototype import clevis_kit  # noqa: E402

HERE = alt.HERE
STEEL = 7.85e-3                                               # g/mm3
SCREW_LENGTHS = (8, 10, 12, 14, 16, 20)                       # M5 button-head lengths as suppliers list them; 14 is not a preferred length everywhere
WASHERS = {
    "5.3 x 12 x 1.0 (reference of the model)": {
        "bore_mm": 5.3, "outer_mm": 12.0, "thickness_mm": 1.0, "for_thread": "M5",
        "source": "no standard and no catalogue source confirmed: DIN 125 A / ISO 7089 for M5 is 5.3 x 10 x 1.0 (below). Whether a 12 mm washer with a 5.3 bore "
                  "can be bought is open", "verified": False},
    "5.3 x 10 x 1.0 (DIN 125 A / ISO 7089, M5)": {
        "bore_mm": 5.3, "outer_mm": 10.0, "thickness_mm": 1.0, "for_thread": "M5",
        "source": "standard sizes from memory of the standard; not read from a sheet on this date", "verified": False},
    "6.4 x 12 x 1.6 (Bossard BN 715, DIN 125 A, M6)": {
        "bore_mm": 6.4, "outer_mm": 12.0, "thickness_mm": 1.6, "for_thread": "M6",
        "source": "Bossard sheet B6_BN715 (https://www.tme.eu/Document/0c32a32bb5cff9506416351ed83b0f63/B6_BN715.pdf), read 2026-12-05: BN 715, DIN 125 A, "
                  "~ISO 7089, flat washers without chamfer, steel 140 HV, zinc plated blue; article 1761773 for thread M6: d1 6.4, d2 12, s 1.6. The sheet gives "
                  "no tolerances", "verified": True},
}


def main(key: str):
    c = alt.context(key)
    a = json.loads((c["out"] / "alternative_full.json").read_text(encoding="utf-8"))
    hw = clevis_kit.PIVOT_HARDWARE[alt.PIVOT]
    T = a["spec"]["thickness_mm"]
    seat_r, cove = a["seat"]["radius_mm"], a["seat"]["cove_mm"]
    sleeve, screw, nut = hw["sleeve"], hw["screw"], hw["nut"]
    play = sleeve["length_over_knuckle_mm"]
    L = T + play["nominal"]
    ro, ri = 0.5 * sleeve["outer_diameter_mm"], 0.5 * sleeve["bore_mm"]
    shank = 5.0                                                  # M5 major diameter, nominal
    out = {"schema": "pyfoldable.prototype.pivot_hardware/1", "physical_qualification": False, "design": a["name"], "pivot": alt.PIVOT,
           "status": "provisional sizes: nothing purchased or measured",
           "sleeve": {"outer_diameter_mm": 2 * ro, "bore_mm": 2 * ri, "length_mm": L, "length_rule": "measured knuckle thickness + 0.15 mm (largest 0.35 mm)",
                      "wall_mm": ro - ri, "end_face_ring_mm2": math.pi * (ro * ro - ri * ri), "in_hole_of_mm": a["spec"]["pin_diameter_mm"] + a["spec"]["hole_clearance_mm"],
                      "mass_g": STEEL * math.pi * (ro * ro - ri * ri) * L,
                      "note": "the sleeve is the pin: both blades turn on it; its length, not the screw's torque, sets the axial play"},
           "screw": {**screw, "shank_diameter_mm": shank, "in_sleeve_bore_radial_play_mm": ri - 0.5 * shank},
           "nut": {**nut, "bearing_radius_mm": 0.5 * nut["across_flats_mm"]},
           "seat": {"ring_radius_mm": seat_r, "cove_mm": cove, "flat_ring_width_mm": seat_r - 0.5 * a["spec"]["hole_diameter_mm"] if "hole_diameter_mm" in a["spec"]
                    else seat_r - 0.5 * (a["spec"]["pin_diameter_mm"] + a["spec"]["hole_clearance_mm"])},
           "washers": {}}
    for name, w in WASHERS.items():
        rb, rw, t = 0.5 * w["bore_mm"], 0.5 * w["outer_mm"], w["thickness_mm"]
        ecc = rb - 0.5 * shank                                   # the washer is centred by the screw only
        grip = L + 2.0 * t
        need = grip + nut["height_mm"] + 0.8                     # one pitch beyond the nut
        length = next((x for x in SCREW_LENGTHS if x >= need), None)
        sup = (a["seat_support"].get("washer_12mm") if abs(w["outer_mm"] - 12.0) < 1e-9 else a["seat_support"].get("washer_10mm")) or {}
        findings = []
        hole_r = 0.5 * (a["spec"]["pin_diameter_mm"] + a["spec"]["hole_clearance_mm"])
        if rw - hole_r < 1.5:
            findings.append(f"it reaches only {rw - hole_r:.2f} mm beyond the pin hole: the retaining ring on the cheek is that narrow (the 12 mm washers reach {6.0 - hole_r:.2f} mm)")
        if rw + ecc > seat_r:
            findings.append(f"off centre by its bore play ({ecc:.2f} mm) the rim leaves the flat ring by {rw + ecc - seat_r:.2f} mm and climbs the cove: it must be centred "
                            f"within {seat_r - rw:.2f} mm when the screw is tightened")
        if ro - rb - ecc < 0.3:
            findings.append(f"off centre it bears on the sleeve's end over {max(ro - rb - ecc, 0.0):.2f} mm on one side (nominal {ro - rb:.2f} mm)")
        if 0.5 * nut["across_flats_mm"] - rb - ecc < 0.3:
            findings.append(f"the thin nut's flats cover its bore by {0.5 * nut['across_flats_mm'] - rb:.2f} mm (centred) and {max(0.5 * nut['across_flats_mm'] - rb - ecc, 0.0):.2f} mm "
                            "(off centre): a wider nut or a second, smaller washer under the nut would be needed")
        if length is None or length not in (8, 10, 12, 16, 20):
            findings.append(f"needs a screw of {need:.1f} mm under the head: {length} mm is not a preferred length everywhere; 16 mm leaves {16 - grip - nut['height_mm']:.1f} mm beyond the nut")
        out["washers"][name] = {
            **w, "radial_play_on_screw_mm": ecc, "mass_each_g": STEEL * math.pi * (rw * rw - rb * rb) * t,
            "on_sleeve_end_ring_width_mm": {"centred": min(ro, rw) - max(rb, ri), "off_centre_least": max(ro - rb - ecc, 0.0)},
            "under_screw_head_ring_width_mm": {"centred": 0.5 * screw["head_diameter_mm"] - rb, "off_centre_least": 0.5 * screw["head_diameter_mm"] - rb - ecc},
            "under_nut_ring_width_mm": {"centred": 0.5 * nut["across_flats_mm"] - rb, "off_centre_least": max(0.5 * nut["across_flats_mm"] - rb - ecc, 0.0)},
            "on_seat": {"rim_margin_in_flat_ring_mm": {"centred": seat_r - rw, "off_centre": seat_r - rw - ecc},
                        "ring_width_on_cheek_mm": rw - 0.5 * (a["spec"]["pin_diameter_mm"] + a["spec"]["hole_clearance_mm"]),
                        "supported_share": {s: (sup.get(s) or {}).get("supported_share") for s in ("plus_w", "minus_w")},
                        "proud_inside_ring_mm3": {s: (sup.get(s) or {}).get("proud_inside_ring_mm3") for s in ("plus_w", "minus_w")}},
            "stack": {"grip_mm": grip, "screw_length_needed_mm": need, "screw_length_mm": length,
                      "beyond_nut_mm": None if length is None else length - grip - nut["height_mm"],
                      "above_head_side_face_mm": t + screw["head_height_mm"], "above_nut_side_face_mm": play["nominal"] + t + nut["height_mm"] + (0 if length is None else max(length - grip - nut["height_mm"], 0.0))},
            "findings": findings,
            "verdict": ("fits as drawn" if not findings else "candidate with conditions: see findings") + ("" if w["verified"] else "; its size is not confirmed on a sheet or a part")}
    out["tool_access"] = {"screw": "hexagon socket 3 mm in the button head (ISO 7380-1 M5, from memory: not checked), from the head side along the pin axis",
                          "nut": "8 mm open spanner on the thin nut, from the side: the nut stands on the washer above the blade surface",
                          "free_length_checked_mm": 30.0, "note": "access cylinders along the pin axis were checked free, open and folded, for the reference joint "
                                                                 "(seat_retention_20261204, section 5); the seats and the pin place are unchanged here"}
    out["what_stays_open"] = ["no part purchased or measured; washer and sleeve sizes to be confirmed on the parts in hand",
                              "that the nut stays tight (thread lock or a prevailing-torque nut, which is taller) is not assessed",
                              "the sleeve is cut or selected to the MEASURED knuckle thickness: the printed thickness decides the play",
                              "a fused ring on the pin (the contact model) against a clamped washer (the hardware): the model's ring stands for the washer clamped on the "
                              "sleeve's end, which is one body with the sleeve only while the screw is tight"]
    (HERE / "hardware.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    for name, w in out["washers"].items():
        print(name, "|", w["verdict"], "| screw", w["stack"]["screw_length_mm"], "| rim margin", round(w["on_seat"]["rim_margin_in_flat_ring_mm"]["off_centre"], 2),
              "| support", w["on_seat"]["supported_share"], "|", len(w["findings"]), "findings")


if __name__ == "__main__":
    main(sys.argv[1])
