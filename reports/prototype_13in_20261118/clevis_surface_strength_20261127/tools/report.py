"""Write the record's README.md from its data files, so that every number in it comes from a file beside it.

    ./venv/bin/python reports/prototype_13in_20261118/clevis_surface_strength_20261127/tools/report.py <candidate>

Reads ``candidates.json``, ``clevis_study.json``, ``aero_zone.json``, ``fe_ct1/fe_cases.json``,
``fe_<candidate>/fe_cases.json`` and the candidate's package. A missing or foreign file leaves its section saying so;
it is never filled with another joint's numbers.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from pyfoldable.prototype import clevis, clevis_kit

OUT = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[4]
P13 = OUT.parent


def load(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def f(x, n=2):
    return "—" if not isinstance(x, (int, float)) else f"{x:.{n}f}"


good = clevis_kit.fe_run_ok
FE_ROUND = ("CT1", "CT2", "CT3-t26", "CT3", "CT3-r2", "CT4")       # the joints with contact solutions, in the order they were solved
ZONE_EN = {"tongue_hole_side": "side of the tongue hole", "tongue_net_hole_to_shoulder": "tongue between the hole and the shoulder",
           "tongue_shoulder": "tongue shoulder", "tail_root": "stop tail root", "cheek_hole": "cheek hole edge", "cheek": "cheek away from the hole",
           "cheek_root": "cheek root", "stop_wall": "edge of the slot and the stop pocket at the clevis root (thin skin)"}


def val(x):
    """A result entry: a number, or [value, x, y, z] at the peak node."""
    x = x[0] if isinstance(x, list) and x else x
    return x if isinstance(x, (int, float)) else None


def trapz(y, x):
    return float(np.sum(0.5 * (y[1:] + y[:-1]) * np.diff(x)))


def tab(fe, pick):
    r = find(fe, pick)
    return None if r is None else r["tab"]["along_load_mm"]


def peak(r, zone, kind="s1"):
    return val(((r.get("stress") or {}).get(zone) or {}).get(kind))


def fe_table(fe):
    rows = ["| Case | Pin | Material | Force (x, y, z) [N] | Mesh at contact | Status | Residual F / M | Tab displacement along the load | σ1 at the side of the tongue hole | Cheek root (σ1, loaded side) | Tail root σ1 | Pin bending |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, r in fe["runs"].items():
        if not isinstance(r, dict) or r.get("error"):
            kind, detail = clevis_kit.fe_failure(r)
            why = {"solver": "MAPDL logged: " + detail, "interrupted": "MAPDL ended with no error logged"}.get(kind, detail or "malformed")
            rows.append(f"| {name} | — | — | — | — | **no solution**: {why} | — | — | — | — | — | — |")
            continue
        eq, pin, ok = r["equilibrium"], r["pin"], good(r)
        cheek = max((v for v in (peak(r, "cheek_root_pos"), peak(r, "cheek_root_neg")) if v is not None), default=None)
        rows.append(f"| {name} | {pin['material']} Ø{pin['diameter_mm']:g} (radial clearance {pin['radial_clearance_mm']:g}) | {r.get('material_model', '—')} | "
                    + ", ".join(f"{x:g}" for x in r["load"]["force_n"]) + f" | {r['mesh']['h_contact_mm']:g} mm | "
                    + ("converged, balanced" if ok else "**not counted**") + f" | {100 * abs(eq['residual_force_ratio']):.3f} % / {100 * abs(eq['residual_moment_ratio']):.3f} % | "
                    + (f"{f(r['tab']['along_load_mm'], 4)} mm | {f(peak(r, 'tongue_hole_side'), 1)} MPa | {f(cheek, 1)} MPa | {f(peak(r, 'tail_root'), 1)} MPa | "
                       f"{f(max(abs(val(pin.get('bending_stress_szz_max_mpa')) or 0.0), abs(val(pin.get('bending_stress_szz_min_mpa')) or 0.0)), 1)} MPa |" if ok else "— | — | — | — | — |"))
    return "\n".join(rows)


def zmax(r, zone):
    """Largest σ1 of a zone over both cheeks (the zone names of one side end in _pos / _neg)."""
    vals = [v for v in (peak(r, zone), peak(r, zone + "_pos"), peak(r, zone + "_neg")) if v is not None] if r else []
    return max(vals) if vals else None


def fe_round_rows(fes, cands):
    """One row per joint with contact solutions: the peaks of its reference pull, its stop and flap cases and the
    screening figure. Missing runs show as dashes; nothing is carried over from another joint."""
    rows = []
    for k, fe in fes.items():
        if not fe:
            continue
        ref = fe["derived"]["reference"]
        run = lambda lab: fe["runs"].get(lab) if good(fe["runs"].get(lab)) else None      # noqa: E731
        pull, stop, flap, scr = run(ref["pull_ref"]), run(ref["stop_ref"]), run("flap0p5"), clevis_kit.fe_screening(fe)
        c = cands[k]
        rows.append(f"| {k} | {c['spec']['tongue_mm']:g} / {c['spec']['cheek_mm']:g} / {c['spec']['tail_reach_mm']:g}, ±{c['spec']['tail_half_angle_deg']:g}° | {c['sections_mm2']['cheek_net']:.0f} | {ref['pin_force_n']:.0f} | "
                    f"{f(zmax(pull, 'tongue_hole_side'), 1)} | {f(zmax(pull, 'cheek_hole'), 1)} | {f(zmax(pull, 'cheek_root'), 1)} | {f(zmax(pull, 'stop_wall'), 1)} | "
                    f"{f(zmax(stop, 'tail_root'), 1)} | {f(zmax(run('combined_ref'), 'tail_root'), 1)} | {f(flap['tab']['along_load_mm'] if flap else None, 2)} | "
                    f"{f((clevis_kit.fe_peak(flap) or {}).get('s1_mpa') if flap else None, 1)} | "
                    + ("—" if not scr else f"{scr['s1_mpa']:.1f} MPa, {scr['zone']} (`{scr['run']}`) → {round(scr['rpm_screening'], -1):.0f} RPM") + " |")
    return rows


def find(fe, pred):
    return next((r for r in fe["runs"].values() if good(r) and pred(r)), None) if fe else None


def steel_iso(r, clearance=True):
    return r["pin"]["material"] == "steel" and (r["pin"]["radial_clearance_mm"] > 0) == clearance and r.get("material_model", "isotropic") == "isotropic"


def main(name):
    cands = load(OUT / "candidates.json")["candidates"]
    sel = load(OUT / "clevis_study.json")["selected"]
    aero = load(OUT / "aero_zone.json")
    fe1, fe2 = load(OUT / "fe_ct1" / "fe_cases.json"), load(OUT / f"fe_{name.lower()}" / "fe_cases.json")
    pred = load(P13 / f"{name}_clevis_specimen" / "predictions.json")
    old = load(P13 / "clevis_development_20261126" / "clevis_study.json")["selected"]
    c1, c2 = cands["CT1"], cands[name]
    assert sel["identity"] == c2["identity"] == pred["joint_sha256"], "study, candidates and package are not the same joint"
    assert old["identity"] == c1["identity"]
    if fe2 and fe2["geometry"]["kit_sha256"] != sel["identity"]:
        fe2 = None
    fes = {k: load(OUT / f"fe_{k.lower()}" / "fe_cases.json") for k in FE_ROUND if k in cands}
    fes = {k: v for k, v in fes.items() if v and v["geometry"]["kit_sha256"] == cands[k]["identity"]}       # a foreign file is not shown
    round_rows = fe_round_rows(fes, cands)
    scr1, scr2 = clevis_kit.fe_screening(fe1), clevis_kit.fe_screening(fe2)
    if aero and aero["joint_sha256"] != sel["identity"]:
        aero = None
    ld1, ld2 = c1["loads_6000"], c2["loads_6000"]
    row1, row2 = ({r["key"]: r for r in c["strength_6000"]} for c in (c1, c2))
    s1, s2, summ = c1["surface"], c2["surface"], sel["play_limit_summary"]
    seat1, seat2 = c1["seating"], c2["seating"]
    spec = sel["spec"]
    d = clevis.reference_design(ROOT)
    t_ref = s2["reference_thickness_at_pin_mm"]

    # ---- candidates table
    cand_rows = []
    for k, v in cands.items():
        if v["reason"]:
            cand_rows.append(f"| {k} | {v['purpose']} | **failed**: {v['reason'][:90]} | | | | | | | | |")
            continue
        s, sw, ld, st = v["surface"], v["sweep"], v["loads_6000"], v["seating"]
        r = {x["key"]: x["stress_mpa"] for x in v["strength_6000"]}
        surface = f"step {s['abrupt_step_mm']:.2f}" if s["skin"] == "plates" else f"smooth {s['smooth_deviation_mm']:.2f}, t/c {100 * s['max_thickness_ratio']:.1f} %"
        cand_rows.append(f"| {'**' + k + '**' if k in (name, 'CT1') else k} | {v['purpose']} | {surface} | {sw['clear_to_deg']:.2f}° | {ld['outer_mass_g']:.2f} g | "
                         f"{ld['cf_force_n']:.0f} N | {ld['seating_moment_nmm']:.0f} N·mm | {st['lever_mm']:.2f} mm ({st['ratio_to_friction']['0.3']:.2f}) | "
                         f"{r['bearing_tongue']:.1f} MPa | {r['pin_bending']:.1f} MPa | {v['lowest_hand_row']['key']} {round(v['lowest_hand_row']['rpm'], -1):.0f} |")

    # ---- aero table and a strip estimate of the profile power
    aero_rows, cd90 = [], {}
    if aero:
        for sec in aero["sections"]:
            cells = []
            for re in aero["reynolds"]:
                pol = next((p for p in sec["polars"] if p.get("reynolds") == re), {})
                pt = next((p for p in pol.get("points", []) if p["alpha_deg"] == 4.0 and p["usable"]), None)
                usable = sum(1 for p in pol.get("points", []) if p["usable"])
                cells.append((f"cl {pt['cl']:.2f}, cd {pt['cd']:.4f}" if pt else "**not converged at 4°**") + f" ({usable}/{len(aero['alpha_deg'])} angles)")
                if re == 90e3 and pt:
                    cd90[sec["thickness_ratio"]] = pt["cd"]
            aero_rows.append(f"| ×{sec['scale']:.2f} | {100 * sec['thickness_ratio']:.1f} % | " + " | ".join(cells) + " |")
    strip = None
    if len(cd90) >= 3:
        tcs, cds = zip(*sorted(cd90.items()))
        scale_of, pts = clevis.zone_scale(d, clevis.ClevisSpec(**{k: v for k, v in spec.items() if k != "thickness_mm"}))
        rr = np.linspace(d.hub_radius_mm, d.planform.tip_radius_mm, 600)
        chord = np.array([d.section(r)[0] for r in rr])
        tc = np.array([min(tcs[0] * scale_of(r), tcs[-1]) for r in rr])
        cd = np.interp(tc, tcs, cds)
        w = chord * rr ** 3
        strip = trapz((cd - cds[0]) * w, rr) / trapz(cds[0] * w, rr)

    # ---- FE comparison lines
    def fe_pair(label, pick, zone, kind="s1"):
        va, vb = (peak(x, zone, kind) if x else None for x in (find(fe1, pick), find(fe2, pick)))
        return f"| {label} | {f(va, 1)} | {f(vb, 1)} |"
    pull80 = lambda r: steel_iso(r) and r["load"]["force_n"] == [0.0, 80.0, 0.0]                      # noqa: E731
    flap2 = lambda r: steel_iso(r) and r["load"]["force_n"][:2] == [0.0, 0.0] and abs(r["load"]["force_n"][2] - 2.0) < 1e-9   # noqa: E731
    ref2 = find(fe2, lambda r: steel_iso(r) and r["load"]["force_n"][0] == 0.0 and r["load"]["force_n"][2] == 0.0 and r["load"]["force_n"][1] > 150.0)
    ref1 = find(fe1, lambda r: steel_iso(r) and r["load"]["force_n"][0] == 0.0 and r["load"]["force_n"][2] == 0.0 and r["load"]["force_n"][1] > 150.0)

    rpm1, rpm2 = ((s or {}).get("rpm_screening") for s in (scr1, scr2))
    flap05 = lambda r: steel_iso(r) and r["load"]["force_n"][:2] == [0.0, 0.0] and abs(r["load"]["force_n"][2] - 0.5) < 1e-9   # noqa: E731

    def scr_text(s):
        return "—" if not s else f"{s['s1_mpa']:.1f} MPa at the {ZONE_EN[s['zone']]} (`{s['run']}`) → {round(s['rpm_screening'], -1):.0f} RPM"

    def fe_gain(label, zone):
        a, b = zmax(ref1, zone), zmax(ref2, zone)
        change = "" if a is None or b is None else f"{100 * (b / a - 1):+.0f} %"
        return f"| Contact FE, pull at its own reference force: σ1 at the {label} | {f(a, 1)} MPa | {f(b, 1)} MPa | {change} |"
    reach = spec["tail_reach_mm"]

    def combined(fe):
        r = (fe or {}).get("runs", {}).get("combined_ref")
        pk = clevis_kit.fe_peak(r) if good(r) else None
        return "—" if not pk else f"{pk['s1_mpa']:.1f} MPa at the {ZONE_EN[pk['zone']]}"
    ct2 = cands.get("CT2")
    path = sel.get("path_check") or {}
    tp, acc = pred["test_plan"], pred["acceptance"]
    by_step = {}
    for ck in tp["checks"]:
        if ck["step"] not in by_step or ck["utilisation_with_safety_factor"] > by_step[ck["step"]]["utilisation_with_safety_factor"]:
            by_step[ck["step"]] = ck
    m1, m2 = c1["matched"], c2["matched"]
    fe_checks = (pred.get("contact_solution") or {}).get("checks") or []
    pull_check = next((c for c in fe_checks if c.get("run") and c["step"].startswith("çekme") and "metal" in c["step"]), None)
    check_rows = [f"| {c['step']} | " + ("**not solved** | — | — |" if c.get("run") is None else
                                         f"`{c['run']}` | {c['s1_mpa']:.1f} MPa at the {ZONE_EN[c['zone']]} | {100 * c['utilisation_with_safety_factor']:.0f} % |")
                  for c in fe_checks]
    text = f"""# CT1 derivative for a smooth deployed surface and a stronger load path, 2026-11-27

