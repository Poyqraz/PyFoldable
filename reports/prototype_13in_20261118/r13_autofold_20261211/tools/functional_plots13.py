"""Figures and case exports of the functional-folding review (owner-private outputs; owner's task of 2026-12-12).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/functional_plots13.py [set]

set: the grid to read (default final). Writes into <PRIV>/functional_report/:
  fig_pass_by_tilt.png         pairs passing / unresolved / failing the 90-95 deg band per tilt, one panel per finalist
  fig_pass_by_friction_15.png  share of passing pairs at 15 deg by friction level and contact state (best finalist)
  fig_drive_laws.png           brake torque and shaft speed against time for four stop laws (two panels, one axis each)
  fig_case_histories.png       the best and the two worst 15 deg pairs of the best finalist: both blades' fold angles with the
                               band, and the shaft speed below (shared time axis)
  case_<label>.csv             the full time series of those three pairs (both blades)
Colours: status colours for pass / unresolved / fail (always with a label), a one-hue blue ramp for the share, categorical
slots in fixed order for laws and blades (validated palette; every line is labelled at its end).
"""
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

import matplotlib
import matplotlib.colors  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import functional13 as f13  # noqa: E402
import functional_report13 as fr  # noqa: E402
import model13 as m13  # noqa: E402
import stops13 as s13  # noqa: E402

OUT = m13.PRIV / "functional_report"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
STATUS = {"PASS": "#0aac23", "UNRESOLVED": "#fbb315", "FAIL": "#dc3c3d"}
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]
BLUES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
plt.rcParams.update({"font.size": 10, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "xtick.color": TEXT2, "ytick.color": TEXT2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.axisbelow": True, "lines.linewidth": 2.0, "legend.frameon": False})


def short(pol):
    return pol.replace(", stop only", " (stop only)").replace("gentle 0.3 s then 0.05 s below", "gentle 0.3 s -> 0.05 s below")


def pass_by_tilt(prs, finalists, which, refined=0):
    fig, axes = plt.subplots(1, len(finalists), figsize=(6.2 * len(finalists), 4.6), sharey=True, squeeze=False)
    for ax, pol in zip(axes[0], finalists):
        ps = [p for p in prs.values() if p["policy"] == pol]
        tilts = sorted({p["beta_deg"] for p in ps})
        x = np.arange(len(tilts))
        bottom = np.zeros(len(tilts))
        for verdict in ("PASS", "UNRESOLVED", "FAIL"):
            n = np.array([sum(1 for p in ps if p["beta_deg"] == b and p["band90"] == verdict) for b in tilts], float)
            ax.bar(x, n, 0.62, bottom=bottom, color=STATUS[verdict], edgecolor="white", linewidth=2, label=verdict.lower())
            for xi, (b0, ni) in enumerate(zip(bottom, n)):
                if ni >= 4:
                    ax.text(xi, b0 + ni / 2, f"{int(ni)}", ha="center", va="center", color="white" if verdict != "UNRESOLVED" else TEXT, fontsize=9)
            bottom += n
        ax.set_xticks(x, [f"{b:g}°" for b in tilts])
        ax.set_xlabel("shaft tilt")
        ax.set_title(short(pol), fontsize=10, color=TEXT)
        ax.grid(axis="x", visible=False)
    axes[0][0].set_ylabel("pairs (both blades judged; no average)")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.93))
    fig.suptitle(f"90-95° band from the zero-speed stop through the 2 s dwell: pairs per tilt ({which} grid{', refined verdicts' if refined else ''})", color=TEXT)
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(OUT / "fig_pass_by_tilt.png", dpi=130)
    plt.close(fig)


def pass_by_friction(prs, pol, which, refined=0):
    levels, contacts = ("low", "mid", "high"), ("centred", "bore_edges", "faces")
    share = np.zeros((3, 3))
    count = np.zeros((3, 3), int)
    total = np.zeros((3, 3), int)
    for p in prs.values():
        if p["policy"] == pol and p["beta_deg"] == 15:
            i, j = levels.index(p["level"]), contacts.index(p["contact"])
            total[i, j] += 1
            count[i, j] += p["band90"] == "PASS"
    share = np.where(total > 0, count / np.maximum(total, 1), 0.0)
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("blue", BLUES)
    ax.imshow(share, cmap=cmap, vmin=0, vmax=1)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{count[i, j]}/{total[i, j]}", ha="center", va="center", color="white" if share[i, j] > 0.55 else TEXT, fontsize=11)
    ax.set_xticks(range(3), ["centred", "bore edges", "faces"])
    ax.set_yticks(range(3), ["low", "mid", "high"])
    ax.set_xlabel("contact state")
    ax.set_ylabel("friction level")
    ax.grid(False)
    ax.set_title(f"Pairs passing at 15° by friction state\n{short(pol)} ({which} grid{', refined verdicts' if refined else ''})", fontsize=10, color=TEXT)
    fig.tight_layout()
    fig.savefig(OUT / "fig_pass_by_friction_15.png", dpi=130)
    plt.close(fig)


