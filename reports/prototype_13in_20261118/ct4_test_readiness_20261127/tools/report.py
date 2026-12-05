"""Write README.md of this record from its data files.

    ./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/tools/report.py

Numbers are read from ``fe_ct4/fe_cases.json``, ``fe_ct1/fe_cases.json``, the updated package's ``predictions.json``
and ``aero/rotor_comparison.json`` when the README is written; the prose around them is this file's.
"""
import json
from pathlib import Path

from pyfoldable.prototype import clevis_kit

here = Path(__file__).resolve().parents[1]
base = here.parent


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


ct4, ct1 = load(here / "fe_ct4" / "fe_cases.json"), load(here / "fe_ct1" / "fe_cases.json")
pred = load(base / "CT4_clevis_specimen_p2" / "predictions.json")
old = load(base / "CT4_clevis_specimen" / "predictions.json")
rc = load(here / "aero" / "rotor_comparison.json")
missing = [n for n, v in (("fe_ct4/fe_cases.json", ct4), ("../CT4_clevis_specimen_p2/predictions.json", pred),
                          ("../CT4_clevis_specimen/predictions.json", old), ("aero/rotor_comparison.json", rc)) if v is None]
if missing:
    raise SystemExit("nothing written; missing: " + ", ".join(missing))
cs, tp, sf = pred["contact_solution"], pred["test_plan"], pred["test_plan"]["safety_factor"]
AX = "xyz"


def axes(name):
    geo = load(here / f"fe_{name}" / "fe_geometry.json")
    return "not written" if not geo else ", ".join(f"{b} {AX[geo['print'][b]['axis']]}" for b in ("clevis", "tongue", "pin"))


complete = [c["step"] for c in cs["checks"] if c.get("run") and not c["pins_missing_mm"]]
incomplete = [c["step"] for c in cs["checks"] if not (c.get("run") and not c["pins_missing_mm"])]
s4, s1 = clevis_kit.fe_directional_screening(ct4, sf), clevis_kit.fe_directional_screening(ct1, sf) if ct1 else None
counted = lambda fe: sum(1 for r in fe["runs"].values() if clevis_kit.fe_run_ok(r))      # noqa: E731


def scr(name, s):
    if not s:
        return f"| {name} | not solved with the second model | — | — | — | — |"
    d = s["demands"]
    return (f"| {name} | {s['criterion']} {s['demand_mpa']:.1f} / {s['allowable_mpa']:g} MPa at {s['zone']} (`{s['run']}`) | "
            f"{d['in_plane_tension']['mpa']:.1f} ({d['in_plane_tension']['zone']}) | {d['across_layer_tension']['mpa']:.1f} ({d['across_layer_tension']['zone']}) | "
            f"{d['across_layer_compression']['mpa']:.1f} / {d['interlayer_shear']['mpa']:.1f} | {s['rpm_screening']:.0f} |")


def check_rows():
    out = []
    for c in cs["checks"]:
        if not c.get("run"):
            out.append(f"| {c['step']} | **unsolved** | — | — | — | — |")
            continue
        out.append(f"| {c['step']} | {c['pins_solved_mm']}" + (f" (missing {c['pins_missing_mm']})" if c["pins_missing_mm"] else "") + " | "
                   + (" – ".join(f"{x:.2f}" for x in c["displacement_range_mm"]) if c["displacement_range_mm"] else "—")
                   + f" | {', '.join(sorted(set().union(*c['closed_contacts'].values())))} | "
                   f"{c['criterion']} {c['demand_mpa']:.1f} / {c['allowable_mpa']:g} MPa, {c['zone']} | {100 * c['utilisation_with_safety_factor']:.0f} % |")
    return "\n".join(out)


unsolved = [c["step"] for c in cs["steps"] if c.get("run") is None]
partial = [f"{c['step']} (no run with Ø{', Ø'.join(f'{x:g}' for x in c['pins_missing_mm'])})" for c in cs["steps"] if c.get("run") and c["pins_missing_mm"]]
axial = max((c["pin_axial_force_n"] for c in cs["steps"] if c.get("run") and c.get("pin_axial_force_n") is not None and c["pin_type"] == "basılı"), default=None)


# ---- aero: CT4 against the reference blade from the stored rows (fail closed = bounds 'error')
rows = {(r["design"], r["bounds"], r["rpm"], r["J"]): r for r in rc["rows"]}
both = sorted((rpm, J) for (dn, b, rpm, J), r in rows.items() if dn == "CT4" and b == "error" and r["status"] == "ok"
              and rows[("reference", "error", rpm, J)]["status"] == "ok")
