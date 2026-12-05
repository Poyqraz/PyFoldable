"""Figures of the surface-and-strength record, drawn from its JSON files and the section functions (no solids).

    ./venv/bin/python reports/prototype_13in_20261118/clevis_surface_strength_20261127/tools/figures.py <candidate>
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from pyfoldable.prototype import clevis  # noqa: E402

OUT = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import study  # noqa: E402

REF, NEW, GREY = "#3d6fa5", "#c8553d", "#888888"


def sections(name):
    """Reference and thickened sections in the hinge frame at five span stations, the scale and the deviation."""
    d = clevis.reference_design(ROOT)
    spec = study.spec_of(name)
    fr = clevis.frame(d, spec)
    scale_of, pts = clevis.zone_scale(d, spec, fr)
    rep = clevis.surface_report(d, spec)
    stations = [pts[1][0], 0.0, pts[3][0], pts[4][0], pts[4][0] + 0.5 * spec.zone_out_mm]
    fig = plt.figure(figsize=(13.0, 8.2))
    gs = fig.add_gridspec(3, 2, height_ratios=[1.0, 1.0, 1.0], width_ratios=[1.35, 1.0])
    slot, T = 0.5 * spec.tongue_mm + spec.axial_gap_mm, spec.thickness_mm
    for k, v in enumerate(stations[:3]):
        ax = fig.add_subplot(gs[k, 0])
        r = spec.hinge_radius_mm + v
        for sc, col, lab in ((1.0, REF, "reference section"), (scale_of(r), NEW, f"thickened ×{scale_of(r):.2f}")):
            s = clevis.scaled_section(d, r, None, sc) - fr["P"]
            ax.plot(s @ fr["e1"], s @ fr["n"], color=col, lw=1.4, label=lab)
        ax.axhspan(-slot, slot, color=GREY, alpha=0.18, lw=0)
        ax.axhline(0.5 * T, color=GREY, lw=0.6, ls=":")
        ax.axhline(-0.5 * T, color=GREY, lw=0.6, ls=":")
        ax.plot([0], [0], "k+", ms=9)
        ax.set_aspect("equal")
        ax.set_xlim(-16, 21)
        ax.set_ylim(-5.2, 5.2)
        ax.set_ylabel("w [mm]")
        ax.set_title(f"v = {v:+.1f} mm from the hinge radius (r = {r:.1f} mm); grey band: the slot; dotted: the knuckle faces", fontsize=9)
        ax.legend(fontsize=8, loc="upper right")
    ax.set_xlabel("u [mm] (chord, toward the trailing edge); + is the pin axis")
    a = fig.add_subplot(gs[0, 1])
    vs = np.array([row["v_mm"] for row in rep["sections"]])
    a.plot(vs, [row["scale"] for row in rep["sections"]], color=NEW)
    a.plot([p[0] for p in pts], [p[1] for p in pts], "o", color=NEW, ms=4)
    a.axvspan(-spec.wall_radius_mm, spec.wall_radius_mm, color=GREY, alpha=0.12, lw=0)
    a.set_ylabel("thickness scale")
    a.set_title("Along the span: scale, deviation and thickness ratio (band: the lap disc)", fontsize=9)
    b = fig.add_subplot(gs[1, 1], sharex=a)
    b.plot(vs, [row["deviation_each_side_mm"] for row in rep["sections"]], color=NEW)
    b.axvspan(-spec.wall_radius_mm, spec.wall_radius_mm, color=GREY, alpha=0.12, lw=0)
    b.set_ylabel("deviation from the\nreference, each side [mm]")
    c = fig.add_subplot(gs[2, 1], sharex=a)
    c.plot(vs, [100.0 * row["thickness_ratio"] for row in rep["sections"]], color=NEW)
    c.axhline(12.0, color=REF, lw=0.9, ls="--")
    c.axvspan(-spec.wall_radius_mm, spec.wall_radius_mm, color=GREY, alpha=0.12, lw=0)
    c.set_ylabel("thickness ratio [%]")
    c.set_xlabel("v [mm] from the hinge radius (outboard +)")
    fig.suptitle(f"{name}: the blade section around the joint against the reference blade "
                 f"(max deviation {rep['smooth_deviation_mm']:.2f} mm each side over {rep['affected_span_mm']:.0f} mm of span)", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "section_overlay.png", dpi=130)
    plt.close(fig)


def candidates(name):
    js = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))["candidates"]
    ok = {k: v for k, v in js.items() if not v["reason"]}
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(15.5, 5.0))
    for k, v in ok.items():
        col = NEW if v["spec"]["skin"] == "blended" else REF
        mark = dict(marker="*", ms=15) if k == name else dict(marker="o", ms=6)
        rows = {r["key"]: r["stress_mpa"] for r in v["strength_6000"]}
        a.plot(v["sweep"]["clear_to_deg"], v["seating"]["lever_mm"], color=col, ls="", **mark)
        a.annotate(k, (v["sweep"]["clear_to_deg"], v["seating"]["lever_mm"]), textcoords="offset points", xytext=(4, 3), fontsize=7)
        b.plot(max(v["surface"]["abrupt_step_mm"], v["surface"]["smooth_deviation_mm"]), rows["bearing_tongue"], color=col, ls="", **mark)
        b.annotate(k, (max(v["surface"]["abrupt_step_mm"], v["surface"]["smooth_deviation_mm"]), rows["bearing_tongue"]),
                   textcoords="offset points", xytext=(4, 3), fontsize=7)
        c.plot(v["loads_6000"]["outer_mass_g"], v["lowest_hand_row"]["rpm"], color=col, ls="", **mark)
        c.annotate(k, (v["loads_6000"]["outer_mass_g"], v["lowest_hand_row"]["rpm"]), textcoords="offset points", xytext=(4, 3), fontsize=7)
    for mu, r in ((0.3, 2.0), (0.3, 2.5)):
        a.axhline(mu * r, color=GREY, lw=0.8, ls=":")
        a.text(a.get_xlim()[0] + 0.3, mu * r + 0.02, f"friction lever μ·r, μ = {mu}, Ø{2 * r:.0f} pin", fontsize=7, color=GREY)
    a.set_xlabel("free fold on the solids [°]")
    a.set_ylabel("seating lever e = M / P [mm]")
    a.set_title("Travel against seating (red: blended skin, blue: plates)", fontsize=10)
    b.set_xlabel("surface departure from the reference at the knuckle [mm]\n(plates: abrupt step; blended: smooth deviation)")
    b.set_ylabel("tongue bearing at the 6000 RPM reference case [MPa]")
    b.set_title("Surface against bearing stress", fontsize=10)
    c.set_xlabel("outer blade mass [g]")
    c.set_ylabel("lowest hand screening estimate [RPM]")
    c.set_title("Mass against the lowest hand row (not limits)", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "candidates.png", dpi=130)
    plt.close(fig)


def aero():
    path = OUT / "aero_zone.json"
    if not path.exists():
        return
    js = json.loads(path.read_text(encoding="utf-8"))
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.0, 4.6))
    for sec in js["sections"]:
        for pol in sec["polars"]:
            if pol.get("reynolds") != 90e3 or "points" not in pol:
                continue
            pts = [p for p in pol["points"] if p["usable"]]
            a.plot([p["cd"] for p in pts], [p["cl"] for p in pts], "o-", ms=3, label=f"t/c {100 * sec['thickness_ratio']:.1f} % (×{sec['scale']:.2f})")
    a.set_xlabel("cd")
    a.set_ylabel("cl")
    a.set_title(f"Section polars at Re 90 000, M {js['mach']} (XFOIL, attached flow only)", fontsize=10)
    a.legend(fontsize=8)
    for re, col in ((60e3, "#9aa5b1"), (90e3, NEW), (115e3, REF)):
        xs, ys = [], []
        for sec in js["sections"]:
            pol = next((p for p in sec["polars"] if p.get("reynolds") == re and "points" in p), None)
            pt = None if pol is None else next((p for p in pol["points"] if p["alpha_deg"] == 4.0 and p["usable"]), None)
            if pt:
                xs.append(100 * sec["thickness_ratio"])
                ys.append(pt["cd"])
        b.plot(xs, ys, "o-", color=col, label=f"Re {re:.0f}")
    b.set_xlabel("section thickness ratio [%]")
    b.set_ylabel("cd at α = 4°")
    b.set_title("Profile drag against thickness (missing points: not converged)", fontsize=10)
    b.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "aero_zone.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    sections(sys.argv[1])
    candidates(sys.argv[1])
    aero()
    print("saved figures in", OUT)
