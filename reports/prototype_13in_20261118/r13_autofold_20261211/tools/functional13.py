"""Functional folding study of the spring-free R13.3 (owner-private outputs; owner's task of 2026-12-12).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/functional13.py --set <name> [--workers N] [--resume]

Every run is judged twice: the earlier exact-contact requirement at the 1 rpm stop (``cycle13.judge``, kept for
comparison) and the owner's functional requirement (``cycle13.judge_functional``: both blades within 90-95 deg from the
solved shaft's zero-speed stop through the 2 s dwell, deployment and holding unchanged). Stop laws are hardware laws
(``stops13.brake_torque``: the brake b in N·m·s, so a heavier rotor does not silently change it); a policy is a law with a
cut mode ("all": the law also brakes ordinary throttle cuts, as the earlier main set; "stop_only": only the deliberate stop
command brakes). Policies are named and applied unchanged to every case of a grid (no per-case choice).

Sets (each a separate grid; none repeats another's cases to inflate a count):
  matched   the earlier main grid at 0, 15 and 90 deg (4 starting phases, 9 friction states, restitution 0 / 0.1 / 0.3),
            linear laws at the earlier tau_b values and 0.075 / 0.125 s, each with cut "all" and "stop_only", and coast;
  matched_old  the same grid with the earlier main set's laws only (coast and the six tau_b, all cuts braked), run again for
            the old 1 rpm reference columns (the decomposition of section 1);
  screen    candidate common policies over tilts 0, 5, 10, 15, 20 deg, 6 starting phases, 9 friction states, restitution
            0 / 0.1;
  final     the finalists: 15 deg with 36 starting phases (5 deg) and restitution 0 / 0.1 / 0.3; 0, 5, 10, 20 deg with 18 phases
            (10 deg) and restitution 0 / 0.1; a 90 deg control with 6 phases;
  holdout   the best common policy on a separate grid: phases offset by 2.5 deg, friction pairs not in the grid,
            restitution 0.05 / 0.2;
  optimize  the bounded law's cap (0.6-1.0 N·m) and the gentle law's switch speed (750-2000 rpm) at 15 deg on 12 phases (a subset of
            the final grid's, so the finalists' own verdicts on the same cases compare directly), 9 states, restitution 0 / 0.1;
  refine    the final grid's borderline pairs run again with the step and tolerances x 0.25 and 4 x the speed knots, and the
            best finalist's 15 deg midpoints (2.5 deg) between neighbouring phases whose verdicts differ;
  stress    the best finalist under one changed condition at a time (unequal blades, separate open and folded restitution,
            static and kinetic friction apart, contact states, motor inertia with the brake hardware held, drag, the
            aerodynamic bounds, a brake delay, interrupted stops, a longer dwell).
"""
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model13 as m13  # noqa: E402
import stops13 as s13  # noqa: E402

RPM = s13.RPM
BASE = {"aero": "nominal", "folded": "cosine_fade", "theta0_deg": 95.0, **s13.DRIVE}
_I = {}


def i_nominal():
    """Rotor (R13.3 assembly, private record) plus the scenario motor inertia [kg·m²]: the inertia at which a time constant
    names a brake. Cached per process."""
    if "I" not in _I:
        _I["I"] = s13.rotor_inertia() + s13.DRIVE["I_motor"]
    return _I["I"]


def b_of(tau):
    return i_nominal() / tau


def linear(tau):
    return {"kind": "coast"} if tau is None else {"kind": "linear", "b": b_of(tau)}


