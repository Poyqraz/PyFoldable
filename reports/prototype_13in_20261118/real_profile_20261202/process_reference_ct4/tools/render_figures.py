"""Figures of the CT4 process reference: matplotlib renderings of the G-code inside the delivered projects.
They are NOT slicer screenshots. Run after inspect_toolpaths.py:  ./venv/bin/python -I <package>/tools/render_figures.py
Writes fig_*.jpg (each <= 400 kB) beside the projects.
"""
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402
from matplotlib.patches import Circle, Patch  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))   # python -I does not add the script directory
import inspect_01a  # noqa: E402
import inspect_01b as b  # noqa: E402
import pr_common as pc  # noqa: E402

cc = pc.cc
ORDER = ["Sparse infill", "Internal solid infill", "Inner wall", "Outer wall", "Gap infill", "Top surface", "Bottom surface",
         "Brim", "Support", "Support transition", "Support interface", "Overhang wall", "Floating vertical shell", "Bridge"]
NOTE = "Rendering of the Bambu Studio 02.09.02.62 G-code inside the delivered project (matplotlib), not a slicer screenshot. Slicing statement only: nothing printed."
INS = json.loads((pc.PKG / "toolpath_inspection.json").read_text())


def boxes(ax, a0, a1, top, half, names, k, height=0.2):
    """Beads seen from the side: horizontal extent of the segment +/- half width, one layer high."""
    for name in ORDER:
        m = k & (names == name)
        if m.any():
            lo, hi = np.minimum(a0[m], a1[m]) - half[m], np.maximum(a0[m], a1[m]) + half[m]
            q = np.stack([np.c_[lo, top[m] - height], np.c_[hi, top[m] - height], np.c_[hi, top[m]], np.c_[lo, top[m]]], axis=1)
            ax.add_collection(PolyCollection(q, facecolors=cc.COLORS[name], edgecolors="none"))


def beads(ax, p0, p1, width, names, k):
    """Beads seen from above: rectangles of the real line width along each segment."""
    for name in ORDER:
        m = k & (names == name)
        if m.any():
            d = p1[m] - p0[m]
            n = np.c_[-d[:, 1], d[:, 0]] / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None] * (width[m] / 2)[:, None]
            ax.add_collection(PolyCollection(np.stack([p0[m] + n, p1[m] + n, p1[m] - n, p0[m] - n], axis=1),
                                             facecolors=cc.COLORS[name], edgecolors="none"))


def fmt(ax, xlim, ylim, xl, yl, title):
    ax.set_xlim(xlim); ax.set_ylim(ylim); ax.set_aspect("equal")
    ax.set_xlabel(xl, fontsize=7); ax.set_ylabel(yl, fontsize=7); ax.set_title(title, fontsize=8); ax.tick_params(labelsize=6)


def save(fig, name, used, extra=()):
    hs = [Patch(color=cc.COLORS[n], label=n) for n in ORDER if n in used] + list(extra)
    fig.legend(handles=hs, loc="lower center", ncol=min(8, len(hs)), fontsize=7, frameon=False)
    fig.text(0.5, 0.995, NOTE, ha="center", va="top", fontsize=7, color="#444444")
    fig.tight_layout(rect=(0, 0.05, 1, 0.975))
    path = pc.PKG / name
    for q in (88, 80, 70, 60, 50):
        fig.savefig(path, dpi=115, pil_kwargs={"quality": q})
        if path.stat().st_size <= 400_000:
            break
    plt.close(fig)
    print(name, path.stat().st_size)


def elevation(ax, s, role, vlim, ulim, wsel, title):
    """Looking along the pin axis: horizontal v (span), vertical u (chord) = print Z - z_pin; bed at the bottom."""
    k = (s["role"] == role) & (s["hinge"][:, 2] >= wsel[0]) & (s["hinge"][:, 2] <= wsel[1])
    k &= (np.maximum(s["h0"][:, 1], s["h1"][:, 1]) > vlim[0]) & (np.minimum(s["h0"][:, 1], s["h1"][:, 1]) < vlim[1])
    k &= (s["hinge"][:, 0] > ulim[0] - 0.3) & (s["hinge"][:, 0] < ulim[1] + 0.3)
    boxes(ax, s["h0"][:, 1], s["h1"][:, 1], s["hinge"][:, 0] + 0.1, s["width"] / 2, s["fname"], k)
    ax.axhline(-b.Z_PIN[role], color="k", lw=0.8)
    fmt(ax, vlim, ulim, "v, span outboard [mm]", "u, chord = print Z - z_pin [mm]", title)
    return set(np.unique(s["fname"][k]))


