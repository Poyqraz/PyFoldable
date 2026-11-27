"""Write FE_NOTES.md from the contact solutions beside it, so every number in it comes from a run record.

    ./venv/bin/python reports/prototype_13in_20261118/clevis_surface_strength_20261127/tools/fe_notes.py <candidate> [<other> ...]

Reads ``fe_ct1/fe_cases.json`` and ``fe_<candidate>/fe_cases.json`` (lower case). A run that did not converge or does
not balance is listed as such and never used in a comparison; a comparison whose runs are missing says so.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pyfoldable.prototype import clevis_kit

OUT = Path(__file__).resolve().parents[1]
QUANT = (("tab_along_load_mm", "tab displacement along the load [mm]", 4), ("tongue_hole_side_s1_mpa", "σ1, side of the tongue hole [MPa]", 2),
         ("cheek_hole_s1_mpa", "σ1, cheek hole edge [MPa]", 2), ("cheek_root_s1_mpa", "σ1, cheek root [MPa]", 2),
         ("tail_root_s1_mpa", "σ1, stop tail root [MPa]", 2), ("pin_tongue_pressure_max_mpa", "largest pin/tongue contact pressure [MPa]", 1),
         ("pin_bending_szz_max_mpa", "pin bending σzz [MPa]", 1), ("stop_force_n", "stop contact force [N]", 2))


def load(name):
    try:
        return json.loads((OUT / f"fe_{name.lower()}" / "fe_cases.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def n(x, d=2):
    return "—" if not isinstance(x, (int, float)) else f"{x:.{d}f}"


def compare(title, c):
    """One derived comparison (quantity -> {run a: value, run b: value, change_percent}) as a table, or a line saying
    that its runs are missing."""
    if not c:
        return f"*{title}: one or both runs are missing or were not counted; no comparison.*\n"
    a, b = [k for k in next(iter(c.values())) if k != "change_percent"]
    rows = [f"| {label} | {n(c[key][a], d)} | {n(c[key][b], d)} | {n(c[key]['change_percent'], 1)} % |" for key, label, d in QUANT if key in c]
    return f"**{title}** (`{a}` → `{b}`)\n\n| Quantity | `{a}` | `{b}` | Change |\n|---|---|---|---|\n" + "\n".join(rows) + "\n"


def runs_table(fe):
    rows = ["| Run | Force (x, y, z) [N] | Pin | Friction | Material | Contact mesh | Nodes | Iterations (step 1, total) | Residual force / moment | Weak springs' share | Counted |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in fe["runs"].items():
        if not isinstance(r, dict) or "equilibrium" not in r:
            kind, detail = clevis_kit.fe_failure(r)
            why = {"solver": "MAPDL logged: " + detail, "interrupted": "MAPDL ended with no error logged"}.get(kind, detail)
            rows.append(f"| {name} | — | — | — | — | — | — | — | — | — | **no solution**: {why} |")
            continue
        e, pin = r["equilibrium"], r["pin"]
        rows.append(f"| {name} | " + ", ".join(f"{x:g}" for x in r["load"]["force_n"]) + f" | {pin['material']} Ø{pin['diameter_mm']:g} | {r['friction']:g} | "
                    f"{r['material_model']} | {r['mesh']['h_contact_mm']:g} mm | {sum(r['mesh']['nodes'].values())} | "
                    + ", ".join(str(i) for i in r["equilibrium_iterations"]) + f" | {100 * abs(e['residual_force_ratio']):.4f} % / {100 * abs(e['residual_moment_ratio']):.4f} % | "
                    f"{100 * abs(e['spring_force_ratio']):.3f} % | {'yes' if clevis_kit.fe_run_ok(r) else '**no**'} |")
    return "\n".join(rows)


def contact_table(r):
    rows = ["| Pair | Sticking / sliding / open near / open far [elements] | Largest pressure [MPa] | Largest penetration [mm] | Closed area [mm²] | Force on the contact side (x, y, z) [N] | Closest approach of the faces [mm] |",
            "|---|---|---|---|---|---|---|"]
    for name, c in r["contacts"].items():
        s, gap = c["status_elements"], (c.get("closest_approach") or {}).get("mm")
        rows.append(f"| {name} | {s['sticking']} / {s['sliding']} / {s['open_near']} / {s['open_far']} | {n(c['pressure_max_mpa'], 1)} | {n(c['penetration_max_mm'], 4)} | "
                    f"{n(c['closed_area_mm2'], 1)} | " + ", ".join(n(x, 1) for x in c["force_on_contact_side_n"]) + f" | {n(gap, 3)} |")
    return "\n".join(rows)


def peaks_table(fe, labels):
    rows = ["| Run | Zone | σ1 [MPa] | At (x, y, z) [mm] |", "|---|---|---|---|"]
    for lab in labels:
        r = fe["runs"].get(lab)
        if not clevis_kit.fe_run_ok(r):
            rows.append(f"| {lab} | *not solved or not counted* | — | — |")
            continue
        zones = {}
        for key, z in r["stress"].items():
            zone = key[:-4] if key.endswith(("_pos", "_neg")) else key
            if zone in clevis_kit.FE_ZONES and z and (zone not in zones or z["s1"][0] > zones[zone][0]):
                zones[zone] = z["s1"]
        for zone, s in sorted(zones.items(), key=lambda kv: -kv[1][0])[:4]:
            rows.append(f"| {lab} | {zone} | {s[0]:.1f} | " + ", ".join(f"{x:g}" for x in s[1:4]) + " |")
    return "\n".join(rows)


def section(name, fe):
    d, ref = fe["derived"], fe["derived"]["reference"]
    pr, sp = ref["pull_ref"], ref["stop_protocol"]
    out = [f"## {name}\n", f"Joint `{fe['geometry']['kit_sha256'][:12]}`; reference resultants ({ref['from']}): pin force {ref['pin_force_n']:.1f} N, seating "
           f"{ref['seating_moment_nmm']:.0f} N·mm, pin couple {ref['pin_couple_nmm']:.0f} N·mm, {ref['pin_axial_force_n']:.1f} N along the pin. "
           f"Not counted: {', '.join(d['not_converged_or_failed']) or 'none'}.\n", runs_table(fe), ""]
    r = fe["runs"].get(pr)
    if clevis_kit.fe_run_ok(r):
        e = r["equilibrium"]
        out += [f"\n**Contact state at the reference pull (`{pr}`)**\n", contact_table(r),
                f"\nFree bodies: residual on the tongue {', '.join(n(x, 3) for x in e['tongue_free_body_residual_n'])} N, on the pin "
                f"{', '.join(n(x, 3) for x in e['pin_free_body_residual_n'])} N (contact forces summed from the contact elements). Share of the load "
                f"taken by the hold nodes at the end of load step 1: {100 * r['springs']['step1_hold_share_of_load']:.0f} % (released in step 2; "
                f"after release only the weak springs remain).\n"]
    out += ["\n**Highest tensile peaks by zone** (nodal values; see the note on sharp edges below)\n",
            peaks_table(fe, [pr, "combined_ref", ref["stop_ref"], sp, "flap0p5", "flap2"]), ""]
    out += ["\n" + compare("Old boundary condition against the new one (pin at the hole diameter in both)", d.get("boundary_condition_old_to_new")),
            compare("Pin at the hole diameter against the real clearance", d.get("fit_zero_to_nominal_clearance"))]
    for k, c in (d.get("mesh_coarse_to_fine") or {}).items():
        out.append(compare(f"Mesh, {k}: contact size 0.6 mm against the fine mesh", c))
    out.append(compare("Mesh, pull 80 N: fine against the third level", (d.get("mesh_fine_to_finer") or {}).get("pull80")))
    for k, c in (d.get("friction_0p2_to") or {}).items():
        out.append(compare(f"Friction 0.2 against `{k}`", c))
    out.append(compare("Load stepping: three times the substeps", d.get("load_stepping_x3")))
    for k, c in (d.get("large_to_small_displacement") or {}).items():
        out.append(compare(f"Large against small displacement, {k}", c))
    for k, c in (d.get("orthotropic_from_isotropic") or {}).items():
        out.append(compare(f"Isotropic against across-layer E and G × {fe['materials']['orthotropic_ratio_across_layers']}, {k}", c))
    fl = d.get("flap")
    if fl:
        out.append("**Flap (force along the pin at the tab)**: " + "; ".join(f"{f:g} N → tilt {t:.2f}°, tab {u:.2f} mm" for f, t, u in
                                                                             zip(fl["tab_force_n"], fl["tilt_about_x_deg"], fl["tab_uz_mm"]))
                   + f". Extrapolated to zero load the faces touch at {fl['tilt_at_touch_deg_extrapolated_to_zero_load']:.2f}° ({fl['tab_uz_at_touch_mm_extrapolated']:.2f} mm "
                   "at the tab): free rocking up to there, then " + ", ".join(f"{v:.0f} N·mm/° ({k.replace('_', ' ')})" for k, v in fl["stiffness_after_touch_nmm_per_deg"].items()) + ".\n")
    c = fe["runs"].get("combined_ref")
    if clevis_kit.fe_run_ok(c):
        a = c["axial_path"]
        out.append(f"**Axial load path in the combined reference case**: applied along the pin {a['applied_fz_n']:.2f} N; on the tongue from pin friction "
                   f"{a['on_tongue_from_pin_friction_z_n']:.2f} N, from the cheek faces {a['on_tongue_from_cheek_faces_z_n']:.2f} N, from the stop and the edges "
                   f"{a['on_tongue_from_stop_and_edges_z_n']:.2f} N; on the pin from the retaining restraint (the clip) {a['on_pin_from_axial_restraint_z_n']:.2f} N and from "
                   f"friction in the cheek holes {a['on_pin_from_cheek_holes_friction_z_n']:.2f} N; clamp {a['clamp_reaction_z_n']:.2f} N.\n")
    return "\n".join(out)


def main(names):
    fes = {k: load(k) for k in ["CT1", *names]}
    any_fe = next(v for v in fes.values() if v)
    text = f"""# Contact model of the clevis/tongue specimen: what it is, how it was checked, what it does not show