def policies(which):
    """Named common policies: (law, cut)."""
    if which == "matched_old":                                          # the earlier main set's laws exactly (all cuts braked)
        out = {"coast": (linear(None), "all")}
        out.update({f"linear {tau:g} s, cuts braked": (linear(tau), "all") for tau in (1.0, 0.5, 0.3, 0.2, 0.1, 0.05)})
        return out
    if which == "matched":
        out = {"coast": (linear(None), "all")}
        for tau in (1.0, 0.5, 0.3, 0.2, 0.125, 0.1, 0.075, 0.05):
            out[f"linear {tau:g} s, cuts braked"] = (linear(tau), "all")
            out[f"linear {tau:g} s, stop only"] = (linear(tau), "stop_only")
        return out
    out = {f"linear {tau:g} s, stop only": (linear(tau), "stop_only") for tau in (0.05, 0.075, 0.1, 0.125)}
    out.update({f"linear {tau:g} s, cuts braked": (linear(tau), "all") for tau in (0.05, 0.1)})
    for cap in (0.4, 0.8):
        out[f"bounded 0.05 s to {cap:g} N·m, stop only"] = ({"kind": "bounded", "b": b_of(0.05), "T_max": cap}, "stop_only")
    for sw in (500.0, 1000.0):
        out[f"gentle 0.3 s then 0.05 s below {sw:g} rpm, stop only"] = (
            {"kind": "staged", "b_above": b_of(0.3), "b_below": b_of(0.05), "w_sw": sw * RPM}, "stop_only")
    for low in (0.15, 0.3):
        out[f"0.05 s then taper {low:g} s below 200 rpm, stop only"] = (
            {"kind": "staged", "b_above": b_of(0.05), "b_below": b_of(low), "w_sw": 200.0 * RPM}, "stop_only")
    return out


def _pair(group, policy, law, cut, key, common, seeds_both):
    """Cases of one pair: one symmetric run for a vertical shaft with equal blades, else blade 2 at the phase + 180 deg."""
    c = {**BASE, **common, "group": group, "policy": policy, "law": law, "cut": cut, "case_key": key, "pair_id": f"{policy}|{key}"}
    if seeds_both:
        return [{**c, "blade": "both"}]
    return [{**c, "blade": "1"}, {**c, "blade": "2", "psi0_deg": (c["psi0_deg"] + 180.0) % 360.0}]


def grid(group, pols, tilts, seeds, restitutions, states=None, extra=None):
    out = []
    states = states or [(lv, ct) for lv in m13.FRICTION for ct in m13.CONTACTS]
    for name, (law, cut) in pols.items():
        for beta in tilts:
            for psi in ((0.0,) if beta == 0 else seeds):
                for lv, ct in states:
                    for e in restitutions:
                        key = f"b{beta:g}/psi{psi:g}/{lv}/{ct}/e{e:g}" if beta else f"b0/{lv}/{ct}/e{e:g}"
                        common = {"beta_deg": beta, "psi0_deg": psi, "level": lv, "contact": ct, "restitution": e, **(extra or {})}
                        out += _pair(group, name, law, cut, key, common, beta == 0)
    return out


def finalists():
    """The finalist policies chosen from the screen (written by the screen's report, ``functional_finalists.json``)."""
    p = m13.PRIV / "functional_finalists.json"
    names = json.loads(p.read_text(encoding="utf-8"))["finalists"]
    every = {**policies("screen"), **policies("matched")}
    return {n: every[n] for n in names}


