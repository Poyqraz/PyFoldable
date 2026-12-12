"""A calculated fold trajectory of two blades on one speed history, as a table for kinematic playback in CAD.

    ./venv/bin/python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/trajectory.py B3 rise1_fall1_shaft_vertical_no_spring [dt_s]

Reads the two private series of a blade pair of ``cycle.py`` (``pair__<case>_a.npz`` and ``_b.npz``: independent runs of the
fold-cycle model on the same prescribed history, blade A with low friction and centred contact, blade B with high friction
and edge contact) and writes ``trajectory_<KEY>_<case>.csv`` here: time, shaft speed, shaft angle and the two fold angles on
one uniform time grid (linear interpolation). It is a replay of a calculated curve, not a second solution and not a
measurement; the blades do not interact in the model.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle  # noqa: E402


def main(key, case, dt=0.01):
    root = cycle.private_root(key) / key / "cycle"
    a, b = (np.load(root / f"pair__{case}_{s}.npz") for s in "ab")
    t = np.arange(0.0, min(a["t_s"][-1], b["t_s"][-1]) + 0.5 * dt, dt)
    on = lambda s, name: np.interp(t, s["t_s"], s[name])                                  # noqa: E731
    rows = np.column_stack([t, on(a, "omega_rad_s") * 30.0 / np.pi, np.degrees(on(a, "psi_rad")), np.degrees(on(a, "theta_rad")), np.degrees(on(b, "theta_rad"))])
    out = HERE / f"trajectory_{key}_{case}.csv"
    head = ("# fold-cycle model pyfoldable.dynamics.skew_hinge_cycle/1, revision " + key + ", pair case " + case + "\n"
            "# prescribed speed history, assumed friction (blade 1: low, centred; blade 2: high, bore edges); calculated, not measured; physical_qualification false\n"
            "t_s,shaft_rpm,shaft_deg,fold_blade1_deg,fold_blade2_deg\n")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(head)
        for r in rows:
            fh.write(f"{r[0]:.3f},{r[1]:.2f},{r[2]:.2f},{r[3]:.3f},{r[4]:.3f}\n")
    print(out.name, len(rows), "rows; final fold angles", round(float(rows[-1, 3]), 2), round(float(rows[-1, 4]), 2))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.01)
