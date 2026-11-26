"""Figures of the clevis/tongue development record, drawn from ``clevis_study.json`` and the laws (no solids).

    ./venv/bin/python reports/prototype_13in_20261118/clevis_development_20261126/tools/figures.py

Frame of the free-body diagram: hinge frame at the pin, u along the chord toward the trailing edge, v span-wise
outboard, w along the pin axis. Fold angle: + forward (tip toward the leading edge), - backward.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402

from pyfoldable.prototype import clevis  # noqa: E402

OUT = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[4]
INNER, OUTER, STEEL, LOAD = "#3d6fa5", "#c8553d", "#6b7280", "#111111"


def _arrow(ax, p, q, text, color=LOAD, dx=0.0, dy=0.0, ha="left"):
    ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.8))
    ax.text(q[0] + dx, q[1] + dy, text, color=color, fontsize=9, ha=ha, va="center")


def free_body(js):
    sel, s = js["selected"], js["selected"]["spec"]
    fr, ld = sel["frame"], sel["loads_by_rpm"][3]
    P, e1, e2 = (np.array(fr[k]) for k in ("P", "e1", "e2"))
    cg = np.array(ld["outer_cg_mm"]) - P
    cg_uv = np.array([cg @ e1, cg @ e2])
    R, lever = s["lap_radius_mm"], ld["stop_lever_mm"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 6.2), gridspec_kw=dict(width_ratios=[1.25, 1.0]))
    # hinge plane: the outer blade as a free body (planform drawn schematically)
    tip_v = js["reference"]["tip_radius_mm"] - s["hinge_radius_mm"]
    a.add_patch(Polygon([(-fr["to_le_mm"], R * 0.55), (fr["to_te_mm"], R * 0.55), (fr["to_te_mm"] * 0.45, tip_v),
                         (-fr["to_le_mm"] * 0.45, tip_v)], closed=True, fc=OUTER, ec="none", alpha=0.25))
    a.add_patch(Circle((0, 0), s["tab_radius_mm"], fc=OUTER, ec="none", alpha=0.45))
    a.add_patch(Rectangle((-1.6, -(R + s["tail_reach_mm"])), 3.2, R + s["tail_reach_mm"], fc=OUTER, ec="none", alpha=0.45))
    a.add_patch(Circle((0, 0), R, fc="none", ec=INNER, lw=1.2, ls="--"))
    a.add_patch(Circle((0, 0), 0.5 * s["pin_diameter_mm"], fc=STEEL, ec="none"))
    a.plot(*cg_uv, "ko", ms=5)
    hub = np.array([-P[0] / e1[0], -s["hinge_radius_mm"]])          # the hub axis seen in the hinge plane
    rad = -hub / np.linalg.norm(hub)
    a.plot([0, rad[0] * tip_v * 1.02], [0, rad[1] * tip_v * 1.02], color="#888888", lw=0.9, ls=":")
    a.text(rad[0] * tip_v * 0.75 + 1.0, rad[1] * tip_v * 0.75, "radial line\nthrough the pin", fontsize=8, color="#666666")
    cf_dir = (cg_uv - hub) / np.linalg.norm(cg_uv - hub)
    _arrow(a, cg_uv, cg_uv + 20 * cf_dir, f"centrifugal force\n{ld['cf_force_n']:.0f} N at the centre of gravity", dx=1.5)
    _arrow(a, (0, 0), (-1.5, -16), "", color=STEEL)
    a.text(6.0, -9.0, f"pin reaction {ld['pin_force_inplane_n']:.0f} N\n(two shear planes)", color=STEEL, fontsize=9, va="center")
    _arrow(a, (-11.0, -lever), (-1.8, -lever), "", color=INNER)
    a.text(-11.5, -lever, f"stop reaction {ld['stop_force_n']:.1f} N\non the tail, lever {lever:.0f} mm", color=INNER, fontsize=9,
           ha="right", va="center")
    a.annotate("", xy=(9, 9), xytext=(-9, 9), arrowprops=dict(arrowstyle="-|>", color=OUTER, lw=1.4, connectionstyle="arc3,rad=-0.6"))
    a.text(21.0, 3.0, f"seating moment {ld['seating_moment_nmm']:.0f} N·mm\n(backward, onto the stop)", color=OUTER, fontsize=9, ha="left")
    a.text(-fr["to_le_mm"] - 1, R * 0.55 + 6, "leading\nedge", fontsize=8, ha="right")
    a.text(fr["to_te_mm"] + 1, R * 0.55 + 6, "trailing\nedge", fontsize=8)
    a.text(cg_uv[0] - 1.2, cg_uv[1], "CG", fontsize=8, ha="right", va="center")
    a.set_aspect("equal")
    a.set_xlim(-42, 46)
    a.set_ylim(-R - 9, tip_v + 4)
    a.set_xlabel("u [mm] (chord, toward the trailing edge)")
    a.set_ylabel("v [mm] (span, outboard)")
    a.set_title(f"Outer blade as a free body, hinge plane, {ld['rpm']:.0f} RPM reference case\n"
                "+θ (forward fold) is counter-clockwise here; centrifugal load only", fontsize=10)
    # pin section: the double-shear path
    T, tg, ck, gap, dp = s["thickness_mm"], s["tongue_mm"], s["cheek_mm"], s["axial_gap_mm"], s["pin_diameter_mm"]
    for w0 in (-0.5 * T, 0.5 * T - ck):
        b.add_patch(Rectangle((-14, w0), 14 + 6, ck, fc=INNER, ec="none", alpha=0.6))
    b.add_patch(Rectangle((-6, -0.5 * tg), 6 + 16, tg, fc=OUTER, ec="none", alpha=0.6))
    b.add_patch(Rectangle((-0.5 * dp, -0.5 * T - 1.6), dp, T + 3.2, fc=STEEL, ec="none"))
    F = ld["pin_force_inplane_n"]
    _arrow(b, (9, 0), (15.5, 0), f"F = {F:.0f} N\n(tongue)", color=OUTER, dx=0.4)
    for w in (-0.5 * T + 0.5 * ck, 0.5 * T - 0.5 * ck):
        _arrow(b, (-8, w), (-13.5, w), "F/2", color=INNER, dx=-0.4, ha="right")
    for w in (-0.5 * tg - 0.5 * gap, 0.5 * tg + 0.5 * gap):
        b.plot([-0.5 * dp - 0.8, 0.5 * dp + 0.8], [w, w], color="k", lw=1.0, ls="--")
    b.text(0.5 * dp + 1.0, 0.5 * tg + 0.5 * gap + 0.45, "shear planes", fontsize=8)
    b.text(-17.5, -0.5 * T - 2.6, f"cheeks 2 × {ck:.1f} mm, tongue {tg:.1f} mm, gaps 2 × {gap:.2f} mm,\n"
           f"pin Ø{dp:.0f} in Ø{dp + s['hole_clearance_mm']:.1f} holes", fontsize=8)
    b.set_aspect("equal")
    b.set_xlim(-18, 22)
    b.set_ylim(-7.5, 6.5)
    b.set_xlabel("v [mm] (span, outboard)")
    b.set_ylabel("w [mm] (pin axis)")
    b.set_title("Section through the pin: tongue between two cheeks\n(thrust adds a couple about u, carried by the two cheeks)",
                fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "fbd_outer_blade.png", dpi=130)
    plt.close(fig)


def frontier(js):
    d = clevis.reference_design(ROOT)
    fin = js["finalists"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 5.0))
    R = np.linspace(8.0, 60.0, 300)
    for name, color, label in (("CT1", OUTER, "forward fold, leading edge"), ("CB-R24", INNER, "backward fold, trailing edge")):
        dist = fin[name]["law"]["edge_distance_mm"]
        a.plot(R, [clevis.travel_law(dist, r) for r in R], color=color, label=f"law, {label} {dist:.1f} mm from the pin")
    for name, v in fin.items():
        if v.get("sweep") and v["spec"]["hinge_radius_mm"] == 99.0 and v["spec"]["axis"] == "chord_normal":
            wall = v["spec"]["lap_radius_mm"] + v["spec"]["radial_gap_mm"]
            a.plot(wall, v["sweep"]["clear_to_deg"], "o", color=OUTER if v["spec"]["fold"] > 0 else INNER)
            a.annotate(name, (wall, v["sweep"]["clear_to_deg"]), textcoords="offset points", xytext=(5, 4), fontsize=8)
    chord = fin["CT1"]["law"]["chord_mm"]
    a.axvline(0.75 * chord, color="#888888", ls=":", lw=1.0)
    a.text(0.75 * chord + 0.5, 6, "lap disc = 1.5 chords", fontsize=8, color="#666666", rotation=90, va="bottom")
    for y in (100.0, 140.0):
        a.axhline(y, color="#bbbbbb", lw=0.8)
    a.text(59.5, 141.5, "140° working target", fontsize=8, ha="right", color="#666666")
    a.set_xlabel("wall radius R [mm]")
    a.set_ylabel("free fold before the full-thickness blades meet [°]")
    a.set_title("Flush fixed-axis joint at r = 99 mm: travel = 180° − 2·asin(d/R)\n(dots: solid sweeps)", fontsize=10)
    a.legend(fontsize=8, loc="lower right")
    a.set_ylim(0, 180)
    # centrifugal moment against the pin position
    xs = np.linspace(1.0, 7.0, 25)
    mom = [clevis.study_row(d, clevis.with_spec(clevis.ClevisSpec(), pin_x_mm=float(x)))["cf_about_axis_nmm"] for x in xs]
    b.plot(xs, mom, color=LOAD)
    b.axhline(0.0, color="#888888", lw=0.8)
    b.fill_between(xs, 0, np.minimum(mom, 0), color=OUTER, alpha=0.15)
    b.fill_between(xs, 0, np.maximum(mom, 0), color=INNER, alpha=0.15)
    b.text(6.9, min(mom) * 0.55, "turns the blade backward:\nseats a forward-folding joint", fontsize=8, ha="right", color=OUTER)
    b.text(1.1, max(mom) * 0.55, "turns the blade forward:\nseats a backward-folding joint", fontsize=8, color=INNER)
    zero = float(np.interp(0.0, mom[::-1], xs[::-1]))
    b.axvline(zero, color="#888888", ls=":", lw=1.0)
    b.text(zero + 0.05, max(mom) * 0.9, f"sign change at {zero:.2f} mm", fontsize=8)
    b.plot([4.5], [np.interp(4.5, xs, mom)], "o", color=OUTER)
    b.annotate("CT1", (4.5, np.interp(4.5, xs, mom)), textcoords="offset points", xytext=(6, -10), fontsize=8)
    b.set_xlabel("pin position aft of the quarter chord [mm]")
    b.set_ylabel("centrifugal moment about the pin axis, +θ sense [N·mm]")
    b.set_title("Centrifugal moment on the outer blade (strip model), 6000 RPM reference case", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "travel_and_seating.png", dpi=130)
    plt.close(fig)
    return zero, float((mom[-1] - mom[0]) / (xs[-1] - xs[0]))


def sweeps(js):
    sel = js["selected"]
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    rows = np.array(sel["sweep_rows"], dtype=float)
    ax.semilogy(rows[:, 0], np.maximum(rows[:, 1], 1e-3), color=INNER, label="inner blade (1° steps)")
    rot = np.array(sel["rotor_sweep"]["rows"], dtype=float)
    for k, name in enumerate(sel["rotor_sweep"]["names"][1:], start=2):
        ax.semilogy(rot[:, 0], np.maximum(rot[:, k], 1e-3), "s--", ms=3, label=name + " (5° steps)")
    ax.axvline(sel["sweep"]["clear_to_deg"], color=OUTER, ls=":")
    ax.text(sel["sweep"]["clear_to_deg"] - 1, 3e-1, f"clear to {sel['sweep']['clear_to_deg']:.2f}°", color=OUTER, ha="right", fontsize=9)
    ax.axvline(0.0, color="#888888", lw=0.8)
    ax.text(-2.6, 30.0, "stop\nengaged", fontsize=8, ha="center")
    ax.set_xlabel("fold angle θ [°] (+ forward)")
    ax.set_ylabel("overlap volume of the outer blade [mm³] (floor 0.001)")
    ax.set_title("CT1, full blade: solid interference through the fold (no failed pose)", fontsize=10)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "fold_sweep.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    js = json.loads((OUT / "clevis_study.json").read_text(encoding="utf-8"))
    free_body(js)
    zero, slope = frontier(js)
    print(f"centrifugal moment changes sign at pin x = {zero:.3f} mm; slope {slope:.1f} N·mm per mm")
    sweeps(js)
    print("saved figures in", OUT)
