## 7. What is resolved, what is not, and the shortlist

**Nothing here is a qualified design.** Every statement below is conditional on the comparison point (7.41 N at 8 m/s, each
candidate's own equal-thrust speed; the template control at its parent's reference speed, centrifugal load only), on exploratory material values (40 MPa in the layer plane, 20 MPa across the layers,
safety factor 2), on a provisional pin head and retainer, and on a reconstructed blade. Utilisation is given only for
tension in and across the layer plane; compression across the layers, shear on the layers, creep and fatigue are not
assessed. Every number is in the tables above or in `candidates/*/fe_summary.json`.

**Correction, 2026-12-05 (tensile coverage).** The governing tensile figures of this record's contact solutions were taken over a fixed list of zones that left out the tongue's hole wall inside the pin's bearing zone, the tail at the wall, the cheek roots' outer fibre and the two whole-body zones. Read again over every structural zone, 26 of this record's 34 judged runs change and 6 move from at most 1.00 to above 1.00 with the safety factor (runs the evidence contract does not count included); old and new figures stand side by side in [TENSILE_COVERAGE_CORRECTION.md](../profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md). Where a sentence below says a governing value is inside or under the exploratory limit, that table decides. The peaks concerned are contact peaks at a hole rim and are not mesh-converged: they are neither a failure prediction nor a margin. The stored solutions and every other number of this record are unchanged.

**Numerical questions that are resolved**

1. *The load reaches the model as intended.* Intended and applied loads agree exactly before the solve (six components,
   two points). After the solve, the beam-spider coupling balances to within 0.01 N·mm; the linear coupling balances the
   forces exactly and the moments to within about 4 to 7 N·mm in the counted runs (12 N·mm in one that is not counted), because it keeps the lever arms of the undeformed model while the
   tongue tilts by about 2°. Both couplings give the same result where both solved: forward 0.707 and 0.720, control 1.204
   and 1.200 (utilisation with the safety factor).
2. *Why the forward stop-tail root kept rising.* It is the sharp re-entrant corner where the tail's flank leaves the tab.
   With the load, the contacts and the contact-zone mesh held fixed and only the corner refined, the peak goes 10.9, 22.5,
   31.6 and 42.7 MPa at mean element edges of 1.17, 0.39, 0.20 and 0.10 mm: it grows by about a third for every halving and
   passes the exploratory limit on the way, while the strain energy moves by 3.3 % at most (8.38 to 8.65 N·mm) and the stop
   force scatters by a few percent without a trend (7.3 to 7.8 N). That is a geometric singularity, not a resolved stress and not a lack of mesh;
   refining further would only raise it. It is not an overloaded section either: the tail root's nominal bending stress
   under that stop force is about 2.6 MPa (a hand value: 7.5 N on its lever over the root's section, 2.0 mm thick; the
   lever and the root width are chord-scaled lengths and are in the private record).
3. *A radius bounds it.* With a 2 mm fillet the same region carries 9.4 to 9.7 MPa and with a 4 mm fillet 7.0 to 7.3 MPa
   over the local sizes that were solved (down to 0.17 mm at 2 mm and 0.32 mm at 4 mm). At 2 mm the series with the
   beam-spider coupling, 9.38, 9.53 and 9.58 MPa at 0.56, 0.31 and 0.17 mm, is converged by the declared rule (+1.6 %, then
   +0.6 %); the 4 mm series is bounded but not converged by it (see below). The governing place moves away from the root, to the pin
   hole of the −z cheek (tension across the layers) and to the side of the tongue hole (tension in the layer plane), at
   0.71 to 0.72 with the safety factor; on the 4 mm variant that ratio is converged over the root mesh (0.359, 0.358,
   0.360 of the allowable), as are its across-layer peak and its strain energy.
4. *The pin.* Held by head and retainer contact, the steel pins of the two source-derived joints carry at most 2.7 MPa of
   nominal tension and 3.0 MPa of shear on their two shear-plane sections (the control's Ø5 pin, at more than twice the
   load, 7.6 MPa of tension). The single-node hold of the earlier model changed little for the
   forward joint's governing value (0.707 against 0.713) and a great deal for the backward one (1.53 against 0.88), and it
   changed the load path of both: held at a node the pin cannot follow the tongue, the tilt halves (1.0° against 1.7°
   forward, 1.2° against 2.4° backward) and the joint then reacts more of the chord couple (164 instead of 89 N·mm
   forward, 155 instead of 43 N·mm backward). How the pin is retained is part of the result, most of all for the backward
   joint.
