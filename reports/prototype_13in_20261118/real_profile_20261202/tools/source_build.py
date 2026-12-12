"""The source blade from the owner's PE0 file: reconstruction, checks against the file, baselines, polar tasks.

    ./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/source_build.py

Writes ``source_geometry.json`` here (provenance, conventions, check bands, what printing changes at each size,
differences from the project template: no station table) and, privately, the designs ``src-asis`` (the
reconstruction at its own size, no print change) and one printable parent per rotor size, with the polar tasks of
their span anchors (``tasks_baseline.json``).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402
from pyfoldable.prototype import cad, clevis, source_blade as sb  # noqa: E402

src = cm.source()
geo, first, second = src
tip = sb.source_tip_m(geo)
check = sb.reconstruction_check(geo, first, second)
asis = sb.design(geo, first, second, name="src-asis")
cm.save_private("src-asis", asis)
tasks = [{"design": "src-asis", "anchors": cm.baseline_anchors(asis, geo)}]
xs = np.linspace(geo.hub_transition_m / tip, sb.OUTER_FRACTION, 60)
sizes = []
for dims in cm.polar_sizes():
    d = cm.parent(dims, src=src)
    cm.save_private(d.name, d)
    tasks.append({"design": d.name, "anchors": cm.baseline_anchors(d, geo)})
    R = d.planform.tip_radius_mm
    chord = np.array([d.section(x * R)[0] for x in xs])
    t_src = np.array([sb.thickness_ratio(asis, x * asis.planform.tip_radius_mm) for x in xs]) * chord
    t_new = np.array([sb.thickness_ratio(d, x * R) for x in xs]) * chord
    te = np.array([(lambda p: p[0, 1] - p[-1, 1])(cad.printable_profile(d, 1.0, radius_mm=x * R)) for x in xs]) * chord
    floor, capped = t_new > t_src * (1 + 1e-6), te < cm.RULE.te_mm * (1 - 1e-6)
    sizes.append({"design": d.name, "tip_radius_mm": R, "diameter_mm": d.planform.diameter_mm, "design_sha256": d.identity,
                  "span_fraction_thickened_to_floor": float(floor.mean()), "span_fraction_edge_below_rule": float(capped.mean()),
                  "thickness_gain_at_tip_station": float(t_new[-1] / t_src[-1]), "edge_mm_at_tip_station": float(te[-1]),
                  "edge_over_thickness_band": [round(float((te / t_new).min()), 2), round(float((te / t_new).max()), 2)]})
(cm.PRIVATE / "tasks_baseline.json").write_text(json.dumps(tasks, indent=1), encoding="utf-8")

ref = clevis.reference_design(cm.ROOT)
a13 = cm.load_private("src-R165.1-print")
x13 = np.linspace(0.20, 0.98, 40)
band = lambda v: [round(float(min(v)), 2), round(float(max(v)), 2)]                                                           # noqa: E731
doc = {
    "schema": "pyfoldable.prototype.source_geometry/1", "physical_qualification": False,
    "source": {"file": "13x55MR-PERF.PE0 (owner upload; private, not redistributed)", "sha256": geo.source_sha256, "title": geo.title,
               "version": geo.version, "simulation_date": str(geo.simulation_date), "stations_in_file": len(geo.stations),
               "importer": "pyfoldable.core.apc_pe0.parse_apc_pe0 (this tree)",
               "declared": {"blades": geo.blade_count, "radius_in": round(geo.radius_m / 0.0254, 4), "last_station_in": round(tip / 0.0254, 4),
                            "hub_radius_in": round(geo.hub_radius_m / 0.0254, 4), "hub_transition_in": round(geo.hub_transition_m / 0.0254, 4),
                            "sections": [{"id": t.airfoil_id, "transition_r_over_R": round(t.station_m / tip, 4)}
                                         for t in sorted(geo.airfoil_transitions, key=lambda t: t.station_m)],
                            "notes": list(geo.notes)}},
    "sections_used": {
        "first": {"id": first.id, "source": cm.E63_URL, "file_sha256": cm.E63_SHA256, "coordinate_sha256": cm.airfoil_coordinate_sha256(first),
                  "note": "public UIUC coordinate file, fetched 2026-12-02; kept outside the repository (private folder), pinned by hash"},
        "second": {"id": second.id, "source": "project catalog (pyfoldable/data/airfoils)", "coordinate_sha256": cm.airfoil_coordinate_sha256(second),
                   "note": "the file's own note names APC12 as equivalent to NACA 4412; the manufacturer's engineering page describes "
                           "its sections as modified forms of familiar airfoils, so this is an equivalent, not the vendor's coordinates"}},
    "conventions": {
        "units": "file in inches and degrees; designs in mm, scaled by one factor to the requested diameter",
        "radial_reference": "the table's last station is the tip (the RADIUS line is that value rounded; the nominal 6.5 in is not used)",
        "span_used_r_over_R": [round(geo.hub_transition_m / tip, 4), sb.OUTER_FRACTION],
        "chord_and_twist": "chord between the mould's leading- and trailing-edge parting lines; twist is that line's angle, the section "
                           "is turned about its leading edge (trailing edge lower)",
        "stacking": "leading-edge parting line at x = -SWEEP (project x is + toward the trailing edge), z = RAKE",
        "thickness_rule": sb.THICKNESS_RULE, "blend_law": sb.BLEND_LAW},
    "check_against_file": {k: v for k, v in check.items() if k != "rows"},
    "check_reading": "max thickness is met by construction. The highest point of the top surface separates the two readings of the "
                     "scaling rule: with the camber line kept (used here) it is closer to the file than with every ordinate scaled. "
                     "The area ratio falls below 1 toward the tip in the second section's zone: the file's sections are fuller than "
                     "the scaled NACA 4412 there, which a finite moulded trailing edge or a thicker aft region would explain; the file "
                     "does not say which, and the reconstruction does not add either",
    "baselines": {
        "src-asis": {"what": "the reconstruction at its own size, no print change: the source-derived nonfolding baseline",
                     "diameter_mm": asis.planform.diameter_mm, "design_sha256": asis.identity},
        "printable": {"what": "one printable nonfolding parent per rotor size",
                      "print_rule": {"te_mm": cm.RULE.te_mm, "te_fraction_of_thickness": cm.RULE.te_fraction,
                                     "min_thickness_mm": cm.RULE.min_thickness_mm, "te_blend_start": cm.RULE.te_blend_start},
                      "manufacturing_changes": [
                          "scaled by one factor to the family's diameter (twist and normalised source sections unchanged)",
                          f"sections thinner than {cm.RULE.min_thickness_mm} mm (three extrusion widths of the declared 0.4 mm nozzle) "
                          "thickened to it about the camber line",
                          f"trailing edge opened to {cm.RULE.te_mm} mm, but to no more than {cm.RULE.te_fraction:.0%} of the local section "
                          f"thickness, from x/c {cm.RULE.te_blend_start} on, symmetric about the camber line",
                          f"stations end at {sb.OUTER_FRACTION} R and that section is carried to R (the source tip runs out to a point)",
                          "placeholder hub cylinder and root taper inboard of the hub transition (no motor interface is declared)"],
                      "note": "the rule's sizes are absolute, so each rotor size has its own sections and its own polar set; the "
                              "earlier template study scaled the trailing edge with the blade instead",
                      "sizes": sizes}},
    "against_project_template_13in_0p20_to_0p98R": {
        "chord_ratio": band([a13.section(x * 165.1)[0] / ref.section(x * 165.1)[0] for x in x13]),
        "twist_difference_deg": band([a13.section(x * 165.1)[1] - ref.section(x * 165.1)[1] for x in x13]),
        "thickness_ratio_source": band([sb.thickness_ratio(asis, x * asis.planform.tip_radius_mm) for x in x13]), "thickness_ratio_template": 0.12,
        "quarter_chord_x_mm": band([cad.quarter_chord(a13, x * 165.1)[0] for x in x13]),
        "quarter_chord_z_mm": band([cad.quarter_chord(a13, x * 165.1)[1] for x in x13])},
    "polar_anchors_r_over_R": [round(x, 4) for x in cm.anchor_fractions(geo)],
    "private_outputs": "outputs/private/source/ (designs with the station table, section coordinates, polar tables, solids): not committed"}
(cm.HERE / "source_geometry.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
for s in sizes:
    print(f"R {s['tip_radius_mm']:6.1f}  floor {s['span_fraction_thickened_to_floor']:.2f}  edge<rule {s['span_fraction_edge_below_rule']:.2f}  "
          f"tip gain {s['thickness_gain_at_tip_station']:.2f}  edge at tip {s['edge_mm_at_tip_station']:.2f} mm")
print("tasks", len(tasks), "designs,", sum(len(t["anchors"]) for t in tasks), "anchors")
