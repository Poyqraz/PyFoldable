"""Write FE_NOTES.md of this record from the contact-solution files (second model) and the first model's files.

    ./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/tools/fe_notes.py

Every table is read from ``fe_ct4/fe_cases.json`` and ``fe_ct1/fe_cases.json`` here and, for the comparison with the
first model, from ``../clevis_surface_strength_20261127/fe_ct4/fe_cases.json``. Runs that did not converge, are out of
balance or failed stay in the tables. Nothing here is measured.
"""
import json
from pathlib import Path

from pyfoldable.prototype import clevis, clevis_kit
from pyfoldable.prototype import design as pd

here = Path(__file__).resolve().parents[1]
base = here.parent
AX = "xyz"


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def f(x, n=2):
    return "—" if x is None else f"{x:.{n}f}"


def vec(v):
    return "(" + ", ".join(f"{x:g}" for x in v) + ")"


def run_rows(fe):
    allow = clevis_kit._fe_allowables(fe)
    rows = []
    for n, r in fe["runs"].items():
        eq, pin, ld = r.get("equilibrium") or {}, r.get("pin") or (r.get("spec") or {}), (r.get("load") or {}).get("force_n") or (r.get("spec") or {}).get("force")
        ok = clevis_kit.fe_run_ok(r)
        d = clevis_kit.fe_demands(r, allow) if ok else None
        kind, detail = (None, None) if ok else clevis_kit.fe_failure(r)
        rows.append({"name": n, "ok": ok, "pin": f"{pin.get('material', pin.get('pin_mat', '?'))} Ø{pin.get('diameter_mm', pin.get('pin_d', 0)):g}",
                     "force": ld, "model": r.get("material_model", (r.get("spec") or {}).get("material", "?")), "r": r, "d": d,
                     "res": (eq.get("residual_force_ratio"), eq.get("residual_moment_ratio")), "why": None if ok else f"{kind}: {str(detail)[:140]}"})
    return rows