5. *Folding with play.* The forward joint, followed through 81 combined poses with its loosest printed pin, meets no
   contact before its nominal 87.00° in any pose that was resolved; two states at 87.00° itself could not be resolved with
   their full float and stay listed as unresolved. The backward joint ends at 75.25° in its worst pose against 78.25°
   nominal.

**Not resolved**

- *The backward candidate's stop wall.* Across-layer tension at the pocket corner of the +z cheek is 15.3, 21.2 and
  23.2 MPa at 0.62, 0.34 and 0.19 mm: above the exploratory value from the second level on, and still rising (+9 % in the
  last step). It is another sharp corner; no radius was studied for it.
- *Mesh verdicts of the fillet peaks by the declared rule.* The rule asks that the last step be no larger than the one
  before. The 4 mm peak series stays within 3.4 % but does not satisfy that (−1.2 %, then +3.4 %) and stops at 0.32 mm;
  the scatter follows the stop force, which varies between 7.3 and 7.8 N from run to run with the contact state. At 2 mm the linear-coupling series gives no
  verdict (one level missed the equilibrium gate), and the governing ratio of the beam-spider series moves by 1.2 % in its
  last step (0.362, 0.360, 0.356), just outside the rule's 1 % band. They are reported as they are, not relabelled.
- *The couple about the span axis.* The linear coupling's moment error is as large as the forward candidate's own span
  couple (5.7 N·mm). The beam-spider coupling, which carries it exactly, solved for the forward reference runs, the 4 mm
  variant and the control, and did not converge for the 2 mm variant's base run, the backward candidate, the printed pin
  and the allowance speed.
- *The allowance-speed case* (2097 rpm, 122.5 N) has no counted run: the linear-coupling run misses the equilibrium gate
  by 1.4 N·mm and the beam-spider run did not converge. Its marked values are in the table; the structural ranking is
  therefore shown at one operating point only.
- *How far the chord couple is relieved.* The tongue is 2 mm thick over a 35 mm lap; it tilts 1.7° (forward) to 2.4°
  (backward) and the span force then takes back most of the chord couple: about the fixed origin the forward joint reacts
  84 to 91 N·mm of the 248 N·mm applied in the runs with this load application (`rotor`, `rotor_x`, the mesh levels,
  `rotor_h06_x`). This depends on where the dead load acts (at the outer blade's centre of mass, as for a rigid outer
  blade) and on the clearances; with the load at the coupling's centroid, so that it travels with the stub end
  (`rotor_c400`), it was 49 N·mm.
- *The pin as a printed part.* Section values of the printed pins are low (1.5 MPa for Ø7.7, 3.4 MPa for Ø5.7, against
  20 MPa across the layers), but the head and retainer junctions are sharp in the model and the contact edges are not
  resolved, and shear on the layers has no declared allowable: still no verdict on a printed pin.
- *The head seat.* The spot face on the cheeks has a radius of 5 mm (`clevis.SEAT_RADIUS_MM`), made for an Ø8 head. The
  Ø8 pin's head is Ø12: in the model it bears on 22.5 mm² of spot face out of its 62.8 mm² and overhangs the rest. The
  seat has to grow with the pin before this joint is drawn for a print.
- *Stub length.* With an outboard stub of 28 mm instead of 14 mm (beam-spider coupling, sharp root) the governing
  utilisation is 0.755 against 0.720, the stop force 7.50 against 7.51 N and the tail-root probe 11.1 against 11.0 MPa. The
  cheek-hole result therefore depends on the stub length by about 5 %: the 14 mm boundary is not far enough to be ignored at
  that level, and every utilisation here carries that much from the boundary alone. The longer stub's linear-coupling run
  did not converge.
- *The fillet variants' folding.* Their specimens fold as far as the sharp one's (97.69° on the short specimen, same
  value); their played checks were not run. The fillets lie inside the slot disc, away from the cheek rims that limit the
  fold: a geometric argument, not a check.

**Shortlist, conditional on the above**

