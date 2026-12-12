## 8. What is resolved, what is not, and what the package is

Every statement below is conditional on what this record does not have: measured material values, purchased and
measured hardware, a motor and application requirement, a second operating point. The numbers are in the tables
above and in the JSON files beside this text; where a sentence here and a table disagree, the table is right.

### Resolved numerically (within the stated model)

1. **The evidence checks.** A run counts only with the complete, re-evaluated set of checks and with its physical
   case; a mesh series counts only with real, distinct levels of one case and one solver setting (section 1). The
   earlier record read again loses one counted run and no verdict.
2. **The head seat.** The issued spot faces do not hold a 12 mm element: about half its ring is supported and it lands
   on skin left standing around the spot face. The revised seat is a whole flat ring, also with the pin off centre,
   with no cheek thinner than its section and no sharp inside corner at its foot (section 2).
3. **Retention.** With pivot S5 the two bearing elements are washers clamped on a sleeve, which is what the model's
   ring on the pin is. In the reference run the head washer carries about 5 N on its rim, on the ring, and the nut
   washer carries nothing; both stay so over the mesh levels (the force is converged, the pressure is not: below).
4. **Tension in the layer plane at the three holes** is converged over three levels in both series (about 13.9 MPa at
   the tongue hole, 11.0 and 9.0 MPa at the cheek holes, against 40 MPa), and so are the pin's three bearing forces,
   the stop force and the strain energy.
5. **Why the earlier beam-spider runs failed.** The solver's own logs say nonlinear non-convergence in the second
   load step in every case, not a process or resource failure. The same chatter was met again here with the beam-spider
   coupling, with and without the contact stiffness updated at every iteration and with the unsymmetric matrix (four
   runs stopped by hand after 25 to 72 minutes, section 3.6); the same model with the linear coupling passed that load
   step in six increments. This series therefore uses the linear coupling, whose moment error is shown per run and gated at 2 %.
6. **Folding of the exact assembly.** Nominal fold clear to 87.00°, in contact at 87.25°; with play, every one of
   81 poses clear at each sampled angle from 15° to 86°, passable to 87° when part of the in-plane float is given up,
   no binding; the pivot's parts at least 1.8 mm from the folding tongue; access free open and folded (section 5).
7. **Slicing.** Both plates slice, reopen and reproduce their settings; the seat rings, the cove and the skirt print
   without support and without seams on the ring face (section 6).

### Not resolved

- **The tensile assessment is unresolved, and the governing value is not below the limit (corrected 2026-12-05).**
  The largest tension across the layers is at the tongue hole's wall, inside the pin's bearing zone: 8.92, 9.68,
  11.39 MPa at region sizes of about 1.0, 0.77 and 0.53 mm (pin at 1.5 times the local size) and 8.92, 9.64, 11.55 MPa
  with the pin refined alike. With the safety factor against the exploratory 20 MPa that is 0.89, 0.97, 1.14 and 0.89,
  0.96, 1.155. At the cheek-hole wall it is 6.85, 7.06, 8.23 and 6.85, 7.05, 8.07 MPa (0.69 to 0.82). Both peaks sit
  where the tilted pin bears on a hole's rim: a contact at a sharp edge, rising with every level. Three levels cannot
  say whether they level off. **These positive tensile peaks are unconverged: they establish neither a reliable
  failure prediction nor a reliable margin, and no statement that the revision is below the limit follows from
  them.**
  *What the text of 2026-12-04 said, and why it was wrong:* it gave "0.69 on the base mesh, 0.81 to 0.82 at the
  finest level" as the governing utilisation. Those are the cheek-hole values. The aggregation used then
  (`clevis_kit.fe_demands`) reads a fixed list of zones that leaves out the tongue's hole wall and the whole-body
  zones, so the larger tongue-hole tension never reached the governing figure; the text mentioned it and still called
  the smaller number governing. `rotor_fe.demands` now counts every zone of a run's stress record except the two it
  names with a reason (the load-introduction region at the coupled stub end; the pin, steel here, judged by its
  section resultants), the tables above are generated with it, and every older run is read again in
  [TENSILE_COVERAGE_CORRECTION.md](../profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md).
- **Head contact pressure.** With the pin refined, the head's largest pressure rises (5.8, 5.6, 8.9 MPa by node) while
  its area shrinks (0.99, 0.65, 0.43 mm²) at a constant force: a washer rim on a flat seat. The pressure is not a
  resolved quantity; the force and the place are.
- **Tongue tilt** moves from 1.69° to 1.64° with steps that grow: not converged by the declared rule.
- **Boundary.** The 28 mm stub gives a governing utilisation of 0.97 against 0.89 at 15 mm on the base mesh (corrected
  2026-12-05: 0.68 against 0.69 by the earlier zone list): an observed difference of two models, not an error bound. A 56 mm stub did not get through its first load step in 41
  minutes (time step at 0.005) and was stopped by hand: no result. The earlier record's 5 % (sharp root, issued seat)
  is not reproduced here and not contradicted either.
