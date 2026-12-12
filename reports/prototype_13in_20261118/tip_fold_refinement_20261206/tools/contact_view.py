"""Where the fold ends, drawn: a cut through both blades at the pin's mid-height, B3 at its first contact and a revision at its stop.

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/contact_view.py C1

The short joints (stubs of 30 and 40 mm) are built, turned into the hinge frame and cut by the plane normal to the pin axis
through the knuckle's middle. Drawn for each design: the inner blade, the outer blade open and folded to the design's fold
end, the wall circle, and an enlarged view of the corner where the fold ends. A drawing of CAD sections in millimetres of
the source-derived joint: it is written to ``outputs/private/tip_fold_refinement_20261206/`` only.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from pyfoldable.prototype import cad, clevis  # noqa: E402

STUBS = (30.0, 40.0)


def cut(b3d, joint, shape, w=0.0):
    local = joint["meta"]["location"].inverse() * b3d.Compound(clevis._w(shape))
    sec = local.intersect(b3d.Plane(origin=(0, 0, w), z_dir=(0, 0, 1)))
    return [] if sec is None else [np.array([[p.X, p.Y] for p in (e.position_at(t) for t in np.linspace(0.0, 1.0, 80))]) for e in sec.edges()]


def main(key, base="B3"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    b3d = cad._b3d()
    fig, axes = plt.subplots(2, 2, figsize=(15, 13))
    for col, k in enumerate((base, key)):
        c = ref.context(k)
        d, spec = c["d"], c["spec"]
        joint = clevis.build(d, spec, stub_mm=STUBS)
        end_path = ref.HERE / f"fold_end_{k}.json"
        end = json.loads(end_path.read_text(encoding="utf-8"))
        deg = (end.get("deliberate_stop") or end["incidental_contact"])["first_contact_deg"]
        plan = clevis.fold_plan(d, spec, joint["meta"]["frame"])
        Rw, f = spec.wall_radius_mm, spec.fold
        a = math.radians(plan["inner_on_wall_deg"])
        corner = np.array([Rw * math.cos(a), Rw * math.sin(a)])
        parts = (("inner blade", joint["inner"], "#555555", 1.6), ("outer blade, open", joint["outer"], "#9db7c9", 1.0),
                 (f"outer blade at {deg:.2f} deg", clevis.outer_at(joint, f * deg), "#c7701a", 1.8))
        for row in (0, 1):
            ax = axes[row, col]
            for label, shape, colour, lw in parts:
                for i, e in enumerate(cut(b3d, joint, shape)):
                    ax.plot(e[:, 0], e[:, 1], color=colour, lw=lw, label=label if i == 0 else None)
            t = np.linspace(0.0, 2.0 * math.pi, 361)
            ax.plot(Rw * np.cos(t), Rw * np.sin(t), "k--", lw=0.7, label="wall circle")
            ax.plot(0.0, 0.0, "k+", ms=10)
            ax.set_aspect("equal")
            ax.grid(alpha=0.25)
            if row == 1:
                ax.set_xlim(corner[0] - 9.0, corner[0] + 9.0)
                ax.set_ylim(corner[1] - 9.0, corner[1] + 9.0)
                ax.annotate("fold ends here", corner, corner + np.array([3.5, -5.5]), arrowprops={"arrowstyle": "->"}, fontsize=10)
                ax.set_title(f"{k}: the corner, enlarged")
            else:
                ax.plot(*corner, "o", mfc="none", mec="#b00020", ms=22)
                ax.set_title(f"{k} ({'designed stop: pad on facet' if spec.fold_stop_deg else 'no stop: first contact of the corners'}), fold end {deg:.2f} deg")
                ax.legend(fontsize=8, loc="best")
            ax.set_xlabel("u [mm] (hinge frame, pin axis toward the viewer)")
            ax.set_ylabel("v [mm]")
    fig.suptitle("Cut through both blades at the knuckle's mid-height, normal to the pin axis. Nominal CAD solids of the short joint; no play, "
                 "no print deviation; not a measurement", fontsize=10)
    fig.tight_layout()
    ref.PRIVATE.mkdir(parents=True, exist_ok=True)
    out = ref.PRIVATE / f"fig_contact_{base}_{key}.png"
    fig.savefig(out, dpi=140)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