def plan(ax, s, role, L, vlim, wlim, title, outline=True):
    """One layer from above: horizontal v (span), vertical w (pin axis); issued mesh section in black."""
    k = (s["role"] == role) & (s["layer"] == L)
    beads(ax, s["h0"][:, [1, 2]], s["h1"][:, [1, 2]], s["width"], s["fname"], k)
    if outline:
        sec = cc.section(cc.mesh_hinge(role), 0, s["zl"][L] - 0.1 - b.Z_PIN[role])
        ax.add_collection(LineCollection(sec[:, :, [1, 2]], colors="k", linewidths=0.5))
    fmt(ax, vlim, wlim, "v, span outboard [mm]", "w, pin axis [mm]", f"{title}, print z = {s['zl'][L]:.1f} mm")
    return set(np.unique(s["fname"][k]))


def across(ax, s, role, vsel, wlim, zlim, title):
    """Cut looking along the span: horizontal w (pin axis), vertical print Z; beads whose span range meets vsel."""
    v0, v1 = np.minimum(s["h0"][:, 1], s["h1"][:, 1]), np.maximum(s["h0"][:, 1], s["h1"][:, 1])
    k = (s["role"] == role) & (v1 > vsel[0]) & (v0 < vsel[1]) & (s["z"] <= zlim[1] + 0.2)
    boxes(ax, s["h0"][:, 2], s["h1"][:, 2], s["z"], s["width"] / 2, s["fname"], k)
    ax.axhline(0, color="k", lw=0.8)
    fmt(ax, wlim, zlim, "w, pin axis [mm]", "print Z [mm]", title)
    return set(np.unique(s["fname"][k]))


CLS = {"i_running_or_contact_face": "#d4007a", "ii_load_bearing_section": "#0072b2", "iii_free_edge_only": "#555555"}


def marks(ax, body, side, xy):
    for cls, col in CLS.items():
        p = [(r[xy[0]], r[xy[1]] if xy[1] != "wm" else sum(r["w_range"]) / 2) for r in INS["plate_01B"]["D1_omitted_thin_regions"]["intervals"]
             if r["body"] == body and r["class"] == cls and (side is None or r["side"] == side)]
        if p:
            ax.plot(*zip(*p), ls="", marker="o", ms=4.5, mfc="none", mec=col, mew=1.0, zorder=5)


s, ps, _ = pc.load_01b()
L_of = lambda z: int(np.argmin(np.abs(s["zl"] - z)))   # noqa: E731
cls_h = [plt.Line2D([], [], ls="", marker="o", mfc="none", mec=c, label="omitted thin interval, class " + n.split("_")[0]) for n, c in CLS.items()]

# D1 ---------------------------------------------------------------------------------------------------------------
fig, axs = plt.subplots(2, 2, figsize=(13, 8.6))
used = elevation(axs[0, 0], s, "clevis", (-40, 20), (-1, 21), (0, 9), "D1 clevis, +w half seen along the pin axis; circles = mesh intervals < 0.4 mm not covered")
marks(axs[0, 0], "clevis", "+w", ("v", "u"))
used |= elevation(axs[0, 1], s, "clevis", (-40, 20), (-1, 21), (-9, 0), "D1 clevis, -w half")
marks(axs[0, 1], "clevis", "-w", ("v", "u"))
used |= plan(axs[1, 0], s, "clevis", L_of(20.6), (-23, -1), (-4.4, 4.2), "D1 clevis layer, +w cheek knife edge near the slot root (black = issued mesh)")
for r in INS["plate_01B"]["D1_omitted_thin_regions"]["intervals"]:
    if r["body"] == "clevis" and abs(r["print_z_mm"] - 20.6) < 0.01:
        axs[1, 0].plot([r["v"]] * 2, r["w_range"], color=CLS[r["class"]], lw=2.5, zorder=6)
