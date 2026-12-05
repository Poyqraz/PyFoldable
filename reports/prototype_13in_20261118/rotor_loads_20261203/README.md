# Rotor loads, pin retention, stop-tail root and played motion (2026-12-04)

Continuation of `real_profile_20261202/` from commit `954819b`. It corrects how the two source-derived 660 mm candidates
(forward fold with a Ø8 pin, backward fold with a Ø6 pin) and the template control are loaded and held in the contact model,
finds out why the forward candidate's stop-tail root did not converge, compares root geometries, and closes the folding
check with clearances. **Physical qualification is false for everything here.** Nothing was printed, measured, spun, sent
or bought. Speeds are comparison points and no speed is permitted by this record. Material values are exploratory.

**Correction, 2026-12-05 (tensile coverage).** The governing tensile figures of this record's contact solutions were taken over a fixed list of zones that left out the tongue's hole wall inside the pin's bearing zone, the tail at the wall, the cheek roots' outer fibre and the two whole-body zones. Read again over every structural zone, 26 of this record's 34 judged runs change and 6 move from at most 1.00 to above 1.00 with the safety factor (runs the evidence contract does not count included); old and new figures stand side by side in [TENSILE_COVERAGE_CORRECTION.md](../profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md). Where a sentence below says a governing value is inside or under the exploratory limit, that table decides. The peaks concerned are contact peaks at a hole rim and are not mesh-converged: they are neither a failure prediction nor a margin. The stored solutions and every other number of this record are unchanged.

The earlier record is unchanged except where it says so itself (its play records and motion table were regenerated, and
one paragraph of its decision text is marked as updated). **Its contact section 7 is superseded by this record**: those
runs used the single-tab loading and the single-node pin hold described below and are not used to rank anything here.

## 1. Evidence reproduced before anything was changed

