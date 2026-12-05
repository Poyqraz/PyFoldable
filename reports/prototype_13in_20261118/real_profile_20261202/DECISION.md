**Nothing here is a qualified design.** The statements below rank options on a reconstructed blade with hand rows, CAD motion and
contact screening at exploratory material values. Every number is in the table above or in the section named.

**Correction, 2026-12-05 (tensile coverage).** The governing tensile figures of this record's contact solutions were taken over a fixed list of zones that left out the tongue's hole wall inside the pin's bearing zone, the tail at the wall, the cheek roots' outer fibre and the two whole-body zones. Read again over every structural zone, 23 of this record's 27 judged runs change and 7 move from at most 1.00 to above 1.00 with the safety factor (runs the evidence contract does not count included); old and new figures stand side by side in [TENSILE_COVERAGE_CORRECTION.md](../profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md). Where a sentence below says a governing value is inside or under the exploratory limit, that table decides. The peaks concerned are contact peaks at a hole rim and are not mesh-converged: they are neither a failure prediction nor a margin. The stored solutions and every other number of this record are unchanged.

**Options that remain**

1. **660.4 mm, hinge at 0.70 R, forward fold, metal Ø8 pin, 1.8 mm cheeks (`SB-h231-p8-t20-c18-fwd55-r73`): leading source-derived
   candidate.** Of the built candidates it is the only one whose hand rows stay inside the exploratory limits with the aerodynamic load
   on both paths of the hinge couple. Every solved contact run of its own specimen with a steel pin is inside them too (section 7): on
   the base mesh pull 0.50, stop 0.36, combined 0.66; friction between 0.05 and 0.4 moves the combined case from 0.62 to 0.69 and
   orthotropic stiffness to 0.73. **Its mesh study does not converge:** the combined case gives 0.66, 0.67 and 0.82 at contact-zone
   sizes of 0.6, 0.5 and 0.4 mm, each time governed by in-plane tension at the root of the stop tail, a peak that still rises with the
   mesh (+23 % in the last step) while the tab deflection, the pin-to-tongue contact pressure and the hole stresses are converged. So 0.82 is the
   highest solved value and not a resolved one: the stop tail's root needs its own local study (root geometry and mesh) before any
   margin is stated, and the friction, stiffness and printed-pin runs were made on the base mesh only. **The contact solution gives no verdict on the printed pin:** with the printed Ø7.7 pin's stiffness and clearance
   the printed bodies stay inside the limit (0.75), but the pin's own peak tension sits at the single node that holds the pin along its
   axis in the model, a point-support stress and not bending. The printed pin is therefore judged by its hand row alone (0.43): not
   excluded and not confirmed, and the metal pin is the basis of this option. It folds further than the backward arrangement and to the
   same folded length. It pays with the surface: the thicker joint zone and the larger deviation from the printable source blade in the
   table.
2. **660.4 mm, backward fold, Ø6 pin (`SB-h231-p6-t20-c18-back40-r73`): kept as the smooth-surface alternative, not as a strength
   choice.** It has the thinnest joint found on the real profile, but its face path and its printed pin go above the hand limit once the
   aerodynamic load is added. Its own contact solutions with a steel pin are inside the limit with less room than the forward
   candidate's, and all three are governed across the layers at the stop wall: pull 0.54, stop 0.56, combined 0.90. Friction
   0.05 leaves the combined case at 0.89; with a printed Ø5.7 pin the printed bodies are at 0.91 and the pin gets no verdict, for the
   same reason as in option 1 (its hand row, 1.06, is above the limit). Two mesh levels only: 0.90 at a contact-zone size of 0.6 mm
   and 0.83 at 0.5 mm, so the stop-wall peak is not a resolved number either; the finest level was not run.
3. **471.7 mm (`SC-h165-L71-p6-t20-c18-back40-r73`): kept as the short-envelope option; its root governs, not its joint.** The first
   blade station is near the across-layer hand limit at the parent's speed and above it at the allowance speed, its joint zone is the
   thickest of the built candidates, and its own sections are not covered by the polar data at the 7.41 N, 8 m/s point. It needs a root
   and print-orientation decision before a joint decision; the screen holds forward-fold arrangements for it with both couple paths
   lower (section 4).
4. **330.2 mm stays the reference size and the size of the CT4 process control, not a folding option on this blade with this joint.**
   Among the 104 screened arrangements inside every bound the lowest higher-path utilisation is 1.00 (section 4); the arrangement that
   was built loses its tongue tab in the kernel and is refused. A 13-inch folding blade on the real profile is a new joint design task (local chord, tab and
   cheek layout), not a parameter choice.
5. **Family D (825 mm and above) is closed by the declared 256 mm bed**, not by aerodynamics; it reopens only with a larger printer or a
   split fixed part.