Owner decision of this date: **a smooth deployed blade surface and structural strength are the priorities; fold
direction and travel are trade-offs.** This record develops CT1 (the revision of the engineer's clevis/tongue concept,
[previous record](../clevis_development_20261126/README.md)) accordingly, selects one derivative, **{name}**, and
prepares its short specimen. F1S-R1 stays the reference of the offset family.

**Physical qualification is false for everything here.** {name} and CT1 have not been sliced, printed or tested.
Every number is geometry, a hand calculation with exploratory material values, a contact solution with the same
values, or a 2-D numerical polar. Speeds are reference cases; none is a limit or a permitted speed.

> **Corrections of 2026-11-27, later record** ([ct4_test_readiness_20261127](../ct4_test_readiness_20261127/README.md)).
> The text below is kept as issued; these points of it are superseded:
>
> 1. **Print axis of the tongue (§5, FE_NOTES.md).** The contact model took the layer direction from a constant that
>    fits CT1's flat tongue. The blended candidates' tongues are printed on edge, so their layers stack along the
>    chord (x), not along the pin (z). The tongue's across-layer stresses and every orthotropic run of the blended
>    candidates in this record are therefore misoriented. Isotropic displacements, contacts and principal stresses
>    stand. CT4 and CT1 are solved again with each body's own axis in the later record.
> 2. **Screening against one value (§5, §9).** A principal peak was compared with the 40 MPa in-plane value although
>    20 MPa is declared across the layers. The later record compares in-plane tension and across-layer tension each
>    with its own declared value.
> 3. **Steps checked with another pin (§9, the issued protocol).** The stop and pin-axis steps of the printed-pin
>    protocol were checked with steel-pin runs, and the 2.53 mm quoted for 1 N along the pin is the steel Ø5 value.
> 4. **Aerodynamics (§6).** "+68 %" is the section drag coefficient at one point, not rotor power. The "about 20 %"
>    strip estimate is the profile-power term only and is not a bound. "Below roughly 4000 RPM" is wrong: without
>    induction the joint station is at Re 60 000 below 3000 RPM. A cell that did not converge is not by itself
>    evidence of separation; the later record adds a solver-sensitivity study with boundary-layer output and a
>    rotor-level comparison.
> 5. **The issued CT4 kit is unchanged.** Its parts are valid; the protocol to follow is the updated package
>    `CT4_clevis_specimen_p2` (the same parts, protocol revision 2).

