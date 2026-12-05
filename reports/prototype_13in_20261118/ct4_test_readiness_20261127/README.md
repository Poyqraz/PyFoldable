# CT4 test readiness: the printed specimen's own axes and pin, a moment-based protocol, and the aerodynamic trade (2026-11-27)

CT4 stays the experimental baseline. This record corrects the evidence and the protocol of the issued CT4 specimen
([clevis_surface_strength_20261127](../clevis_surface_strength_20261127/README.md)) and quantifies what its thickened
joint zone costs the rotor. **The CT4 geometry did not change**: joint `3294b58688e6`. The 9 printable
files (3MF, STL) that the code writes today hold exactly what the issued ones hold (STL: the same bytes; 3MF: the same
meshes, names and placements, apart from the exporter's random object UUIDs), and the updated package carries the
issued geometry files themselves (13 files, STEP included, byte for byte).

**Correction, 2026-12-05 (tensile coverage).** The governing tensile figures of this record's contact solutions were taken over a fixed list of zones that left out the tongue's hole wall inside the pin's bearing zone, the tail at the wall, the cheek roots' outer fibre and the two whole-body zones. Read again over every structural zone, 11 of this record's 33 judged runs change and 0 move from at most 1.00 to above 1.00 with the safety factor (runs the evidence contract does not count included); old and new figures stand side by side in [TENSILE_COVERAGE_CORRECTION.md](../profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md). Where a sentence below says a governing value is inside or under the exploratory limit, that table decides. The peaks concerned are contact peaks at a hole rim and are not mesh-converged: they are neither a failure prediction nor a margin. The stored solutions and every other number of this record are unchanged.

**Physical qualification is false for everything here.** Nothing was sliced, printed or measured. Every number is
geometry, a contact solution with exploratory material values, a 2-D numerical polar or a strip-theory rotor
solution. Speeds are reference or what-if cases; none is a limit or a permitted speed.

## 1. Outcome

- **Print axes.** The contact model took the layer direction of each body from a constant that was right for CT1's
  flat tongue and wrong for CT4's on-edge tongue. It now comes from the print transform itself
  (`clevis.print_layer_axes`, the rotation `clevis.print_oriented` applies; layers stack along): CT4 clevis x, tongue x, pin z;
  CT1 clevis x, tongue z, pin z. Drawing: [print_frames.png](print_frames.png). §2 of [FE_NOTES.md](FE_NOTES.md) lists which
  earlier results stand. A run counts only if its layer axes are the ones its geometry file states.
- **Screening by material axis.** In-plane tension is compared with the declared in-plane value, across-layer tension
  with the declared across-layer value; compression across the layers and shear on the layer plane are reported
  without a ratio because no value is declared for them. No composite failure criterion is applied.
- **Each experiment with its own pin.** Printed-pin steps are solved with the kit's printed pins (PLA
  Ø4.7 / 4.8 / 4.9 in Ø5.2 holes), metal-pin steps with the steel pin. Of the 4 largest
  steps, 4 are solved with every pin they are run with. A step without a
  run of its own is listed as unsolved (§3).
- **Protocol revision 2 of the same parts** (`../CT4_clevis_specimen_p2/`, kit `61a0ec8c12e5`; issued kit
  `b18c479d89c6` unchanged in `../CT4_clevis_specimen/`): low load steps, the fixture stated against
  the hinge frame and gravity, own-weight baseline, loading and unloading readings, hypotheses with what rejects them.
- **Records are judged by force and by moment about the pin** for the stop and pin-axis tests (§5).
- **Aerodynamic trade** (§6): where both blades are covered fail-closed (6 points at 6000 and 7000 RPM), CT4's
  thickened zone changes thrust by -4.8 to -1.4 % (6 points) and shaft power by +0.6 to +2.6 % (6 points) at equal RPM and advance ratio; at equal
  thrust and forward speed shaft power is +3.7 to +4.2 % (2 points). No revision is selected on that basis.

## 2. Material-axis screening at each joint's own reference loads (6000 RPM reference case)

| Joint | Governing demand / declared value | In-plane tension [MPa] | Across-layer tension [MPa] | Across-layer compression / interlayer shear [MPa] | Screening [RPM], SF 2 |
|---|---|---|---|---|---|
| CT4 | across_layer_tension 16.1 / 20 MPa at stop_wall (`pull207`) | 28.4 (cheek_hole) | 16.1 (stop_wall) | -20.3 / 13.5 | 4722 |
| CT1 | in_plane_tension 28.8 / 40 MPa at tongue_hole_side (`pull188`) | 28.8 (tongue_hole_side) | 13.7 (cheek_hole) | -22.4 / 14.8 | 4999 |