def cases(which):
    if which == "matched":
        out = grid("matched", policies("matched"), (0, 15, 90), (0.0, 45.0, 90.0, 135.0), (0.0, 0.1, 0.3))
    elif which == "matched_old":
        out = grid("matched", policies("matched_old"), (0, 15, 90), (0.0, 45.0, 90.0, 135.0), (0.0, 0.1, 0.3))
    elif which == "screen":
        out = grid("screen", policies("screen"), (0, 5, 10, 15, 20), tuple(float(x) for x in range(0, 180, 30)), (0.0, 0.1))
    elif which == "final":                                             # 5 deg phases and three restitutions at 15 deg; 10 deg elsewhere
        fin = finalists()
        out = grid("final", fin, (15,), tuple(float(x) for x in range(0, 180, 5)), (0.0, 0.1, 0.3))
        out += grid("final", fin, (0, 5, 10, 20), tuple(float(x) for x in range(0, 180, 10)), (0.0, 0.1))
        out += grid("final", fin, (90,), tuple(float(x) for x in range(0, 180, 30)), (0.0, 0.1))
    elif which == "holdout":
        best = dict(list(finalists().items())[:1])
        out = []
        for mu in ((0.3, 0.18), (0.3, 0.255), (0.5, 0.3), (0.5, 0.425)):
            for ct in m13.CONTACTS:
                out += grid("holdout", best, (10, 15), tuple(2.5 + x for x in range(0, 180, 5)), (0.05, 0.2), [("mid", ct)],
                            {"mu": list(mu), "mu_label": f"{mu[0]:g}/{mu[1]:g}"})
        for c in out:
            c["case_key"] += f"/mu{c['mu_label']}"
            c["pair_id"] = f"{c['policy']}|{c['case_key']}"
    elif which == "stress":                                             # the best finalist only
        out = []
        tilts, seeds = (0, 15), tuple(float(x) for x in range(0, 180, 30))
        variants = {"unequal mass +5%": {"_blade2": {"mass_scale": 1.05}}, "unequal friction x1.5": {"_blade2": {"friction_scale": 1.5}},
                    "unequal start 60 deg": {"_blade2": {"theta0_deg": 60.0}}, "unequal folded restitution 0.1": {"_blade2": {"restitution_folded": 0.1}},
                    "open 0.3, folded 0": {"restitution": 0.3, "restitution_folded": 0.0}, "open 0, folded 0.05": {"restitution": 0.0, "restitution_folded": 0.05},
                    "kinetic 0.5 of static": {"_mu_ratio": 0.5}, "kinetic 0.95 of static": {"_mu_ratio": 0.95},
                    "motor inertia 5e-6, same brake": {"I_motor": 5e-6}, "motor inertia 2e-4, same brake": {"I_motor": 2e-4},
                    "bearing drag 1e-3": {"q_bearing": 1e-3}, "bearing drag 1e-2": {"q_bearing": 1e-2},
                    "air load low": {"aero": "low"}, "air load high": {"aero": "high"},
                    "brake delay 20 ms": {"_delay": 0.02}, "brake delay 50 ms": {"_delay": 0.05},
                    "stop broken off at 300 rpm": {"interrupt_rpm": 300.0}, "stop broken off at 100 rpm": {"interrupt_rpm": 100.0},
                    "dwell 10 s": {"rest_s": 10.0}}
        for vname, v in variants.items():
            for pname, (law, cut) in list(finalists().items())[:1]:
                lw = dict(law, delay_s=v["_delay"]) if "_delay" in v else law
                extra = {k: x for k, x in v.items() if not k.startswith("_")}
                es = (v["restitution"],) if "restitution" in v else (0.0, 0.1)    # a variant that sets e runs it once, not under each e
                for c in grid("stress", {f"{pname} | {vname}": (lw, cut)}, tilts, seeds, es, extra=extra):
                    c["variant"] = vname
                    if "_mu_ratio" in v:
                        mu_s = m13.FRICTION[c["level"]][0]
                        c["mu"] = [mu_s, v["_mu_ratio"] * mu_s]
                    if "_blade2" in v and c["blade"] == "both":    # an unequal pair is two runs even on a vertical shaft
                        out += [{**c, "blade": "1"}, {**c, "blade": "2", **v["_blade2"]}]
                    elif "_blade2" in v and c["blade"] == "2":
                        out.append({**c, **v["_blade2"]})
                    else:
                        out.append(c)
    elif which == "optimize":                                          # the cap and the switch speed as variables, at 15 deg
        pols = {}
        for cap in (0.6, 0.7, 0.9, 1.0):
            pols[f"bounded 0.05 s to {cap:g} N·m, stop only"] = ({"kind": "bounded", "b": b_of(0.05), "T_max": cap}, "stop_only")
        for sw in (750.0, 1500.0, 2000.0):
            pols[f"gentle 0.3 s then 0.05 s below {sw:g} rpm, stop only"] = (
                {"kind": "staged", "b_above": b_of(0.3), "b_below": b_of(0.05), "w_sw": sw * RPM}, "stop_only")
        out = grid("optimize", pols, (15,), tuple(float(x) for x in range(0, 180, 15)), (0.0, 0.1))
    elif which == "refine":
        return refine_cases()
    else:
        raise ValueError(which)
    for i, c in enumerate(out):
        c["id"] = f"functional_{which}:{i:06d}"
    return out