## 1. Decision

**Selected: {name}** (joint `{sel['identity'][:12]}`, specimen kit `{pred['kit_design_sha256'][:12]}`). It keeps CT1's layout
(tongue in double shear between two cheeks, pin normal to the local chord plane, forward fold, tail stop pressed on by the
centrifugal load) and changes these things:

| Change | CT1 | {name} | Why |
|---|---|---|---|
| Skin | flat cheek plates and a root block proud of the blade | cheeks and root cut from a smoothly thickened blade section | no step in the deployed surface |
| Tongue / cheeks at the pin | 2.4 / 1.6 mm | {spec['tongue_mm']:g} / {spec['cheek_mm']:g} mm | a blended cheek is a skin that follows the airfoil and thins away from the pin's chord line; the contact solutions put the highest stress in the cheeks, so the knuckle's extra thickness goes to them (§3, third round) |
| Pin and holes | Ø4.0 in Ø4.2 | Ø{spec['pin_diameter_mm']:g} in Ø{spec['pin_diameter_mm'] + spec['hole_clearance_mm']:g} | bearing area, pin bending |
| Pin position aft of the quarter chord | 4.5 mm | {spec['pin_x_mm']:g} mm | seating lever against pin friction |
| Stop tail | ±12°, 3 mm reach | ±{spec['tail_half_angle_deg']:g}°, {reach:g} mm reach | wider: the higher seating moment loads its root more{"; shorter: its pocket is cut through the root where the blended section is thin, and a shorter tail needs a narrower pocket" if reach < 3.0 else ""} |

Gains and costs against CT1, each in its own configuration at the 6000 RPM reference case (centrifugal load only):