def drive_laws():
    I = f13.i_nominal()
    qa0 = m13.load_inputs()["aero"]["loads"]["nominal"]["rotor"]["torque_nm"]
    pols = {**f13.policies("screen")}
    names = ["linear 0.05 s, stop only", "bounded 0.05 s to 0.8 N·m, stop only", "gentle 0.3 s then 0.05 s below 1000 rpm, stop only", "linear 0.1 s, stop only"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(8.6, 6.4), sharex=True)
    for k, n in enumerate(names):
        law = pols[n][0]
        ts, ws, t_end, _ = s13.decel_law(3000.0 * s13.RPM, 0.0, I, qa0, s13.DRIVE["q_bearing"], law, 0.0)
        g = np.linspace(0.0, t_end, 2000)
        w = np.interp(g, ts, ws)
        T = np.array([s13.brake_torque(law, x, t) for x, t in zip(w, g)])
        ls = "--" if n.startswith("linear 0.05") else "-"
        a1.plot(g, T, color=SERIES[k], ls=ls)
        a2.plot(g, w / s13.RPM, color=SERIES[k], ls=ls)
        a1.annotate(short(n).replace(" (stop only)", ""), (g[np.argmax(T)], T.max()), xytext=(6, 4 - 12 * k), textcoords="offset points", color=TEXT, fontsize=8)
        a2.annotate(f"{t_end:.2f} s", (t_end, 0.0), xytext=(4, 10 + 12 * k), textcoords="offset points", color=TEXT, fontsize=8)
    a1.set_ylabel("brake torque (N·m)")
    a2.set_ylabel("shaft speed (rpm)")
    a2.set_xlabel("time after the stop command (s)")
    a1.set_title("Stop laws from 3000 rpm (dashed: above the root's structural limit)", fontsize=10, color=TEXT)
    fig.tight_layout()
    fig.savefig(OUT / "fig_drive_laws.png", dpi=130)
    plt.close(fig)


def full_run(case):
    model, hist, phases = s13.build(case)
    w_max = max(abs(v) for v in hist.omegas_rad_s)
    step = min(1e-3, 0.9 * (math.pi / 8) / w_max) if case["beta_deg"] not in (0, 180) else 1e-3
    return phases, m13.run(model, hist, math.radians(case["theta0_deg"]), max_step_s=step, output_dt_s=max(step, 1e-3), rtol=1e-8, atol=1e-10)