ratio = lambda key: [100.0 * (rows[("CT4", "error", *k)][key] / rows[("reference", "error", *k)][key] - 1.0) for k in both]      # noqa: E731
dT, dP = ratio("thrust_n"), ratio("power_w")
ref_cov = sum(1 for (dn, b, rpm, J), r in rows.items() if dn == "reference" and b == "error" and J >= 0.2 and r["status"] == "ok")
ct4_cov = sum(1 for (dn, b, rpm, J), r in rows.items() if dn == "CT4" and b == "error" and J >= 0.2 and r["status"] == "ok")
n_grid = sum(1 for (dn, b, rpm, J) in rows if dn == "CT4" and b == "error" and J >= 0.2)
et = {(e["design"], e["reference_rpm"], e["speed_m_s"]): e for e in rc["equal_thrust"]}


def equal_thrust(design, against="reference"):
    out = []
    for (dn, rpm, v), e in sorted(et.items(), key=lambda kv: kv[0][1:]):
        o = et.get((against, rpm, v))
        if dn == design and e["status"] == "ok" and o and o["status"] == "ok":
            out.append(100.0 * (e["power_w"] / o["power_w"] - 1.0))
    return out


def span(xs, n=1):
    return "not covered" if not xs else f"{min(xs):+.{n}f} to {max(xs):+.{n}f} %" + (f" ({len(xs)} points)" if len(xs) != 1 else " (1 point)")


options = [d for d in rc["variants_solved"] if d not in ("reference", "CT4")]
low = sorted((rpm, J) for (dn, b, rpm, J), r in rows.items() if dn == "CT4" and b == "clamp" and rpm < 6000 and r["status"] == "ok")
low_T = [100.0 * (rows[("CT4", "clamp", *k)]["thrust_n"] / rows[("reference", "clamp", *k)]["thrust_n"] - 1.0) for k in low]
low_P = [100.0 * (rows[("CT4", "clamp", *k)]["power_w"] / rows[("reference", "clamp", *k)]["power_w"] - 1.0) for k in low]
same = pred["issued_kit"]["geometry_files_identical"]
flap_rows = [c for c in cs["steps"] if c["test"] == "pim ekseni" and c.get("run")]
pin_idle = "" if not flap_rows or any(k.startswith("pin_") for c in flap_rows for v in c["closed_contacts"].values() for k in v) else (
    "- **Along the pin the model's pin carries no load** in any solved step (the tongue bears on the cheek faces and the stop), so that\n"
    "  result is the same for every pin diameter and for the steel pin: "
    + ", ".join(f"{c['load_n']:g} N: {max(c['tab_along_load_mm'].values()):.2f} mm" for c in flap_rows if c["pin_type"] == "basılı")
    + ". It follows from the centred start; a pin that starts against a hole would take load.")
effect = "; ".join(f"{'pull' if e['force_n'][1] else 'stop' if e['force_n'][0] else 'pin axis'} {max(abs(x) for x in e['force_n']):.0f} N with Ø{e['pin_mm']:g}: "
                   f"{e['tab_printed_mm']:.3f} mm printed, {e['tab_steel_mm']:.3f} mm steel at the same fit" for e in cs.get("pin_material_effect") or [])
printable = [n for n in same if not n.endswith(".step")]
covered_rpm = sorted({rpm for rpm, _ in both})
rpm_text = "no point" if not both else f"{len(both)} points at " + " and ".join(f"{r:.0f}" for r in covered_rpm) + " RPM"
gain = [x for o in options for x in equal_thrust(o, "CT4")]