| Quantity | CT1 | {name} | Change |
|---|---|---|---|
| Abrupt step at the knuckle, each surface | {s1['abrupt_step_mm']:.2f} mm | {s2['abrupt_step_mm']:.2f} mm | removed |
| Smooth deviation from the reference section, each surface | 0 | {s2['smooth_deviation_mm']:.2f} mm over {s2['affected_span_mm']:.0f} mm of span | **cost**: not an unchanged airfoil |
| Largest thickness ratio | {100 * s1['max_thickness_ratio']:.1f} % | {100 * s2['max_thickness_ratio']:.1f} % | **cost** (§6) |
| Free fold, full rotor, nominal | {old['sweep']['clear_to_deg']:.2f}° | {sel['sweep']['clear_to_deg']:.2f}° | **cost**: {old['sweep']['clear_to_deg'] - sel['sweep']['clear_to_deg']:.2f}° of travel |
| Free fold with the joint's play | 102.25° (7 single perturbations) | {summ['lowest_deg']:.2f}° ({summ['poses']} combined poses) | |
| Folded circumscribed diameter | {old['folded']['circumscribed_diameter_mm']:.0f} mm | {sel['folded']['circumscribed_diameter_mm']:.0f} mm | {"unchanged" if abs(old['folded']['circumscribed_diameter_mm'] - sel['folded']['circumscribed_diameter_mm']) < 0.5 else "changed"} |
| Outer blade mass / centrifugal force | {ld1['outer_mass_g']:.2f} g / {ld1['cf_force_n']:.0f} N | {ld2['outer_mass_g']:.2f} g / {ld2['cf_force_n']:.0f} N | **cost**: {100 * (ld2['cf_force_n'] / ld1['cf_force_n'] - 1):+.0f} % load |
| Seating moment | {ld1['seating_moment_nmm']:.0f} N·mm | {ld2['seating_moment_nmm']:.0f} N·mm | ×{ld2['seating_moment_nmm'] / ld1['seating_moment_nmm']:.1f} |
| Seating lever e = M / P | {seat1['lever_mm']:.2f} mm | {seat2['lever_mm']:.2f} mm | ×{seat2['lever_mm'] / seat1['lever_mm']:.1f} |
| e against the pin's friction lever μ·r (μ = 0.2 / 0.3 / 0.4) | {seat1['ratio_to_friction']['0.2']:.2f} / {seat1['ratio_to_friction']['0.3']:.2f} / {seat1['ratio_to_friction']['0.4']:.2f} | {seat2['ratio_to_friction']['0.2']:.2f} / {seat2['ratio_to_friction']['0.3']:.2f} / {seat2['ratio_to_friction']['0.4']:.2f} | {"above 1 in every case" if min(seat2['ratio_to_friction'].values()) > 1 else "see §7"} |
| Stop force / tail root bending (hand) | {ld1['stop_force_n']:.1f} N / {row1['stop_tail_bending']['stress_mpa']:.1f} MPa | {ld2['stop_force_n']:.1f} N / {row2['stop_tail_bending']['stress_mpa']:.1f} MPa | |
| Tongue bearing (hand) | {row1['bearing_tongue']['stress_mpa']:.1f} MPa | {row2['bearing_tongue']['stress_mpa']:.1f} MPa | {100 * (row2['bearing_tongue']['stress_mpa'] / row1['bearing_tongue']['stress_mpa'] - 1):+.0f} % |
| Cheek bearing (hand) | {row1['bearing_cheeks']['stress_mpa']:.1f} MPa | {row2['bearing_cheeks']['stress_mpa']:.1f} MPa | {100 * (row2['bearing_cheeks']['stress_mpa'] / row1['bearing_cheeks']['stress_mpa'] - 1):+.0f} % |
| Pin bending (hand, steel pin) | {row1['pin_bending']['stress_mpa']:.1f} MPa | {row2['pin_bending']['stress_mpa']:.1f} MPa | {100 * (row2['pin_bending']['stress_mpa'] / row1['pin_bending']['stress_mpa'] - 1):+.0f} % |
| Lowest hand screening row | {c1['lowest_hand_row']['key']}, {round(c1['lowest_hand_row']['rpm'], -1):.0f} RPM | {c2['lowest_hand_row']['key']}, {round(c2['lowest_hand_row']['rpm'], -1):.0f} RPM | not limits |
{fe_gain("side of the tongue hole", "tongue_hole_side")}
{fe_gain("cheek hole edge", "cheek_hole")}
{fe_gain("cheek root", "cheek_root")}
{fe_gain("roof edge of the stop pocket (sharp edge, mesh-bound)", "stop_wall")}
| Contact FE, combined reference case (pull, seating moment, pin couple and the force along the pin together): highest tensile peak | {combined(fe1)} | {combined(fe2)} | |
| Contact FE, flap 0.5 N at the tab: tab deflection | {f(tab(fe1, flap05), 2)} mm | {f(tab(fe2, flap05), 2)} mm | |
| Contact FE screening: highest tensile peak of the reference cases against 40 MPa, SF 2 | {scr_text(scr1)} | {scr_text(scr2)} | **not limits** (§5) |

Under the same external loads (200 N pin force, 100 N·mm pin couple, 100 N·mm stop moment; hand rows):

| Stress [MPa] | CT1 | {name} |
|---|---|---|
| Pin shear / pin bending | {m1['pin_shear']:.1f} / {m1['pin_bending']:.1f} | {m2['pin_shear']:.1f} / {m2['pin_bending']:.1f} |
| Bearing, tongue / cheeks | {m1['bearing_tongue']:.1f} / {m1['bearing_cheeks']:.1f} | {m2['bearing_tongue']:.1f} / {m2['bearing_cheeks']:.1f} |
| Tongue net section / neck | {m1['net_tongue']:.1f} / {m1['neck_tongue']:.1f} | {m2['net_tongue']:.1f} / {m2['neck_tongue']:.1f} |
| Cheeks net section | {m1['net_cheeks']:.1f} | {m2['net_cheeks']:.1f} |
| Cheek root, couple by face contact (plate idealisation) | {m1['cheek_root']:.1f} | {m2['cheek_root']:.1f} |
| Stop tail root bending | {m1['stop_tail_bending']:.1f} | {m2['stop_tail_bending']:.1f} |

**What {name} is and is not, stated plainly.** It is selected for the surface and for the seating margin, and it is the
strongest blended candidate the contact solutions found. It is **{"not " if not (rpm1 and rpm2 and rpm2 > rpm1) else ""}stronger than CT1** in those solutions at the reference
case: its outer blade is {100 * (ld2['cf_force_n'] / ld1['cf_force_n'] - 1):.0f} % heavier in centrifugal load, its cheeks are a skin with a net section of
{c2['sections_mm2']['cheek_net']:.0f} mm² against the plates' {c1['sections_mm2']['cheek_net']:.0f} mm², and the stop tail's pocket is cut through the root where that skin is thin. Its
highest tensile peak is {scr_text(scr2)}; CT1's is {scr_text(scr1)}. It also folds {old['sweep']['clear_to_deg'] - sel['sweep']['clear_to_deg']:.0f}° less, and its thickened
sections cost drag in the 2-D polars (§6). What it gains over CT1 is no step in the deployed surface, a seating lever
{seat2['lever_mm'] / seat1['lever_mm']:.1f} times as long, and {abs(100 * (row2['pin_bending']['stress_mpa'] / row1['pin_bending']['stress_mpa'] - 1)):.0f} % less pin bending. **The specimen is built to test exactly the doubtful part**: the
blended cheeks and the root over the pocket under a span-wise pull (§9).

If strength at the reference case outweighs the surface, **CT1 is the configuration with more margin in this
record**: level with {name} at the governing peak (the difference between the two screening figures is smaller than the
mesh sensitivity of a sharp-edge peak) and well below it at the cheek holes and the root, with its 1.3 mm steps and
its marginal seating lever. The nearest plated alternative with the better seating is row P-65 in
§3 (a {cands['P-65']['surface']['abrupt_step_mm']:.2f} mm step; no contact solution yet).

## 2. What was corrected in the previous record

- **Protocol-control defect** (`clevis_kit.classify`): every pull was compared with the metal-pin maximum, so a
  printed-pin record at 60 or 80 N carried no warning. Reproduced through the real parser and classifier, then fixed
  by changing the evidence model: record schema `/2` lists **load trials**, each with its pin type, nominal and
  measured diameter, force, lever and repeats, and each trial is judged against the step of its own pin. Unknown
  hardware is flagged and held to the printed-pin step. An over-limit trial stays in the record with its flag; it is
  not deleted and not relabelled. The archived CT1 kit keeps schema `/1`; above the printed-pin step its free-text
  pin cannot be confirmed, so such a record is always flagged. The 40 N printed-pin step itself remains an
  exploratory step from assumed material values, not a safe load.