Generated by `tools/fe_notes.py` from the `fe_*/fe_cases.json` files in this folder; the model is `tools/fe_cases.py`
({any_fe['solver']}). Units {any_fe['units']}; hinge frame: x chord toward the trailing edge, y span outboard, z pin
axis, origin on the pin axis at the tongue mid-plane. **Nothing here is measured**: PLA E = {any_fe['materials']['PLA'][0]:.0f} MPa,
ν = {any_fe['materials']['PLA'][1]}, exploratory allowables {any_fe['materials']['exploratory_allowables']}.

## Model

- **Bodies**: clevis part, tongue part (PLA) and a pin (steel or PLA) at its real diameter, centred in its holes.
  10-node tetrahedra; mid-side nodes of the holes and the pin lie on the true cylinders.
- **Contact** (CONTA174/TARGE170, augmented Lagrange, frictional, separation and sliding allowed, geometric gaps
  kept, no adjust-to-touch, no stabilisation damping): pin/tongue hole, pin/each cheek hole, tongue faces/cheek inner
  faces (two pairs), stop tail/pocket wall, and the remaining facing edges. Pairs are found by proximity.
- **Supports**: the clamp block is fixed. One pin end node is held along the axis; it stands for the retaining clip.
- **Load**: a force vector on a pilot node at the centre of the load-tab hole, spread over the hole nodes by RBE3.
  There is no displacement constraint at the tab. Because the tongue and the pin start out of contact, three tongue
  nodes, three pin nodes and the load point hang on weak springs; in load step 1 they are additionally held so that
  the clearances close under control, in load step 2 the holds are released and the whole force goes through the
  joint. The springs' share of the load is reported for every run.
