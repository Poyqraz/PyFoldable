# Current state and repository reality report

**Audited 2026-09-17. Code baseline:**
`ca81d2d2b19622d65453e269d7bfcb48e70aec32` (merged GEOM-04 PR #63).
This is a dated snapshot, not a claim that the branch never advances. Recheck git
before starting. The dated entries below continue to 2026-11-17. The reality summary and
capability inventory were last aligned with code at `7e14ab2` (2026-11-17, phase-1 work
packages WP0–WP10 on `feature/dust-mbdyn-precice-coupling`).

**2026-09-19 documentation reconciliation** at main `d7afc391d5f41b15259826b99a5ed7560153439e`
(no application change): an independent re-audit of the 2026-09-17 snapshot
corrected stale `pythrust/foldable/` paths and undated “next PY-06 / PY-05”
sentences in historical plans. A large onboarding dump and task→file map were
reviewed against AGENTS.md, this file, architecture overview and the commands
guide, then **not** added; they duplicated those pages. This increment does not
change application behavior.

**2026-09-24 CMM-1.** A separate partial coupled screening transient is
implemented. States are hinge angle, hinge rate, and shaft speed. PR-07 motor
algebra and foldable BEM are reused; PY-05, PR-07, and GEOM #67–#69 behavior
stay in place. Aerodynamic hinge torque is omitted, not reported as a physical
zero. Each accepted RK45 dense interval is audited on its continuous
quartic by real-axis extremum isolation. Boundary equality requires the same
isolated stationary root; unresolved root identity fails closed, and v1 does
not publish a `model_domain_exit` point. Represented mass pivots, not analytical positivity
alone, authorize the solve. A standalone report contains the exact sealed
request. `physical_qualification` remains false and `full_propeller_clearance`
remains null. Contract: [CMM-1](../cmm1_partial_coupled_transient.md).

**2026-09-25 CMM-1 numerical verification.** Phase 4 evidence is
[numerical verification](../cmm1_numerical_verification.md). Phase-4 evidence
was merged in PR #72. Final PR head
`7494ffa7c2ba9f676152b02eebe54b794d7a8f52`. Merge commit
`b99c3f9f109e034380edfd6120c144bc9f66f030`. Numerical verification is complete
for the declared CMM-1 screening model. The production screening code was
unchanged by that evidence PR. `physical_qualification` remains false.
PR-06C remains unresolved. No aerodynamic hinge load exists. No GEOM gate is
promoted. There is no calibration and no experimental validation. CMM-2 is
not approved.

**2026-09-25 planar aerodynamic load prerequisite.** A screening adapter maps
the existing projected foldable-BEM field to a whole-rotor shaft generalized
aerodynamic load and one one-tip planar hinge generalized load. Model id
`planar_projected_material_load_v1`. Qualification
`screening_only_projected_rate_independent`. The prerequisite was independently
reviewed and merged in PR #74. ADR-006 is accepted. Final reviewed head
`d6624ba3e61f8dbb48001d784d8cd51d321c0e10`. Merge commit
`f6fe71912060a26f2dbd8d0665db5f2bda09b48f`. The production model remains
screening-only. This does not implement CMM-2 transient coupling, does not
change CMM-1 or its Phase-4 evidence, and does not establish folded-tip
aerodynamics or a validated hinge torque. `physical_qualification` remains
false. CMM-1 still omits aerodynamic hinge torque
(`unavailable_omitted_by_cmm1`). PR-06C remains unresolved. No GEOM gate is
promoted. There is no calibration and no experimental validation. CMM-2 is
not approved and not implemented. Contract:
[planar aero-load prerequisite](../cmm2_planar_aero_load_prerequisite.md).

**2026-09-26 CMM-2 PR-A isolated dynamics.** A separate screening transient
uses the accepted planar load identifiers with analytic paired loads. Model
class `coupled_aero_hinge_screening_only`. Implementation id
`cmm2_planar_projected_rate_independent_coupling_v1`. Whole-rotor shaft load
is not multiplied by `N`; one-tip hinge load is multiplied once. The isolated
slice was independently reviewed and merged in PR #76. ADR-007 is accepted for
that screening dynamics contract only. Final reviewed head
`da4dcb2589c1a58f1cb97ceb285968a66036e97f`. Merge commit
`63c75346c09280ed4572784aca1a6f1014463744`. The accepted slice includes the
reviewed centrifugal compatibility correction: CMM-2 uses the same `speed**2`
expression as CMM-1. The reviewed 21,062-state zero-hinge characterization
included square-equal and square-divergent shaft speeds and observed 0 ULP on
the compatibility quantities. That observation is not a universal IEEE-754
theorem. Production FoldableBEM source binding is absent. A source-bound
sealed CMM-2 production report is absent. Independent CMM-2 numerical
verification is not complete. The next CMM-2 implementation slice is that
production binding. There is no dashboard. The slice does not change CMM-1.
`physical_qualification` remains false. CMM-1 still reports
`aerodynamic_hinge_torque_status = unavailable_omitted_by_cmm1`. PR-06C
remains unresolved. No GEOM gate is promoted. There is no calibration and no
experimental validation. This does not state that CMM-2 is complete or
physically validated. Contract:
[CMM-2 PR-A](../cmm2_coupled_transient_contract.md).

**2026-09-28 CMM-2 PR-B source-bound screening service.** A separate application
module seals a CMM-2 request and binds PR-07, one FoldableBEM solve, and one
call to the accepted planar map on that same returned object. Service id
`pyfoldable.application.cmm2_coupled_transient_service`. Service implementation
id `cmm2_source_bound_screening_service_v1`. The dynamics implementation id is
unchanged. Whole-rotor shaft load is the mapped generalized field and is not
multiplied by `N`. One-tip hinge load is the mapped one-tip field. The
collective mapped hinge field is not fed into that slot. `bounds` stays
`"error"`. The request hash and report hash identify content. They do not
authenticate a source or establish qualification. The slice was independently
reviewed and merged in PR #78. ADR-008 is accepted for this software
integration only. Final reviewed head
`653526bca79160a2ec41e2e2ebea802dd8b39d1c`. Merge commit
`6f72b28273b38334851df570b1c4cccbbc6b5140`. Independent CMM-2 numerical
verification, PR-C, is not implemented. There is no dashboard. The service
does not change CMM-1 or the accepted load-map mathematics.
`physical_qualification` remains false. PR-06C remains unresolved. No GEOM
gate is promoted. There is no calibration and no experimental validation.
This does not state that CMM-2 is complete or physically validated. Binding:
[CMM-2 source-bound production binding](../cmm2_source_bound_production_binding.md).

**2026-09-29 CMM-2 PR-C verification contract.** The numerical-verification
contract was independently reviewed at head
`613072514f793f2a1bc65704f9158f536210707f`. The narrow C2V-02
initial-acceleration arithmetic amendment was independently reviewed at
technical head `b840ec55b4d1dd57197b97e91e1a48a7fbe7da0d`. That review is
APPROVE from a separate read-only automated reviewer and is not a submitted
GitHub review. Status is REVIEWED / FROZEN FOR IMPLEMENTATION WITH C2V-02
ARITHMETIC AMENDMENT. The amendment changes only initial-acceleration
accounting. Ordinary Q2 remains required. The analytic bridge is an
accounting bound. The trajectory acceptance policy was never reopened.
Implementation against this amended contract has not started. No merged or
accepted PR-C verification implementation exists. Draft PR #81 contains a
blocked evidence implementation attempt. That draft is unmerged and BLOCKED.
Its C2V-02 and C2V-03 trajectory results remain FAIL. Independent CMM-2
numerical verification remains not established. No accepted PR-C evidence
exists. ADR-009 is not created and is not accepted. `physical_qualification`
remains false. PR-06C remains unresolved. No GEOM gate is promoted. There is
no calibration and no experimental validation. Contract:
[CMM-2 PR-C numerical verification contract](../cmm2_numerical_verification_contract.md).

**2026-09-30 CMM-2 Radau remediation contract.** The design contract is
REVIEWED / FROZEN FOR IMPLEMENTATION — CMM-2 RADAU AMENDMENT at technical
reviewed head `2ec4da9acdccc7508fab7c33f289ec9771b2ea65`. That review is
APPROVE FOR CONTRACT FREEZE from a separate read-only automated reviewer and
is not a submitted GitHub review. The later status-closure commit is not that
technical head. Freezing approves the design contract. It does not authorize
production implementation, demonstrate feasibility, establish PR-C
verification, or accept ADR-009. Current production remains RK45/v1. The
frozen amendment governs a separately authorized future CMM-2 v2
implementation. Radau is not implemented. CMM-1 remains RK45. Q1–Q4, DOP853
A/B, fixtures, controls and trajectory gates remain unchanged; Q5 and
runtime/partition/minimum-SciPy measurements remain pending. Draft PR #81 is a
separate blocked evidence attempt, not accepted PR-C verification. Independent
CMM-2 numerical verification is not established. ADR-009 is not created or
accepted; `physical_qualification=false`. PR-06C remains unresolved, with no GEOM
promotion, calibration or experimental validation. Earlier dated acceptance
records remain historical provenance. Contract:
[CMM-2 Radau remediation contract](../cmm2_radau_remediation_contract.md).

**2026-11-12 optional DUST–MBDyn–preCICE dynamic route (proposed, unreviewed).** Branch
`feature/dust-mbdyn-precice-coupling` from PR #113 revision `5d9a5175`. The research
workspace gains an optional coupled analysis: pinned DUST 3b1d2e61 + preCICE 2.5.0 +
MBDyn develop 55c86cc6 run as external processes under a detached supervisor, bound to
the same design and retained-provider admission as the fully deployed BEM (unchanged).
Prescribed constant shaft speed, rigid proximal/distal segments, ideal in-plane fold
hinge with declared spring/damper/penalty-stop law; every accepted window is audited
against the admitted polar envelope; failed, unconverged, uncovered, cancelled or
timed-out runs keep only a labelled valid prefix. Genuine coupled runs with hinge
release, stop contact and rebound were executed (run ledger in the
[handoff](handoffs/coupled-dust-mbdyn-precice-20261112.md)). The earlier post-release thrust
rise was traced to free vortices at the hinge between per-segment lifting lines; the default
aerodynamic topology is now one continuous lifting line per blade with RBF coupling
(`continuous_rbf`); earlier records restore as `split_rigid`. The rbf route sits ≈ 1.4 % below
standalone DUST thrust for the same line (locked open, 5°): located in DUST 3b1d2e61's rbf
branch, which evaluates the lifting-line body velocity at the leading line instead of the
control point (reproduced by a diagnostic standalone build), partly offset by MBDyn's
step-dependent node speed; not corrected, bias during motion not measured. Histories are short
analysis windows (main case: 2 latched + 3 released revolutions); the 24 MiB record bound is
reported before a run as the supported duration, and records transport as bounded `.json.gz`
or `.json.xz`; uploads are capped by the server-wide 5 MiB limit on every Streamlit version, so
the main record restores by upload as `.json.xz` (4.60 MB) or from its run folder.
Closure evidence: `reports/coupled_closure_20261112/`. The *Akış ve tepki* view shows the
DUST wake (vortex particles, panel wake, dust_post velocity plane) with θ, loads and hinge
moments on one timeline, from a flow companion extracted on request from the run's retained
outputs and bound to the sealed record by raw-file sha256 (no solver; stays in the run folder). Deployment extension: prescribed smooth shaft-speed
ramp (drive torque is an output; no motor law), fold geometry envelope (−23° for the 800 mm design)
enforced before and during runs, and a trajectory check of section Re/Mach against the admitted
table. Demonstrated: deployment from −20° during a 2200→2400 RPM ramp (completed, inside the table);
−20° at 2400 RPM leaves the table's Mach 0.31 in the opening swing (fail-closed). Spin-up from rest
remains unsupported (deep stall and low Re outside the data). Evidence: `reports/coupled_deployment_20261112/`. The retained 800 mm table supports
deployment only inside that envelope; spin-up and folded starts are not covered. All six catalog profiles now
have retained attached-flow XFOIL families (2026-11-16; [catalog polars](../../reports/catalog_polars_20261116/README.md)),
so the BEM and the coupled preparation run for every profile. A second retained
NACA2412 family (`research_axial_800_deploy_xfoil_v3`, locally built XFOIL 6.99, Re 100k–400k ×
Mach 0.07–0.36, same attached α −6…8°; two failed declarations retained) lets −22.5° at 2400 RPM and
−20° released at 1600 RPM during a 1600→2400 ramp complete; the estimated (no-induction, untested)
floor becomes ≈ 1500 RPM at 14 m/s, set by α. The user chooses between the two NACA2412 versions; the interpolation caveat is shown.
Evidence: `reports/coupled_deploy_polars_20261112/`. A *Mühendislik değerlendirmesi* result tab
classifies each deployment output as comparative, preliminary (scales with declared mechanics),
illustrative (assumed stop law, ideal drive) or a numerical check, with contact impulse/energy and shaft
momentum checks (`pyfoldable/coupled/assessment.py`, `reports/coupled_engineering_20261113/`); the
−23° fold limit is labelled as the aerodynamic representation's, not the mechanism's travel.
Measurement plan: [prototype measurement plan](../prototype_measurement_plan.md). A lofted 3-D blade
(catalog profile, declared stations, coupled-model fold convention) replaces the design 3B/Plan preview
and colours BEM and coupled sectional results on the surface (strips, kind and unit labelled), with fold
contacts screened and no interlocked pose drawn; coupled playback and the flow scene are synchronised to
one accepted window ([lofted 3-D blade](../blade_3d_view.md)). The 2.5-D preview and GEOM-01/03/04
clearance now use the same section placement and fold side as the coupled model (owner decision
2026-11-13; previously a mirrored section folding toward the leading edge; archived clearance reports
predate it). Integrated-app increment (2026-11-16): the *Analiz* page states per method whether steady BEM
and the time-dependent coupled analysis are ready or what they need; every BEM result is saved locally
(`outputs/research_results/<sha>.json`, override `PYFOLDABLE_RESULTS`; tests use a temporary folder) and
reopens from *Karşılaştırma / kayıtlar* next to a readable list of local coupled runs; an unmatched
comparison names each differing field and offers a matched rerun when the same scenario family has a
version for the other profile. The BEM result can be played as a rotating propeller (explanatory, loads
constant, slow-motion factor shown) with thrust/rotation arrows, and a momentum-theory slipstream labelled
as a reconstruction (not a DUST wake, not CFD); coupled playback has physical time, event jumps and speed
buttons, and the DUST velocity plane shows axial/swirl/radial components with in-plane vectors and
instantaneous in-plane streamlines. Browser walkthrough: `reports/app_demo_20261116/`. Complete opening–closing cycle (2026-11-17): a predicted 1-DOF hinge cycle per blade with a prescribed shaft history, return spring/latch/actuator options (the passive mechanism does not refold), an exploratory aero strip model, Newton–Euler connection loads with contributions, events, contact impulse and stiffness sensitivity, energy balance, a pin-and-lug axial offset in the loft and interference scan, hand pre-checks of the clevis–tang, and MBDyn joint-reaction loads for coupled records ([fold cycle and connection loads](../fold_cycle_and_connection_loads.md)). ADR-010 is
proposed, not accepted. `physical_qualification` remains false. Design and limits:
[coupled dynamic analysis](../coupled_dynamic_analysis.md).

## Reality summary

The project is a Python scientific library plus two Streamlit apps: the research workspace
`apps/pyfoldable_research.py` (the owner's entry point) and the older engineering dashboard. A
bundled PyThrust compatibility slice is in the same setuptools distribution.
There is no database, ORM/migration system, user authentication/authorization,
REST backend, worker queue, broker, cloud storage integration or deployment IaC.
Storage is versioned config/evidence files, ignored generated outputs, an optional
filesystem polar cache, ephemeral UI session state and ignored local folders of saved BEM results
(`outputs/research_results`), fold cycles (`outputs/fold_cycles`) and coupled run folders
(`outputs/coupled_runs`). API boundaries are Python
functions/dataclasses and strict TOML/JSON contracts. Dependencies and runtime
ranges: [pyproject.toml](../../pyproject.toml); UI routing:
[research workspace](../../apps/pyfoldable_research.py) and
[dashboard](../../apps/pyfoldable_dashboard.py); CI:
[workflows](../../.github/workflows).

## Capability inventory

| State | What exists / what remains | Evidence |
| --- | --- | --- |
| Current | Polar adapters, cache/locks, retries/health, family generation and reviewed real-backend regression envelope | `pyfoldable/core/polar_*.py`, `pyfoldable/providers/`, [qualification contract](../polar_real_backend_qualification.md) |
| Current | Canonical SI design; section analysis, BEM annulus/rotor, foldable projection and coupled motor equilibrium; distinct legacy V1/V2 path retained | `pyfoldable/core/config.py`, `bem*.py`, `foldable_rotor.py`, `motor_bem_coupling.py`; `pyfoldable/integration.py` |
| Current | Active draft/profile/polar binding and explicit BEM/chord–twist search UI (PY-01–04A); bounded grid/failure ledger | `pyfoldable/application/design_analysis.py`, `active_design_search.py`, [search contract](../py04_deterministic_design_search.md) |
| Current | PY-05 prescribed-drive transient, source-bound geometry/mass binding and explicit-run UI | [completion](../py05_completion.md), `pyfoldable/dynamics/mechanism_transient.py`, `tests/ui/test_bound_mechanism_ui.py` |
| Current | PY-06A/B1/C/D1: matched experiments, comparison service, motor correlation and mechanism observation/partition APIs | `pyfoldable/core/measurement_comparison.py`, `motor_rotor_correlation.py`, `mechanism_observation.py`; `pyfoldable/application/measurement_comparison.py` |
| Current | GEOM-01–04: feasibility scan, explicit station import/edit, continuous retained-surface bounds, triangle refinement, finite/convex hardware and UI | [GEOM-02](../geom02_station_contract.md), [GEOM-03](../geom03_surface_clearance.md), [GEOM-04](../geom04_surface_hardware.md), `pyfoldable/application/surface_clearance.py`, `tests/geometry/` |
| Partial | Default GEOM-01 surface gates stay unknown. Opt-in `geom01_negative_clearance_v1` may set either gate to False from accepted GEOM-04 witnesses; it cannot set True or select a candidate. Optional `geom01_positive_readiness_v1` only diagnoses proof prerequisites and does not assign either gate | `pyfoldable/application/geometry_clearance_policy.py`, `geometry_clearance_readiness.py`, `geometry_search.py`; [GEOM-01](../geom01_feasibility_plan.md) |
| Partial | CFD/FEA/experiment UI inspects specific existing canonical contracts in session; not arbitrary ANSYS or raw experimental import, not evidence promotion | `pyfoldable/application/evidence_import.py::_CANONICAL_IDENTITIES`, `inspect_evidence_upload`; `tests/application/test_evidence_import.py` |
| Current | Isolated CMM-2 paired-load screening dynamics are implemented, independently reviewed, and merged in PR #76. ADR-007 accepts that slice only | `pyfoldable/dynamics/cmm2_coupled_transient.py`, [CMM-2 PR-A](../cmm2_coupled_transient_contract.md) |
| Current | Source-bound CMM-2 screening service and sealed deterministic report were independently reviewed and merged in PR #78. ADR-008 accepts that software slice only | `pyfoldable/application/cmm2_coupled_transient_service.py`, [CMM-2 PR-B](../cmm2_source_bound_production_binding.md) |
| Partial | No merged or accepted PR-C verification implementation exists. Draft PR #81 contains a blocked evidence implementation attempt and is unmerged; its C2V-02 and C2V-03 trajectory results remain FAIL. Prior reviewed contract head `613072514f793f2a1bc65704f9158f536210707f`. Reviewed amended technical head `b840ec55b4d1dd57197b97e91e1a48a7fbe7da0d`. Status is REVIEWED / FROZEN FOR IMPLEMENTATION WITH C2V-02 ARITHMETIC AMENDMENT. The amendment changes only initial-acceleration accounting. Ordinary Q2 remains required. The trajectory acceptance policy was never reopened. Implementation against this amended contract has not started. Independent CMM-2 numerical verification is not established. ADR-009 is absent. `physical_qualification` is false | [CMM-2 PR-C contract](../cmm2_numerical_verification_contract.md) |
| Partial | Full workspace coverage: Motor–Pervane, Doğrulama ve Kanıtlar, Raporlar are placeholder pages despite lower-layer APIs | `apps/pyfoldable_dashboard.py::main`, `_render_planned_page` |
| Current | Research workspace: pages Tasarım, Analiz, Sonuçlar, Karşılaştırma / kayıtlar, Görseller; six catalog profiles with retained attached-flow families, each on its own grid; explicit BEM saved locally and reopened; matched and equal-thrust/equal-power comparison (fail-closed trim) | `apps/pyfoldable_research.py`; `pyfoldable/application/research_ui.py`, `research_design.py`; [research application](../research_application.md), `tests/ui/test_research_release_ui.py`, `tests/application/test_research_comparison.py` |
| Partial | Optional DUST–MBDyn–preCICE route (external processes, run folders): prescribed constant or ramped shaft speed, opening from small folds inside the −23° envelope and the admitted table, stop contact, rebound and latch release under the declared penalty law; sealed records re-derived on restore; no closing, spin-up from rest or torque-driven shaft | `pyfoldable/coupled/`; `pyfoldable/application/coupled_analysis.py`, `coupled_ui.py`; [coupled analysis](../coupled_dynamic_analysis.md), `tests/coupled/`, `tests/ui/test_coupled_ui.py` |
| Partial | Screening open–close cycle per blade (prescribed shaft, exploratory aero strips): Newton–Euler connection loads, stop impacts, restitution, latch, actuator, contact sensitivity, energy check; pin-and-lug hand pre-checks; MBDyn joint-reaction loads of coupled records. Mechanics are exploratory declarations | `pyfoldable/dynamics/fold_cycle.py`, `pin_lug.py`; `pyfoldable/coupled/hinge_loads.py`; [fold cycle](../fold_cycle_and_connection_loads.md), `tests/dynamics/test_fold_cycle.py`, `tests/ui/test_fold_cycle_ui.py` |
| Current | Lofted 3-D blade (catalog profile, declared stations, coupled-model fold convention, optional distal axial offset) with results on the surface and a fold-contact interference scan | `pyfoldable/visualization/blade_surface.py`, `fold_interference.py`, `blade_results.py`; [lofted blade](../blade_3d_view.md), `tests/visualization/test_fold_interference.py`, `tests/ui/test_blade3d_ui.py` |
| Current | *Görseller* gallery: figure cards built on request, with source and evidence class named and failures visible; read-only `reports/` listing; legacy generators in a temporary folder | `pyfoldable/application/gallery_ui.py`, `gallery_figures.py`; `tests/ui/test_gallery_ui.py`, `tests/application/test_gallery_figures.py` |
| Current (2026-11-18, Draft branch `feature/printable-folding-prototype`) | Printable 13-inch segmented prototype: parametric B-rep solids (one lug per segment, shaft-parallel pin, axial offset δ, stop nose/pad ahead of the pin, swept reliefs, pin set), full-travel clearance on the solids with joint play, mass properties, rotating-frame connection loads, single-lug checks plus verified plane-stress lug FE, bounded exploration, STEP/STL/3MF exports and drawing; *Prototip* page. Finding: 5–6 mm does not clear the template blade's backward fold (≈ 11.2 mm needed; twist ×0.6 clears at 9.5 mm). Second increment: offset study (required offset ≈ joint-section height + clearance: a blade-shape limit; mechanism floor ≈ 4.1 mm + play), hinge-zone shaping, compact candidate E (5.9 mm needed at 140°, set at 6.0 mm, with lower pitch near the joint; with-play verdict waits for measured play), B's measurement kit (coupon + fit-pair fixtures, record template, `fit.parse`/`apply`, *Prototip → Ölçüm prototipi*), loft/lug fusion robustness fixes. Third increment: E's own measurement kit (`fit_kit_E`; B kept as reference); direct vs transferred play (transferred measurements are exploration only; the verdict uses direct play with a k = 2 uncertainty margin or the worst-case model); folded dimensions by fold angle; in-page kit generator; aero screening `pyfoldable/prototype/aero.py` (real XFOIL polars of the printable sections, BEM blade-shape effect: E −40…−48 % thrust at J 0.2; joint step unresolved) in [aero doc](../prototype_13in_aero.md). Fourth: browser walkthrough of E (headless Chrome over DevTools; playback, plan and side-view fixes); equal-thrust, equal-inflow decision table (`aero.run_decision`): E ×1.22 RPM / ×1.11 power, F1 (δ 6.5 mm) ×1.15 / ×1.06, F2 (δ 8.5 mm) ×1.10 / ×1.04 vs the 13×5.5-class reference (δ 10 mm); every useful point is above the SF 2 joint limit (2800–3300 RPM); F1 recommended as the next full-size candidate, E's kit stays the first print. Fifth: strengthened F1 (F1S: Ø4 pin set, nose 4 mm deep and 4 mm ahead of the LE; joint sizing in the actual assembly shows a deeper nose breaks the 140° fold) with its own kit `fit_kit_F1S`; δ 6.5 mm nominal (7.5 mm with worst-case play); operating envelope with the distal's BEM loads: ≈ 4750 RPM at SF 2 (stop-nose root), 3.6 N per rotor at J 0.2; matched pin sets (`design.hardware_for_pin`) now follow the pin diameter. Sixth: F1S print handoff for the P1S operator (`F1S_print_handoff/`, a geometry-and-instructions package, not sliced: print-oriented 3MF/STL, Turkish guide, hardware checks, operator form, prefilled record schema /2); a fit pair for every coupon step; process-bound evidence (direct only if the specimen's printer, nozzle, material, filament, layer, walls and infill match the declared process and no setting change is reported; older measured designs load as transferred). Seventh: printed-pin hinge demonstrator (`printed_pin.py`, `F1S_printed_pin_demo/`): upright headed PLA pin Ø3.80/3.90/4.00 with a flat PLA C-clip outside the bearing span, the F1S fit-test joint at the metal-design hole, 143° hand-fold travel, no interference, free access; trial records are printed-pin observations shown on the page, never applied to a design; no operating envelope. Eighth (2026-11-26): joint review after the first print (`joint_review_20261126/`): the one-notch pin works by hand and the three-notch pin does not fit (owner-reported, unmeasured); the stop nose and pad were fused to their bodies through 2.1 and 4.3 mm², so `cad.build` now measures the stop-root patches and `strength.checks` uses them as screening estimates (F1S 1282 RPM; by equilibrium alone at most 3834 RPM, where 4701 was published; earlier stop-root limits withdrawn); `connection.stop_tie` gives F1S-R1 (`F1S_R1_printed_pin_demo/`, not printed), shown on the *Prototip* page as its own kit beside the first print; an independent clevis/tongue proposal was rebuilt from its Fusion file and cannot fold backward (forward clear to 72°). Ninth (2026-11-26, direction change by the owner): the clevis/tongue concept is the primary direction (`clevis_development_20261126/`, `pyfoldable/prototype/clevis.py`, `clevis_kit.py`, `clevis_docs.py`): travel law `180° − 2·asin(d/R)` and centrifugal seating law checked on solids; of 672 flush fixed-axis law candidates none meets 140° with seating and a compact disc; selected revision CT1 (joint `03bb91cae741`, specimen kit `c94aa763f6f1`: flush, forward fold to 103.75° on the full-rotor solids and 102.25° with the joint's play taken up, pin normal to the chord plane, double shear, Ø4 pin in three Ø4.2 holes, tail stop seated by the centrifugal load) with its short specimen `CT1_clevis_specimen/` (not sliced, not printed, not sent), a frictional contact solution in ANSYS MAPDL that rejected the first 7 mm tongue tab, an independent review after which an unresolved boolean can no longer read as a clear pose and four hand rows were corrected, a matched-load comparison with F1S-R1, and *Prototip → Çatal–dil mafsalı* with three separate identities (CT1, the engineer's original, the comparison); the 140° backward working target is not met by CT1 (F1S-R1 meets it by giving up flushness). Surface-and-strength follow-up of 2026-11-27 (`reports/prototype_13in_20261118/clevis_surface_strength_20261127/`): a protocol-control defect fixed with record schema `/2` (each load trial carries its own pin; the archived CT1 kit keeps `/1` and its identity), a blended skin (smooth thickening of the section, not an unchanged airfoil), a three-round study in which contact solutions with clearance fits, face and stop contacts and force-and-moment balance rejected the first selection CT2, and the selected derivative CT4 (joint `3294b58688e6`, specimen kit `b18c479d89c6`, `CT4_clevis_specimen/`: not sliced, not printed, not sent), which is chosen for the surface and the seating margin and is level with CT1, not stronger, in those solutions; *Prototip → Çatal–dil mafsalı* now shows CT4, CT1, the engineer's original and the comparison as four identities. CT4 test readiness (2026-11-28, `reports/prototype_13in_20261118/ct4_test_readiness_20261127/`): print (layer) axes derived from the print transform and carried into the contact model, stress screened by material axis (CT4 across layer tension 16.1 of 20 MPa at stop wall (4722 RPM), CT1 in plane tension 28.8 of 40 MPa at tongue hole side (4999 RPM)), each protocol step solved with its own pin, load trials judged by force and moment, protocol revision 2 of the same parts in `CT4_clevis_specimen_p2/` (kit `61a0ec8c12e5`; the issued kit `b18c479d89c6` unchanged, geometry unchanged), and a rotor-level comparison of the thickened zone (where both blades are covered fail-closed (6 points at 6000 and 7000 RPM) thrust changes by -4.8 to -1.4 % and shaft power by +0.6 to +2.6 % at equal RPM and advance ratio; at equal thrust and forward speed shaft power is +3.7 to +4.2 %; no revision selected). Print observation and full rotor (2026-12-02, `reports/prototype_13in_20261118/full_rotor_20261202/`): a CT4 specimen was printed, assembled and folded by hand (operator video; qualitative record `ct4_print_observation.json`, every process and measurement field empty; supports under the parts were removable, internal surfaces poor); the issued instructions sliced for the first time as a labelled reference case (Bambu Studio 02.09.02.62 command line; on edge the slot and holes need no support, but the tongue's stop flank starts in air; provisional choice: on edge, Arachne walls, tree supports from the build plate only); flat-print material axes re-solved (across-layer 16.1/20 becomes in-plane 29.2/40); `pyfoldable/prototype/rotor_family.py` with four dimensional families (105 candidates, 26 kept, family D outside the polar data: no load computed) and the leading candidate B-h231-interface (D 660.4 mm, hinge at 0.70 R, CT4 pin interface; solids, loads and a specimen draft, not an issued kit); the owner's genuine PE0 parsed privately, source blade not reconstructed; *Prototip → Tam rotor adayı*. Real profile (2026-12-03, `reports/prototype_13in_20261118/real_profile_20261202/`): the source blade reconstructed privately from the owner's PE0 (`pyfoldable/core/apc_pe0.py`, `pyfoldable/prototype/source_blade.py`; station table, sections, polars and solids stay under the ignored `outputs/private/`), printable baselines per size, parent-reference performance kept apart from candidate performance, 3232 screened arrangements with bounds and reasons (a built candidate's hinge couple is charged to its higher path), built candidates with their own zone sections, speed, complete pin resultant, fold and rotor-reach checks (`pyfoldable/prototype/clevis_motion.py`), candidate-specific contact solutions (the template control `B-h231-interface` is above the exploratory limit at its own centrifugal load; every solved run of the two source-derived specimens with a steel pin was reported inside it, but the leading candidate's mesh study does not converge at the stop tail's root (0.66, 0.67, 0.82; corrected 2026-12-05: with the tongue hole's wall counted the same runs read 1.00, 0.97, 1.12, see `profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md`) and the runs give no verdict on a printed pin), the unchanged CT4 as a saved, reopenable slicer reference (`process_reference_ct4/`), corrections beside the 2026-12-02 record (`candidate_corrections.json`, that record unchanged); leading source-derived candidate `SB-h231-p8-t20-c18-fwd55-r73` (660.4 mm, forward fold, Ø8 pin), 13 inches needs a joint redesign on the real profile; *Prototip → Gerçek profil çalışması*. Rotor loads (2026-12-04, `reports/prototype_13in_20261118/rotor_loads_20261203/`, supersedes the real-profile record's contact section): the outer blade's external loads as six components about the pin point (`pyfoldable/prototype/rotor_fe.py`), contact model 3 with the load checked before and after the solve and the pin retained by head and retainer contact; the forward candidate's rising stop-tail-root peak is a sharp re-entrant corner (10.9 to 42.7 MPa under local refinement), and with a tail-root radius (`ClevisSpec.tail_root_fillet_mm`, 2 or 4 mm) the root carries 9.4 to 9.7 or 7.0 to 7.3 MPa and the pin holes govern at 0.71 to 0.72 with the safety factor; the backward comparator is at 1.53 at its stop wall and rising with the mesh; folding with combined play: forward 87.00° (81 sampled poses, two states unresolved with their full float), backward 75.25°; preferred option: forward fold, Ø8 metal pin, 2 mm tail-root radius, not sliced and with its head seat open; owner-private bundle by `tools/bundle.py`; *Prototip → Yük aktarımı, pim tutma ve kuyruk kökü*. Not qualified; one demonstrator and one CT4 specimen printed and hand-assembled, nothing measured; owner speed/motor/thrust/printer/travel missing Seat revision (2026-12-05, `reports/prototype_13in_20261118/seat_retention_20261204/`): the checks that decide whether a stored contact run counts now require the complete, re-evaluated check set and a physical-case identity (hardware, load point, solids); the forward candidate's pin seat is a whole flat ring (`seat_radius_mm`, `seat_land`) with a provisional sleeve-and-washer pivot; its own contact series is converged for in-plane tension and bearing forces and **not** for the governing across-layer tension, which sits at the tongue hole's wall (0.89 on the base mesh, 1.14 to 1.155 at the finest level, rising: corrected 2026-12-05, the earlier 0.69/0.8 were the cheek-hole values of a zone list that left the tongue hole out; an unconverged contact peak, neither a failure prediction nor a margin); folding with play is shown at sampled angles to 86° and passable to 87°; a source-profile specimen exists as an owner-private **design draft** (sliced, not printed), not a ready print instruction. Profile and assembly (2026-12-05, `profile_assembly_20261205/`): tensile coverage corrected (`rotor_fe.demands`: every stress zone unless named artificial; 71 of 108 stored figures change); generator levers `blend`, `hole_relief_mm`, `seat_cove_mm`; four designs built and compared; **A1 selected provisionally** (reference joint, curvature-continuous blends); native SolidWorks assembly of the two-blade rotor with pivot S5 (imported blade bodies, native hardware); A1 specimen with slicer pose comparison and a Turkish observation form. **Known gap:** no contact solution of A2-A3; A1's own (2026-12-06) reads 0.90 on the base mesh and 1.05 at the first refinement at the tongue hole (rising, unconverged). Fold dynamics and revision B3 (2026-12-06, `fold_dynamics_20261205/`): generator levers `blend="envelope"`, `face_land_mm`, `fold_relief_deg`, far-side specimen flat with an edge gauge; catalogue pivot S5C and `pivot_float`; **B3 selected** (envelope law, 14 mm seats, lands, split hub with collared root shanks); first contact of the fold at 86.70 deg with **no designed fold-end stop**; new model `pyfoldable/dynamics/skew_hinge_cycle.py` (tilted pin, static friction, rigid stops, prescribed speed): opens and seats in all runs under assumed friction, folds only by rundown deceleration and capture, spring window computed, no spring drawn; B3/B5 contact runs solved but **not counted** (load balance about the span axis), B5's hole chamfers lower the governing demand in a like-for-like uncounted comparison; second CT4 print recorded as stated (photographs not found). **Open after B3:** counted contact solutions of B3/B5, motor interface, return spring as a design. Tip and fold-stop refinement (2026-12-06, `tip_fold_refinement_20261206/`): B3's hooked tip traced to a spline loft through repeated held sections (leading edge 0.77 mm off and reversing) and to the planform stopping at 0.98 R; generator levers `tip_loft="stations"` (numerical correction), `PrintRule.min_chord_mm` with `outer_fraction=1` (tip finish: the source table to the tip radius, 4 mm end chord, even station grid) and `fold_stop_deg` (a bounded corner bite with a pad that meets a facet; refused beyond 25 deg of arc or 8 mm of reach); `mass.solid_props` integrates adaptively (the fixed-order integral was 0.2 to 1 % off on thin skins); `cad.tessellate` meshes a body with short seams by merging same-surface faces. **C1 selected as a geometric candidate**: tip finish plus a stop at 100.00 deg (+13.30 deg over B3's first contact, 85 % of the outer blade's shell section left at the corner, plane cuts through the corner down to 0.30 of their out-of-plane modulus); native SolidWorks rotor without interference at 100.0 deg; with combined play every one of 81 poses is clear from 15 to 99 deg and the first contact is on the pad. Packed length unchanged (width +0.36 %, height +3.77 % on the same bodies; packed sizes in millimetres are private since 2026-12-08, `joint_continuity_20261208/PRIVACY_AUDIT.md`); opening-impact energy 1.40 to 1.45 times B3's in five representative cycle cases. **Known gap:** no contact solution and no print of C1; the tip's aerodynamic effect is not evaluated (outside the rotor route's stations); the B3-type specimen cannot show the stop (its facet falls on the edge gauge); the 0.3 mm facet slices as 0.2 mm terraces. **Design candidate S95R** (2026-12-09, `reports/prototype_13in_20261118/joint_continuity_20261208/`): cheek and tongue fills (`cheek_fill_mm`, `tongue_fill_mm`, `tongue_fill_flush`) close the deployed joint's through-openings from 11.8 % to 2.4 % of the joint window; the contact solutions' load accounting is repaired (beam-spider coupling, no widened tolerance) and gives accepted solutions; `fold_stop_root_mm` rounds the bite's root and the stop is set at 95 deg (100 deg stays just over the exploratory line); specimen layout with pad and facet on their own parts. **Known gap:** nothing printed; no peak mesh-converged and the tongue's hole at the exploratory line in every design; the joint is not flush (reduced flow model: most of the remaining lift loss sits behind the cheek band, where the flat tongue layer leaves the cambered section); the pivot stack stands proud (a flush pivot is a different pivot). **Study for the next revision** (2026-12-09, `reports/prototype_13in_20261118/joint_revision_study_20261209/`; nothing built, `ClevisSpec` unchanged): recommends the pivot proposal T4C (`clevis_kit.PIVOT_HARDWARE["T4C"]`: threaded spacer, washer and extra-low head on each face, no nut; no flush pivot was found on catalogue parts) and, for the slot, a lean of the layer of about 3 deg as the one bounded lever to try (`tools/slot_fit.py`: thickness limits the stack's fit, not placement). **Known gap:** the slot result is a geometric proxy without a flow case; `slot_lean_deg` does not exist; T4C has no flow case and no thread test. | `pyfoldable/prototype/`, `pyfoldable/application/prototype_ui.py`; [prototype doc](../prototype_13in.md); `tests/prototype/`, `tests/ui/test_prototype_ui.py`; `reports/prototype_13in_20261118/` |
| Planned / evidence-dependent | PY-06D2 identifiable parameter fitting, E structural correlation, F consolidated comparison UI, physically supported Pareto recommendations | [PY-06 plan](../py06_calibration_uncertainty_plan.md), [Python roadmap](../python_research_execution_plan.md) |
| Not delivered | Qualified project rotor/structure/deployment, including qualified impact, bounce and latch loads (screening versions exist in the rows above); general CAD solids, asynchronous folding and full BEM–motor–hinge feedback | [validation roadmap](../validation_and_development_roadmap.md), [PY-05 limits](../py05_completion.md), [GEOM-04 limits](../geom04_surface_hardware.md) |

Short implementation filenames within a row share its preceding directory.
Stages named PR-07/PR-09/PR-10 are roadmap labels, not necessarily GitHub PR numbers.
PY-05 (mechanism) is distinct from the older PR-05 (polar family) series.

## Physical evidence and completed-work anchor

`configs/ui/dashboard.toml` binds PR-06C to **blocked**, PR-06D to
**screening_only**, and PR-07/08/09/10 to **pending** report decisions. The canonical
140 mm target, station coverage and representative polar/rotor accuracy are not
fixed merely by completing a UI or numerical solver. Literature remains scoped
context; imported hashes do not authenticate measurements. The first-party
synthetic reference and its 0.70 pretest factor are not calibrated project results.
See `data/propellers/apc_202602/README.md` and
`reports/foldable_v2_engineering_design/model_assumptions_and_limits.md`.

GEOM-04 is shipped in [PR #62](https://github.com/Poyqraz/PyFoldable/pull/62) and
[PR #63](https://github.com/Poyqraz/PyFoldable/pull/63). PR #63 final head
`95e049c70d2959baa2b5500b85e61bf2c44016bd` passed Python 3.10/3.11
[CI run 35186732969](https://github.com/Poyqraz/PyFoldable/actions/runs/35186732969).
Python 3.11 recorded **1464 passed, 9 skipped, 37 subtests passed**. This is
historical exact-head evidence, not a required permanent test count. Independent
review and Cursor Bugbot completed; Bugbot's reverse-query witness-label finding
was fixed with an observed RED/GREEN regression. Merged tree
`ea649f86a844e3f18d9d1d371f8c9f77d0d19c97` matched the tested tree.

Do not repeat GEOM-04 implementation on resumption. No product refactor/migration
is in progress in this documentation branch. Keep PR #3 and unrelated report
edits outside this workstream; inspect live git state rather than assuming a
particular user's uncommitted file still exists.

## DOCUMENTATION DRIFT

Claims below were found at the audited code baseline. Corrections preserve old
results/plans as history; they do not recompute experiments or change solver logic.

| Documentation claim | Repository reality / evidence | Correction / disposition in this increment |
| --- | --- | --- |
| AGENTS test command paired with `1063 passed` | PY-04A-era count; GEOM-04 regression and exact-head CI above are newer | Remove floating count from onboarding; retain dated CI evidence here |
| AGENTS assumes a preinstalled environment from an update script | No provisioning script or Cursor environment file is tracked | Document explicit venv/pip setup; external cloud bootstrap remains unknown |
| PY-06 plan: “GEOM-02 … is next” | GEOM-02–04 code and UI are merged | Replace stale next-task sentence with shipped progression and unresolved candidate integration |
| README workspace overview lacks later geometry/hardware and mechanism paths | Dashboard renders geometry search, clearance and bound mechanism | Add concise capability pointers to authoritative contracts/current state |
| README package-wide `reference_load_postprocess` wording | True of the old V2 report; `core/motor_bem_coupling.py` provides a separate coupled solver | Scope paragraph to historical V2 output and link modern solver; leave old numbers untouched |
| README 7100 RPM table has no adjacent fixture/target-factor warning | Synthetic reference and fixed pretest factor documented in data README and report assumptions | Add immediate classification; retain values as historical model output |
| GEOM-01 result reason `unknown_no_swept_surface_collision_model` | With no negative policy, or when `surface_path_clearance` stays `None`, this diagnostic remains. A v1 policy `False` on that gate records `negative_clearance_policy_relevant_violation` | **Corrected 2026-09-23**: unknown is not a pass; interblade-only `False` does not rewrite the surface-path diagnostic |
| `docs/foldable_conventions.md` and `docs/superpowers/specs/v2_thrust_split_audit.md` name `pythrust/foldable/` | Code lives under `pyfoldable/dynamics/` and related `pyfoldable` modules; `pythrust/` is only propellers/propulsion | **Corrected 2026-09-19**; keep V1/V2 vs core/PY-05 distinction |
| Undated “next PY-06” / “next PY-05” in PY-04/PY-05 delivery prose | PY-05 and PY-06A–D1 plus GEOM-01–04 have shipped | **Corrected 2026-09-19** as dated delivery history; remaining work stays evidence-dependent |
| PY-04A “1063 passed” read as the standing suite size | Dated milestone; current command is `./venv/bin/python -m pytest tests/ -q` | **Corrected 2026-09-19** in the PY-04A record; keep the count as history |
| Independent 2026-09-18 20-section dump / navigation map | Same facts already live in AGENTS.md, this file, architecture overview, commands | **Not imported**; avoid a second always-loaded dump |

`docs/development_roadmap.md` already identifies itself as PR-04/05 history; its
chronology remains intact. Historical test counts in dated delivery records remain
history. The current roadmap and feature contracts have authority over undated
“next” wording in older plans.

## Risks, technical debt and next candidate

- UI state coupling and private helper reuse make broad refactors risky; source
  hashes can also change report identity after code edits. Restart long-lived
  processes for reproducibility. See [architecture risks](../architecture/overview.md#high-risk-coupling).
- Source-checkout paths couple runtime workflows to reports/test fixtures. Wheel
  installation alone is not a tested workspace deployment.
- Dependency ranges are broad and no lockfile is tracked. CI must identify the
  environment actually tested; this is not a promise that all future combinations
  work (`pyproject.toml`, `.github/workflows/tests.yml`).
- Legacy tests can skip for absent generated/reference data. Preserve skipped
  checks explicitly; green CI is not proof of these missing integrations.
- Full numerical solver qualification, input-rights provenance and cache/geometry
  validation remain review-sensitive. No production hosting/security policy exists.

**Subsequent update 2026-09-20:** the application service can bind
candidate-specific GEOM-04 inputs as **evidence only**. The 2026-09-17 Partial
row still describes the GEOM-01 gates: `surface_path_clearance` and
`interblade_clearance` remain unknown. Bound runs rebuild each candidate
draft/request, validate exclusions/hardware against that candidate hinge,
give each candidate its configured GEOM-04 limits, and record `N ×` aggregate
ceilings. Completed artifacts are identity-bound or the search aborts.
Only intentional `SurfaceClearanceValidationError` from candidate prepare
becomes bounded `candidate_validation_failed`; other programming
`ValueError`, `TypeError`, `SearchError` and `ArithmeticError` values abort
(the prepare `ArithmeticError` is wrapped as `SearchError` so it is not a
failed grid row). Valid reports are attached unchanged. Query/interval
acceptance follows the GEOM-04 producer contract; malformed interval
evidence aborts before oversize classification.
`physical_qualification=true` anywhere in the accepted report tree, or
`full_propeller_clearance` other than null, aborts before generic snapshot
handling; nested `physical_qualification=False` remains valid. Non-finite JSON, schema errors and query-level accounting
contradictions abort. Evidence is the complete namespaced GEOM-04 report;
a valid payload that exceeds 256 KiB fails closed without wiping the
GEOM-01 audit. They do not assign True or False to
the protected GEOM-01 constraints or set `physical_qualification`. See
[GEOM-01](../geom01_feasibility_plan.md).

**Subsequent update 2026-09-22:** evidence acquisition and the decision policy
are separate. With no policy, the gates above stay `None`. Supplying
`geom01_negative_clearance_v1` binds its declaration into the GEOM-01 request
identity and may set `surface_path_clearance` or `interblade_clearance` to
`False` only. `True` is not a v1 result. The policy does not rerun GEOM-04,
does not mutate the attached report, and does not change generic grid
selection. A `False` gate makes the existing grid mark that candidate
infeasible; unresolved gates stay blocked. `physical_qualification` stays
false and `full_propeller_clearance` stays null.

**Subsequent update 2026-09-23:** a usable violation witness is strictly below
the policy threshold, and the query witness equals the single violation
interval witness exactly. Hardware roles follow producer position, so a
hardware body may use a blade-shaped name. Enabled clearance binding records
`selection_effect=negative_policy_may_set_clearance_constraints_false_never_true`.
Disabled or absent policy keeps
`evidence_only_does_not_alter_geom01_constraints`. Final surface `False`
sets `surface_path_clearance_status` to
`negative_clearance_policy_relevant_violation`; `None` keeps
`unknown_no_swept_surface_collision_model`.

**Subsequent update 2026-09-23 — positive readiness diagnostic.** Optional
`geom01_positive_readiness_v1` reads the final retained GEOM-04 state after
evidence attachment, negative policy, and oversize rollback. It does not
execute GEOM-04 and it does not assign `surface_path_clearance` or
`interblade_clearance`. `preconditions_satisfied` is not gate `True`.
Surface-path readiness stays blocked by
`shared_hinge_contact_domain_unresolved` for the current open-surface model.
Interblade readiness can be `preconditions_satisfied` on a full-span,
zero-exclusion separated candidate and still leaves the GEOM-01 gate at
`None` unless the negative policy has set `False`. The readiness namespace is
omitted in full when it would exceed the existing 256 KiB details budget.
This diagnostic does not authorize a future `True` promotion. A separated
claim is validated against the producer threshold even when the readiness
question uses another threshold; only a producer-valid report can then record
`threshold_mismatch`. Gate dimensions carry explicit states (`satisfied`,
`blocked`, `not_assessed`, `not_applicable`). Readiness `ArithmeticError`
aborts the search as `SearchError` rather than becoming a failed candidate row.

**Follow-up, not a merge blocker:** an extra dyadic zero-width singleton can
sit beside an already separated parent interval and still be accepted. It adds
no angular extent and no separation proof, and it did not create a false
`preconditions_satisfied`. A parent/child ledger check is deferred. The
GEOM-04 subdivision producer is unchanged.

**Proposed next bounded development slice, not implemented or newly authorized by
this document:** optional dashboard opt-in to bind already-scoped GEOM-04
inputs on the unbound UI path, and any `True` promotion of the clearance
gates. The opt-in v1 negative mapping and the readiness diagnostic above are
separate from that UI work and do not authorize `True`. PY-06D2 is not the
automatic next task without identifiable measured data.

Unresolved inputs: engineers' CAD/material/ANSYS/raw-measurement packages and their
rights/quality; representative polar validation; a separately agreed hosting model
if public deployment is desired. No dates, hidden credentials, external Cursor
setup or completed measurements are inferred from conversation.

## Onboarding report index (A–Q)

| Requested topic | Canonical home |
| --- | --- |
| A reality; I gaps; J risks; K debt; Q unresolved assumptions | This dated current-state report |
| B product; C architecture; D data; E critical flows | [Architecture overview](../architecture/overview.md) |
| F commands; G testing; H security | [Development contract](../development/commands.md) |
| L AGENTS structure / Done | [Root contract](../../AGENTS.md): orientation → map → commands → invariants → change protocol |
| M Cursor rules; N skills; P handoff | [Handoff and Cursor readiness](handoff-protocol.md) |
| O documentation changes | This drift ledger; architecture/decision/command/handoff docs; pointers from README and roadmaps |

No repository dump, application refactor, database or vendor-specific automation
was added to satisfy the documentation structure. Update only affected canonical
pages as capabilities evolve; keep detailed numeric contracts in their existing files.

## 2026-10-01 numerical-feasibility proposal — not frozen

At main `4cf0d0ea017fa824ba8d4a063ceddd015dae09d6`, CMM-2 still ships
RK45/v1. The [numerical-feasibility proposal](../cmm2_numerical_feasibility_amendment.md)
is PROPOSED / NOT FROZEN / NOT IMPLEMENTED. It separates certified root
accuracy from timestamp quantization and specifies a synthetic C2V09-28 source.
The initial real BEM passed with that source; mapping rejected incomplete
station-span coverage, so the candidate is not selected or freeze-ready.
Draft PR #84 remains BLOCKED; PR #81 remains Draft/BLOCKED and unchanged at
`1fdf213bb991b2f155bf812d837bb4dcb73a8cc8`. No accepted independent CMM-2
numerical evidence exists. ADR-009 is not created/accepted and
`physical_qualification=false`; no GEOM, calibration or experimental promotion.
Earlier dated snapshots and frozen normative contracts are not rewritten.

Prospective append-only [C2V09-29 declaration](../cmm2_c2v09_candidate29_proposal.md) retains candidate28
and its mapper rejection, adding a first-party synthetic constant terminal
station under proposed selector v3 (00…27,28,29). Status remains **PROPOSED /
NOT FROZEN / NOT IMPLEMENTED**. Committed-declaration review precedes any
initial-only source/preflight measurement; no trajectory, freeze or acceptance
follows. Main RK45/v1 and unmerged PR81/84 identities are unchanged.

After separate committed-declaration review, [candidate29 initial preflight](../cmm2_c2v09_candidate29_initial_preflight.md)
measured source/Q2/detectability/Q4 checks but retained a literal partition
predicate failure. Candidate29 remains BLOCKED / NOT SELECTED; candidate28
mapper rejection is preserved. No proposed-candidate trajectory was run,
no v2 seal exists, and this is not accepted independent numerical evidence.

A subsequent [prospective partition-policy declaration](../cmm2_c2v09_partition_policy_proposal.md)
uses unchanged candidate29 and a whole stored-scale angle neighborhood. It
preserves literal v1 FAIL/raw zeros and every historical capture; no structural
alias is relabelled as passing v1. The separately versioned proposal and Q4
successor conjunction are **PROPOSED / NOT FROZEN / NOT IMPLEMENTED**.
Committed-declaration review precedes any new initial-only assessment; no
trajectory, ordered selection, v2 seal or acceptance is authorized.

The [prospective partition initial assessment](../cmm2_c2v09_partition_initial_assessment.md)
keeps literal v1 FAIL and unchanged candidate29. Conditional source algebra
and conjunctive Q4 replay do not close the unresolved actual whole-neighborhood
runtime/source proof; prospective result BLOCKED / NOT SELECTED. No trajectories,
ordered selection, v2 seal, freeze or accepted independent numerical evidence.

A [prospective v3 scope/runtime clarification](../cmm2_c2v09_partition_scope_runtime_proposal.md)
separates geometric ownership over the exact initial angle neighborhood,
inherited initial source preflight and unproved every-angle BEM success.
Status PROPOSED / NOT FROZEN / NOT IMPLEMENTED; candidate29 unchanged and
NOT SELECTED. Historical v2 words/results and literal v1 FAIL remain.
Independent committed-declaration review precedes concrete-runtime arithmetic
certification; zero new source/trajectory calls, selection or v2 seal.

The [concrete-runtime geometric certificate](../cmm2_c2v09_partition_runtime_certificate.md)
proves initial whole-neighborhood geometric scope A for one pinned CPython/math/
libm/CPU-dispatch/RN environment, conditional on a valid returned source object.
Initial source evidence B is preserved; every-angle BEM-success scope C remains
unproved and is not inherited from frozen PR-C11. Original v1 FAIL and historical
v2 BLOCKED remain; candidate29 NOT SELECTED. No new source/trajectory calls,
ordered selection, v2 seal, freeze or accepted PR-C evidence; qualificationfalse.

## 2026-10-02 cumulative numerical-feasibility implementation closure — design frozen

The [authoritative cumulative subsection](../cmm2_numerical_feasibility_amendment.md#7-cumulative-implementation-authority-and-live-eligibility)
combines the unchanged timestamp policy, append-only00…27,28,29 selector and
partition v2 explicitly narrowed by geometric scope v3. It specifies exact
partition precedence, mandatory live eligibility and future canonical selection/
v2-seal provenance. Status is **REVIEWED / FROZEN FOR IMPLEMENTATION — CMM-2
NUMERICAL FEASIBILITY AMENDMENT**, NOT IMPLEMENTED. Actual technical reviewed
HEAD `fd55fa97676c84c896511765e94561a706252239` received separate independent
APPROVE FOR CONTRACT FREEZE; its checks and push/PR baseline CI passed before
the later status-only closure. That closure HEAD is not the technical review HEAD;
fresh closure-head CI remains required. Earlier statuses/results remain historical.
The approved bounded A mathematics requires no additional certificate here;
live runtime applicability is reserved for future executable implementation.
Candidate29 remains unchanged / NOT SELECTED; old v1 FAIL, candidate28 rejection
and historical v2 BLOCKED remain. No new source calls, selector, trajectories,
v2 seal or implementation authorization. Main remains RK45/v1; PR81/84 untouched,
ADR-009 unaccepted and physical_qualification=false.

## 2026-10-02 strength-aware radial hinge assessment — proposal only

The [separate design proposal](../strength_aware_radial_hinge_assessment_proposal.md)
is **PROPOSED / NOT IMPLEMENTED**, based on main
`a5286cc6d80ea0130bd3bdc87d2b42277c499900`. It scopes a first candidate dossier
to one actual 250 mm blade and one declared joint design; their real identities,
sections, directional PA-CF evidence, load cases/limits and structural results
must be supplied. Legacy scaled mass/midpoint CG/reference-scaled thrust are not
structural evidence. A 13-inch diameter remains a separate scenario.
Existing GEOM-01, active BEM and PR-09 boundaries are preserved; missing clearance
or physical evidence cannot select a safe winner. CAD/material/test preparation
can proceed alongside CMM-2 verification without changing PR #81/#84 or their
contracts. No runs, CAD edits, new gates, freeze, ADR-009 acceptance or physical
qualification follow this documentation proposal.

## 2026-10-02 radial hinge proposal — parent-blade intent clarification

The [existing proposal](../strength_aware_radial_hinge_assessment_proposal.md#parent-blade-and-deployed-correspondence)
remains **PROPOSED / NOT IMPLEMENTED**. One original blade is the study reference;
presumed optimality needs a declared condition/source and is not validated global
optimality. Complementary fixed/moving cuts inherit the parent's global radial
sections, chord, twist and deployed placement. The next CAD comparison binds
parent/child lineage and joint-region differences at both hinge positions.
Hardware offsets and deployed surface displacement are distinct declarations;
new offset topology is not cleared by planar GEOM-01 or existing BEM. Actual CAD,
conditions and strength evidence remain required. The duplicated-root/twist-reset
control and its greater-loss hypothesis are optional and unmeasured. No runs,
new gates, freeze or qualification follows; PR #81/#84 contracts are unchanged.

## 2026-10-03 bounded parent-blade station reporting — separate Draft implementation

The [station comparison service/CLI](../parent_blade_station_comparison.md) reports
explicit source-bound parent/fixed/tip correspondence in one declared deployed
shaft frame. It retains original global radius, chord/twist/profile values,
differences, gaps and separate joint declarations; no interpolation, rescaling,
twist reset or arbitrary transform support is inferred. Tests are synthetic
software checks. The broader radial-hinge proposal remains PROPOSED / NOT
IMPLEMENTED; complete 3D equivalence, clearance, strength and safe selection are
unestablished. No source solver, FEA or trajectory runs, design freeze, ADR-009
acceptance or physical qualification follows. PR #81/#84 remain separate.

## 2026-10-03 superseding product clarification — CAD-independent primary workflow

This clarification supersedes the external-native-CAD-first wording in the dated
2026-10-02 hinge proposal snapshots above, without rewriting their historical
claims. PyFoldable must operate from internally defined/generated parametric blade
and joint geometry. External CAD/STEP reference/import, manufacturing CAD export
and external validation are optional routes, not universal entry prerequisites.
An identified generated design can support the first dossier; declared geometry
and source lineage remain distinct from manufactured/as-built evidence.

Current draft/station/profile services and PR #88 station reporting do not supply
a complete parametric blade/joint solid generator. The [next bounded proposal](../parent_blade_station_comparison.md#next-bounded-cad-independent-slice-proposed-only)
would generate complementary station bundles at two declared hinge positions from
one immutable internal parent and feed them directly to the comparison service.
It preserves global radii, chord/twist/profile inheritance and joint declarations;
unsupported geometry and missing inputs stay explicit. That generator is NOT
IMPLEMENTED here. The broader proposal remains PROPOSED / NOT IMPLEMENTED.
Station equality does not establish complete solids, clearance, strength or a
safe winner. Physical/material/test evidence remains necessary for the relevant
claims; physical_qualification=false, ADR-009 unaccepted, PR #81/#84 unchanged.


## 2026-10-03 bounded internal parent/two-cut generator — separate Draft implementation

PR #88 station reporting and CAD-independent documentation merged without freezing
the broader PROPOSED / NOT IMPLEMENTED hinge assessment. The subsequent authorized
[generator service/example](../parent_blade_station_generation.md) realizes one
identified internal parent through the existing draft/profile/station services,
then copies stored global SI radii, chord/twist and coordinate identity for two
declared complementary cuts. Explicit original-index mappings and parent canonical
hash lineage feed the unchanged comparison report. Earlier "next slice not
implemented" statements above describe their historical increments.

The new Draft slice retains missing hinge/end stations, signed coverage and
insufficient-child diagnostics; no interpolation, padding, root/twist replay or
child scaling occurs. External CAD/STEP is not required. Demonstrations are synthetic
software checks. Complete 3D solids, joint offsets/transforms, mass properties,
clearance, strength and safe winner remain unestablished. No solver/source/trajectory
run or numerical gate change follows. Broader proposal remains PROPOSED / NOT
IMPLEMENTED; physical_qualification=false, ADR-009 unaccepted, PR #81/#84/#89 untouched.


## 2026-10-03 local PE0 geometry reports — separate bounded Draft implementation

PR #90 merged at `23399a55e404d58e5bfbb5c512afd748c776c3a3` with the
reviewed station-generator tree and successful main CI, without freezing the broader
hinge assessment. The [local PE0 adapter](../local_apc_pe0_geometry_reporting.md)
now reports all source columns/rows, source definitions and separate nominal/footer/
terminal radius conventions, then copies two complementary cuts with parent indices
and lineage. Mixed-profile/transition coordinate comparison stays unsupported; no
single-profile blade shortcut, interpolation, rescaling or twist reset is used.

The requested APC 13x5.5MR member was not available for a genuine local demonstration.
Its pinned identity and coordinator facts remain separate from first-party synthetic
software tests. No APC archive/full derivative is vendored or silently downloaded.
This Draft slice does not establish BEM performance, strength, optimum hinge or
qualification. The broader proposal remains PROPOSED / NOT IMPLEMENTED;
physical_qualification=false, ADR-009 unaccepted, C2V-09 and PR #81/#84/#91 untouched.


### 2026-10-03 subsequent supplied genuine PE0 execution — Draft PR #92

The earlier unavailable-demonstration paragraph is a historical availability record.
The user subsequently supplied the genuine member in a private execution package.
The repaired [adapter receipt](../local_apc_pe0_geometry_reporting.md#2026-10-03-supplied-genuine-member--repaired-execution)
records verified member identity, 51 complete rows, retained terminal station and
unchanged copied indices 0–27 / 28–50 and 0–33 / 34–50 at the two declared hinges.
Header boundaries, recognized contradictions at any length and empty/duplicate
scalar footers now fail closed. Missing hinge rows and unresolved section geometry
remain explicit. Vendor bytes/full reports remain outside public Git history.
This Draft geometry-reporting repair performs no BEM/FEA/trajectory or qualification
promotion; broader proposal PROPOSED / NOT IMPLEMENTED, physical_qualification=false.
C2V-09 and PR #81/#84/#91 remain untouched; ADR-009 remains unaccepted.


### 2026-10-03 merged PE0 reporting and prospective mixed-profile parent scope

PR #92 is merged on main `988a8524c4a8814eeee54071a86b6da67f0b150b`. Its bounded
source reporting and genuine receipt supersede the current-status meaning of the
earlier Draft/unavailable records above; those historical records remain intact.
This is source retention/copying, not mixed-profile surface reconstruction.

The [new continuous parent geometry proposal](../generated_mixed_profile_parent_geometry_contract.md)
is **PROPOSED / NOT IMPLEMENTED**. It declares future generated sections/surfaces
as distinct from manufacturer records and as-built evidence; complementary children
inherit global chord/twist/profile functions without a distal reset. Missing source
hinge rows remain missing even if a future generated function evaluates there.
Transition, thickness, sweep/rake placement and coordinate rights are explicit
model choices/pending evidence. No surface/solver execution, freeze or strength
acceptance; external CAD/STEP remains optional. 13-inch and 250 mm scenarios stay
separate. PR #81/#84/#91 and C2V-09 unchanged; `physical_qualification=false`,
ADR-009 unaccepted, unknown clearance/physical gates preserved.

## 2026-10-16 catalog profile comparison is software-complete and data-blocked

The geometry workspace can select NACA0012, NACA2412, NACA23012, NACA4415,
or NACA63-412, require a coordinate-matched polar bundle, and explicitly run
the existing fully-open BEM path. Comparison rows are immutable snapshots.
Changing the active profile invalidates the active result and does not
relabel saved rows. A failed explicit run remains visible for that request
until those inputs change; rerendering does not solve again or invent totals.
Unlike settings are not presented as a controlled comparison. The admitted
policy includes the nested annulus settings, and repeating one coordinate
identity does not become a two-profile comparison. Genuine
provider comparison remains BLOCKED: no matching real-provider bundles are
in this tree, and the blocked PR #97 provider requests are not repeated.
Inert fixtures are labeled as such. `physical_qualification=false`. Hinge
optimization, mixed-profile surfaces, and joint-loss models stay outside
this workflow.

## 2026-10-16 genuine profile comparison is still blocked on polar acquisition

Draft PR #103 (`fc545b1584d679951fd28db0767cd71c790a7b06`) is the
software-workflow baseline for catalog-profile switching and immutable
fully-open BEM snapshots. It remains Draft and unmerged and is not a genuine
numerical comparison. The offline
[polar-query diagnostic](../../reports/polar_query_feasibility/report.md) keeps
PR #97's failure record: NACA0012's Mach 0, low-Reynolds cell rejected angles
−40° through −24°, NACA2412 timed out on that cell, and no BEM call was made.
The conditional first query is the inboard no-induction angle, about +30.7°.
The potential search image reaches about −39.7° and is not an observed query.
NeuralFoil's current adapter rejects nonzero Mach, so it is not a replacement.
The next probe is `xfoil_positive_first_potential_image_probe_v1`, unexecuted.
Joint and geometry records are unchanged. `physical_qualification=false`.

Correction: that probe's failure would not make the kinematic image, either
profile, or the project infeasible, and its Mach-grid change blocks a
sequencing-only conclusion. The Re 200000 fixture captures are real,
promoted separately from their raw review, and do not cover this baseline.
`physical_qualification=false`. Genuine comparison remains UNESTABLISHED.

Further correction: the adapter does not itself stop the next cell. The
manifest records the limit, and `run_declared_probe` enforces it: eight cells,
one 90 s attempt, 37 descending angles, no retry, no INIT, and no BEM call.
Partial or evidence-incomplete output does not authorize another launch.
Declared build flags are not verified executable provenance. The genuine probe
remains unexecuted.

Further correction: a complete captured result is admitted only when its canonical
request and provider identity match the launched cell and the declared provider.
Retained capture request identity is bound to that same launched request. An
unreadable polar file is a read-failure receipt with unavailable coefficients,
written before temporary-directory cleanup. Before/after executable hashes remain
file observations. The genuine probe remains unexecuted.
`physical_qualification=false`. Genuine comparison remains UNESTABLISHED.

## 2026-11-06 retained-provider application integration — separate Draft

This branch integrates pinned unmerged #103 `fc545b1584d679951fd28db0767cd71c790a7b06`
and #104 `8ba282e49ecf3c7ac96ada100c2721fa28a5803f`; it is not main. Their source
branches and PR #105 are unchanged. The [application contract](../provider_design_analysis.md)
records the implemented admission → internal polar bundle → existing explicit
fully-open BEM → immutable snapshot boundary and small no-upload UI route.

All five catalog profiles remain selectable. Actual coordinate/request/capture
bytes, complete point/family coverage, declared policy and retained provenance are
checked; a claimed success/hash is insufficient. Template source bytes and explicit
root value/unit/meaning/source declaration are bound to the request. Hub radius,
root datum and first aerodynamic station remain separate; missing root blocks
preparation and exposed proximal must exceed distal. Existing chord/twist/global
parent geometry is retained. No CAD upload, profile substitution, provider fallback
or automatic solve is introduced. The default application registry is empty;
deployment registration/persistence and complete matching genuine data remain
missing. A family-catalog selector, candidate grid and mechanical integration are
not supplied by this bounded slice.

The earlier unexecuted-probe statements are historical. The one owner-authorized
probe finished on 2026-11-06: cell00 partial, 35/37 usable rows, +32° and −38°
unavailable, seven later cells not launched, zero BEM. Its retained bytes are used
only as a negative admission witness; no points/run/package are repaired or repeated.
Positive application/UI acceptance uses inert records and an inert BEM seam.
Genuine single-case BEM success is not established by this increment; genuine
two-profile comparison remains **UNESTABLISHED**, existing comparison block stays
in place and `physical_qualification=false`. No scientific gates or historic
screening results change. #106's separate documentation root-datum correction is
published at `f705d6b4c8dc528a0def94470798ae0ea2942db9`, tree
`98a789415904e0302b52e4c6151a374eddcccbac`; it is not treated as merged.

### 2026-11-06 PR107 independent-review repair delta

Application admission now rejects contradictory/malformed supported polar headers
and inconsistent present returncode/parsed-row-count/repanel metadata. Exact
printed-precision bins preserve genuine rounded headers. Preflight rejection retains
the actual attempted selection and canonical identity before validation; JSON/CSV
references resolve without inventing executed requests or totals. See the
[existing contract](../provider_design_analysis.md#pr107-independent-review-repair--2026-11-06).
The reviewed provider/snapshot sources, negative fixture and original archives
are unchanged. Registry/persistence scope is unchanged; no new study or scientific
policy change. Genuine comparison UNESTABLISHED; `physical_qualification=false`.

### 2026-11-06 local provider-record persistence — separate stacked Draft

The next bounded increment is stacked on reviewed #107
`8f2d38a826b6118ab97273dbd26ef6bbf43d23ae`, tree
`08feaa83ac120f783f3f59cafecbbd9a20a06118`; it does not merge/modify #103–107.
The [existing application contract](../provider_design_analysis.md#persistent-operator-store--2026-11-06-stacked-increment)
now specifies an operator-only immutable local record store and configured runtime
loader behind the existing no-upload route. Earlier empty-registry statements are
historical. No normal production data is installed by this increment.

Registration retains independent ordered plans, exact preimages and original
result/capture/provenance bytes, including partial, source-bound unlaunched and
unknown-status slots. It is storage, not admission. Runtime still uses the reviewed
complete-family admission. Explicit version binding and fresh disk verification
block stale runs after corruption/removal; there is no profile/version fallback.
All five profiles remain selectable. Inert close/reopen/load/prepare/execute and
persistent actual-partial rejection are software evidence only. Provider records
persist; comparison history remains session-scoped. Operator setup and limits are
in the contract; the English [review handoff](handoffs/provider-record-store-2026-11-06.md)
records the bounded delta.

Remaining integration work includes complete matching attributable provider data,
separately authorized genuine single-case BEM, then a controlled genuine
coordinate-distinct two-profile comparison. Existing template/hinge/mechanical
integration gaps remain. No experiment, missing-point repair, genuine BEM, geometry
selection or gate change occurred. Genuine comparison **UNESTABLISHED**;
`physical_qualification=false`.

### 2026-11-09 owner requirement — NACA4412 as sixth catalog profile

A separate branch from reviewed #108 `df9571542594c5f51206a4bce3cc5ff9bf107b63`
adds NACA4412 after the original five IDs; default NACA2412 is unchanged.
The [coordinate contract](../py02_profile_coordinate_identity.md#2026-11-09--sixth-selectable-profile-naca4412)
records the PDAS first/common-x transcription, open TE, separate byte/coordinate
hashes and distinction from the historical UIUC mixed-profile endpoint.

The existing no-upload catalog→draft/preview→stored-provider admission→explicit
BEM boundary→immutable snapshot/export route now supports all six profiles.
Selectable geometry does not imply available coefficients. No applicable genuine
NACA4412 family is established; missing/foreign/incomplete data block preparation.
Positive demonstrations use inert records and an inert BEM seam. Profile switching
invalidates active state while saved attribution stays unchanged.

The catalog digest changes new drafts; old coordinate identities, canonical
provider requests, stored versions and snapshots remain intact. Historical PR97
replay explicitly uses its checked original catalog metadata, retaining all old
hash gates and archived reports. Genuine 35/37 evidence stays unchanged/incomplete;
seven cells remain NOT_LAUNCHED. No new provider/BEM/CFD study or production family.
The NACA0012 two-state CFD package and #111 branch/evidence are unchanged.

Source-bound root declarations, shared parent planform/chord/twist, longer-proximal
intent and separate 250 mm/APC 13-inch scenarios remain. Genuine single-case BEM
and two-profile comparison **UNESTABLISHED**; `physical_qualification=false`.
The next numerical deliverable remains method/data feasibility followed by complete
applicable evidence, fresh admission and explicit genuine BEM; this software
addition does not establish it. No merge.


### 2026-11-11 — integrated research release candidate

Owner priority is now the no-upload end-to-end research application. A single
screen at apps/pyfoldable_research.py selects six catalog profiles, declares
root/hub/hinge and chord/twist geometry, applies conditions, explicitly runs
independent geometry/open BEM/optional PY-05 modules, compares and exports.
Provider records are durable; user-result recovery is checked export/import.
Session history itself remains session-scoped. Missing mechanics does not erase
independent geometry or aerodynamic predictions. No joint-loss model is implied.

A new explicitly declared axial800mm/2400RPM/14m_s research reference produced
the first two matched real retained-provider/application BEM results:
NACA0012 33.421707752866034N,2.4880853705679464N·m,625.3240577344399W;
NACA2412 43.647174413635845N,3.277371908165304N·m,823.6934007818944W.
Twelve cold XFOIL calls yielded96/96requested points; two explicit Streamlit
BEM actions used616and690covered trial queries, no clamps/retries or failures.
These are observed unqualified numerical predictions pending Astra-B release
review, not physical/reference agreement or a qualified winner.

The new axial template explicitly allows either length order. The named historical
project250 template retains proximal-longer; no root is inferred from hub/first
station. Historic text and250mm/7100RPM,APC13in and330mm housing scenarios survive.
That250mm case and four other profiles' real numerical readiness remain unresolved.
Complete retained data are bundled for the two reference profiles only.
(Superseded 2026-11-16: all six profiles have retained families; see the 2026-11-12 entry above
and [coupled analysis §10](../coupled_dynamic_analysis.md).)

See [operator/owner walkthrough and model scope](../research_application.md)
and reports/research_release_20261111/observed-results.json. Software delivery,
genuine numerical execution,reference agreement,joint loss and qualification
are separate statuses. Reference agreement NOT_ASSESSED; joint loss NOT_MODELED;
physical_qualification=false. A0 maintenance/MorphoCopter are separate.
No CFD/FEA/optimization or merge; no change to BEM equations/bounds/admission.

### 2026-11-11 — PR #113 WSL usability and saved-result correspondence

The normal research app has four views: Tasarım, Analiz, Sonuçlar and
Karşılaştırma / kayıtlar. Each retains the current design context. The
declared root is distinct from the hub and station span; a second input
mode derives hinge and diameter from entered segment lengths. Plan,
profile and 3D views share the actual source geometry; the preview does
not produce folded aerodynamics or fill missing spans.

Analysis displays the selected store version and model domain. It can
preselect the only ready matching version on first use. It requires
explicit selection among multiple versions and never replaces a lost
selection. Unready controls do not create solver-failure records. An
explicit solve reads and admits the selected version again. PY-05 remains
an independent action with explicit mechanical declarations.

Restore verifies the saved outer inputs, draft, derived geometry, provider
selection/request/cells, and any computed mechanism request and initial pose
before insertion. The two original 800 mm records retain their data and
recover without solving. Earlier v1 records without source template bytes
cannot independently prove the input scale declarations. New exports retain
those bytes. Hashes provide content correspondence, not authentication.
See [research application](../research_application.md). The 800 mm
numerical scope, unavailable 250 mm case and qualification status are unchanged.

### 2026-11-11 — PR #113 release closure

Saved v1 results also check the retained BEM v5 annuli, convergence, polar
query summaries and load arithmetic before entering history. PY-05 v2
histories check each recorded RPM against the retained drive, with a
consistent completed or first-contact termination. Import and comparison
still use the original result contents without executing either solver or
consulting the current provider store. The enabled BEM action has explicit
text contrast and keyboard focus in both supported themes. The retained
800 mm numerical results and their scientific scope are unchanged.

### 2026-11-11 — PR #113 retained load and drive correspondence

Restore now checks section differential loads before accepting integrated
loads, and verifies PY-05 drive derivative, applied moment, derived sample
channels and accumulated work/dissipation. Shared pure helpers preserve the
existing equations and report quadrature. An ordinary drive knot uses the
outgoing segment; contact uses the segment that reached the stop. The
original 800 mm results and approved action styling are unchanged. Restore
does not consult the current provider store or solve a trajectory.

The follow-up bounds effective-energy roundoff at the cosine term before
near-open subtraction; it does not loosen other channels or change the model.
Six fully resealed contradictions accepted by 9ab4a685 (differential thrust,
torque, ramp derivative, applied torque, spring torque and accumulated viscous
loss) now reject. The two original 800 mm UI exports still restore/re-export
byte-identically and reproduce the original comparison with current defaults
set to 7100 RPM, no provider store and zero provider/BEM/ODE calls. See
[the restoration handoff](handoffs/pr113-correspondence-20261111.md) for evidence
and the remaining external Astra-B review; no DUST integration or merge.