- **"No flush fixed-axis joint can reach 140°"** was too broad. What the earlier search showed: within **672
  candidates** — pin normal to the chord plane, circular lap disc of at most 1.5 chords, straight parallel edges —
  none reaches 140° and stays seated. It did not cover tilted axes (a tilted axis is still fixed) or other lap
  contours. The travel law is a screening relation with those assumptions.
- **"The centrifugal force has no component along the pin"** was wrong for a tilted pin: the field Ω²(x, y, 0)
  has a chord-wise part, and the pin of CT1 is tilted toward the chord. About {abs(ld1['pin_axial_force_n']):.1f} N for CT1
  and {abs(ld2['pin_axial_force_n']):.1f} N for {name} at 6000 RPM act along the pin (`pin_axial_force_n`). §5 traces where it goes.
- **"102.25° with play"** came from seven single perturbations, not a worst case. §4 uses the extreme poses the
  clearances allow together and says what that still does not prove.
- **The 5180 RPM figure** of CT1 was a linear extrapolation of one pull case with a zero-clearance pin. §5 replaces
  the model; no figure here is an operating limit either.

## 3. Bounded design study

`tools/study.py` → `candidates.json`. Every candidate is built as solids on the reference blade (13×5.5-class, pitch
unchanged) and gets: the surface report against the reference section, a fold sweep (2° steps, first contact refined
to 0.25°; a pose counts as clear only when the intersection is empty and a cut agrees), mass and the free body at
6000 RPM, the hand rows, the same rows under one matched load set, and the seating lever against pin friction.
First round: the skin, the stack, the pin position, the pin diameter, the lap radius, the tail. Second round: the
combination those pointed to and its neighbours. Third round, after the contact solutions: the stack and the stop
tail inside that combination's outer surface. All {len(cands)} rows are kept.

| Candidate | What it tests | Surface at the knuckle [mm] | Free fold | Outer mass | Centrifugal force | Seating moment | Lever e (÷ μ·r at μ 0.3) | Tongue bearing | Pin bending | Lowest hand row [RPM] |
|---|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(cand_rows)}

![Candidates](candidates.png)

Reading, and the reason each direction was or was not taken:

- **Skin.** Blended: no abrupt step; the price is a smooth thickening and mass (B-61 against CT1). With CT1's pin
  position the added outboard mass *lowers* the seating lever (B-61), so the skin had to come with the pin moved aft.
- **Pin position.** Each 0.5 mm aft adds about 0.4 mm of seating lever and costs about 4° of travel (p50, B-65,
  p60). 6.0 mm gives a lever above twice the friction lever at μ = 0.3 with a Ø4 pin and still above it at μ = 0.4
  with a Ø5 pin.
- **Pin diameter.** Ø5 lowers tongue bearing by a fifth and halves pin bending; it raises the friction lever by a
  quarter, which the pin position pays for.
- **Stack.** More tongue for the same stack (t34) starves the cheeks; thicker cheeks (B-71, c18) are stronger but
  need a section of 26 to 27 % thickness; thinner stacks (t60, t56) need less section but bear harder. 3.0 / 1.5 with
  a Ø5 pin balances tongue and cheek **bearing in the hand rows**; the contact solutions overturned that balance
  (third round below).
- **Lap radius.** 17 mm shortens the zone by 3 mm and costs 10° of travel: not worth it.
- **Tail.** The wider, longer tail halves its root bending for 0.1 g.
- **Shorter blends** (z) save 6 mm of affected span and steepen the change; kept at the longer blends.

### Third round: what the contact solutions changed

CT2 (tongue 3.0, cheeks 1.5 mm, Ø5 pin 6.0 mm aft, wider tail) was the selection after two rounds of hand rows. Its
contact solutions (§5) then showed what those rows could not: a blended cheek is a skin whose thickness follows the
airfoil. It has its nominal thickness only on the pin's chord line and thins toward both edges, the hole sits near
the thin aft edge of the band in which the cheeks exist, and the stop tail's pocket is cut through the root exactly
where that skin is thinnest. CT2's highest stresses were at the cheek holes and at the pocket, not at the tongue
hole, and its screening figure fell below CT1's. **CT2 is rejected for that reason**; its solutions are kept in
`fe_ct2/`.

The third round keeps CT2's knuckle thickness, so the outer surface, the sections and the polars of §4 and §6 are
unchanged, and moves stack thickness from the tongue to the cheeks (CT3-t26, CT3). Two further candidates then
change the stop tail: a 2 mm reach halves the width of the pocket in the root (CT3-r2), and a ±22° tail gives the tail
root a third more width (CT4), because in the combined reference case the peak had moved to that root. Each was solved
with the same contact model, at its own reference loads:

| Joint | Tongue / cheek / tail reach [mm], tail half angle | Cheek net section [mm²] | Reference pin force [N] | σ1 side of the tongue hole | σ1 cheek hole edge | σ1 cheek root | σ1 roof edge of the stop pocket | Tail root σ1 at its seating moment | Tail root σ1, combined reference case | Flap 0.5 N: tab deflection [mm] | Flap 0.5 N: highest σ1 | Screening: highest tensile peak of the reference cases |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
{chr(10).join(round_rows)}

Stresses in MPa, nodal peaks on the 0.6 mm contact mesh; a dash is a case that was not solved for that joint. The
peaks at the hole sides lie on smooth surfaces. Those at the pocket's roof and at the cheek root lie on sharp
re-entrant edges and are mesh-bound ([FE_NOTES.md](FE_NOTES.md)); they are compared between joints on the same mesh
and are a warning about that detail, not a section stress.

Not pursued, and why: a stop that needs no pocket in the root (a web between the cheeks that the tongue's edge meets:
on this blade the tongue's 11 mm tab already fills the cheek band on the trailing-edge side, so there is no room for
it without shrinking the tab that the first contact solution of the earlier record asked for; it is the next thing
to design if the pocket proves to be the weak place); another hinge radius (the earlier record's finalist at
82.5 mm needed a 22.6 mm lap disc for the same travel and changes the folded size and the outer mass; nothing in the
contact results points there); a local chord increase (it would keep the thickness ratio lower but changes the planform and
the pitch distribution the brief asks to preserve); a metal sleeve in the tongue (a Ø5 pin already gives the
bearing area of a Ø4 pin in a Ø5 sleeve, without a second fit); ribs on the cheeks (the blended root already puts
the full section behind them); tilting the hinge plane about the chord axis by about 1° to follow the twisted
section's middle (it would cut the needed thickening by about two points of thickness ratio; it changes the load
equations' frame and is the first thing to try next).

## 4. Surface

![Section overlays](section_overlay.png)