| Option | State | Governing utilisation with the safety factor | Fold | What it needs next |
|---|---|---|---|---|
| Forward fold, Ø8 metal pin, **2 mm tail-root radius** (`SB-h231-p8-t20-c18-fwd55-r73-rf2`) | **preferred** | 0.71 to 0.72 at the pin holes; root region 9.4 to 9.7 MPa in the layer plane (0.48) | 87.00° nominal; played 87.00° over 81 sampled poses with two states unresolved (sharp-root solids) | a head seat sized for its pin; its own played check; a print of the radius |
| The same with a 4 mm radius (`…-rf4`) | alternative root | 0.72 at the pin holes; root region 7.0 to 7.3 MPa (0.36) | as above | as above; 12.6 mg more in the outer blade against 3.6 mg |
| Forward fold with the sharp root (as built in the earlier record) | **superseded as a design statement** | no number: the root peak is unbounded in the model | 87.00° | replaced by the radius |
| Backward fold, Ø6 pin (`SB-h231-p6-t20-c18-back40-r73`) | comparator, not preferred | 1.53 at the stop wall on the base mesh, rising with the mesh | 75.25° played | a stop-pocket corner with a radius and a retention design, then the same study |
| Template control (`B-h231-interface`) | control only | 1.20 at the cheek hole (its own load point: parent reference speed, centrifugal only; 0.6 mm mesh, both couplings) | not re-run | nothing |

That the radii can be printed is argued from their size alone: in the tongue's on-edge orientation a 2 mm radius is a
staircase of about ten layers at a 0.2 mm layer height and a 4 mm radius of about twenty, against a 0.4 mm nozzle. **The
fillet variants were not sliced**, so support, overhang and the printed radius are open. The smaller radius is preferred
because the root no longer governs with either, and the larger one's only gain is in a place that is not critical. The surface, the thickness ratio and the aerodynamic comparison of the earlier record
are unchanged: the radius lies in the tongue layer inside the knuckle and the outer blade gains 3.6 mg (9.8487 to
9.8524 g), which moves the loads by 0.03 %.

The 471.7 mm option and the 13-inch statement of the earlier record were not re-solved here and stand as written there,
with their scope: one 13-inch arrangement could not be built and the screened ones were at the limit, which is not a
proof about every 13-inch folding architecture.

**The next physical experiment (one; nothing was started, sent or bought)** is unchanged: the reprint of the unchanged,
issued CT4 specimen from the saved reference projects (`real_profile_20261202/process_reference_ct4/`), as a process
control. It is not a structural test of these candidates. No rotor spin test follows from these calculations.

**What the pending inputs can change.** *Motor*: the speed and with it every load; contact results do not scale
linearly, so another speed is another set of runs. *Pin hardware*: head and retainer dimensions and the axial play are
provisional, and the backward result depends on them. *Printer and process*: whether a 2 mm radius, the spot faces and
the pin fit come out as drawn; the layer direction of the tongue. *Requirement*: a required fold direction would bring
the backward joint back, with its stop pocket to be redesigned.

## 8. Files and limits

- `candidates/<specimen>/fe_summary.json`: rounded summary of every run of a specimen (public). The run files, the
  load-case files with the hinge frame, the specimens and the solids of the source-derived candidates are private
  (`outputs/private/`); the control's run file and load case are beside its public geometry
  (`real_profile_20261202/candidates/B-h231-interface/fe_b-h231-interface/`).
- `tools/`: `load_case.py`, `variant.py`, `fe_rotor.py`, `summary.py`, `write_report.py`, `bundle.py`. Library:
  `pyfoldable/prototype/rotor_fe.py`, `clevis.py` (`tail_root_fillet_mm`, the checked union), `clevis_motion.py`.
- `tools/bundle.py` writes the owner-private bundle (`outputs/private/bundle_rotor_loads.zip`): STEP files of the
  candidates and specimens, load cases, run files with their APDL text, the reference runs' solver input, the tools, a
  manifest of SHA-256 hashes, and the result of reopening every STEP file. It is not in the repository.
- Limits of the model: linear elastic PLA with exploratory stiffness; isotropic unless a run says otherwise; friction 0.2
  unless a run says otherwise; a 14 mm blade stub with the whole outer blade's load at its end; a rigid outer blade for
  the travel of the load; a clamped inner stub; no body load in the specimen; study mesh 0.9 mm in the contact zones; the
  clip's seat in its groove not modelled; one operating point.