def cases_and_histories(rows, which, pol):
    by = {}
    for r in rows:
        if r["policy"] == pol and r["beta_deg"] == 15:
            by.setdefault(r["pair_id"], []).append(r)
    by = {k: v for k, v in by.items() if len(v) == 2}
    allc = {c["id"]: c for c in f13.cases(which)}
    fails = {k: v for k, v in by.items() if any(x["functional"] == "FAIL" for x in v)}
    passes = {k: v for k, v in by.items() if all(x["functional"] == "PASS" for x in v)}
    pick = {}
    if passes:
        pick["best"] = max(passes, key=lambda k: min(x["least_angle_in_dwell_deg"] for x in passes[k]))
    reopen = lambda k: max((x.get("largest_reopening_after_band_entry_deg") or 0.0) for x in by[k])          # noqa: E731
    if fails:                                         # named by what they show; each blade's own failure class is drawn with it
        pick["largest_reopening"] = max(fails, key=reopen)
        rebounds = [k for k in fails if any(x.get("functional_class") == "rebound beyond the band" for x in fails[k])]
        if rebounds:
            pick["largest_true_rebound"] = max(rebounds, key=reopen)
        pick["least_travel"] = min(fails, key=lambda k: min((x.get("most_folded_after_shutdown_deg") or 0.0) for x in fails[k]))
    for old in OUT.glob("case_*.csv"):                 # no case file of an earlier pick survives a new figure
        old.unlink()
    fig, axes = plt.subplots(2, len(pick), figsize=(4.8 * len(pick), 6.0), sharex="col", gridspec_kw={"height_ratios": [2.2, 1]}, squeeze=False)
    for col, (label, pid) in enumerate(pick.items()):
        runs = []
        for x in sorted(by[pid], key=lambda r: r["blade"]):
            phases, res = full_run(allc[x["id"]])
            runs.append((x, phases, res))
        ph = runs[0][1]
        t0 = ph["shutdown_from_s"]
        with (OUT / f"case_{label}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["pair_id", pid])
            w.writerow(["blade", "t_s", "t_rel_stop_command_s", "omega_rad_s", "theta_deg", "theta_dot_rad_s", "state"])
            for x, _, res in runs:
                s = res["series"]
                for i in range(len(s["t_s"])):
                    w.writerow([x["blade"], s["t_s"][i], s["t_s"][i] - t0, s["omega_rad_s"][i], math.degrees(s["theta_rad"][i]), s["theta_dot_rad_s"][i], int(s["state"][i])])
        ax, axw = axes[0][col], axes[1][col]
        ax.axhspan(90, 95, color="#efefef", zorder=0)
        ax.text(0.01, 92.5, "band 90-95°", transform=ax.get_yaxis_transform(), va="center", color=TEXT2, fontsize=8)
        tz = runs[0][0].get("zero_stop_s")
        for k, (x, _, res) in enumerate(runs):
            s = res["series"]
            t = np.asarray(s["t_s"]) - t0
            keep = t >= -0.2
            ax.plot(t[keep], np.degrees(np.asarray(s["theta_rad"]))[keep], color=SERIES[k], label=f"blade {x['blade']}")
            what = x["functional"].lower() if x["functional"] == "PASS" else x.get("functional_class") or x["functional"].lower()
            ax.annotate(f"blade {x['blade']}: {what}", (t[keep][-1], math.degrees(s["theta_rad"][-1])), xytext=(-150, -14 - 12 * k),
                        textcoords="offset points", color=TEXT, fontsize=7)
            if k == 0:
                axw.plot(t[keep], np.asarray(s["omega_rad_s"])[keep] / s13.RPM, color=TEXT2)
        if tz is not None:
            for a in (ax, axw):
                a.axvline(tz - t0, color=TEXT2, ls=":", lw=1)
                a.axvline(tz - t0 + m13.DWELL_S, color=TEXT2, ls=":", lw=1)
            ax.text(tz - t0, 2, " zero-speed stop", color=TEXT2, fontsize=8, rotation=90, va="bottom")
        ax.set_ylim(-3, 100)
        ax.set_title(f"{label.replace('_', ' ')}\n{pid.split('|')[1]}", fontsize=9, color=TEXT)
        ax.set_ylabel("fold angle (°)")
        axw.set_ylabel("shaft speed (rpm)")
        axw.set_xlabel("time after the stop command (s)")
        ax.legend(loc="lower right", fontsize=8)
    fig.suptitle(f"15° tilt, {short(pol)}: the best pair and failing pairs, each blade with its failure class (shaft speed below)", color=TEXT, fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "fig_case_histories.png", dpi=130)
    plt.close(fig)
    return pick


def main(argv):
    which = argv[0] if argv else "final"
    OUT.mkdir(exist_ok=True)
    rows = fr.load(f"functional_{which}.jsonl")
    fin = json.loads((m13.PRIV / "functional_finalists.json").read_text(encoding="utf-8"))["finalists"]
    prs, refined = fr.pairs(rows, strict=False), 0
    if which == "final":                                                 # the refined verdicts replace the borderline pairs, as in the report
        prs, refined = fr.with_refined(prs, rows)
    pols = [p for p in fin if any(q["policy"] == p for q in prs.values())] or sorted({q["policy"] for q in prs.values()})[:2]
    pass_by_tilt(prs, pols, which, refined)
    pass_by_friction(prs, pols[0], which, refined)
    drive_laws()
    pick = cases_and_histories(rows, which, pols[0])
    (OUT / "figure_cases.json").write_text(json.dumps({"set": which, "policy": pols[0], "cases": pick,
                                                        "counts": {p: dict(Counter(q["band90"] for q in prs.values() if q["policy"] == p)) for p in pols}}, indent=1) + "\n",
                                           encoding="utf-8")
    print("figures written; cases", pick)


if __name__ == "__main__":
    main(sys.argv[1:])