- The section is thickened about its camber line by a factor that follows the span (right column): {", ".join(f"×{k:.2f} at v = {v:+.1f}" for v, k in s2['zone_points'])} mm
  from the hinge radius, with cosine blends. The trailing edge keeps its thickness (the scale fades over the last
  quarter of the chord). The pin, the root and the station past the hole each get the scale they need; they differ
  because the twisted section's middle drifts off the flat hinge plane along the span.
- Largest deviation from the reference surface: **{s2['smooth_deviation_mm']:.2f} mm each side**; largest thickness ratio
  **{100 * s2['max_thickness_ratio']:.1f} %** (reference 12 %); span affected {s2['affected_span_mm']:.0f} mm of the blade's
  {d.planform.tip_radius_mm - d.hub_radius_mm:.0f} mm; reference thickness at the pin {t_ref:.2f} mm, knuckle {spec['thickness_mm']:.1f} mm.
- **A smooth transition is not an unchanged airfoil.** The camber line, the chord and the pitch are unchanged; the
  thickness is not.
- What still interrupts the surface, in {name} as in CT1: the slot's openings at the leading and trailing edge
  (the section is thinner than the slot there), the {s2['axial_gap_mm']:g} mm and {s2['radial_gap_mm']:g} mm gaps, a recess of
  {s2['recess_beside_cheeks_mm']:.2f} mm beside the cheeks where they end, two flat seats of Ø10 mm, and the pin head
  ({pred['geometry']['pin_head_diameter_mm']:g} mm wide, 1.6 mm high) and the clip, which stand on those seats.

## 5. Contact solutions (ANSYS MAPDL)

`tools/fe_cases.py` (model, boundary-condition review, equilibrium over all constraints, mesh, friction and stepping
checks: [FE_NOTES.md](FE_NOTES.md)). What changed against the earlier model: the pin has its real clearance and its
real material; the tongue faces, the stop tail and the slot edges are contact surfaces with their gaps; the load is a
force vector at the load tab with no displacement constraint there; a run counts only when the solver converged and the
reaction force **and moment** over every constrained region balance the load within 1 %; a printed PLA pin and a
layer-direction sensitivity are separate cases. Materials are exploratory (PLA E = 3000 MPa, isotropic unless stated);
nothing is measured.

**CT1** (`fe_ct1/fe_cases.json`):

{fe_table(fe1) if fe1 else "*No contact solutions for CT1 in this folder.*"}

**{name}** (`fe_{name.lower()}/fe_cases.json`):

{fe_table(fe2) if fe2 else "*No contact solutions of this joint yet: the cases are **pending**, and nothing from CT1 is shown in their place.*"}

Same kind of load on both (steel pin with its clearance, isotropic):

| Quantity | CT1 | {name} |
|---|---|---|
| Pull 80 N: tab displacement [mm] | {f(tab(fe1, pull80), 4)} | {f(tab(fe2, pull80), 4)} |
{fe_pair("Pull 80 N: σ1 at the side of the tongue hole [MPa]", pull80, "tongue_hole_side")}
| Pull 80 N: σ1 at the cheek hole edge [MPa] | {f(zmax(find(fe1, pull80), "cheek_hole"), 1)} | {f(zmax(find(fe2, pull80), "cheek_hole"), 1)} |
| Pull 80 N: σ1 at the roof edge of the stop pocket [MPa] | {f(zmax(find(fe1, pull80), "stop_wall"), 1)} | {f(zmax(find(fe2, pull80), "stop_wall"), 1)} |
| Flap 0.5 N at the tab: tab displacement [mm] | {f(tab(fe1, flap05), 3)} | {f(tab(fe2, flap05), 3)} |
| Flap 2 N at the tab: tab displacement [mm] | {f(tab(fe1, flap2), 3)} | {f(tab(fe2, flap2), 3)} |
| Flap 2 N: highest σ1 in the clevis part [MPa] | {f((clevis_kit.fe_peak(find(fe1, flap2)) or {}).get("s1_mpa") if find(fe1, flap2) else None, 1)} | {f((clevis_kit.fe_peak(find(fe2, flap2)) or {}).get("s1_mpa") if find(fe2, flap2) else None, 1)} |

**Screening from the contact solutions** (`clevis_kit.fe_screening`): the highest tensile principal stress of the pull
at the joint's own reference pin force and of the combined reference case, **in whichever zone it lies**, against the
in-plane exploratory allowable of 40 MPa with safety factor 2, scaled with the speed squared. CT1: {scr_text(scr1)}.
{name}: {scr_text(scr2)}. The earlier record looked at the tongue hole only and used a pin without clearance (5180 RPM); that
figure is withdrawn. **None of these is an operating limit**: they are nodal peaks with assumed material values, and a
peak on a sharp edge grows with the mesh.

What the model still does not include: measured material data, plasticity, creep, layer anisotropy beyond one
sensitivity case, the full blade (the specimen stub is loaded with the full blade's resultants at the tab, which adds
shear of M / lever at the pin, about 1 % of the pull), fatigue, and the real printed surface.

## 6. Aerodynamics of the thickened zone

`tools/aero_zone.py` → `aero_zone.json`: the reference section and the thickened sections of the joint station
through the project's pinned XFOIL route (same settings as `pyfoldable.prototype.aero`), at Mach {aero['mach'] if aero else '—'}.

| Thickness scale | Thickness ratio | Re 60 000, α = 4° | Re 90 000, α = 4° | Re 115 000, α = 4° |
|---|---|---|---|---|
{chr(10).join(aero_rows) if aero_rows else "| *no polars of this joint* | | | | |"}

![Section polars](aero_zone.png)

- At Re 90 000 the lift at 4° is kept; the profile drag rises with thickness, steeply beyond about 21 %.
- At Re 60 000 the thickest sections do not stay attached in the 2-D solution (cells missing or lift collapsed). The
  route is valid for attached flow only, so below roughly 4000 RPM at this station the thick zone is **outside the
  validated range**, and its behaviour there is unknown.
- A strip estimate with the Re 90 000 values (profile power ∝ ∫ cd·c·r³ dr over the blade, reference cd constant):
  the thickened zone adds about **{f(100 * strip if strip is not None else None, 0)} %** to the rotor's profile power.
  This is a rough bound on one term, not a rotor result: induced power, the 3-D flow between thick and thin sections,
  the slot, the gaps and the hardware are not in it.
- CT1's plates keep the reference section but put 1.3 mm steps and a root block in the flow. That flow is not
  resolved by any tool here, so the two skins cannot be ranked aerodynamically from this record.

## 7. Seating and its sensitivity

The centrifugal moment that presses the blade on its stop is M; the pin force is P. Both scale with the speed squared,
so the **lever e = M / P** does not depend on the speed. Pin friction resists the last motion onto the stop with a
torque of about μ·P·r, i.e. a lever μ·r. With e below μ·r the centrifugal load alone cannot be relied on to seat the
blade; it may stay a little short of the stop until something else (drag, vibration) moves it.