REFINE = {"step_scale": 0.25, "n_knots": 480}                         # rtol, atol and the step x 0.25; 4 x the speed knots


def refine_cases():
    """Borderline pairs of the final grid run again finer (REFINE): a pair with an UNRESOLVED band verdict, a blade whose least
    angle in the dwell lies within 1 deg of 90 deg, or whose verdicts at the zero stop and at 1 rpm differ. Ids keep the
    final grid's (functional_refine:<final id>)."""
    src = Path(os.environ.get("FUNCTIONAL_OUT_DIR", str(m13.PRIV))) / "functional_final.jsonl"
    rows = [json.loads(x) for x in src.read_text(encoding="utf-8").splitlines() if x.strip()]
    near = set()
    for r in rows:
        a = r.get("least_angle_in_dwell_deg")
        if r.get("band90_verdict") == "UNRESOLVED" or (a is not None and abs(a - 90.0) <= 1.0) or \
                (r.get("band90_verdict_1rpm") not in (None, r.get("band90_verdict"))):
            near.add(r["pair_id"])
    final = {c["id"]: c for c in cases("final")}
    out = []
    for r in rows:
        if r["pair_id"] in near:
            out.append({**final[r["id"]], **REFINE, "group": "refine", "id": f"functional_refine:{r['id'].split(':')[1]}", "refines": r["id"]})
    # finer phases where the verdict changes: the best finalist at 15 deg, the midpoint between neighbouring 5 deg phases whose pair
    # verdicts differ (same state and restitution), at the final grid's own settings
    best = list(finalists())[0]
    verdict = {}
    for r in rows:
        if r["policy"] == best and r["beta_deg"] == 15:
            k = (r["level"], r["contact"], r["restitution"], r["psi0_deg"] if r["blade"] == "1" else (r["psi0_deg"] - 180.0) % 360.0)
            verdict.setdefault(k, []).append(r.get("functional"))
    pv = {k: ("FAIL" if "FAIL" in v else "PASS" if all(x == "PASS" for x in v) else "UNRESOLVED") for k, v in verdict.items() if len(v) == 2}
    law, cut = finalists()[best]
    mids = []
    for (lv, ct, e, psi), v in sorted(pv.items()):
        nxt = pv.get((lv, ct, e, (psi + 5.0) % 180.0))                    # 180 deg is 0 deg with the blades swapped: the same pair
        if nxt is not None and nxt != v:
            mids.append((lv, ct, e, psi + 2.5))
    for lv, ct, e, psi in mids:
        key = f"b15/psi{psi:g}/{lv}/{ct}/e{e:g}"
        common = {"beta_deg": 15, "psi0_deg": psi, "level": lv, "contact": ct, "restitution": e}
        for c in _pair("phase_midpoint", best, law, cut, key, common, False):
            c["id"] = f"functional_refine:mid:{key}:{c['blade']}"
            out.append(c)
    return out


def run_case(case):
    return s13.run_case(case)


HERE = Path(__file__).resolve().parent
SOURCES = (HERE / "functional13.py", HERE / "stops13.py", HERE / "cycle13.py", HERE / "model13.py", m13.REPO / "pyfoldable/dynamics/skew_hinge_cycle.py")


def code_fingerprint():
    """The code that decides a row (this study's tools and the hinge cycle), so a resumed file never mixes two versions."""
    h = hashlib.sha256()
    for p in SOURCES:
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:16]