def run_table(rows):
    out = ["| Run | Pin | Force (x, y, z) [N] | Material | Result | Residual F / M | Tab along load [mm] | Contacts carrying load | Pin axial restraint [N] | Solve [s] |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for w in rows:
        r = w["r"]
        res = " / ".join("—" if x is None else f"{100 * abs(x):.2f} %" for x in w["res"])
        out.append(f"| `{w['name']}` | {w['pin']} | {vec(w['force']) if w['force'] else '—'} | {w['model']} | "
                   + ("counts" if w["ok"] else f"**does not count** ({w['why']})") + f" | {res} | "
                   + (f(r["tab"]["along_load_mm"], 3) if w["ok"] else "—") + " | " + (", ".join(clevis_kit._closed_contacts(r)) if w["ok"] else "—")
                   + f" | {f(clevis_kit._pin_axial_n(r), 3) if w['ok'] else '—'} | {r.get('seconds', '—')} |")
    return "\n".join(out)


def demand_table(rows):
    out = ["| Run | In-plane tension [MPa] (zone) | Across-layer tension [MPa] (zone) | Across-layer compression [MPa] | Interlayer shear [MPa] (zone) | "
           "Printed pin: across-layer tension / shear [MPa] | Governing (share of its declared value) |", "|---|---|---|---|---|---|---|"]
    for w in rows:
        d = w["d"]
        if not d:
            continue
        g = d["governing"]
        pin = "—" if "pin_across_layer_tension" not in d else f"{f(d['pin_across_layer_tension']['mpa'], 1)} / {f(d['pin_interlayer_shear']['mpa'], 1)}"
        out.append(f"| `{w['name']}` | {f(d['in_plane_tension']['mpa'], 1)} ({d['in_plane_tension']['zone']}) | "
                   f"{f(d['across_layer_tension']['mpa'], 1)} ({d['across_layer_tension']['zone']}) | {f(d['across_layer_compression']['mpa'], 1)} | "
                   f"{f(d['interlayer_shear']['mpa'], 1)} ({d['interlayer_shear']['zone']}) | {pin} | "
                   f"{g['criterion']} at {g['zone']}: {100 * g['ratio_to_allowable']:.0f} % of {g['allowable_mpa']:g} MPa |")
    return "\n".join(out)


def step_table(steps):
    out = ["| Test, step, pin | Force vector [N] | Arm → moment [N·mm] | Pins solved (missing) | Tab along load per pin [mm] | Contacts carrying load | "
           "Governing demand, zone, share with SF |", "|---|---|---|---|---|---|---|"]
    for c in steps:
        arm = "none (collinear)" if c["arm_mm"] is None else f"{c['arm_mm']:.1f} → {c['moment_nmm']:.1f}"
        if c.get("run") is None:
            out.append(f"| {c['step']} | {vec(c['force_n'])} | {arm} | **unsolved** (missing {c['pins_missing_mm']}) | — | — | — |")
            continue
        closed = sorted(set().union(*c["closed_contacts"].values()))
        out.append(f"| {c['step']} | {vec(c['force_n'])} | {arm} | {c['pins_solved_mm']} ({c['pins_missing_mm'] or 'none'}) | "
                   + "; ".join(f"Ø{k}: {v:.3f}" for k, v in sorted(c["tab_along_load_mm"].items())) + f" | {', '.join(closed)} | "
                   f"{c['criterion']} {c['demand_mpa']:.1f} MPa, {c['zone']}, {100 * c['utilisation_with_safety_factor']:.0f} % |")
    return "\n".join(out)


def curves(steps, pins):
    """Load-displacement points of the printed-pin steps per test and pin, and the increment between neighbours."""
    out = []
    for test in ("pim ekseni", "stop"):
        for dia in pins:
            key = f"{dia:g}"
            pts = sorted((c["load_n"], c["tab_along_load_mm"][key]) for c in steps if c["test"] == test and c["pin_type"] == "basılı"
                         and c.get("run") is not None and key in c["tab_along_load_mm"])
            if len(pts) < 2:
                continue
            inc = "; ".join(f"{a[0]:g}→{b[0]:g} N: +{b[1] - a[1]:.3f} mm ({(b[1] - a[1]) / (b[0] - a[0]):.3f} mm/N)" for a, b in zip(pts, pts[1:]))
            out.append(f"- **{ {'pim ekseni': 'along the pin (+w)', 'stop': 'toward the stop (+u)'}[test] }, printed pin Ø{key}**: "
                       + ", ".join(f"{F:g} N: {u:.3f} mm" for F, u in pts) + f". Increments: {inc}.")
    return "\n".join(out) or "No test has two solved steps with the same pin."


def ortho_pairs(rows):
    by = {w["name"]: w for w in rows if w["ok"]}
    out = ["| Case | Tab along load iso → ortho [mm] | In-plane tension iso → ortho [MPa] | Across-layer tension iso → ortho [MPa] | Interlayer shear iso → ortho [MPa] |",
           "|---|---|---|---|---|"]
    for n, w in by.items():
        o = by.get(n + "_ortho")
        if not o or not w["d"] or not o["d"]:
            continue
        g = lambda k: f"{w['d'][k]['mpa']:.1f} → {o['d'][k]['mpa']:.1f}"                           # noqa: E731
        out.append(f"| `{n}` | {w['r']['tab']['along_load_mm']:.3f} → {o['r']['tab']['along_load_mm']:.3f} | {g('in_plane_tension')} | "
                   f"{g('across_layer_tension')} | {g('interlayer_shear')} |")
    return "\n".join(out) if len(out) > 2 else "No isotropic/orthotropic pair counts yet."


def first_model_compare(new, old):
    """The tongue's across-layer stress of the first model (projected on z, the flat-tongue axis) beside the second
    model's (projected on x, the axis the on-edge tongue is printed along), for the runs both files hold."""
    out = ["| Run | Zone | First model: 'across layers' = σzz [MPa] | Second model: across layers = σxx [MPa] | Tab along load first → second [mm] |",
           "|---|---|---|---|---|"]
    for n, r in new["runs"].items():
        q = (old or {}).get("runs", {}).get(n)
        if not (clevis_kit.fe_run_ok(r) and q and clevis_kit.fe_run_ok(q)) or r.get("material_model") != q.get("material_model"):
            continue
        for zone in ("tongue_hole_side", "tongue_net_hole_to_shoulder", "tail_root"):
            a, b = (q["stress"].get(zone) or {}).get("s_across_layers_max"), (r["stress"].get(zone) or {}).get("s_across_layers_max")
            if a and b:
                out.append(f"| `{n}` ({r.get('material_model')}) | {zone} | {a[0]:.1f} | {b[0]:.1f} | {q['tab']['along_load_mm']:.3f} → {r['tab']['along_load_mm']:.3f} |")
    return "\n".join(out) if len(out) > 2 else "No run is held by both files."


def frames(name):
    geo = load(here / f"fe_{name}" / "fe_geometry.json")
    pr = geo["print"]
    return " | ".join(f"{b}: layers stack along {AX[pr[b]['axis']]} (bed normal {vec(pr[b]['bed_normal_hinge'])}, turn about v {pr[b]['turn_about_v_deg']:g}°)"
                      for b in ("clevis", "tongue", "pin"))


ct4, ct1 = load(here / "fe_ct4" / "fe_cases.json"), load(here / "fe_ct1" / "fe_cases.json")
if ct4 is None or clevis_kit._fe_allowables(ct4) is None:
    raise SystemExit("fe_ct4/fe_cases.json is missing or declares no allowables: nothing to write")
old4 = load(base / "clevis_surface_strength_20261127" / "fe_ct4" / "fe_cases.json")
rec = json.loads((base / "CT4_clevis_specimen" / "spec.json").read_text(encoding="utf-8"))
d, spec = pd.from_json(json.dumps(rec["reference_design"])), clevis.ClevisSpec(**rec["clevis"])
plan = clevis_kit.load_plan(spec, clevis_kit.PROTOCOL)
sf = d.operating.safety_factor
rows4 = run_rows(ct4)
steps = clevis_kit.fe_load_steps(ct4, ct4["geometry"]["tab_lever_mm"], sf, plan)
scr4 = clevis_kit.fe_directional_screening(ct4, sf)
scr1 = clevis_kit.fe_directional_screening(ct1, sf) if ct1 else None
old_ortho = sorted(n for n, r in (old4 or {}).get("runs", {}).items() if isinstance(r, dict) and r.get("material_model") == "orthotropic")
effect = clevis_kit.fe_pin_material_effect(ct4)


def screening(name, s):
    if not s:
        return f"- **{name}**: no screening (the reference pull of the second model does not count or is not solved)."
    dm = s["demands"]
    return (f"- **{name}** (`{s['run']}` of {s['runs_used']}" + ("" if not s["runs_missing"] else f"; **not solved: {s['runs_missing']}, so this is the pull alone**")
            + f", reference pin force {s['reference_pin_force_n']:.0f} N): governing {s['criterion']} "
            f"{s['demand_mpa']:.1f} MPa at {s['zone']} against {s['allowable_mpa']:g} MPa → screening {s['rpm_screening']:.0f} RPM with safety factor "
            f"{s['safety_factor']:g}. In the same run: in-plane tension {dm['in_plane_tension']['mpa']:.1f} MPa ({dm['in_plane_tension']['zone']}), "
            f"across-layer tension {dm['across_layer_tension']['mpa']:.1f} MPa ({dm['across_layer_tension']['zone']}), across-layer compression "
            f"{dm['across_layer_compression']['mpa']:.1f} MPa, interlayer shear {dm['interlayer_shear']['mpa']:.1f} MPa.")


text = f"""# Contact solutions with each body's own print axis (second model)

Generated by `tools/fe_notes.py` from `fe_ct4/fe_cases.json` and `fe_ct1/fe_cases.json`; the model is `tools/fe_cases.py`
(ANSYS MAPDL + PyMAPDL, gmsh tet10; the same bodies, contacts, supports, loading and convergence rule as the first
model, [clevis_surface_strength_20261127/FE_NOTES.md](../clevis_surface_strength_20261127/FE_NOTES.md)). Units mm, N,
MPa; hinge frame x = u (chord, toward the trailing edge), y = v (span, outboard), z = w (pin axis, from the pin head
to the clip). **Nothing here is measured.** Material values are exploratory: {ct4['materials'].get('exploratory_allowables')}.
A run counts only if it converged and its force and moment residuals are within 1 %.

## 1. What changed against the first model

- **Print (material) axes come from the print transform.** The first model used one constant, clevis x / tongue z /
  pin z: CT1's flat tongue. CT4's tongue is printed on edge like its clevis, so its layers stack along x. The axes
  are now `clevis.print_layer_axes(spec)`, i.e. the very rotation `clevis.print_oriented` applies to the exported
  plates, written to `fe_<joint>/fe_geometry.json` (`print`) and stored with every run (`layer_axis`, `print_frames`).
  The script stops when a geometry file does not carry them. Drawing: [print_frames.png](print_frames.png).
  - CT4: {frames('ct4')}
  - CT1: {frames('ct1')}
- **Stresses are reported in the material axes of each body**: normal stress along the stacking axis
  (`s_across_layers_max/min`), resultant shear on the layer plane (`tau_interlayer_max`) and the two principal
  stresses within the layer plane (`s_in_plane_max/min`), per zone, with the node of each peak.
- **Each experiment is solved with its own pin**: the three printed pins ({ct4['geometry']['printed_pin_diameters_mm']} mm, PLA)
  for the printed-pin steps, the steel Ø{ct4['geometry']['pin_diameter_mm']:g} pin for the metal-pin steps.

## 2. Which first-model results stand

- **Stand (isotropic runs)**: displacements, contact states and pressures, reactions, principal and von Mises
  stresses, and the across-layer projections of the **clevis** (x) and the **pin** (z), whose axes were right. An
  isotropic solution does not depend on the layer axis; only the projection of the tongue's stress did.
- **Misoriented, superseded here**: (a) the tongue's `s_across_layers_*` in every CT4 run of the first model (it is
  σzz there, not σxx); (b) every orthotropic CT4 run of the first model, because the tongue's reduced stiffness was
  put on the wrong axis: {", ".join(f"`{n}`" for n in old_ortho) or "none"}. The same holds for the other blended
  candidates of that record (CT2, CT3, CT3-t26, CT3-r2: on-edge tongues); they were rejected there and are not rerun.
- **CT1** was solved with the right axes (flat tongue); it is rerun here only so that both joints have the
  material-axis stresses from the same script.
- The first model compared one principal peak with the 40 MPa in-plane value. That screening is superseded by §4.

Tongue zones, first model beside second, for the runs both files hold:

{first_model_compare(ct4, old4)}

## 3. Runs (CT4)

{run_table(rows4)}

## 4. Material-axis demands and what they are compared with

In-plane tension is compared with the declared {ct4['materials']['exploratory_allowables']['in_plane_mpa']:g} MPa and across-layer
tension with the declared {ct4['materials']['exploratory_allowables']['interlayer_mpa']:g} MPa (for a printed pin, which is
printed upright, bending tension is across its layers). **No value is declared for compression across the layers or
for shear on the layer plane; those two are reported as demands only**, and no combined (composite) failure
criterion is applied. All values are nodal peaks: at sharp edges they grow with mesh refinement.

{demand_table(rows4)}

Screening at each joint's own reference loads (6000 RPM reference case; a screening figure, never a limit):

{screening('CT4', scr4)}
{screening('CT1', scr1)}

## 5. The protocol's steps, each with the pin it is run with

{step_table(steps)}

Initial state of every run: pin centred in its holes, tongue centred in the slot, stop tail touching its wall, no
gravity. The tab displacement therefore **includes the take-up of the free play** and depends on where the parts
really start; the increments between steps are what a measurement can be compared with:

{curves(steps, ct4['geometry']['printed_pin_diameters_mm'])}

The pin's own flexibility at the same fit (a steel pin at a printed pin's diameter is not a hardware configuration):

{chr(10).join(f"- force {vec(e['force_n'])} N, pin Ø{e['pin_mm']:g}: tab {e['tab_printed_mm']:.3f} mm with the printed pin (`{e['printed_run']}`), {e['tab_steel_mm']:.3f} mm with a steel pin of the same diameter (`{e['steel_run']}`)." for e in effect) or "- no pair of runs counts yet."}

## 6. Orthotropic sensitivity with the corrected axes

Across-layer E and G reduced (exploratory factor); the same loads as their isotropic twins:

{ortho_pairs(rows4)}

## 7. Pin retention

The model holds one pin end node along the axis; this stands for the head and the clip. The column "Pin axial
restraint" of §3 is the force that restraint carries. The clip's sideways escape from its groove and the head's
seating on the cheek are **not modelled**.

## 8. Runs that do not count

{chr(10).join(f"- `{w['name']}`: {w['why']}" for w in rows4 if not w['ok']) or "- none"}

A run that does not count is an unresolved numerical case. It is not a prediction of failure at that load.
"""
if ct1:
    text += f"""
## 9. CT1 with the second model

{run_table(run_rows(ct1))}

{demand_table(run_rows(ct1))}
"""
(here / "FE_NOTES.md").write_text(text, encoding="utf-8")
print("FE_NOTES.md", len(text.splitlines()), "lines; CT4 runs", len(rows4), "counting", sum(w["ok"] for w in rows4))