6. **`B-h231-interface` (NACA2412 template) is a control branch only.** Its own contact solution at its own centrifugal load is above the
   exploratory limit with the safety factor, already in the pull case (1.17, one mesh, one friction value: the finer and the
   low-friction pull runs did not solve), so the earlier "1.12 times the speed" is not supported as a reserve. Its combined runs with a
   steel pin (1.26 to 1.34 with isotropic stiffness, 1.03 with orthotropic) applied a larger couple about the chord axis than its own
   and were not rerun (section 7); the pull case does not depend on that.

**What changed against the earlier record, and why**

- *Template to real profile.* The source blade is thinner at the hinge, swept back and drooped. The issued pin place unseats on it, the
  centrifugal force bends the hinge even without thrust, and the same knuckle is a larger share of the section. The earlier surface figure
  (0.57 mm at 14 %) belongs to the template and does not transfer.
- *The hinge couple is charged to its higher path.* Which path a joint takes is a contact question; charged to the lower, the backward
  Ø6 arrangement looked acceptable, charged to the higher it is not, and the forward Ø8 arrangement leads.
- *Fold claims are geometric where they can be and sampled where they must be.* The rest of the rotor is excluded by distance for every
  angle pair. Play is taken with a named pin. The three joints whose played checks ran (the control, the backward candidate and
  the 471.7 mm candidate) allow about 0.30 mm of in-plane float mid-fold, which is less than the float of the two loosest printed pins
  of each set (0.4 and 0.5 mm), so those pins can touch inside the joint while folding; the solids cannot say whether that rubs or
  binds. *Updated 2026-12-04:* the forward candidate's played checks, which had failed because its shortened joint did not build
  (the kernel returned an empty union without an error; `clevis.build` now refuses such a union and cuts the tab to the other loft),
  were run with every face state combined with every in-plane direction: 81 sampled poses, none ends before the nominal 87.00°, and
  two states at 87.00° stay unresolved with their full float. The backward candidate, sampled the same way, ends at 75.25° in its
  worst pose against 78.25° nominal (section 6; `rotor_loads_20261203/` for the loads and contact results that supersede section 7).
- *Aerodynamics are the candidate's own.* At the provisional point the 660 mm rotor needs about a fifth less power than the 13-inch
  printable blade and about two and a half times its torque at a third of its speed. Hover is not covered for any size.
- *A joint the kernel builds without its tab or stop tail is now a failed build*, not a part.

**Next physical experiment (one; nothing was started, sent or bought)**

Reprint the **unchanged issued CT4 specimen** from the saved reference projects (`process_reference_ct4/CT4_01B_process_reference.3mf`,
clevis and tongue on edge; `CT4_01A_process_reference.3mf`, pins and clips) and return the checklist of `PROCESS_REFERENCE.md` section 7:
the saved slicer project of the print, printer and nozzle, plate, filament, orientation and supports, which plates and which pin, and
photographs with a scale of the named faces (slot inner faces, stop flank and stop wall, hole roofs, cheek edges, pin grooves, supports
before removal). Asked in addition here: measured pin and hole diameters and the fold angle reached by hand. It is a **process control**: it shows whether this printer with recorded settings reproduces the thin
cheek edges, hole roofs, stop flank and pin fit that every candidate here inherits. It tests no source-derived candidate and gives no
strength number. The source-derived specimens exist as private design models and are not issued kits.

**What the missing inputs could change**

- *Motor* (speed constant, continuous torque and power, shaft and hub interface, largest diameter that fits the installation): decides
  between the 660 mm and the 472 mm option, or returns the work to 13 inches; no speed here is approved for any motor.
- *Operator and printer data* (nozzle, bed, material, settings, orientation, measured holes and pins): the print rule (0.4 mm nozzle,
  1.2 mm floor, 256 mm bed), the pin diameters to issue, and whether the reference process is the operator's process.
- *Requirement* (thrust, speed, hover, folded length, fold angle and direction): every aerodynamic point is a provisional comparison
  point; a hover requirement needs polar data that does not exist here; a required fold direction can exchange options 1 and 2.
- *Pin hardware* (a metal Ø8 or Ø6 pin, or printed pins only): in the hand rows a printed pin is inside the limit for the forward
  candidate (0.43) and above it for the backward one (1.06). The contact solutions add no verdict on the printed pin of either
  (section 7). In the template control, where the peak is a bending stress on the pin's surface, printed Ø4.7 and Ø4.8 pins are above
  the limit (1.60 and 1.52), at a thinner pin and more than twice the pin force. With printed pins only, option 1 rests on a hand row.
- *Measured material values and a measured blade mass*: every utilisation uses exploratory allowables; the file's own section areas say
  the real blade may be heavier than the model (section 5).