text = f"""# CT4 test readiness: the printed specimen's own axes and pin, a moment-based protocol, and the aerodynamic trade (2026-11-27)

CT4 stays the experimental baseline. This record corrects the evidence and the protocol of the issued CT4 specimen
([clevis_surface_strength_20261127](../clevis_surface_strength_20261127/README.md)) and quantifies what its thickened
joint zone costs the rotor. **The CT4 geometry did not change**: joint `{pred['joint_sha256'][:12]}`. The {len(printable)} printable
files (3MF, STL) that the code writes today hold exactly what the issued ones hold (STL: the same bytes; 3MF: the same
meshes, names and placements, apart from the exporter's random object UUIDs), and the updated package carries the
issued geometry files themselves ({len(same)} files, STEP included, byte for byte).

**Physical qualification is false for everything here.** Nothing was sliced, printed or measured. Every number is
geometry, a contact solution with exploratory material values, a 2-D numerical polar or a strip-theory rotor
solution. Speeds are reference or what-if cases; none is a limit or a permitted speed.

## 1. Outcome

- **Print axes.** The contact model took the layer direction of each body from a constant that was right for CT1's
  flat tongue and wrong for CT4's on-edge tongue. It now comes from the print transform itself
  (`clevis.print_layer_axes`, the rotation `clevis.print_oriented` applies; layers stack along): CT4 {axes('ct4')};
  CT1 {axes('ct1')}. Drawing: [print_frames.png](print_frames.png). §2 of [FE_NOTES.md](FE_NOTES.md) lists which
  earlier results stand. A run counts only if its layer axes are the ones its geometry file states.
- **Screening by material axis.** In-plane tension is compared with the declared in-plane value, across-layer tension
  with the declared across-layer value; compression across the layers and shear on the layer plane are reported
  without a ratio because no value is declared for them. No composite failure criterion is applied.
- **Each experiment with its own pin.** Printed-pin steps are solved with the kit's printed pins (PLA
  Ø{" / ".join(f"{x:g}" for x in pred['pin_diameters_mm'])} in Ø{pred['geometry']['hole_diameter_mm']:g} holes), metal-pin steps with the steel pin. Of the {len(cs['checks'])} largest
  steps, {len(complete)} are solved with every pin they are run with{"" if not incomplete else " (**not complete: " + "; ".join(incomplete) + "**)"}. A step without a
  run of its own is listed as unsolved (§3).
- **Protocol revision 2 of the same parts** (`../CT4_clevis_specimen_p2/`, kit `{pred['kit_design_sha256'][:12]}`; issued kit
  `{old['kit_design_sha256'][:12]}` unchanged in `../CT4_clevis_specimen/`): low load steps, the fixture stated against
  the hinge frame and gravity, own-weight baseline, loading and unloading readings, hypotheses with what rejects them.
- **Records are judged by force and by moment about the pin** for the stop and pin-axis tests (§5).
- **Aerodynamic trade** (§6): where both blades are covered fail-closed ({rpm_text}), CT4's
  thickened zone changes thrust by {span(dT)} and shaft power by {span(dP)} at equal RPM and advance ratio; at equal
  thrust and forward speed shaft power is {span(equal_thrust('CT4'), 1)}. No revision is selected on that basis.

## 2. Material-axis screening at each joint's own reference loads (6000 RPM reference case)

| Joint | Governing demand / declared value | In-plane tension [MPa] | Across-layer tension [MPa] | Across-layer compression / interlayer shear [MPa] | Screening [RPM], SF {sf:g} |
|---|---|---|---|---|---|
{scr('CT4', s4)}
{scr('CT1', s1)}

Nodal peaks with assumed properties on one mesh: screening figures for comparing the two joints, never limits.
CT4 runs counted: {counted(ct4)} of {len(ct4['runs'])}{"" if not ct1 else f"; CT1: {counted(ct1)} of {len(ct1['runs'])}"}. Full tables, the runs that do not count and the
orthotropic sensitivity with the corrected axes: [FE_NOTES.md](FE_NOTES.md).

## 3. The protocol's largest steps, each with the pin it is run with

| Step | Pins solved [mm] | Tab displacement along the load [mm] | Contacts carrying load | Governing demand | Share of the declared value with SF {sf:g} |
|---|---|---|---|---|---|
{check_rows()}

- Every step of the plan, with its force vector, perpendicular arm, moment, per-pin displacement, contact state and
  governing zone, is in §5 of [FE_NOTES.md](FE_NOTES.md) and, in Turkish, in the package's `DENEME_PROTOKOLU.md`.
- **Steps without a run of their own** ({len(unsolved)} of {len(cs['steps'])}): {"; ".join(unsolved) or "none"}. The model says nothing about
  them; that is not a prediction of damage.{"" if not partial else " **Solved with some of the printed pins only:** " + "; ".join(partial) + "."}
- Initial state of every run: pin centred in its holes, tongue centred in the slot, stop tail on its wall, no gravity.
  The displacement includes the take-up of the free play and depends on where the parts really start; a measurement
  is compared with the **increments** between steps. Fit and pin flexibility: the tab displacement follows the pin's
  clearance (table above, per-pin values in FE_NOTES §5); the pin's own material adds little ({effect or "no comparison run"}).
- **Pin retention.** The model holds one pin end along the axis in place of the head and the clip; over the
  printed-pin steps that restraint carries at most {("%.2f N" % axial) if axial is not None else "(no run)"}. The clip's sideways escape and the head's seating are
  not modelled; the protocol asks for the clip to be checked after every trial.
{pin_idle}

## 4. Protocol revision 2 and the updated package

| | Issued kit (`CT4_clevis_specimen`) | Updated package (`CT4_clevis_specimen_p2`) |
|---|---|---|
| Kit identity | `{old['kit_design_sha256'][:12]}` (protocol 1) | `{pred['kit_design_sha256'][:12]}` (protocol {pred['protocol_revision']}) |
| Joint, specimen, plates, pins, clip | joint `{old['joint_sha256'][:12]}` | the same: {len(same)} geometry files byte-identical |
| Toward the stop, at the tab [N] | {old['test_plan']['stop_steps_n']} | {tp['stop_steps_n']} |
| Along the pin axis, at the tab [N] | {old['test_plan']['flap_steps_n']} | {tp['flap_steps_n']} |
| Span-wise pull, printed / metal pin [N] | {old['test_plan']['tension_steps_n']} / {old['test_plan']['tension_steps_metal_pin_n']} | unchanged |
| Model values behind the steps | principal peaks; steel-pin runs behind the stop and pin-axis steps | material-axis demands; each step with its own pin |
| Fixture | "blade plane horizontal / vertical" | by visible faces, in the hinge frame, with the gravity direction |
| Baseline | not stated | tongue resting under its own weight ({pred['fixture']['tongue_part_mass_g']:.1f} g solid, {pred['fixture']['own_weight_as_tab_force_n']:.3f} N equivalent at the tab), hook and string weighed |
| Readings | one deflection per force | every loading and unloading point (`readings`), three repeats |

The largest step of each test did not grow. A record written for the issued kit stays with that kit; the page and
the parser refuse it against the updated package. **Slicing is still pending**: no slicer is installed on this
machine, so neither plate was opened or sliced; the operator's preview checks are in the package's `BASKI_REHBERI.md`,
and the PNGs in `gorseller/` are CAD previews, not slicer previews.

## 5. Record checks: force and moment

A stop or pin-axis load acts on the joint as a moment about the pin. The issued check compared the force only: 6 N
toward the stop at a 100 mm arm (600 N·mm against {tp['stop_moment_at_max_nmm']:.0f} N·mm) and 1 N along the pin at 100 mm (100 against
{tp['flap_moment_at_max_nmm']:.1f} N·mm) carried no warning. Reproduced on the issued tree before the change, then fixed:

- stop and pin-axis trials are judged by `force × lever_mm` against the protocol's largest force at the tab lever;
- a trial without its arm is flagged as unverified (the tab lever is shown as an assumption, not applied silently);
- a load direction more than {clevis_kit.OFF_AXIS_TOL_DEG:g}° off the protocol's is flagged; a span-wise pull has no bending arm, and a stated
  misalignment of the pull is reported as its lateral component;
- `readings`, `off_axis_deg` and `fixture` are optional fields of record schema /2; earlier records stay valid;
- every out-of-protocol observation stays in the table with its flag. The archived CT1 contract (/1) is untouched.

## 6. Aerodynamic trade of the thickened zone

Full study: [aero/AERO_NOTES.md](aero/AERO_NOTES.md) (XFOIL sensitivity with boundary-layer evidence, rotor comparison
with locally consistent Reynolds and Mach numbers, five ways to reduce the thickness burden). Grid {rc['grid']['rpm'][0]:.0f}–{rc['grid']['rpm'][-1]:.0f} RPM ×
J {rc['grid']['advance_ratio'][0]:g}–{rc['grid']['advance_ratio'][-1]:g}, **exploratory what-if**: no motor, thrust requirement or maximum speed is declared.

| Quantity (CT4 zone against the unmodified blade) | Result |
|---|---|
| Fail-closed coverage, J ≥ 0.2 | reference {ref_cov}/{n_grid}, CT4 {ct4_cov}/{n_grid} (CT4: {rpm_text}) |
| Thrust at equal RPM and J, covered points | {span(dT)} |
| Shaft power (= torque) at equal RPM and J, covered points | {span(dP)} |
| Shaft power at equal thrust and forward speed, fail closed | {span(equal_thrust('CT4'), 1)} |
| Below {min(covered_rpm) if covered_rpm else 0:.0f} RPM | **no fail-closed number**: a thick station has no complete polar cell at the queried Reynolds number. Clamped diagnostic only (not evidence of the same grade): thrust {span(low_T)}, power {span(low_P)} |

- **"+68 %"** in the earlier record is the section drag coefficient of the thickest section at one point (Re 90 000,
  α 4°: {rc['earlier_numbers']['section_cd_alpha4_re90k_reference']} → {rc['earlier_numbers']['section_cd_alpha4_re90k_thickest']}). It is not rotor power.
- **"About 20 %"** is the profile-power term of a strip estimate. It is neither total rotor power nor a bound; in the
  rotor solutions here the total shaft power differs by the few percent of the table.
- **Non-convergence is not separation evidence by itself.** The failed cells of the earlier record were rerun over
  panels, iteration limits and continuation schedules decided before any outcome (192 runs, all stored): no setting
  recovers them as a group, and where one converges the values agree. The separation statement rests on the
  boundary-layer output of the converged runs instead: at Re 60 000 the thickest section's upper-surface skin
  friction is negative to the trailing edge at every angle solved. These are 2-D solutions with free transition at
  the declared n_crit; transition sensitivity was not varied and is the largest open question.
- **Every rotor number rests on bridged polar cells** (the reference blade's included), so the sign of the
  differences is more credible than their size.
- CT1's exposed plate steps, root block and slot are not resolved by any tool here: CT1 cannot be ranked against CT4.

Ways to reduce the thickness burden (quantified, none selected; equal thrust and forward speed, fail closed):

| Option | Shaft power against the reference blade | Shaft power against CT4 |
|---|---|---|
| CT4 (baseline) | {span(equal_thrust('CT4'), 1)} | — |
{chr(10).join(f"| {o} | {span(equal_thrust(o), 1)} | {span(equal_thrust(o, 'CT4'), 1)} |" for o in options)}

Against CT4 the options change shaft power by {span(gain, 1)} over their common points, at a cost in cheek
section and seating margin for the thinner knuckles (strength rows in AERO_NOTES Table O2) or a new planform for the
chord options. **That is not a meaningful improvement on this evidence, so no new revision is selected and CT4
remains the controlled baseline.** The open aerodynamic question is the low-Reynolds behaviour of the thick
sections, which this route cannot answer.

## 7. Solved, assumed, not done

- **Solved (numerically)**: the print frames; material-axis stresses at the reference loads (CT4: {"yes" if s4 and not s4["runs_missing"] else "pull only" if s4 else "no"};
  CT1: {"yes" if s1 and not s1["runs_missing"] else "pull only" if s1 else "no"}); {len(complete)} of the {len(cs['checks'])} largest protocol steps with every pin they are run
  with; {len(cs['steps']) - len(unsolved)} of the {len(cs['steps'])} steps of the plan with at least one pin; the rotor comparison ({rpm_text}).
- **Assumed**: PLA E, ν, the 40 / 20 MPa exploratory values and the orthotropy factor; friction 0.2; the centred
  initial state; a solid tongue for the own-weight figure; ±{pred['measurement']['single_reading_uncertainty_mm']:g} mm for one reading; n_crit and free transition.
- **Not done**: slicing; any print or measurement; mesh refinement of the second model (the first model's mesh study
  of the isotropic principal stresses stands, the material-axis peaks were not refined); the clip's sideways
  retention; allowables for across-layer compression and interlayer shear; CT4 rotor numbers where the polar
  coverage fails; the steps listed as unsolved in §3.

## 8. Files and reproduction

- `tools/fe_frames.py` → `fe_ct4|fe_ct1/fe_geometry.json` (print frames added to the first record's geometry);
  `tools/fe_cases.py` (second contact model; Windows Python with MAPDL: `python tools/fe_cases.py <fe folder> <work
  dir> <labels> port=N nproc=N`) → `fe_*/fe_cases.json`; `tools/fe_notes.py` → `FE_NOTES.md`;
  `tools/print_frames_figure.py` → `print_frames.png`; `tools/make_package.py` → `../CT4_clevis_specimen_p2/`;
  `tools/report.py` → this file; `aero/tools/*` → `aero/`.
- Run history: the first launch of the second model stopped in post-processing on a script error (a loop variable
  overwrote the clevis node mask) and was restarted from the corrected script; two runs were interrupted when their
  working folder was removed and were solved again. `fe_cases.json` holds the final run of each label; each record
  carries the hash of the script that produced it.
- The STEP bodies of the contact model are the first record's (`../clevis_surface_strength_20261127/fe_ct4/`,
  `../clevis_development_20261126/fe/` for CT1); `fe_geometry.json` names the folder.
"""
(here / "README.md").write_text(text, encoding="utf-8")
print("README.md", len(text.splitlines()), "lines")