- **Where the load acts and the axial play** (base mesh, sections 3.4 and 3.5). With the dead load at the coupled stub
  end instead of the centre of mass the governing utilisation is 0.85 against 0.89 and the tilt 1.34° against 1.69°. At
  the largest axial play (0.35 mm) it is 0.94, and the head washer carries 1.1 N instead of 5.0 N: with more play the
  washers restrain the pin less (figures corrected 2026-12-05; by the earlier zone list 0.65, 0.69 and 0.75). These are single runs on the base mesh, on a quantity that is not mesh-converged.
- **The adverse point is not solved.** Its run converged in the solver and missed the equilibrium gate (moment error
  15.8 N·mm against 7.1), as it did in the earlier record: not counted, no value. It is a scenario, not a requirement or
  a bound, and no speed margin follows from the one point that is solved.
- **The fixture case** (one force at the tab hole) is counted: 0.85 (corrected 2026-12-05; 0.61 by the earlier zone
  list). It is another loading and defines no protocol.
- **Coupling.** The linear coupling's moment error is 2 to 6 N·mm in the counted runs against a gate of 7.1 N·mm:
  inside the gate, close to it. Two runs exceeded it (7.4 and 15.8 N·mm) and are not counted. No beam-spider run of
  this revision exists to cross-check the counted ones.
- **The dead load.** Agreement of the initial resultant is a statement about the undeformed model. The reacted moment
  about the fixed hinge origin differs from the intended one by the load point's travel (section 3.4). A centrifugal
  field that follows the blade and an aerodynamic load that follows its attitude are not modelled.
- **The tail root in this revision.** The earlier record's converged 2 mm root result belongs to the earlier seat and
  head. Here the root region reads 9.7 MPa at every level of the hole series, whose root mesh is the base mesh. The one
  root level of this revision's own (0.25 mm) missed the equilibrium gate by 0.3 N·mm and is not counted: this
  revision has no root study of its own.
- **Identity of the solids.** The joint identity covers the design fields; the cove is a build rule and is not in it.
  The solids are tied to the runs by the SHA-256 of the two STEP files in each run's physical case, and the folding
  record by the hash of the CAD module it was built with. A later change of that rule would keep the joint identity:
  the rule should become a field before another variant is made.
- **Hardware.** Everything about S5 is provisional: no part is purchased or measured; whether a 5.3 × 12 washer can be
  bought is not confirmed (the 10 mm ISO washer seats fully on a 0.9 mm ring); that the nut stays tight is not
  assessed; the solid pin stands for sleeve and screw.
- **Printing.** Four findings touch functional surfaces in the reference slicing: the tongue's stop face and its lower
  tail root are built over support or air, brim runs into the slot mouth, the bore's crown closes over air with seams
  at its corner (section 6). The first two come from the tongue's print pose.
- **Criteria without a declared allowable:** compression across the layers, shear on the layer plane, creep, fatigue,
  temperature. Nothing here assesses them.
- **A static load protocol** is not issued. One fixture solve at one load does not define load steps, readings or a
  rejection criterion, and a contact result is not scaled to lower loads.

### Comparators

The backward design with a Ø6 pin stays above the exploratory limit at its stop wall (1.53 with the safety factor on
its base mesh, 2.3 at the finest level solved, rising: section 4; its figures do not change with the full zone
coverage). The forward revision reads 0.89 on its base mesh and 1.14 to 1.155 at the finest level solved, rising
(corrected 2026-12-05: the earlier text said it was below the limit at every level solved, which the tongue-hole
peak does not support). On the same footing the forward revision's values are lower at every level compared, so the
ranking does not change: forward remains preferable under these assumptions. Both governing values are unconverged
contact or corner peaks, so neither is a margin and the distance between the two designs is not a number either.

### Readiness

**The specimen package is a design draft, not a ready print instruction.** Two things keep it there:

1. the tensile assessment is unresolved: the governing peak has no converged value and is above the exploratory
   limit at the finest level solved (above);
2. in the reference slicing the tongue's stop face and lower tail root are printed over support.

It is complete as an inspectable draft: one revision of STEP, STL and saved slicer projects with hashes, drawings,
a Turkish start-here guide, an operator note and a measurement protocol (section 7). What it can be used for as it
is: the dimensional, seating, axial-play and folding measurements of the protocol, which do not depend on either
point; stop-seating observations are to be read knowing the stop face's condition. What it is not for: any load test.

What would move it on, in this order: (a) a print pose or a support rule for the tongue that puts the working stop
flank and the lower root on clean layers, sliced and inspected again; (b) a relief at the hole rims (a small chamfer
or radius where the pin bears on the cheeks' inner faces) and one more mesh level, to see whether the edge peak levels
off; (c) the owner's hardware, measured.

### The next physical measurement

The unchanged CT4 reprint stays what it was: a process control, independent of this revision, and it does not validate
this geometry. For this specimen the first measurement, once the owner decides to print the draft, is section 1 and 2
of the protocol on plate A: hole sizes in two directions, knuckle thickness on the seat ring, and whether a 0.05 mm
feeler enters under either washer at four points with the pin pushed home. That tests the one thing this record
changed in the solid. No rotor spin test is proposed from these calculations.
