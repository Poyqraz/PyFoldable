"""The owner-private profile review of one design: station table and continuity figures, from ``profile_stations.json``.

    python reports/prototype_13in_20261118/profile_assembly_20261205/tools/profile_review.py A1

Writes ``outputs/private/profile_assembly_20261205/PROFILE_REVIEW_<KEY>.md``. Station-level values of the source-derived
blade: private. The public record carries the joint-level values (``profile_summary.json``, ``alternatives.json``).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PRIVATE = HERE.parents[2] / "outputs/private/profile_assembly_20261205"


def main(key: str):
    p = json.loads((PRIVATE / "profile_stations.json").read_text(encoding="utf-8"))
    a = json.loads((PRIVATE / key / "alternative_full.json").read_text(encoding="utf-8"))
    s, r0, pv = p["summary"][key], p["summary"]["R0"], p["provenance"]
    f = lambda x, n=2: f"{x:.{n}f}"                                # noqa: E731
    out = [f"# Profile review: {key} · `{s['name']}` (private: station values of the source-derived blade)", "",
           "**Design values. Nothing printed, nothing measured.** Sections are the ones the generator lofts through; the built solids were measured against them "
           f"by the CAD kernel (largest distance {a['surface_check']['largest_mm']:.4f} mm, {a['surface_check']['method']}).", "",
           "## 1. Where the profile comes from", "", f"- **Kind:** {pv['kind']}.", f"- **Source file:** {pv['source_file']}, SHA-256 `{pv['source_file_sha256']}`.",
           "- **Inferred, not given by the file:** " + "; ".join(pv["what_is_inferred"]) + ".",
           f"- **Scale from the source:** ×{pv['scale_from_source']:g}; parent `{pv['parent_design']}` (`{pv['parent_design_sha256'][:12]}`).",
           "- **Print changes of the parent against the reconstruction:** " + "; ".join(pv["print_changes_of_the_parent"]) + ".",
           "- **Frames:** " + " ".join(f"*{k}*: {v}." for k, v in pv["frames"].items()),
           "- **Lengths [mm]:** " + ", ".join(f"{k.replace('_mm', '').replace('_', ' ')} {v:.2f}" for k, v in pv["lengths"].items() if isinstance(v, float)) + f". {pv['lengths']['note']}.", "",
           "## 2. Sections at the joint's stations (one frame: the section's own chord line)", "",
           "Source: the reconstruction at this size. Parent: the printable nonfolding blade. Candidate: this design. Chord and pitch are the same in all three.", "",
           "| Station | r [mm] | r/R | chord [mm] | pitch [°] | scale k | t/c source / parent / candidate | t max [mm] parent → candidate | at x/c | camber / at x/c | TE [mm] source / parent / candidate | LE radius [% c] parent → candidate | deviation each side [mm] / [% c] |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in p["named"][key]:
        so, pa, ca = n["source"], n["parent"], n["candidate"]
        out.append(f"| {n['station']} | {f(n['radius_mm'], 1)} | {f(n['r_over_R'], 3)} | {f(n['chord_mm'])} | {f(n['pitch_deg'])} | {f(n['scale'], 3)} | "
                   f"{f(so['thickness_ratio'], 3)} / {f(pa['thickness_ratio'], 3)} / {f(ca['thickness_ratio'], 3)} | {f(pa['thickness_mm'])} → {f(ca['thickness_mm'])} | {f(ca['thickness_at_x_over_c'])} | "
                   f"{f(ca['camber_ratio'], 3)} / {f(ca['camber_at_x_over_c'])} | {f(so['te_thickness_mm'])} / {f(pa['te_thickness_mm'])} / {f(ca['te_thickness_mm'])} | "
                   f"{f(100 * pa['le_radius_over_c'])} → {f(100 * ca['le_radius_over_c'])} | {f(n['deviation_upper_mm'])} / {f(100 * n['deviation_over_chord'])} |")
    out += ["", "The leading-edge radius is read from the thickness at the three chord stations nearest the nose: an estimate for comparing sections on the same stations. "
            "The thickening scales the whole thickness distribution, so the nose radius grows with the square of the scale: about four times the parent's at the knuckle.", "",
            "## 3. What the thickening does to the surface", "",
            "| Quantity | This design | Reference R0 |", "|---|---|---|",
            f"| blend law | {s['blend_law']} | {r0['blend_law']} |",
            f"| largest thickness ratio | {f(s['thickness_ratio_max'], 3)} (parent at the pin {f(s['parent_thickness_ratio_at_pin'], 3)}) | {f(r0['thickness_ratio_max'], 3)} |",
            f"| largest deviation of each surface from the parent | {f(s['largest_deviation_each_side_mm'])} mm = {f(100 * s['largest_deviation_over_chord'])} % of the local chord | {f(r0['largest_deviation_each_side_mm'])} mm |",
            f"| transition inboard | {f(s['transition_inboard_mm'], 1)} mm = {f(100 * s['transition_inboard_over_chord'], 0)} % of the hinge chord | {f(r0['transition_inboard_mm'], 1)} mm = {f(100 * r0['transition_inboard_over_chord'], 0)} % |",
            f"| transition outboard | {f(s['transition_outboard_mm'], 1)} mm = {f(100 * s['transition_outboard_over_chord'], 0)} % of the hinge chord | {f(r0['transition_outboard_mm'], 1)} mm = {f(100 * r0['transition_outboard_over_chord'], 0)} % |",
            f"| thickened span | {f(s['thickened_span_mm'], 1)} mm = {f(100 * s['thickened_span_over_R'], 1)} % of the tip radius | {f(r0['thickened_span_mm'], 1)} mm = {f(100 * r0['thickened_span_over_R'], 1)} % |",
            f"| steepest spanwise change of the thickness | {f(s['largest_thickness_slope_mm_per_mm'], 3)} mm per mm | {f(r0['largest_thickness_slope_mm_per_mm'], 3)} |",
            f"| largest spanwise curvature of the thickness | {f(s['largest_thickness_second_derivative_per_mm'], 4)} per mm | {f(r0['largest_thickness_second_derivative_per_mm'], 4)} |",
            f"| jump of the scale's second derivative at the blend ends (inboard, outboard) | {s['scale_second_derivative_jump_at_blend_ends_per_mm2'][0]:.1e}, {s['scale_second_derivative_jump_at_blend_ends_per_mm2'][1]:.1e} per mm² | "
            f"{r0['scale_second_derivative_jump_at_blend_ends_per_mm2'][0]:.1e}, {r0['scale_second_derivative_jump_at_blend_ends_per_mm2'][1]:.1e} |",
            f"| chordwise | {s['chordwise_fade']} | the same |",
            f"| camber line | changed by at most {s['camber_line_change_over_c_max']:.1e} of the chord (none: by construction) | the same |",
            "| pitch, chord, stacking | unchanged | unchanged |", "",
            "**Steps and gaps on the two surfaces (design values).** No abrupt step: the knuckle is the thickened section itself. Gaps: "
            f"{a['surface']['face_gap_mm']} mm across the span between the two blades at the knuckle's cylindrical shoulder (both surfaces), {a['surface']['radial_gap_mm']} mm radial, "
            f"{a['surface']['axial_gap_mm']} mm on each side of the tongue (visible at the two edges, where the slot is open). Beside the cheeks the surface drops by "
            f"{a['surface']['recess_beside_cheeks_mm']} mm to the tongue's face. Exposed hardware: a button head and washer on the −w face, a washer and thin nut on the +w face, "
            "each on a flat ring of 13 mm cut into the skin (a pocket where the skin stands above the knuckle plane).", "",
            "**A ripple that remains.** Between the pin and the station just past the hole the scale rises from "
            f"{p['named'][key][2]['scale']:.3f} to {p['named'][key][3]['scale']:.3f} before it falls to the wall radius: each station takes the thickness it needs. In the spanwise "
            "curvature plot this is a short reversal of about the size of the blend-end curvature; it is in every alternative. One scale over those three stations would remove it at "
            "the cost of a slightly thicker root station. Not done here.", "",
            "## 4. Continuity", "",
            "- The blade skin of each part is one spline loft through sections 3 mm apart; the thickening is a property of the sections, not a patch on the skin. The loft is "
            "curvature-continuous along the span wherever the sections vary smoothly.",
            f"- The scale law of this design is {s['blend_law']}: its first and second derivatives are zero at both ends of each blend, so slope and curvature of the thickness do not "
            "jump where the blend meets the parent blade. The reference's cosine law has a curvature jump there (the table's last-but-three row).",
            "- Zebra stripes and curvature shading of both blade parts were captured in SolidWorks (`solidworks_" + key + "/goruntuler/16_zebra_*.png`, `17_egrilik_*.png`): stripes "
            "run through the blends without a break. They are images to look at, not a measurement.",
            "- Figures: `sections_" + key + ".png` (overlays at the six stations), `spanwise_thickness.png` (thickness ratio, thickness and its spanwise curvature for all alternatives).", ""]
    (PRIVATE / f"PROFILE_REVIEW_{key}.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
    print("written", f"PROFILE_REVIEW_{key}.md", len(out), "lines")


if __name__ == "__main__":
    main(sys.argv[1])