Nodal peaks with assumed properties on one mesh: screening figures for comparing the two joints, never limits.
CT4 runs counted: 31 of 31; CT1: 2 of 2. Full tables, the runs that do not count and the
orthotropic sensitivity with the corrected axes: [FE_NOTES.md](FE_NOTES.md).

## 3. The protocol's largest steps, each with the pin it is run with

| Step | Pins solved [mm] | Tab displacement along the load [mm] | Contacts carrying load | Governing demand | Share of the declared value with SF 2 |
|---|---|---|---|---|---|
| çekme 40 N, basılı pim | [4.7, 4.8, 4.9] | 0.35 – 0.55 | pin_cheek_neg, pin_cheek_pos, pin_tongue, stop | across_layer_tension 3.8 / 20 MPa, cheek_hole | 38 % |
| stop 6 N, basılı pim | [4.7, 4.8, 4.9] | 1.14 – 1.71 | edge, pin_cheek_neg, pin_cheek_pos, pin_tongue, stop | in_plane_tension 9.6 / 40 MPa, tail_root | 48 % |
| pim eksenine paralel 1 N, basılı pim | [4.7, 4.8, 4.9] | 2.53 – 2.53 | face_neg, face_pos, stop | across_layer_tension 5.6 / 20 MPa, stop_wall | 56 % |
| çekme 80 N, metal pim | [5.0] | 0.28 – 0.28 | pin_cheek_neg, pin_cheek_pos, pin_tongue, stop | across_layer_tension 6.6 / 20 MPa, stop_wall | 66 % |

- Every step of the plan, with its force vector, perpendicular arm, moment, per-pin displacement, contact state and
  governing zone, is in §5 of [FE_NOTES.md](FE_NOTES.md) and, in Turkish, in the package's `DENEME_PROTOKOLU.md`.
- **Steps without a run of their own** (0 of 17): none. The model says nothing about
  them; that is not a prediction of damage. **Solved with some of the printed pins only:** çekme 20 N, basılı pim (no run with Ø4.7, Ø4.9); pim ekseni 0.1 N, basılı pim (no run with Ø4.7, Ø4.9); pim ekseni 0.25 N, basılı pim (no run with Ø4.7, Ø4.9); pim ekseni 0.5 N, basılı pim (no run with Ø4.7, Ø4.9); pim ekseni 0.75 N, basılı pim (no run with Ø4.7, Ø4.9); stop 0.25 N, basılı pim (no run with Ø4.7, Ø4.9); stop 0.5 N, basılı pim (no run with Ø4.7, Ø4.9); stop 1 N, basılı pim (no run with Ø4.7, Ø4.9); stop 2 N, basılı pim (no run with Ø4.7, Ø4.9); stop 4 N, basılı pim (no run with Ø4.7, Ø4.9).
- Initial state of every run: pin centred in its holes, tongue centred in the slot, stop tail on its wall, no gravity.
  The displacement includes the take-up of the free play and depends on where the parts really start; a measurement
  is compared with the **increments** between steps. Fit and pin flexibility: the tab displacement follows the pin's
  clearance (table above, per-pin values in FE_NOTES §5); the pin's own material adds little (pull 40 N with Ø4.8: 0.455 mm printed, 0.447 mm steel at the same fit; stop 6 N with Ø4.8: 1.432 mm printed, 1.419 mm steel at the same fit).
- **Pin retention.** The model holds one pin end along the axis in place of the head and the clip; over the
  printed-pin steps that restraint carries at most 0.79 N. The clip's sideways escape and the head's seating are
  not modelled; the protocol asks for the clip to be checked after every trial.
- **Along the pin the model's pin carries no load** in any solved step (the tongue bears on the cheek faces and the stop), so that
  result is the same for every pin diameter and for the steel pin: 0.1 N: 0.75 mm, 0.25 N: 1.06 mm, 0.5 N: 1.58 mm, 0.75 N: 2.09 mm, 1 N: 2.53 mm. It follows from the centred start; a pin that starts against a hole would take load.

## 4. Protocol revision 2 and the updated package

| | Issued kit (`CT4_clevis_specimen`) | Updated package (`CT4_clevis_specimen_p2`) |
|---|---|---|
| Kit identity | `b18c479d89c6` (protocol 1) | `61a0ec8c12e5` (protocol 2) |
| Joint, specimen, plates, pins, clip | joint `3294b58688e6` | the same: 13 geometry files byte-identical |
| Toward the stop, at the tab [N] | [1.0, 2.0, 4.0, 6.0] | [0.25, 0.5, 1.0, 2.0, 4.0, 6.0] |
| Along the pin axis, at the tab [N] | [0.25, 0.5, 1.0] | [0.1, 0.25, 0.5, 0.75, 1.0] |
| Span-wise pull, printed / metal pin [N] | [20.0, 40.0] / [60.0, 80.0] | unchanged |
| Model values behind the steps | principal peaks; steel-pin runs behind the stop and pin-axis steps | material-axis demands; each step with its own pin |
| Fixture | "blade plane horizontal / vertical" | by visible faces, in the hinge frame, with the gravity direction |
| Baseline | not stated | tongue resting under its own weight (4.4 g solid, 0.018 N equivalent at the tab), hook and string weighed |
| Readings | one deflection per force | every loading and unloading point (`readings`), three repeats |