- **Statics with large displacement**, so the dead load moves with the tab hole as a weight on a line does. Linear
  elastic. Orthotropy (across-layer stiffness reduced) is a sensitivity case only.
- **A run counts** only if the solver converged in every load step and the reactions over **all** constrained
  regions balance the applied force **and its moment about the origin** within 1 %. Failed runs stay in the file.
  A run without a solution is one of two things, and its record says which. "MAPDL ended with no error logged":
  the record cannot say why. In this work such runs were stopped from outside or ran while the 16 GB machine was
  short of memory with several solver processes at once; where they mattered they were run again, and for the
  rejected joint they were not. "MAPDL logged": the solver's own message, for example a load step that did not
  converge. Either way it is **no solution**, not a pass. The 2 N load along the pin did not converge for the blended joints it was tried on (CT2, CT4): the step
  that releases the hold nodes fails. That is why the blended kit's largest step along the pin is 1 N.

## Review of the earlier boundary conditions

The earlier model (`../clevis_development_20261126/tools/fe_mapdl.py`) put the pin at the hole diameter, applied FY on
the nodes of the tab hole and held those nodes in x and z. That constraint is a support the test does not have: it
reacts sideways force and moment at the tab. The first comparison under CT1 below solves the same case both ways.
The legacy run's `tab_constraint_ux_uz` reaction is in its `equilibrium` block. The larger difference comes from the
fit: with the real clearance the pin bears on a narrower arc, and the peaks at the holes rise.

## Sharp edges and what the peak values mean

The solids have sharp re-entrant edges: the slot's end wall against the cheek faces, the stop pocket's walls against
its roof, the edge where a thin skin ends. A nodal stress at such an edge grows with mesh refinement and is not a
section stress. The tables give those peaks **with their coordinates** so they can be told apart from the stresses at
the hole sides, which are smooth surfaces and converge. A screening figure built on a sharp-edge peak is a warning
about that detail, not a strength estimate.

"""
    for k, fe in fes.items():
        text += (section(k, fe) if fe else f"## {k}\n\n*No contact solutions of this joint in this folder.*\n") + "\n"
    text += """## What the model does not include

Measured material data, plasticity, creep, layer anisotropy beyond one sensitivity case, residual stress and voids of
the print, fatigue, the full blade (the specimen stub is loaded with the full blade's resultants at the tab), dynamic
loads, and temperature. The speeds quoted from these solutions are screening estimates, not limits.
"""
    (OUT / "FE_NOTES.md").write_text(text, encoding="utf-8")
    print("FE_NOTES written;", len(text), "chars;", {k: bool(v) for k, v in fes.items()})


if __name__ == "__main__":
    main(sys.argv[1:])