- CT1: e = {seat1['lever_mm']:.2f} mm against μ·r = 0.4 / 0.6 / 0.8 mm (μ = 0.2 / 0.3 / 0.4, Ø4 pin): marginal to insufficient.
- {name}: e = {seat2['lever_mm']:.2f} mm against μ·r = 0.5 / 0.75 / 1.0 mm (Ø5 pin): above in each case.
- Pin position: about 173 N·mm per mm at 6000 RPM (law, previous record). {name}'s seating moment of {ld2['seating_moment_nmm']:.0f} N·mm
  is a margin of about {ld2['seating_moment_nmm'] / 173.4:.1f} mm of pin position (CT1: 0.54 mm).
- Aerodynamic resultants on the outer blade as parameters (no thrust or drag is declared): {"; ".join(f"thrust {a['thrust_n']:g} N, drag {a['drag_n']:g} N → seating {a['seating_moment_nmm']:.0f} N·mm, pin couple {a['pin_couple_nmm']:.0f} N·mm" for a in sel['aero_sensitivity_6000'] if (a['thrust_n'], a['drag_n']) in ((1.0, 0.0), (3.0, 0.0), (0.0, 0.6), (3.0, 0.6)))}.
- Mass: a heavier or lighter outer blade scales M and P together, so e does not change with the mass itself. It
  changes with the chord-wise position of the outer blade's centre of mass: 1 mm of that is worth 1 mm of pin
  position. A printed blade whose infill or wall pattern shifts the centre of mass by a few tenths of a millimetre
  uses most of CT1's 0.54 mm margin and a small part of {name}'s.
- μ is not measured for a printed or a steel pin in printed holes; the three values span what is plausible.

## 8. Fold verification of {name}

`tools/selected.py`. Full blade solids; a pose is clear only when the intersection is empty and a cut agrees.

- **Own inner blade**, 1° steps, first contact refined to 0.25°: clear from 0° to **{sel['sweep']['clear_to_deg']:.2f}°**, first
  contact at {sel['sweep']['first_contact_deg']:.0f}°; no unresolved pose; overlap when open 0 mm³.
- **Stop engagement** is kept apart from interference: 1° backward the overlap sits at {sel['sweep']['stop_contact_radius_mm']:.1f} mm
  from the pin at {sel['sweep']['stop_contact_psi_deg']:.0f}° (the tail on its wall; the flank is at {270 - spec['tail_half_angle_deg']:.0f}°).
- **Hub and the opposite inner blade**, 5° steps to the limit: {"no overlap and no unresolved pose" if sel['rotor_sweep']['clear'] else "**overlap or unresolved pose**"}.
- **Combined play.** Axial float and rocking share the axial gap, so their maxima cannot be added:
  `clevis.admissible_play` scales each of the 26 sign combinations of (axial float, rocking about the chord axis,
  rocking about the span axis) to the boundary of what the gap allows, and adds the pin's radial float in four
  directions, alone and with rocking: {summ['poses']} poses. The gap is held over every point of the tongue that
  comes under a cheek **anywhere in the fold** (`play_footprint`): open, a blended cheek covers the tongue only
  inside its band, and folding turns the tongue's trailing-edge side under it. A pose bounded on the open footprint
  alone overlapped along the path; that was the unresolved finding of the first run and is fixed with a test. For each, the fold limit is found on the blade bodies in 0.5°
  steps: lowest **{summ['lowest_deg']:.2f}°** (pose "{summ['lowest_pose']}"), nominal {summ['nominal_deg']:.2f}°; unresolved or still blocked: {summ['unresolved_or_blocked'] or "none"}.
  This samples the extreme poses of the admissible set; it is **not a proof of the global minimum** over all poses.
- **Stop contact is not interference.** Open, the stop tail bears on its wall with no gap, by design. Play that
  pushes the tail toward the wall is taken by the stop and would show as an overlap at exactly 0°; the nominal open
  pose (overlap 0) and the stop engagement are reported above, and the played poses are checked from 1° on.
- **The assembled joint along the fold path** (tongue, tab and tail included, with the pin and the clip; angles
  {", ".join(f"{a:g}" for a in path.get('angles_deg', []))}°; {len((path.get('with_pin_and_clip') or {}).get('poses', {}))} poses with the hardware, {len((path.get('radial_float') or {}).get('poses', {}))} radial-float poses):
  {"**not run for this joint**" if not path else "no blocking overlap and no unresolved pose" if not path['blocked'] else "**blocked or unresolved**: " + str(path['blocked'])}.
- **Specimen and rotor are different predictions.** The short specimen clears to {f((sel.get('specimen_sweep') or {}).get('clear_to_deg'), 2)}°;
  the full rotor to {sel['sweep']['clear_to_deg']:.2f}°. The specimen has a print flat cut along its fold-side edge, which is
  the edge that closes the fold on the rotor. A specimen that folds to its own limit says nothing about the rotor's.
- Folded, at the limit: circumscribed diameter {sel['folded']['circumscribed_diameter_mm']:.0f} mm, width {sel['folded']['width_mm']:.0f} mm (law);
  deployed {sel['folded']['deployed_diameter_mm']:.1f} mm.

## 9. Specimen and experiment

Package: [`../{name}_clevis_specimen/`](../{name}_clevis_specimen/) (`tools/make_kit.py {name}`), Turkish, self-contained,
kit `{pred['kit_design_sha256'][:12]}`. **It was not sent to anyone.** CT1's package stays as issued.

- Two parts with 12 and 14 mm of blade either side of the knuckle, a clamp block on the clevis part and a load tab on
  the tongue part, both clear of the cheeks, the tongue and the stop. **Both parts print standing on a flat cut 1.5 mm
  into the fold-side edge** (specimen only): the thickened section has no face to lie on, and cutting the tongue part
  flat at the tongue's lower face removed the lower half of the outer blade's root, which is part of the load path.
- Printed pins Ø{" / ".join(f"{p:g}" for p in pred['pin_diameters_mm'])} (0 / 1 / 2 notches), two clips. A Ø{spec['pin_diameter_mm']:g} metal pin is
  optional and needed only for the two higher pull steps.
- Slicing is **pending**: no slicer is installed here. The guide lists what to check in the preview (hole roofs of
  the horizontal holes, the two thin cheeks with the empty slot, the standing tongue plate and its brim).

What the experiment is built to tell apart:

