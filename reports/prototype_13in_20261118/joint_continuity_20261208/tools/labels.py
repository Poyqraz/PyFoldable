"""What is what in the deployed joint: plan cuts of the baseline and of a revision with the load-carrying and the aerodynamic features named.

    ./venv/bin/python reports/prototype_13in_20261118/joint_continuity_20261208/tools/labels.py C1 S2

Three cuts normal to the pin axis for each key: the tongue's mid-plane, the upper cheek's layer and the lower cheek's layer. The figure
is private in both of its forms (axes in wall radii and in millimetres): a plan drawn to scale shows the pin hole, the pad and the fill's
arm, whose sizes are public, and any of them gives the unit back. Nothing is written into the record's folder. A drawing of nominal CAD,
not a flow result.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jc  # noqa: E402
from pyfoldable.prototype import cad, clevis  # noqa: E402

STUBS = (30.0, 40.0)
COLOURS = {"inner": "#2b2b2b", "outer": "#c7701a"}


def cuts(key):
    b3d = cad._b3d()
    c = jc.context(key)
    s = c["spec"]
    joint = clevis.build(c["d"], s, stub_mm=STUBS)
    back = joint["meta"]["location"].inverse()
    slot = 0.5 * s.tongue_mm + s.axial_gap_mm
    out = {}
    for name, w in (("tongue's mid-plane", 0.0), ("upper cheek's layer (+w, suction side)", slot + 0.4), ("lower cheek's layer (-w, pressure side)", -(slot + 0.4))):
        lines = []
        for body in ("inner", "outer"):
            sec = (back * b3d.Compound(clevis._w(joint[body]))).intersect(b3d.Plane(origin=(0, 0, w), z_dir=(0, 0, 1)))
            for e in ([] if sec is None else sec.edges()):
                lines.append((body, np.array([[q.X, q.Y] for q in (e.position_at(t) for t in np.linspace(0.0, 1.0, 40))])))
        out[name] = lines
    return joint, out


def notes(joint):
    """(text, polar angle deg, radius in wall radii, text place as a fraction of the axes) of the named features, from the joint's own fields."""
    s, m = joint["spec"], joint["meta"]
    Rw, Rt, dl, f = s.wall_radius_mm, s.lap_radius_mm, s.tail_half_angle_deg, s.fold
    tail_r = (Rt + 0.5 * s.tail_reach_mm) / Rw
    rows = [("stop tail (structural:\ncarries the deployed stop)", 270.0, tail_r, (0.50, 0.02)),
            ("bearing face of the deployed stop\n(tail flank on the pocket's end wall)", 270.0 - f * dl, (Rt + 0.6 * s.tail_reach_mm) / Rw, (0.01, 0.10)),
            ("clearance pocket: the tail's path\nwhen folding (empty when deployed)", 270.0 + f * (dl + 0.35 * m["design_travel_deg"]), tail_r, (0.62, 0.22))]
    stop = m.get("fold_stop")
    if stop:
        lo, _ = stop["sector_deg"]
        rows += [("folded-stop pad (on the outer blade's\nshoulder, in the bite)", lo + 2.0, 1.0 + (stop["pad_from_wall_mm"] + 0.5 * stop["pad_mm"]) / Rw, (0.01, 0.93)),
                 ("folded-stop facet (on the inner\nblade's nose; meets the pad at the stop)", lo + 2.0 - f * stop["stop_deg"], 1.0 + (stop["pad_from_wall_mm"] + 0.5 * stop["pad_mm"]) / Rw, (0.01, 0.36))]
    return rows


def main(keys):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    built = {k: cuts(k) for k in keys}
    for scale, folder, unit in ((None, jc.PRIVATE, "wall radii"), (1.0, jc.PRIVATE, "mm")):
        fig, axes = plt.subplots(len(keys), 3, figsize=(21, 7.6 * len(keys)), squeeze=False)
        for row, key in zip(axes, keys):
            joint, layers = built[key]
            Rw = joint["spec"].wall_radius_mm
            k = 1.0 / Rw if scale is None else 1.0
            fill = joint["meta"].get("fill") or {}
            for ax, (name, lines) in zip(row, layers.items()):
                seen = set()
                for body, p in lines:
                    ax.plot(k * p[:, 0], k * p[:, 1], color=COLOURS[body], lw=1.1, label=None if body in seen else f"{body} blade")
                    seen.add(body)
                t = np.linspace(0.0, 2.0 * math.pi, 361)
                ax.plot(k * Rw * np.cos(t), k * Rw * np.sin(t), "k--", lw=0.5, label="wall circle")
                ax.plot([0.0], [0.0], "k+", ms=9)
                if name.startswith("tongue"):
                    for text, psi, r, place in notes(joint):
                        x, y = r * math.cos(math.radians(psi)), r * math.sin(math.radians(psi))
                        ax.annotate(text, (k * Rw * x, k * Rw * y), xytext=place, textcoords="axes fraction", fontsize=8, arrowprops={"arrowstyle": "->", "lw": 0.7},
                                    bbox={"boxstyle": "round", "fc": "white", "ec": "0.6", "lw": 0.5})
                ax.set_aspect("equal")
                ax.grid(alpha=0.25)
                ax.set_xlim(-1.75 * k * Rw, 1.35 * k * Rw)
                ax.set_ylim(-1.6 * k * Rw, 1.45 * k * Rw)
                ax.set_xlabel(f"u, toward the trailing edge [{unit}]")
                ax.set_ylabel(f"v, outboard [{unit}]")
                ax.set_title(f"{key}: cut in the {name}" + (f"\ncheek fill {fill.get('cheek_fill_mm', 0):g} mm, tongue fill {fill.get('tongue_fill_mm', 0):g} mm" if fill else "\nas issued (no fill)"),
                             fontsize=9)
                ax.legend(fontsize=7, loc="lower right")
        fig.suptitle("Deployed joint, plan cuts normal to the pin axis. Leading edge (fold side) at -u. The skins are the inner blade's cheeks over and under the "
                     "tongue's slot and the outer blade's own surface outboard of the wall circle. Nominal CAD: not a print, not a flow result", fontsize=9)
        fig.tight_layout()
        folder.mkdir(parents=True, exist_ok=True)
        fig.savefig(folder / ("fig_labels.png" if scale is None else "fig_labels_mm.png"), dpi=110)
        plt.close(fig)


if __name__ == "__main__":
    main(sys.argv[1:] or ["C1", "S2"])
