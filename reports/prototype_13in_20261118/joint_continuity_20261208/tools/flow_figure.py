"""Surface pressure and wall shear of solved flow cases, seen along the pin axis from both sides (private picture).

    bash outputs/private/joint_continuity_20261208/flow/cases/<name>/run.sh sample 5      # once per case
    ./venv/bin/python reports/prototype_13in_20261118/joint_continuity_20261208/tools/flow_figure.py M1_advance

One row per geometry (REF, C1, S2) of the cases ``<KEY>_<suffix>``. A face is drawn in a view when it is the outermost
face of its plan bin on that side, so recess floors show where the skin is missing and through-openings stay white.
cp = (p - p_inf) / q, cf = |wall shear| / q with q the inflow's dynamic pressure. Steady RANS with wall functions: a
picture of that solution, not of the boundary layer of a printed blade.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flow_case as fc  # noqa: E402

BIN = 0.008          # chords


def views(a):
    x, y, z = a[:, 0], a[:, 1], a[:, 2]
    key = np.floor(x / BIN).astype(np.int64) * 1000000 + np.floor(y / BIN).astype(np.int64)
    out = {}
    for side, sign in (("+z (suction side)", 1.0), ("-z (pressure side)", -1.0)):
        order = np.lexsort((-sign * z, key))                    # per bin the outermost face first
        first = np.r_[True, np.diff(key[order]) != 0]
        out[side] = a[order][first]
    return out


def main(suffix):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = [(k, fc.OUT / "cases" / f"{k}_{suffix}") for k in ("REF", "C1", "S2", "S3")]
    rows = [(k, sorted((d / "postProcessing/bladeSample").glob("*/blade.xy"))) for k, d in rows if (d / "postProcessing/bladeSample").exists()]
    rows = [(k, f[-1]) for k, f in rows if f]
    if not rows:
        raise SystemExit("no sampled case: run.sh sample first")
    fig, axes = plt.subplots(len(rows), 4, figsize=(22, 6.5 * len(rows)), squeeze=False)
    for i, (k, f) in enumerate(rows):
        a = np.loadtxt(f)
        v = views(a)
        for j, (side, quantity) in enumerate([(s, q) for q in ("cp", "cf") for s in v]):
            b = v[side]
            c = 2.0 * b[:, 3] if quantity == "cp" else 2.0 * np.linalg.norm(b[:, 4:7], axis=1)
            lim = dict(vmin=-1.0, vmax=1.0, cmap="RdBu_r") if quantity == "cp" else dict(vmin=0.0, vmax=0.02, cmap="viridis")
            ax = axes[i, j]
            im = ax.scatter(b[:, 1], -b[:, 0], c=c, s=3.0, marker="s", linewidths=0, **lim)
            fig.colorbar(im, ax=ax, shrink=0.7)
            ax.set_aspect("equal")
            ax.set_title(f"{k}: {quantity}, seen from {side}; iteration {f.parent.name}", fontsize=9)
            ax.set_xlabel("span / chord (outboard to the right)")
            ax.set_ylabel("-chord (leading edge up, flow downward)")
    fig.suptitle(f"{suffix}: steady RANS with wall functions in a slab without rotation; local picture of that solution only", fontsize=11)
    fig.tight_layout()
    out = fc.OUT / f"fig_flow_surface_{suffix}.png"
    fig.savefig(out, dpi=110)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "M1_advance")