| Hypothesis | Observable | Model value |
|---|---|---|
| The fit permits assembly and folding with controlled play | which pin enters; end play by feeler gauge; free play at the tab, before and after 50 cycles | end play {pred['geometry']['end_play_total_mm']:.2f} mm; free play at the tab {pred['geometry']['rocking_at_tab_total_mm']:.2f} mm (slot gap only) |
| The stop stays seated | stop loads {" → ".join(f"{x:g}" for x in tp['stop_steps_n'])} N hung at the tab ({tp['stop_moment_at_max_nmm']:.0f} N·mm at the largest; reference seating {pred['reference_case']['seating_moment_nmm']:.0f} N·mm) | tail root bending at the largest step {by_step[next(k for k in by_step if k.startswith('stop'))]['stress_mpa']:.1f} MPa |
| Stiffness and contact onset agree with the model | load along the pin {" → ".join(f"{x:g}" for x in tp['flap_steps_n'])} N by hung weights (the largest is the largest this joint's contact model solved and carries with the safety factor; 2 N did not converge for it; CT1's kit goes to 2 N), tab deflection against a reference block (millimetre scale: resolvable with a caliper), three repeats; the knee is the contact onset | {("FE: " + f(pred['contact_solution']['flap']['deflection_mm'], 2) + " mm at " + f(pred['contact_solution']['flap']['force_n'], 1) + " N") if (pred.get('contact_solution') or {}).get('flap') else "FE flap case of this joint: see §5"} |
| The blended cheeks and the root over the stop pocket carry the pull | after every pull step, both faces: whitening or a hairline crack at the cheek hole edges and at the pocket's roof (the thin skin beside the tail, trailing-edge side); the residual length | {("contact FE at the largest pull step: " + f(pull_check['s1_mpa'], 1) + " MPa at the " + ZONE_EN[pull_check['zone']] + ", " + f(100 * pull_check['utilisation_with_safety_factor'], 0) + " % of the allowable with SF 2") if pull_check else "no contact solution of that step"} |
| The load path survives the pull without damage | pull {" → ".join(f"{x:g}" for x in tp['tension_steps_n'])} N with a printed pin, {" → ".join(f"{x:g}" for x in tp['tension_steps_metal_pin_n'])} N only with the metal pin; **residual** length after unloading | the tab moves {f((pred.get('contact_solution') or {}).get('tab_displacement_mm'), 2)} mm at 80 N in the contact solution, most of it the pin's clearance being taken up (the pin starts centred): that depends on where the pin starts, so it is not the observable; the residual length after unloading is |

Whether the geometry lowers compliance or damage **against CT1** cannot be read from one specimen. The contact
solutions give the expectation ({f(tab(fe1, flap05), 2)} mm for CT1 and {f(tab(fe2, flap05), 2)} mm for {name} at the tab under 0.5 N along the
pin; peaks as in §5). A measured comparison needs CT1's own kit printed with the same settings; its package is
unchanged and can be printed alongside. The recommended first print is {name} alone.

Each load trial is one record row with its pin. The model checks the largest step of each test before a package is
written and refuses the package otherwise:

| Largest step | Governing hand row | Stress | Share of the allowable with SF {tp['safety_factor']:g} |
|---|---|---|---|
{chr(10).join(f"| {k} | {v['label']} | {v['stress_mpa']:.1f} MPa | {100 * v['utilisation_with_safety_factor']:.0f} % |" for k, v in by_step.items())}

The joint's own contact solutions at the same largest steps (a step they do not carry also stops the package; an
unsolved step is shown as such in the protocol):

| Largest step | Run | Highest tensile peak | Share of the allowable with SF {tp['safety_factor']:g} |
|---|---|---|---|
{chr(10).join(check_rows) if check_rows else "| *no contact solutions in the package* | | | |"}

The largest pull is {100 * tp['largest_tension_over_reference']:.0f} % of the 6000 RPM reference pin force: the test does not reach the reference
load. A broken printed pin is recorded as the pin's result, not the joint's. Hand fit and static load are covered;
fatigue and spin are not, and the specimen must not be spun. Fold threshold of the specimen: {acc['fold_min_deg']:.0f}° (its own
sweep less 5°).

## 10. Application, tests, review

- *Prototip → Çatal–dil mafsalı*: four views with separate identities: {name} (default), CT1, the engineer's original,
  and the comparison. Each kit shows only its own study and contact solutions; a foreign or missing file gives a
  notice, not numbers. Load trials are shown one row each with their status; failed or unbalanced FE cases stay in the
  table, each with its highest tensile peak and where it lies. The comparison shows the hand rows and, for CT1 and
  {name}, the screening from the same contact model; the page says that {name} is selected for the surface and the
  seating and is not stronger than CT1 at the reference load.
- Tests: `tests/prototype/test_clevis.py`, `tests/ui/test_prototype_ui.py`.

## 11. Operating inputs that would change the choice

| Missing input | What it would decide |
|---|---|
| Thrust and drag carried by the outer blade | whether the flap softness and the cheek roots are adequate (§5 flap cases are per newton, not per operating point) |
| Maximum speed and duty cycle | whether bearing and the lug peak have margin, and whether creep of PLA under a steady pin load matters |
| Lowest operating speed | whether the thick zone works below Re ≈ 60 000 (§6); if it must, a thinner stack or plates |
| Confirmed fold requirement | whether {sel['sweep']['clear_to_deg']:.0f}° forward is enough; more travel costs seating (§3) |
| Measured pin and hole sizes, friction, material stiffness and strength | every clearance, fit, friction and stress figure here |
| The operator's nozzle, plate and settings | printability of the standing parts and the horizontal holes |

## 12. Files and commands

| File | Content |
|---|---|
| `candidates.json`, `candidates.png` | every candidate with its sweep, loads, rows, surface and seating |
| `clevis_study.json` | {name}: sweeps, rotor, play poses and limits, path check, specimen sweep, loads, sensitivities, comparison; and CT2's block as the rejected first selection |
| `aero_zone.json`, `aero_zone.png` | section polars of the thickened zone |
| `section_overlay.png` | sections against the reference blade |
| `fe_{name.lower()}/` | hinge-frame STEP of the two parts, `fe_geometry.json`, `fe_cases.json` (settings, command text, equilibrium, contacts, stresses per run) |
| `fe_ct1/`, {", ".join(f"`fe_{k.lower()}/`" for k in fes if k not in ("CT1", name))} | `fe_geometry.json` and `fe_cases.json` of CT1 and of the joints that were not selected, CT2 included. Their STEP files are not committed: `tools/fe_geometry.py <name>` writes them again, and CT1's are those of `../clevis_development_20261126/fe/` |
| `FE_NOTES.md` | the contact model, its checks and its limits |
| `tools/` | `study.py`, `selected.py`, `aero_zone.py`, `fe_geometry.py`, `fe_cases.py`, `fe_notes.py`, `make_kit.py`, `figures.py`, `report.py` |
| `NOTES.md` | working log and commands |
"""
    (OUT / "README.md").write_text(text, encoding="utf-8")
    print("README written;", len(text), "chars; FE of", name, "present:", bool(fe2), "| strip", strip, "| rpm", rpm1, rpm2)


if __name__ == "__main__":
    main(sys.argv[1])
