"""Section drawing of the print (material) frames the contact model uses, read from each fe_geometry.json.

    ./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/tools/print_frames_figure.py

Section through the pin, looking outboard along the span (v points into the page): chord (u) to the right, pin axis
(w) up. The
hatching of each body shows its printed layers: the lines are the layer planes, the arrow is the bed normal (the
stacking direction) that ``clevis.print_layer_axes`` gives for that body. A schematic, not to the knuckle's outline.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

here = Path(__file__).resolve().parents[1]
COL = {"clevis": "#4c78a8", "tongue": "#e45756", "pin": "#555555"}
TR = {"clevis": "çatal (yanaklar)", "tongue": "dil", "pin": "basılı pim"}
AX = {0: "u", 1: "v", 2: "w"}


def layers(ax, x0, x1, z0, z1, axis, color, zorder):
    """Layer planes of a body in the u-w section: stacked along u -> lines parallel to w; along w -> parallel to u."""
    step = 0.4
    if axis == 0:
        x = x0 + step
        while x < x1:
            ax.plot([x, x], [z0, z1], color=color, lw=0.5, zorder=zorder)
            x += step
    elif axis == 2:
        z = z0 + step
        while z < z1:
            ax.plot([x0, x1], [z, z], color=color, lw=0.5, zorder=zorder)
            z += step


def draw(ax, name):
    geo = json.loads((here / f"fe_{name.lower()}" / "fe_geometry.json").read_text(encoding="utf-8"))
    pr, t, c, T, dp = geo["print"], geo["tongue_mm"], geo["cheek_mm"], geo["thickness_mm"], geo["printed_pin_diameters_mm"]
    dmid = sorted(dp)[len(dp) // 2]
    half = 9.0
    boxes = [("clevis", -half, half, 0.5 * T - c, 0.5 * T), ("clevis", -half, half, -0.5 * T, -0.5 * T + c),
             ("tongue", -half - 3.0, half - 2.0, -0.5 * t, 0.5 * t), ("pin", -0.5 * dmid, 0.5 * dmid, -0.5 * T - 1.5, 0.5 * T + 2.5)]
    for body, x0, x1, z0, z1 in boxes:
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc="white", ec=COL[body], lw=1.4, zorder=3 if body == "pin" else 2))
        layers(ax, x0, x1, z0, z1, pr[body]["axis"], COL[body], 3.5 if body == "pin" else 2.5)
    # bed normal of each body, drawn beside it
    spots = {"clevis": (half + 2.0, 0.5 * T - 0.5 * c), "tongue": (-half - 6.5, 0.0), "pin": (0.5 * dmid + 1.2, 0.5 * T + 1.6)}
    for body, (x, z) in spots.items():
        n = pr[body]["bed_normal_hinge"]
        ax.annotate("", xy=(x + 3.0 * n[0], z + 3.0 * n[2]), xytext=(x, z), arrowprops=dict(arrowstyle="->", color=COL[body], lw=1.6))
        left = body == "tongue"                               # the tongue's label goes left of its arrow, clear of the section
        ax.text(x - 0.6 if left else x + (3.4 if n[0] else 0.4), z + (0.0 if left else 3.3 if n[2] else -1.3),
                f"{TR[body]}\ntabla normali {AX[pr[body]['axis']]}", color=COL[body], fontsize=8, va="center", ha="right" if left else "left")
    ax.annotate("", xy=(-half - 6.0, -0.5 * T - 4.0), xytext=(-half - 10.0, -0.5 * T - 4.0), arrowprops=dict(arrowstyle="->", color="k"))
    ax.annotate("", xy=(-half - 10.0, -0.5 * T), xytext=(-half - 10.0, -0.5 * T - 4.0), arrowprops=dict(arrowstyle="->", color="k"))
    ax.text(-half - 5.6, -0.5 * T - 4.0, "u (veter, firar kenarına)", fontsize=8, va="center")
    ax.text(-half - 10.0, -0.5 * T + 0.4, "w (pim ekseni)", fontsize=8, ha="center")
    ax.plot([-half - 10.0], [-0.5 * T - 4.0], marker="o", ms=7, mfc="white", mec="k")
    ax.plot([-half - 10.0], [-0.5 * T - 4.0], marker="x", ms=4, color="k")        # u x v = w: v into the page
    ax.text(-half - 10.6, -0.5 * T - 5.6, "v (açıklık, sayfanın içine: kökten uca bakış)", fontsize=8)
    ax.set_title(f"{name} ({'yüzeye uyumlu' if geo.get('skin') == 'blended' else 'plakalı'}): katman yığılma ekseni — çatal "
                 f"{AX[pr['clevis']['axis']]}, dil {AX[pr['tongue']['axis']]}, pim {AX[pr['pin']['axis']]}", fontsize=9)
    ax.set_aspect("equal")
    ax.set_xlim(-half - 16.0, half + 14.0)
    ax.set_ylim(-0.5 * T - 7.5, 0.5 * T + 5.5)
    ax.axis("off")


fig, axes = plt.subplots(2, 1, figsize=(9.0, 8.4))
for ax, name in zip(axes, ("CT4", "CT1")):
    draw(ax, name)
fig.suptitle("Baskı (malzeme) eksenleri: pim ekseninden kesit, açıklık boyunca bakış. Çizgiler katman düzlemleri, oklar tabla normali.\n"
             "Şematik; fe_geometry.json içindeki 'print' kaydından çizilir (clevis.print_layer_axes).", fontsize=9)
fig.tight_layout(rect=(0, 0, 1, 0.94))
out = here / "print_frames.png"
fig.savefig(out, dpi=150, facecolor="white")
print(out)