used |= elevation(axs[1, 1], s, "tongue", (12, 36), (-12.5, 16), (-9, 9), "D1 tongue blade root (all omitted intervals of the tongue are here)")
marks(axs[1, 1], "tongue", None, ("v", "u"))
save(fig, "fig_D1_omitted_thin_regions.jpg", used, cls_h)

# D2 ---------------------------------------------------------------------------------------------------------------
fig, axs = plt.subplots(1, 3, figsize=(13, 5.2))
used = set()
for ax, (role, wsel, lab) in zip(axs, (("clevis", (b.FACE, 4.5), "clevis cheek +w"), ("clevis", (-4.5, -b.FACE), "clevis cheek -w"),
                                       ("tongue", (-1.3, 1.3), "tongue"))):
    used |= elevation(ax, s, role, (-4.2, 4.2), (-0.6, 4.4), wsel, f"D2 pin-hole roof, {lab} (circle = CAD hole 5.2)")
    ax.add_patch(Circle((0, 0), b.HOLE_R, fill=False, ec="k", lw=0.8))
save(fig, "fig_D2_pin_hole_roofs.jpg", used)

# D3 ---------------------------------------------------------------------------------------------------------------
fig, axs = plt.subplots(1, 3, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1.5, 0.8, 1.1]})
used = elevation(axs[0], s, "tongue", (-24.5, -5), (-12.4, -1.5), (-9, 9), "D3 tongue stop tail and knuckle underside, seen along the pin axis")
for r in b.BAND:
    axs[0].plot(*(r * b.E_FL)[::-1], marker="x", color="k", ms=6)
axs[0].plot([b.TAB * b.E_FL[1], b.BAND[1] * b.E_FL[1]], [b.TAB * b.E_FL[0], b.BAND[1] * b.E_FL[0]], color="k", lw=0.7, ls="--")
axs[0].annotate("bearing band r 18.8 to 20.5\n(CAD flank, polar 248 deg)", (b.BAND[0] * b.E_FL[1], b.BAND[0] * b.E_FL[0]), (-16.5, -3.2),
                fontsize=6.5, arrowprops={"arrowstyle": "-", "lw": 0.5})
used |= across(axs[1], s, "tongue", (b.BAND[1] * b.E_FL[1], b.BAND[0] * b.E_FL[1]), (-3.2, 3.2), (0, 7.2),
               "D3 cut along the span through\nthe bearing band (v -19.0 to -17.4)")
k = (s["role"] == "tongue") & np.isin(s["layer"], [L_of(4.0), L_of(4.2), L_of(4.4), L_of(4.8)]) & \
    (np.isin(s["fname"], pc.SUPPORT) | (s["layer"] == L_of(4.8)))
beads(axs[2], s["h0"][:, [1, 2]], s["h1"][:, [1, 2]], s["width"], s["fname"], k)
fmt(axs[2], (-23, -15.5), (-3, 3), "v, span outboard [mm]", "w, pin axis [mm]", "D3 from above: support z 4.0 to 4.4 and the\nfirst tail layer (z 4.8) drawn over it")
for r in b.BAND:
    axs[2].axvline(r * b.E_FL[1], color="k", lw=0.6, ls="--")
used |= set(np.unique(s["fname"][k]))
save(fig, "fig_D3_stop_flank.jpg", used)

# D4 ---------------------------------------------------------------------------------------------------------------
fig, axs = plt.subplots(2, 2, figsize=(13, 7.6), gridspec_kw={"width_ratios": [2.2, 1]})
used = elevation(axs[0, 0], s, "clevis", (-12, 20), (-12.5, -7.5), (b.FACE, 9), "D4 clevis cheek +w lower edge and what is under it (beads with w > 1.45)")
used |= elevation(axs[1, 0], s, "clevis", (-12, 20), (-12.5, -7.5), (-9, -b.FACE), "D4 clevis cheek -w lower edge and what is under it (beads with w < -1.45)")
used |= across(axs[0, 1], s, "clevis", (6.0, 9.0), (-4.6, 4.6), (0, 6), "D4 cut along the span, v 6 to 9 mm")
used |= across(axs[1, 1], s, "clevis", (-3.0, 0.0), (-4.6, 4.6), (0, 6), "D4 cut along the span, v -3 to 0 mm")
save(fig, "fig_D4_cheek_lower_edges.jpg", used)