| # | Statement checked | Verdict | What this record does about it |
|---|---|---|---|
| 1 | The forward candidate's combined steel-pin utilisations were 0.660, 0.670 and 0.825 at contact sizes 0.6, 0.5 and 0.4 mm: a mesh-sensitive peak, not a reserve | reproduced from the stored runs (`real_profile_20261202/candidates/SB-h231-p8-t20-c18-fwd55-r73/fe_summary.json`) | the peak sits on a sharp re-entrant corner; section 5 shows what it does under local refinement and with a radius |
| 2 | The earlier loading was one tab force `(fold·Ms/L, P, Mc/L)`; the blade's own force along the pin and the couple about the span axis were not applied | reproduced | section 2: the external loads as six signed components. The forward blade's external force along the pin is +6.33 N (the −6.33 N of the earlier summary is the pin's reaction on the blade); the tab carried +4.37 N there, the force that made the chord couple. The external span couple is +5.7 N·mm forward and −35.7 N·mm backward (the earlier figures, with the opposite sign, were again the reaction) |
| 3 | `clevis.loads` balances the blade with an analytical stop reaction and the contact model then took the pin reaction's in-plane magnitude as an external span pull | reproduced: 85.86 N was applied along the span where the external load is 85.39 N along the span and 1.85 N along the chord; along the chord the pin reaction differs from the external load by the hand balance's 7.08 N stop reaction | the model is loaded with the external resultant and the contacts find the stop and pin reactions (stop force in section 4) |
| 4 | The pin was held along its axis at one end node, and a distance rule marked peaks near it | reproduced; the rule gave "no verdict", which was the right reading and no more | the pin is retained by head and retainer contact, its section resultants are recovered, and no distance rule is used (sections 3 and 4) |
| 5 | The forward candidate's played-motion record failed with `tongue (outer): expected one solid, got 0`; other play records never combined in-plane float with rocking | reproduced, with its cause: the kernel returned an empty union of the tab and the blade body without an error | `clevis.build` checks that union's volume and cuts the tab to the other loft when it fails; both 660 mm candidates were followed through 81 combined poses (section 6) |
| 6 | The delivered archive held the CT4 process projects and JSON reports, but no solids of the source-derived candidates | reproduced: those solids are private | `tools/bundle.py` writes an owner-private bundle with the candidates' STEP files, specimens, model inputs and results, hashed and reopened (section 8) |

## 2. Load cases: the outer blade's external loads as six components

`tools/load_case.py`, `pyfoldable/prototype/rotor_fe.py` (`external_wrench`). Hinge frame: x chord toward the trailing edge, y span outboard,
z pin axis; origin at the pin point on the tongue mid-plane; N and N·mm. Centrifugal field of the solid's own mass plus the complete
aerodynamic resultant of the outer blade, **not** a pin or stop reaction. The hand balance (rigid, frictionless pin, stop reaction at its
lever) is shown beside it for comparison only; it is not applied to any model.

| Specimen | Load point | rpm | External force Fx, Fy, Fz [N] | External moment Mx, My, Mz [N·mm] | Seating moment [N·mm] | Hand stop reaction on the blade [N] | Earlier single-tab loading: force / moment about the origin | Components where the single tab differs |
|---|---|---|---|---|---|---|---|---|
| `SB-h231-p8-t20-c18-fwd55-r73` **(reference)** | candidate's own speed | 1751 | 1.85, 85.39, 6.33 | 247.7, 5.7, -257.6 | 257.6 | 7.08, 0.00, -0.00 | 4.55, 85.86, 4.37 / 247.7, 0.0, -257.6 | Fx, Fz, My |
| `SB-h231-p8-t20-c18-fwd55-r73` | parent reference speed | 1802 | 1.96, 90.51, 6.75 | 265.7, 6.5, -272.6 | 272.6 | 7.49, -0.00, 0.00 | 4.81, 91.00, 4.69 / 265.7, 0.0, -272.6 | Fx, Fz, My |
| `SB-h231-p8-t20-c18-fwd55-r73` | allowance speed (knuckle span without thrust, Cd 1) | 2097 | 2.61, 122.54, 9.60 | 388.8, 11.4, -366.4 | 366.4 | 10.07, 0.00, 0.00 | 6.47, 123.19, 6.87 / 388.8, 0.0, -366.4 | Fx, Fz, My |
| `SB-h231-p8-t20-c18-fwd55-r73-rf2` **(reference)** | candidate's own speed | 1751 | 1.85, 85.42, 6.33 | 247.6, 5.7, -257.5 | 257.5 | 7.08, 0.00, -0.00 | 4.55, 85.88, 4.37 / 247.6, 0.0, -257.5 | Fx, Fz, My |
| `SB-h231-p8-t20-c18-fwd55-r73-rf2` | parent reference speed | 1802 | 1.96, 90.53, 6.75 | 265.6, 6.4, -272.6 | 272.6 | 7.49, 0.00, -0.00 | 4.81, 91.03, 4.69 / 265.6, 0.0, -272.6 | Fx, Fz, My |
| `SB-h231-p8-t20-c18-fwd55-r73-rf2` | allowance speed (knuckle span without thrust, Cd 1) | 2097 | 2.61, 122.57, 9.61 | 388.7, 11.4, -366.4 | 366.4 | 10.07, 0.00, -0.00 | 6.47, 123.23, 6.87 / 388.7, 0.0, -366.4 | Fx, Fz, My |
| `SB-h231-p8-t20-c18-fwd55-r73-rf4` **(reference)** | candidate's own speed | 1751 | 1.86, 85.48, 6.33 | 247.6, 5.7, -257.5 | 257.5 | 7.08, 0.00, -0.00 | 4.55, 85.95, 4.37 / 247.6, 0.0, -257.5 | Fx, Fz, My |
| `SB-h231-p8-t20-c18-fwd55-r73-rf4` | parent reference speed | 1802 | 1.96, 90.60, 6.75 | 265.6, 6.4, -272.5 | 272.5 | 7.49, 0.00, -0.00 | 4.81, 91.09, 4.69 / 265.6, 0.0, -272.5 | Fx, Fz, My |
| `SB-h231-p8-t20-c18-fwd55-r73-rf4` | allowance speed (knuckle span without thrust, Cd 1) | 2097 | 2.61, 122.67, 9.61 | 388.6, 11.4, -366.3 | 366.3 | 10.07, 0.00, -0.00 | 6.47, 123.32, 6.86 / 388.6, 0.0, -366.3 | Fx, Fz, My |
| `SB-h231-p6-t20-c18-back40-r73` **(reference)** | candidate's own speed | 1764 | 1.44, 83.85, 6.49 | 242.7, -35.7, 265.7 | 265.7 | -7.30, -0.00, 0.00 | -4.61, 84.05, 4.21 / 242.7, 0.0, 265.7 | Fx, Fz, My |
| `SB-h231-p6-t20-c18-back40-r73` | parent reference speed | 1802 | 1.49, 87.52, 6.81 | 255.7, -37.1, 277.6 | 277.6 | -7.63, -0.00, 0.00 | -4.82, 87.73, 4.44 / 255.7, 0.0, 277.6 | Fx, Fz, My |
| `SB-h231-p6-t20-c18-back40-r73` | allowance speed (knuckle span without thrust, Cd 1) | 2097 | 1.98, 118.49, 9.69 | 375.3, -51.1, 378.4 | 378.4 | -10.40, -0.00, -0.00 | -6.57, 118.79, 6.51 / 375.3, 0.0, 378.4 | Fx, Fz, My |
| `B-h231-interface` **(reference)** | parent reference speed (template study) | 2004 | 6.66, 188.75, 1.37 | 29.3, -11.6, -702.8 | 702.8 | 18.02, 0.00, -0.00 | 11.75, 190.36, 0.49 / 29.3, 0.0, -702.8 | Fx, My |

The single-tab loading of the second contact model carried the pin-reaction magnitude as a span pull and realised the seating moment and the
chord couple by tab forces. It therefore put the stop's share of the load on the tab as shear (Fx), a couple-sized force where the blade's own
force along the pin belongs (Fz), and no couple about the span axis (My). A reaction and an applied load are not interchangeable: the blade's
external force along the pin is the opposite of the pin's reaction on it. That loading is kept under the purpose `fixture` (`fixture_tab`).

## 3. Contact model 3

`tools/fe_rotor.py` (docstring: full description). In short:

- **Load.** The wrench acts on a load node at the outer blade's centre of mass, as a force and the remaining free couple. That node sits on a
  stiff arm (BEAM188, steel, Ø10) from the pilot of a force-distributing coupling (RBE3) over 60 nodes at the outer end of the blade stub. A
  linear coupling alone lets a dead load travel with the coupled nodes; on the arm it travels with the centre of mass, as a rigid outer blade's
  load would. The whole outer blade's resultant is applied there and the specimen carries no body load: the stub's own centrifugal load is
  neither counted twice nor left out, but it crosses the stub's section instead of arising along it.
- **Three load steps.** In-plane part (Fx, Fy, Mz) with hold nodes fixed; the rest (Fz, Mx, My) added; hold reactions ramped to zero.
- **Pin.** No node is held. Head under the −z cheek, retainer ring beyond the +z cheek, the kit hardware's axial play shared a third under
  the head and two thirds under the retainer, contact on the cheeks' spot faces. For a metal pin this is a provisional configuration.
- **Checks, declared before the runs.** Intended against applied load, read back from the model before the solve: 1% of the
  force and of the moment about the origin per component (absolute floors 0.02 N, 0.5 N·mm), about the origin and about a
  second point. Applied against reacted after the solve: 2 % (the solver stops at a residual of 0.5 % of the force). Weak springs and
  released hold nodes: at most 2 % of the load, summed node by node. Tongue and pin balance as free bodies under the contact sums (this fixes
  the sign of those sums). A run that fails any of these is not counted.
- **Mesh criterion, declared before the studies.** at least three solved levels of one fixed-region quantity; the last step is at most 5 % and not larger than the step before it (unless both are within 1 %). A value below an allowable is not convergence.
- **Study mesh.** Contact-zone element size 0.9 mm (0.6 mm in the second model; 0.6 mm runs where they solved: `rotor_h06`, `rotor_h06_x`).
  The mesh studies vary a local size on a fixed probe region and leave the contact-zone size alone.

## 4. Runs

### `SB-h231-p8-t20-c18-fwd55-r73`: forward Ø8, sharp tail root (as built)

| Run | Purpose | Nodes | Governing criterion of the printed bodies | Stress / exploratory allowable [MPa] | Ratio to allowable | Utilisation with safety factor 2 | Stop force [N] | Tongue tilt about the chord axis [°] | Largest moment error of the load checks [N·mm] / moment share of the supports |
|---|---|---|---|---|---|---|---|---|---|
| rotor_c400 | rotor_equivalent | 175967 | in plane tension at tail root | 13.0 / 40 | 0.32 | 0.65 | 7.85 | 1.31 | 2.3 / 0.7 % |
| rotor_slab (**not counted**: did not converge: solver or equilibrium check; applied vs reacted: Mx) | rotor_equivalent | 175967 | in plane tension at tail root | 13.4 / 40 | 0.33 | 0.67 | 8.14 | 1.31 | 55.9 / 0.3 % |
| rotor | rotor_equivalent | 88259 | across layer tension at cheek hole | 7.1 / 20 | 0.35 | 0.71 | 7.36 | 1.68 | 5.0 / 1.2 % |
| rotor_rootlow_300 | rotor_equivalent | 90626 | in plane tension at tail root | 22.5 / 40 | 0.56 | 1.12 | 7.76 | 1.69 | 4.7 / 1.1 % |
| rotor_rootlow_150 | rotor_equivalent | 101218 | in plane tension at tail root | 31.6 / 40 | 0.79 | 1.58 | 7.32 | 1.70 | 6.1 / 1.2 % |
| rotor_rootlow_75 | rotor_equivalent | 172408 | in plane tension at tail root | 42.7 / 40 | 1.07 | 2.13 | 7.57 | 1.74 | 4.6 / 1.2 % |
| rotor_hold_node | rotor_equivalent | 84397 | in plane tension at tongue hole side | 14.3 / 40 | 0.36 | 0.71 | 7.58 | 1.04 | 4.5 / 0.7 % |
| rotor_mu04 | rotor_equivalent | 88259 | across layer tension at cheek hole | 7.5 / 20 | 0.38 | 0.75 | 8.17 | 1.67 | 4.9 / 1.2 % |
| rotor_h06 (**not counted**: did not converge: solver or equilibrium check; applied vs reacted: My) | rotor_equivalent | 175796 | in plane tension at tongue hole side | 13.9 / 40 | 0.35 | 0.69 | 7.72 | 1.60 | 7.5 / 1.2 % |
| rotor_pla770 | rotor_equivalent | 88053 | across layer tension at cheek hole | 6.8 / 20 | 0.34 | 0.68 | 8.19 | 1.77 | 5.1 / 1.2 % |
| rotor_allowance_speed_knuckle_ (**not counted**: did not converge: solver or equilibrium check; applied vs reacted: My) | rotor_equivalent | 88259 | in plane tension at tongue hole side | 19.5 / 40 | 0.49 | 0.98 | 10.18 | 2.27 | 12.1 / 1.6 % |
| fixture_tab | fixture | 88259 | in plane tension at tongue hole side | 12.3 / 40 | 0.31 | 0.62 | 7.54 | 1.09 | 0.4 / 0.8 % |
| rotor_x | rotor_equivalent | 88259 | across layer tension at cheek hole | 7.2 / 20 | 0.36 | 0.72 | 7.51 | 1.67 | 0.0 / 0.5 % |
| rotor_allowance_speed_knuckle__x | rotor_equivalent |  | **not counted**: did not converge: RuntimeError: MapdlExitedError: Error: MAPDL server connection terminated unexpectedly while running: <path> call; loads not checked |  |  |  |  |  |  |
| rotor_h06_x | rotor_equivalent | 175796 | in plane tension at tongue hole side | 13.9 / 40 | 0.35 | 0.70 | 7.63 | 1.60 | 0.0 / 0.5 % |
| rotor_pla770_x | rotor_equivalent |  | **not counted**: did not converge: RuntimeError: MapdlExitedError: Error: MAPDL server connection terminated unexpectedly while running: <path> call; loads not checked |  |  |  |  |  |  |

Reference run `rotor_x`: the load point travels 0.01, 0.25, 1.93 mm; about the fixed origin the joint reacts
Mx 84 N·mm of the 248 N·mm applied about the undeformed origin: the tongue tilts in its clearances and bends,
and the span force then relieves the chord couple. Along the pin the applied force is 6.33 N; the cheek faces carry -3.01 N, pin friction -3.92 N,
the head -8.63 N and the retainer 0.00 N.

| Pin section z [mm] | Axial [N] | Shear [N] | Bending [N·mm] | Axial stress [MPa] | Bending stress [MPa] | Largest shear stress [MPa] |
|---|---|---|---|---|---|---|
| 1.125 | 2.64 | 21.81 | 63.5 | 0.05 | 1.26 | 0.58 |
| -1.125 | 6.53 | 60.98 | 11.5 | 0.13 | 0.23 | 1.62 |

`rotor_pla770` (printed pin Ø7.7): nominal section tension 1.51 MPa against 20 MPa across the layers, 0.15 with the safety factor. Nominal section value from the contact forces; the head and retainer junctions and the contact edges are not resolved, and shear on the layers has no declared allowable: not a verdict on the pin. Nodal peaks: shank between seats 4.1 MPa, head and its junction 4.2 MPa, retainer and its junction 1.3 MPa, shank axis core 0.6 MPa.

Against the run `rotor` (linear coupling, study mesh) of the same specimen. `_x` is the same run with the beam-spider coupling; a label names
whatever else differs (pin, friction, load point, hold, mesh):

| Run | Utilisation with safety factor | Governing zone | Stop force [N] | Largest axial force on a pin section [N] |
|---|---|---|---|---|
| rotor_c400 | 0.71 → 0.65 | cheek hole → tail root | 7.36 → 7.85 | 6.60 → 6.13 |
| rotor_hold_node | 0.71 → 0.71 | cheek hole → tongue hole side | 7.36 → 7.58 | 6.60 → 9.32 |
| rotor_mu04 | 0.71 → 0.75 | cheek hole → cheek hole | 7.36 → 8.17 | 6.60 → 6.62 |
| rotor_pla770 | 0.71 → 0.68 | cheek hole → cheek hole | 7.36 → 8.19 | 6.60 → 6.70 |
| fixture_tab | 0.71 → 0.62 | cheek hole → tongue hole side | 7.36 → 7.54 | 6.60 → 4.29 |
| rotor_x | 0.71 → 0.72 | cheek hole → cheek hole | 7.36 → 7.51 | 6.60 → 6.53 |
| rotor_h06_x | 0.71 → 0.70 | cheek hole → tongue hole side | 7.36 → 7.63 | 6.60 → 6.68 |

### `SB-h231-p8-t20-c18-fwd55-r73-rf2`: forward Ø8, 2 mm tail-root fillet

| Run | Purpose | Nodes | Governing criterion of the printed bodies | Stress / exploratory allowable [MPa] | Ratio to allowable | Utilisation with safety factor 2 | Stop force [N] | Tongue tilt about the chord axis [°] | Largest moment error of the load checks [N·mm] / moment share of the supports |
|---|---|---|---|---|---|---|---|---|---|
| rotor | rotor_equivalent | 89222 | in plane tension at tongue hole side | 14.1 / 40 | 0.35 | 0.71 | 7.34 | 1.69 | 5.1 / 1.2 % |
| rotor_rootlow_500 | rotor_equivalent | 91045 | across layer tension at cheek hole | 7.2 / 20 | 0.36 | 0.72 | 7.49 | 1.70 | 4.9 / 1.2 % |
| rotor_rootlow_250 (**not counted**: did not converge: solver or equilibrium check; applied vs reacted: My) | rotor_equivalent | 100067 | across layer tension at cheek hole | 7.2 / 20 | 0.36 | 0.72 | 7.67 | 1.69 | 7.7 / 1.2 % |
| rotor_rootlow_125 | rotor_equivalent | 152493 | across layer tension at cheek hole | 7.2 / 20 | 0.36 | 0.72 | 7.57 | 1.72 | 3.8 / 1.2 % |
| rotor_x | rotor_equivalent |  | **not counted**: did not converge: RuntimeError: MapdlExitedError: Error: MAPDL server connection terminated unexpectedly while running: <path> call; loads not checked |  |  |  |  |  |  |
| rotor_rootlow_500_x | rotor_equivalent | 91045 | across layer tension at cheek hole | 7.2 / 20 | 0.36 | 0.72 | 7.50 | 1.69 | 0.0 / 0.5 % |
| rotor_rootlow_250_x | rotor_equivalent | 100067 | across layer tension at cheek hole | 7.2 / 20 | 0.36 | 0.72 | 7.60 | 1.69 | 0.0 / 0.5 % |
| rotor_rootlow_125_x | rotor_equivalent | 152493 | across layer tension at cheek hole | 7.1 / 20 | 0.36 | 0.71 | 7.44 | 1.70 | 0.0 / 0.5 % |

Reference run `rotor`: the load point travels 0.00, 0.26, 1.88 mm; about the fixed origin the joint reacts
Mx 90 N·mm of the 248 N·mm applied about the undeformed origin: the tongue tilts in its clearances and bends,
and the span force then relieves the chord couple. Along the pin the applied force is 6.33 N; the cheek faces carry -3.19 N, pin friction -3.94 N,
the head -8.36 N and the retainer 0.00 N.

| Pin section z [mm] | Axial [N] | Shear [N] | Bending [N·mm] | Axial stress [MPa] | Bending stress [MPa] | Largest shear stress [MPa] |
|---|---|---|---|---|---|---|
| 1.125 | 2.72 | 21.81 | 64.2 | 0.05 | 1.28 | 0.58 |
| -1.125 | 6.61 | 61.34 | 11.4 | 0.13 | 0.23 | 1.63 |

### `SB-h231-p8-t20-c18-fwd55-r73-rf4`: forward Ø8, 4 mm tail-root fillet

| Run | Purpose | Nodes | Governing criterion of the printed bodies | Stress / exploratory allowable [MPa] | Ratio to allowable | Utilisation with safety factor 2 | Stop force [N] | Tongue tilt about the chord axis [°] | Largest moment error of the load checks [N·mm] / moment share of the supports |
|---|---|---|---|---|---|---|---|---|---|
| rotor | rotor_equivalent | 89169 | across layer tension at cheek hole | 7.2 / 20 | 0.36 | 0.72 | 7.54 | 1.69 | 6.4 / 1.2 % |
| rotor_rootlow_500 | rotor_equivalent | 95190 | across layer tension at cheek hole | 7.2 / 20 | 0.36 | 0.72 | 7.56 | 1.69 | 5.8 / 1.1 % |
| rotor_rootlow_250 | rotor_equivalent | 123833 | across layer tension at cheek hole | 7.2 / 20 | 0.36 | 0.72 | 7.70 | 1.70 | 6.1 / 1.2 % |
| rotor_x | rotor_equivalent | 89169 | across layer tension at cheek hole | 7.2 / 20 | 0.36 | 0.72 | 7.51 | 1.68 | 0.0 / 0.5 % |

Reference run `rotor_x`: the load point travels 0.00, 0.25, 1.92 mm; about the fixed origin the joint reacts
Mx 85 N·mm of the 248 N·mm applied about the undeformed origin: the tongue tilts in its clearances and bends,
and the span force then relieves the chord couple. Along the pin the applied force is 6.33 N; the cheek faces carry -3.01 N, pin friction -3.95 N,
the head -8.52 N and the retainer 0.00 N.

| Pin section z [mm] | Axial [N] | Shear [N] | Bending [N·mm] | Axial stress [MPa] | Bending stress [MPa] | Largest shear stress [MPa] |
|---|---|---|---|---|---|---|
| 1.125 | 2.65 | 21.89 | 63.8 | 0.05 | 1.27 | 0.58 |
| -1.125 | 6.57 | 60.97 | 11.7 | 0.13 | 0.23 | 1.62 |

Against the run `rotor` (linear coupling, study mesh) of the same specimen. `_x` is the same run with the beam-spider coupling; a label names
whatever else differs (pin, friction, load point, hold, mesh):

| Run | Utilisation with safety factor | Governing zone | Stop force [N] | Largest axial force on a pin section [N] |
|---|---|---|---|---|
| rotor_x | 0.72 → 0.72 | cheek hole → cheek hole | 7.54 → 7.51 | 6.68 → 6.57 |

### `SB-h231-p6-t20-c18-back40-r73`: backward Ø6 (comparator), sharp tail root

| Run | Purpose | Nodes | Governing criterion of the printed bodies | Stress / exploratory allowable [MPa] | Ratio to allowable | Utilisation with safety factor 2 | Stop force [N] | Tongue tilt about the chord axis [°] | Largest moment error of the load checks [N·mm] / moment share of the supports |
|---|---|---|---|---|---|---|---|---|---|
| rotor_slab (**not counted**: did not converge: solver or equilibrium check; applied vs reacted: Mx) | rotor_equivalent | 162768 | across layer tension at stop wall | 14.3 / 20 | 0.71 | 1.43 | 6.57 | 1.69 | 59.4 / 0.3 % |
| rotor | rotor_equivalent | 83738 | across layer tension at stop wall | 15.3 / 20 | 0.76 | 1.53 | 6.83 | 2.38 | 6.7 / 1.5 % |
| rotor_hold_node | rotor_equivalent | 80624 | in plane tension at tongue hole side | 17.6 / 40 | 0.44 | 0.88 | 6.77 | 1.20 | 5.8 / 0.9 % |
| rotor_pla570 | rotor_equivalent | 83505 | across layer tension at stop wall | 15.5 / 20 | 0.78 | 1.55 | 6.92 | 2.46 | 6.6 / 1.6 % |
| rotor_wall_300 | rotor_equivalent | 84774 | across layer tension at stop wall | 21.2 / 20 | 1.06 | 2.12 | 6.88 | 2.38 | 6.7 / 1.5 % |
| rotor_wall_150 | rotor_equivalent | 87953 | across layer tension at stop wall | 23.2 / 20 | 1.16 | 2.32 | 6.80 | 2.38 | 6.7 / 1.5 % |
| rotor_x | rotor_equivalent |  | **not counted**: did not converge: RuntimeError: MapdlExitedError: Error: MAPDL server connection terminated unexpectedly while running: <path> call; loads not checked |  |  |  |  |  |  |

Reference run `rotor`: the load point travels -0.09, 0.23, 2.46 mm; about the fixed origin the joint reacts
Mx 43 N·mm of the 243 N·mm applied about the undeformed origin: the tongue tilts in its clearances and bends,
and the span force then relieves the chord couple. Along the pin the applied force is 6.49 N; the cheek faces carry -1.50 N, pin friction -5.11 N,
the head -6.51 N and the retainer 0.00 N.

| Pin section z [mm] | Axial [N] | Shear [N] | Bending [N·mm] | Axial stress [MPa] | Bending stress [MPa] | Largest shear stress [MPa] |
|---|---|---|---|---|---|---|
| 1.125 | 1.45 | 18.24 | 55.3 | 0.05 | 2.61 | 0.86 |
| -1.125 | 6.53 | 63.33 | 37.8 | 0.23 | 1.78 | 2.99 |

`rotor_pla570` (printed pin Ø5.7): nominal section tension 3.44 MPa against 20 MPa across the layers, 0.34 with the safety factor. Nominal section value from the contact forces; the head and retainer junctions and the contact edges are not resolved, and shear on the layers has no declared allowable: not a verdict on the pin. Nodal peaks: shank between seats 4.3 MPa, head and its junction 5.5 MPa, retainer and its junction 3.2 MPa, shank axis core 0.9 MPa.

Against the run `rotor` (linear coupling, study mesh) of the same specimen. `_x` is the same run with the beam-spider coupling; a label names
whatever else differs (pin, friction, load point, hold, mesh):

| Run | Utilisation with safety factor | Governing zone | Stop force [N] | Largest axial force on a pin section [N] |
|---|---|---|---|---|
| rotor_hold_node | 1.53 → 0.88 | stop wall → tongue hole side | 6.83 → 6.77 | 6.53 → 9.62 |
| rotor_pla570 | 1.53 → 1.55 | stop wall → stop wall | 6.83 → 6.92 | 6.53 → 6.51 |
| rotor_wall_300 | 1.53 → 2.12 | stop wall → stop wall | 6.83 → 6.88 | 6.53 → 6.52 |
| rotor_wall_150 | 1.53 → 2.32 | stop wall → stop wall | 6.83 → 6.80 | 6.53 → 6.53 |

### `B-h231-interface`: NACA2412 template control, sharp tail root

| Run | Purpose | Nodes | Governing criterion of the printed bodies | Stress / exploratory allowable [MPa] | Ratio to allowable | Utilisation with safety factor 2 | Stop force [N] | Tongue tilt about the chord axis [°] | Largest moment error of the load checks [N·mm] / moment share of the supports |
|---|---|---|---|---|---|---|---|---|---|
| rotor | rotor_equivalent |  | **not counted**: did not converge: RuntimeError: MapdlExitedError: Error: MAPDL server connection terminated unexpectedly while running: <path> called by: input Sugges |  |  |  |  |  |  |
| rotor_h06 | rotor_equivalent | 190291 | across layer tension at cheek hole | 12.0 / 20 | 0.60 | 1.20 | 19.33 | 0.05 | 4.0 / 0.1 % |
| rotor_h06_x | rotor_equivalent | 190291 | across layer tension at cheek hole | 12.0 / 20 | 0.60 | 1.20 | 19.32 | 0.08 | 0.0 / 0.1 % |

Reference run `rotor_h06_x`: the load point travels 0.03, 0.34, 0.11 mm; about the fixed origin the joint reacts
Mx 10 N·mm of the 29 N·mm applied about the undeformed origin: the tongue tilts in its clearances and bends,
and the span force then relieves the chord couple. Along the pin the applied force is 1.37 N; the cheek faces carry 0.00 N, pin friction -1.62 N,
the head 0.00 N and the retainer 0.00 N.

| Pin section z [mm] | Axial [N] | Shear [N] | Bending [N·mm] | Axial stress [MPa] | Bending stress [MPa] | Largest shear stress [MPa] |
|---|---|---|---|---|---|---|
| 1.325 | -0.10 | 87.69 | 92.8 | -0.00 | 7.56 | 5.95 |
| -1.325 | 1.53 | 91.81 | 90.0 | 0.08 | 7.33 | 6.23 |

### Stub length check

The forward specimen again with an outboard stub of 28 mm instead of 14 mm (`SB-h231-p8-t20-c18-fwd55-r73-ls28`, `rotor_x`): the coupling then starts 23.5 mm beyond the
shoulder instead of 9.5 mm. Governing utilisation with the safety factor 0.720 → 0.755
(cheek hole → cheek hole), stop force 7.51 → 7.50 N, tail-root probe 11.00 → 11.14 MPa, tilt 1.67 → 1.94°.

## 5. Stop-tail root: geometry, local mesh study, fillet alternatives

The tongue is a disc about the pin (the tab) with the stop tail on a sector of ±22°. Where a flank of the tail leaves the tab circle the
two meet at a right angle with no radius: a re-entrant corner of 270° in the plane of the tongue, through its whole thickness. The second
model's governing peak sat on that corner. `fig_tongue_plan.png` shows the outline, the probe regions and the fillet alternatives;
`fig_root_paths.png` the in-plane principal stress along the fixed path across the tail root for every solved level.

**`SB-h231-p8-t20-c18-fwd55-r73`** (forward Ø8, sharp tail root (as built)): levels rotor, rotor_rootlow_300, rotor_rootlow_150, rotor_rootlow_75.

| Quantity (fixed region) | Values, coarse to fine | Mean element edge in the region [mm] | Last step | Verdict | Why |
|---|---|---|---|---|---|
| rootlow: tail_root_low.s_in_plane_max | 10.95, 22.47, 31.64, 42.69 | 1.17, 0.39, 0.20, 0.10 | +34.9 % | **not converged** | the last step is +34.9 % |
| rootlow: tail_root_low.s_across_layers_max | 5.53, 10.42, 14.43, 20.32 | 1.17, 0.39, 0.20, 0.10 | +40.8 % | **not converged** | the last step is +40.8 % |
| rootlow: tail_root_low.tau_interlayer_max | 3.31, 6.02, 7.89, 10.36 | 1.17, 0.39, 0.20, 0.10 | +31.3 % | **not converged** | the last step is +31.3 % |
| rootlow: bodies.governing_ratio | 0.35, 0.56, 0.79, 1.07 | 1.17, 0.39, 0.20, 0.10 | +34.9 % | **not converged** | the last step is +34.9 % |
| rootlow: stop.force_n | 7.36, 7.76, 7.32, 7.57 | 1.17, 0.39, 0.20, 0.10 | +3.4 % | **converged** | last step +3.4 % after -5.7 % |
| rootlow: strain_energy_nmm | 8.38, 8.38, 8.39, 8.65 | 1.17, 0.39, 0.20, 0.10 | +3.0 % | **not converged** | the steps are growing (+0.1 %, then +3.0 %) |

| Level | Probe | Nodes / elements in the region | Elements across the tongue thickness | Elements per fillet radius | Lowest element quality | In-plane tension peak [MPa] at x, y, z [mm] |
|---|---|---|---|---|---|---|
| rotor | tail_root_low | 75 / 73 | 1.7 | n/a | 0.33 | 10.95 at -6.47, -16.02, -1.00 |
| rotor | tail_root_high | 70 / 65 | 1.7 | n/a | 0.38 | 0.73 at 6.47, -16.02, -1.00 |
| rotor_rootlow_300 | tail_root_low | 1358 / 994 | 5.2 | n/a | 0.49 | 22.47 at -6.47, -16.02, -0.71 |
| rotor_rootlow_300 | tail_root_high | 56 / 51 | 1.6 | n/a | 0.44 | 0.26 at 6.47, -16.02, -1.00 |
| rotor_rootlow_150 | tail_root_low | 8724 / 6590 | 10.0 | n/a | 0.44 | 31.64 at -6.47, -16.02, -0.86 |
| rotor_rootlow_150 | tail_root_high | 63 / 64 | 1.7 | n/a | 0.40 | 0.62 at 6.47, -16.02, -1.00 |
| rotor_rootlow_75 | tail_root_low | 62102 / 46993 | 19.8 | n/a | 0.34 | 42.69 at -6.47, -16.02, -0.85 |
| rotor_rootlow_75 | tail_root_high | 55 / 56 | 1.6 | n/a | 0.38 | 0.41 at 6.47, -16.02, -1.00 |

**`SB-h231-p8-t20-c18-fwd55-r73-rf2`** (forward Ø8, 2 mm tail-root fillet): levels rotor, rotor_rootlow_500, rotor_rootlow_250 (**not counted**), rotor_rootlow_125, rotor_rootlow_500_x, rotor_rootlow_250_x, rotor_rootlow_125_x.

| Quantity (fixed region) | Values, coarse to fine | Mean element edge in the region [mm] | Last step | Verdict | Why |
|---|---|---|---|---|---|
| rootlow: tail_root_low.s_in_plane_max | 9.55, 9.43, n/a, 9.70 | 0.93, 0.56, n/a, 0.17 | n/a | **insufficient levels** | fewer than three solved levels with a finite value (a failed level is not passed over) |
| rootlow: tail_root_low.s_across_layers_max | 4.54, 4.76, n/a, 5.04 | 0.93, 0.56, n/a, 0.17 | n/a | **insufficient levels** | fewer than three solved levels with a finite value (a failed level is not passed over) |
| rootlow: tail_root_low.tau_interlayer_max | 4.46, 4.58, n/a, 4.78 | 0.93, 0.56, n/a, 0.17 | n/a | **insufficient levels** | fewer than three solved levels with a finite value (a failed level is not passed over) |
| rootlow: bodies.governing_ratio | 0.35, 0.36, n/a, 0.36 | 0.93, 0.56, n/a, 0.17 | n/a | **insufficient levels** | fewer than three solved levels with a finite value (a failed level is not passed over) |
| rootlow: stop.force_n | 7.34, 7.49, n/a, 7.57 | 0.93, 0.56, n/a, 0.17 | n/a | **insufficient levels** | fewer than three solved levels with a finite value (a failed level is not passed over) |
| rootlow: strain_energy_nmm | 8.43, 8.53, n/a, 8.42 | 0.93, 0.56, n/a, 0.17 | n/a | **insufficient levels** | fewer than three solved levels with a finite value (a failed level is not passed over) |
| rootlow (beam-spider coupling) (starting at rotor_rootlow_500_x: rotor_x not counted): tail_root_low.s_in_plane_max | 9.38, 9.53, 9.58 | 0.56, 0.31, 0.17 | +0.6 % | **converged** | last step +0.6 % after +1.6 % |
| rootlow (beam-spider coupling) (starting at rotor_rootlow_500_x: rotor_x not counted): tail_root_low.s_across_layers_max | 4.79, 4.94, 5.03 | 0.56, 0.31, 0.17 | +1.8 % | **converged** | last step +1.8 % after +3.1 % |
| rootlow (beam-spider coupling) (starting at rotor_rootlow_500_x: rotor_x not counted): tail_root_low.tau_interlayer_max | 4.59, 4.64, 4.75 | 0.56, 0.31, 0.17 | +2.2 % | **not converged** | the steps are growing (+1.2 %, then +2.2 %) |
| rootlow (beam-spider coupling) (starting at rotor_rootlow_500_x: rotor_x not counted): bodies.governing_ratio | 0.36, 0.36, 0.36 | 0.56, 0.31, 0.17 | -1.2 % | **not converged** | the steps are growing (-0.4 %, then -1.2 %) |
| rootlow (beam-spider coupling) (starting at rotor_rootlow_500_x: rotor_x not counted): stop.force_n | 7.50, 7.60, 7.44 | 0.56, 0.31, 0.17 | -2.1 % | **not converged** | the steps are growing (+1.4 %, then -2.1 %) |
| rootlow (beam-spider coupling) (starting at rotor_rootlow_500_x: rotor_x not counted): strain_energy_nmm | 8.13, 8.05, 8.06 | 0.56, 0.31, 0.17 | +0.1 % | **converged** | last step +0.1 % after -0.9 % |

| Level | Probe | Nodes / elements in the region | Elements across the tongue thickness | Elements per fillet radius | Lowest element quality | In-plane tension peak [MPa] at x, y, z [mm] |
|---|---|---|---|---|---|---|
| rotor | tail_root_low | 542 / 345 | 2.2 | 2.2 | 0.02 | 9.55 at -7.06, -16.69, -1.00 |
| rotor | tail_root_high | 556 / 355 | 2.2 | 2.2 | 0.02 | 1.68 at 7.41, -15.86, -1.00 |
| rotor_rootlow_500 | tail_root_low | 1559 / 1038 | 3.6 | 3.6 | 0.04 | 9.43 at -7.06, -16.69, -1.00 |
| rotor_rootlow_500 | tail_root_high | 557 / 359 | 2.2 | 2.2 | 0.02 | 1.65 at 7.41, -15.86, -1.00 |
| rotor_rootlow_250 (**not counted**) | tail_root_low | 7968 / 5512 | 6.5 | 6.5 | 0.07 | 9.59 at -7.06, -16.69, -1.00 |
| rotor_rootlow_250 (**not counted**) | tail_root_high | 536 / 327 | 2.2 | 2.2 | 0.02 | 1.65 at 7.41, -15.86, -1.00 |
| rotor_rootlow_125 | tail_root_low | 46313 / 33828 | 12.1 | 12.1 | 0.06 | 9.70 at -7.06, -16.69, -1.00 |
| rotor_rootlow_125 | tail_root_high | 532 / 341 | 2.2 | 2.2 | 0.02 | 1.57 at 7.53, -15.71, -1.00 |
| rotor_rootlow_500_x | tail_root_low | 1559 / 1038 | 3.6 | 3.6 | 0.04 | 9.38 at -7.06, -16.69, -1.00 |
| rotor_rootlow_500_x | tail_root_high | 557 / 359 | 2.2 | 2.2 | 0.02 | 1.53 at 7.41, -15.86, -1.00 |
| rotor_rootlow_250_x | tail_root_low | 7968 / 5512 | 6.5 | 6.5 | 0.07 | 9.53 at -7.06, -16.69, -1.00 |
| rotor_rootlow_250_x | tail_root_high | 536 / 327 | 2.2 | 2.2 | 0.02 | 1.53 at 7.41, -15.86, -1.00 |
| rotor_rootlow_125_x | tail_root_low | 46313 / 33828 | 12.1 | 12.1 | 0.06 | 9.58 at -7.06, -16.69, -1.00 |
| rotor_rootlow_125_x | tail_root_high | 532 / 341 | 2.2 | 2.2 | 0.02 | 1.53 at 7.53, -15.71, -1.00 |

**`SB-h231-p8-t20-c18-fwd55-r73-rf4`** (forward Ø8, 4 mm tail-root fillet): levels rotor, rotor_rootlow_500, rotor_rootlow_250.

| Quantity (fixed region) | Values, coarse to fine | Mean element edge in the region [mm] | Last step | Verdict | Why |
|---|---|---|---|---|---|
| rootlow: tail_root_low.s_in_plane_max | 7.10, 7.01, 7.25 | 1.17, 0.59, 0.32 | +3.4 % | **not converged** | the steps are growing (-1.2 %, then +3.4 %) |
| rootlow: tail_root_low.s_across_layers_max | 3.31, 3.57, 3.73 | 1.17, 0.59, 0.32 | +4.4 % | **converged** | last step +4.4 % after +7.8 % |
| rootlow: tail_root_low.tau_interlayer_max | 3.41, 3.52, 3.62 | 1.17, 0.59, 0.32 | +2.8 % | **converged** | last step +2.8 % after +3.4 % |
| rootlow: bodies.governing_ratio | 0.36, 0.36, 0.36 | 1.17, 0.59, 0.32 | +0.6 % | **converged** | last step +0.6 % after -0.2 % |
| rootlow: stop.force_n | 7.54, 7.56, 7.70 | 1.17, 0.59, 0.32 | +1.9 % | **not converged** | the steps are growing (+0.2 %, then +1.9 %) |
| rootlow: strain_energy_nmm | 8.52, 8.29, 8.44 | 1.17, 0.59, 0.32 | +1.7 % | **converged** | last step +1.7 % after -2.7 % |

| Level | Probe | Nodes / elements in the region | Elements across the tongue thickness | Elements per fillet radius | Lowest element quality | In-plane tension peak [MPa] at x, y, z [mm] |
|---|---|---|---|---|---|---|
| rotor | tail_root_low | 793 / 502 | 1.7 | 3.4 | 0.03 | 7.10 at -7.63, -17.00, -1.00 |
| rotor | tail_root_high | 821 / 503 | 1.8 | 3.5 | 0.03 | 1.81 at 8.16, -15.73, -1.00 |
| rotor_rootlow_500 | tail_root_low | 4782 / 3159 | 3.4 | 6.8 | 0.06 | 7.01 at -7.63, -17.00, -1.00 |
| rotor_rootlow_500 | tail_root_high | 796 / 491 | 1.7 | 3.4 | 0.03 | 1.79 at 8.16, -15.73, -1.00 |
| rotor_rootlow_250 | tail_root_low | 26030 / 18088 | 6.2 | 12.4 | 0.06 | 7.25 at -7.63, -17.00, -1.00 |
| rotor_rootlow_250 | tail_root_high | 806 / 491 | 1.7 | 3.5 | 0.03 | 1.74 at 8.16, -15.73, -1.00 |

**`SB-h231-p6-t20-c18-back40-r73`** (backward Ø6 (comparator), sharp tail root): levels rotor, rotor_wall_300, rotor_wall_150.

| Quantity (fixed region) | Values, coarse to fine | Mean element edge in the region [mm] | Last step | Verdict | Why |
|---|---|---|---|---|---|
| wall: stop_wall_corner.s_in_plane_max | 13.87, 17.20, 19.93 | 0.62, 0.34, 0.19 | +15.9 % | **not converged** | the last step is +15.9 % |
| wall: stop_wall_corner.s_across_layers_max | 15.25, 21.25, 23.19 | 0.62, 0.34, 0.19 | +9.1 % | **not converged** | the last step is +9.1 % |
| wall: stop_wall_corner.tau_interlayer_max | 5.04, 6.28, 8.13 | 0.62, 0.34, 0.19 | +29.3 % | **not converged** | the last step is +29.3 % |
| wall: bodies.governing_ratio | 0.76, 1.06, 1.16 | 0.62, 0.34, 0.19 | +9.1 % | **not converged** | the last step is +9.1 % |
| wall: stop.force_n | 6.83, 6.88, 6.80 | 0.62, 0.34, 0.19 | -1.1 % | **not converged** | the steps are growing (+0.8 %, then -1.1 %) |
| wall: strain_energy_nmm | 9.22, 9.23, 9.23 | 0.62, 0.34, 0.19 | +0.0 % | **converged** | last step +0.0 % after +0.0 % |

| Level | Probe | Nodes / elements in the region | Elements across the tongue thickness | Elements per fillet radius | Lowest element quality | In-plane tension peak [MPa] at x, y, z [mm] |
|---|---|---|---|---|---|---|
| rotor | tail_root_low | 65 / 53 | 1.7 | n/a | 0.38 | 1.33 at -7.27, -15.67, 0.01 |
| rotor | tail_root_high | 71 / 60 | 1.7 | n/a | 0.40 | 10.72 at 6.47, -16.02, -1.00 |
| rotor | stop_wall_corner | 131 / 104 | n/a | n/a | 0.21 | 13.87 at 11.98, -33.02, 1.25 |
| rotor_wall_300 | tail_root_low | 65 / 53 | 1.7 | n/a | 0.38 | 1.34 at -7.27, -15.67, 0.01 |
| rotor_wall_300 | tail_root_high | 71 / 60 | 1.7 | n/a | 0.40 | 10.76 at 6.47, -16.02, -1.00 |
| rotor_wall_300 | stop_wall_corner | 640 / 387 | n/a | n/a | 0.33 | 17.20 at 11.98, -33.02, 1.47 |
| rotor_wall_150 | tail_root_low | 65 / 53 | 1.7 | n/a | 0.38 | 1.33 at -7.27, -15.67, 0.01 |
| rotor_wall_150 | tail_root_high | 71 / 60 | 1.7 | n/a | 0.40 | 10.70 at 6.47, -16.02, -1.00 |
| rotor_wall_150 | stop_wall_corner | 3067 / 2022 | n/a | n/a | 0.37 | 19.93 at 11.98, -33.02, 1.25 |

## 6. Folding with play

`real_profile_20261202/candidates/<name>/candidate.json` (play stage of 2026-12-03, `pyfoldable/prototype/clevis_motion.py`). Rigid bodies,
nominal geometry, **sampled** poses on the short joint; the loosest named printed pin, moved with the pose; every face state (axial float,
rocking) alone and combined with the in-plane float in eight directions; seated pose, then 15° steps and 1° over the last 6°.

| Candidate | Nominal free fold | Sampled poses | Lowest played travel | Limiting pose | Unresolved states |
|---|---|---|---|---|---|
| `SB-h231-p8-t20-c18-fwd55-r73` | 87.00° | 81 | 87.00° | nominal | {"in-plane 135, rx-1": [87.0], "in-plane 180, ry-1": [87.0]} |
| `SB-h231-p6-t20-c18-back40-r73` | 78.25° | 81 | 75.25° | in-plane 315, w-1 | none recorded |

The fillet variants were not swept: their fillets lie inside the slot disc, between the cheeks, and do not reach the cheek rims that limit
both folds; this is a geometric argument, not a played check of the variants.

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
   under that stop force is about 2.6 MPa (a hand value: 7.5 N on a 19 mm lever over a 2.0 × 12.9 mm section).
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