def resumable(out, todo, fp):
    """The lines of an interrupted run to keep: its complete rows, each written by this code (``fp``) for this set's case in
    the same place (id, pair, blade, policy, case key). A partial last line is dropped; anything else stops the resume."""
    lines = []
    for x in out.read_text(encoding="utf-8").split("\n"):
        if not x.strip():
            continue
        try:
            lines.append((x, json.loads(x)))
        except json.JSONDecodeError:
            break
    same = ("id", "pair_id", "blade", "policy", "case_key")
    if len(lines) > len(todo) or any(r.get("code") != fp or any(r.get(k) != c.get(k) for k in same) for (_, r), c in zip(lines, todo)):
        raise SystemExit(f"{out.name}: the existing rows are not this code's first cases of the set, in order; not resumed")
    return [x for x, _ in lines]


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d                      # noqa: E731
    which, workers = opt("--set", "matched"), int(opt("--workers", 16))
    todo = cases(which)
    out = Path(os.environ.get("FUNCTIONAL_OUT_DIR", str(m13.PRIV))) / f"functional_{which}.jsonl"   # outside the repo while the suite runs
    keep = None if "--full-rows" in argv else KEEP
    fp = code_fingerprint()
    mode, done = "w", 0
    if "--resume" in argv and out.exists():                             # an interrupted run of the same code
        kept = resumable(out, todo, fp)
        out.write_text("".join(x + "\n" for x in kept), encoding="utf-8")
        mode, done = "a", len(kept)
        print(f"resumed after {done} runs", flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool, out.open(mode, encoding="utf-8") as f:
        for i, row in enumerate(pool.map(run_case, todo[done:], chunksize=4), start=done):
            row["code"] = fp
            f.write(json.dumps(row if keep is None else {k: row.get(k) for k in keep}, default=float) + "\n")
            if (i + 1) % 500 == 0:
                f.flush()
                print(f"{i + 1}/{len(todo)}", flush=True)
    print("written", out, len(todo), "runs")


KEEP = ("id", "group", "policy", "cut", "case_key", "pair_id", "blade", "variant", "beta_deg", "psi0_deg", "level", "contact", "restitution",
        "restitution_folded", "mu", "mass_scale", "friction_scale", "theta0_deg", "I_motor", "q_bearing", "aero", "interrupt_rpm", "rest_s",
        "solver_status", "energy_relative_residual", "energy_check_passed", "requirement", "failure_reason", "mechanism",
        "deployed_s", "useful_from_s", "held_through_useful", "unseated_in_useful", "holding_margin_min_nm", "held_after_restart",
        "release_rpm", "released_after_shutdown", "first_folded_contact_s", "motor_stop_s", "settled_closure_s", "closure_lateness_s",
        "rest_state", "rest_angle_deg", "rest_psi_rad", "rest_gravity_nm", "rest_capacity_nm", "retention_margin_nm",
        "retention_margin_any_phase_nm", "retention_margin_tilt5_nm", "retention_margin_tilt15_nm", "folded_contacts_after_shutdown",
        "folded_rebounds_after_shutdown", "folded_zero_speed_departures_after_shutdown", "left_folded_by", "left_folded_s", "zero_stop_s", "dwell_end_s", "angle_at_zero_stop_deg",
        "angular_speed_at_zero_stop_rad_s", "least_angle_in_dwell_deg", "angle_at_dwell_end_deg", "moving_at_dwell_end",
        "band90_verdict", "band92_verdict", "band93_verdict", "band94_verdict", "band90_entry_rel_stop_s", "band92_entry_rel_stop_s",
        "band93_entry_rel_stop_s", "band94_entry_rel_stop_s", "one_rpm_stop_s", "band90_verdict_1rpm", "band92_verdict_1rpm", "band93_verdict_1rpm",
        "band94_verdict_1rpm", "most_folded_after_shutdown_deg", "largest_reopening_after_band_entry_deg",
        "last_event_rel_stop_s", "band90_exit_rel_stop_s", "band90_exit_started_by", "band90_exit_motion_start_rel_stop_s",
        "band90_exit_post_impact_speed_rad_s", "band90_exit_release_margin_nm", "band90_exit_rest_before_s", "band90_exit_opening_load",
        "exact_seat_zero_verdict", "f_deploy", "f_hold", "f_restart", "f_band90", "f_band92", "f_band93", "f_band94",
        "f_exact_zero", "f_energy", "functional", "functional_class", "stop_s", "reduction_s", "impact_energy_peak_j", "shaft_torque_peak_nm",
        "max_step_s", "seconds", "step_scale", "n_knots", "refines", "code")


if __name__ == "__main__":
    main(sys.argv[1:])