# D5 ---------------------------------------------------------------------------------------------------------------
sa, _, objs = inspect_01a.load()
La = lambda z: int(np.argmin(np.abs(sa["zl"] - z)))   # noqa: E731
fig, axs = plt.subplots(2, 4, figsize=(14, 8), gridspec_kw={"width_ratios": [1, 1, 1, 1.35]})
used = set()
names = sorted(n for n in objs if "pim" in n)
for ax, n in zip(axs[0, :3], names):
    o = objs[n]
    sl, k = o["s"], o["mask"]
    c = INS["plate_01A"]["pins"][n]["shank_representative_layer"]["wall_loops_inside_out"]
    cy = np.nanmean((sl["y0"][k & (sa["layer"] == La(5.0))] + sl["y1"][k & (sa["layer"] == La(5.0))]) / 2)
    cx = np.nanmean((sl["x0"][k & (sa["layer"] == La(5.0))] + sl["x1"][k & (sa["layer"] == La(5.0))]) / 2)
    cross = k & ((sl["y0"] - cy) * (sl["y1"] - cy) <= 0) & (sl["y0"] != sl["y1"])
    f = (cy - sl["y0"][cross]) / (sl["y1"][cross] - sl["y0"][cross])
    xc = np.full(len(k), np.nan)
    xc[cross] = sl["x0"][cross] + f * (sl["x1"][cross] - sl["x0"][cross]) - cx
    boxes(ax, xc, xc, sa["z"], sa["width"] / 2, sa["fname"], cross)
    ax.axhline(0, color="k", lw=0.8)
    fmt(ax, (-5, 5), (-0.3, 11.6), "x through the pin axis [mm]", "print Z [mm]", f"D5 pin {n[9:13]}: axial cut")
    used |= set(np.unique(sa["fname"][cross]))
o = objs[names[0]]
for ax, z, lab in ((axs[1, 0], 5.0, "shank"), (axs[1, 1], 10.2, "first layer above the groove\n(black: outer wall of the layer below)"), (axs[1, 2], 11.2, "last layer (tip chamfer)")):
    sl, k = o["s"], o["mask"] & (sa["layer"] == La(z))
    beads(ax, np.c_[sl["x0"], sl["y0"]], np.c_[sl["x1"], sl["y1"]], sa["width"], sa["fname"], k)
    if z == 10.2:
        kb = o["mask"] & (sa["layer"] == La(10.0)) & (sa["fname"] == "Outer wall")
        ax.add_collection(LineCollection(np.stack([np.c_[sl["x0"][kb], sl["y0"][kb]], np.c_[sl["x1"][kb], sl["y1"][kb]]], axis=1), colors="k", linewidths=0.8))
    xm, ym = np.nanmean(sl["x0"][k]), np.nanmean(sl["y0"][k])
    fmt(ax, (xm - 3, xm + 3), (ym - 3, ym + 3), "object x [mm]", "object y [mm]", f"D5 pin {names[0][9:13]}, {lab}, z = {z}")
    used |= set(np.unique(sa["fname"][k]))
o = objs["CT4_klips_1"]
for ax, z in ((axs[0, 3], 0.8), (axs[1, 3], 1.6)):
    sl, k = o["s"], o["mask"] & (sa["layer"] == La(z))
    beads(ax, np.c_[sl["x0"], sl["y0"]], np.c_[sl["x1"], sl["y1"]], sa["width"], sa["fname"], k)
    sec = cc.section(o["tri"], 2, z - 0.1)
    ax.add_collection(LineCollection(sec[:, :, :2], colors="k", linewidths=0.5))
    fmt(ax, (-5, 5), (-3.8, 3.8), "object x [mm]", "object y [mm]", f"D5 clip 1, z = {z} (black = mesh section)")
    used |= set(np.unique(sa["fname"][k]))
save(fig, "fig_D5_plate_01A_pins_and_clip.jpg", used)