The largest step of each test did not grow. A record written for the issued kit stays with that kit; the page and
the parser refuse it against the updated package. **Slicing is still pending**: no slicer is installed on this
machine, so neither plate was opened or sliced; the operator's preview checks are in the package's `BASKI_REHBERI.md`,
and the PNGs in `gorseller/` are CAD previews, not slicer previews.

## 5. Record checks: force and moment

A stop or pin-axis load acts on the joint as a moment about the pin. The issued check compared the force only: 6 N
toward the stop at a 100 mm arm (600 N·mm against 242 N·mm) and 1 N along the pin at 100 mm (100 against
40.3 N·mm) carried no warning. Reproduced on the issued tree before the change, then fixed:

- stop and pin-axis trials are judged by `force × lever_mm` against the protocol's largest force at the tab lever;
- a trial without its arm is flagged as unverified (the tab lever is shown as an assumption, not applied silently);
- a load direction more than 10° off the protocol's is flagged; a span-wise pull has no bending arm, and a stated
  misalignment of the pull is reported as its lateral component;
- `readings`, `off_axis_deg` and `fixture` are optional fields of record schema /2; earlier records stay valid;
- every out-of-protocol observation stays in the table with its flag. The archived CT1 contract (/1) is untouched.

## 6. Aerodynamic trade of the thickened zone

Full study: [aero/AERO_NOTES.md](aero/AERO_NOTES.md) (XFOIL sensitivity with boundary-layer evidence, rotor comparison
with locally consistent Reynolds and Mach numbers, five ways to reduce the thickness burden). Grid 3000–7000 RPM ×
J 0–0.4, **exploratory what-if**: no motor, thrust requirement or maximum speed is declared.

| Quantity (CT4 zone against the unmodified blade) | Result |
|---|---|
| Fail-closed coverage, J ≥ 0.2 | reference 15/15, CT4 6/15 (CT4: 6 points at 6000 and 7000 RPM) |
| Thrust at equal RPM and J, covered points | -4.8 to -1.4 % (6 points) |
| Shaft power (= torque) at equal RPM and J, covered points | +0.6 to +2.6 % (6 points) |
| Shaft power at equal thrust and forward speed, fail closed | +3.7 to +4.2 % (2 points) |
| Below 6000 RPM | **no fail-closed number**: a thick station has no complete polar cell at the queried Reynolds number. Clamped diagnostic only (not evidence of the same grade): thrust -21.0 to -1.1 % (15 points), power -3.2 to +3.0 % (15 points) |

- **"+68 %"** in the earlier record is the section drag coefficient of the thickest section at one point (Re 90 000,
  α 4°: 0.01948 → 0.03266). It is not rotor power.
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
| CT4 (baseline) | +3.7 to +4.2 % (2 points) | — |
| A_plane_aligned | +2.7 to +3.9 % (4 points) | -1.0 to -0.9 % (2 points) |
| B_chord_110 | +2.1 to +2.7 % (2 points) | -1.5 to -1.4 % (2 points) |
| B_chord_115 | +1.7 to +2.5 % (5 points) | -1.9 to -1.8 % (2 points) |
| C_CT2-t60 | +2.8 to +3.4 % (2 points) | -0.9 to -0.7 % (2 points) |
| C_CT2-t56 | +2.3 to +3.0 % (4 points) | -1.4 to -1.3 % (2 points) |

Against CT4 the options change shaft power by -1.9 to -0.7 % (10 points) over their common points, at a cost in cheek
section and seating margin for the thinner knuckles (strength rows in AERO_NOTES Table O2) or a new planform for the
chord options. **That is not a meaningful improvement on this evidence, so no new revision is selected and CT4
remains the controlled baseline.** The open aerodynamic question is the low-Reynolds behaviour of the thick
sections, which this route cannot answer.

## 7. Solved, assumed, not done

- **Solved (numerically)**: the print frames; material-axis stresses at the reference loads (CT4: yes;
  CT1: yes); 4 of the 4 largest protocol steps with every pin they are run
  with; 17 of the 17 steps of the plan with at least one pin; the rotor comparison (6 points at 6000 and 7000 RPM).
- **Assumed**: PLA E, ν, the 40 / 20 MPa exploratory values and the orthotropy factor; friction 0.2; the centred
  initial state; a solid tongue for the own-weight figure; ±0.05 mm for one reading; n_crit and free transition.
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
