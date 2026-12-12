"""Gravity-moment table for the unpowered bench protocol (owner-private output: geometry-derived).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/bench13.py

Shaft horizontal, rotor at rest. The operator's phase reading phi is the direction of blade 1's tip measured from straight
up (12 o'clock), counterclockwise as seen from the upper-hub side (the sense of rotation): phi = psi − 270 deg in the
rotor-phase convention of ``gravity13`` (psi 0: blade 1 horizontal; psi 90: blade 1 straight down). For each phi the
table gives the gravity moment about each blade's hinge axis at fold angles 0, 45 and 95 deg (positive toward folding),
for the CAD outer-blade mass; a measured mass scales it proportionally (the CAD centre of mass assumed). Also written:
the phases where a blade hangs as a pendulum about 45 deg (moment zero, falling with the angle) with the gravity
stiffness there, and the phases where gravity folds (or opens) a blade over its whole travel (rebound releases).
"""
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gravity13 as g13  # noqa: E402
import model13 as m13  # noqa: E402

OUT = m13.PRIV / "bench_R13.3-OP1"
FOLDS = (0.0, 45.0, 95.0)


def psi_of(phi_deg):
    return (phi_deg + 270.0) % 360.0


def moments(inp, phi_deg, blade, folds=FOLDS):
    m, c0, P = inp["mass_kg"], np.array(inp["com_m"]), np.array(inp["hinge_point_m"])
    a = inp["fold_sign"] * np.array(inp["hinge_axis"])
    psi = psi_of(phi_deg) + (180.0 if blade == 2 else 0.0)
    tau, _ = g13.curves(m, c0, P, a, g13.gravity_rotor(90.0, psi), thetas=np.radians(folds))
    return tau


def main():
    inp = m13.load_inputs()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for phi in range(0, 360, 5):
        t1, t2 = moments(inp, phi, 1), moments(inp, phi, 2)
        rows.append([phi] + [round(float(x), 4) for x in (*t1, *t2)])
    with (OUT / "YERCEKIMI_TORK_TABLOSU.csv").open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["faz_derece", "kanat1_0_Nmm", "kanat1_45_Nmm", "kanat1_95_Nmm", "kanat2_0_Nmm", "kanat2_45_Nmm", "kanat2_95_Nmm"])
        w.writerows(rows)
    fine = np.arange(0.0, 360.0, 0.1)
    out = {"mass_g": inp["mass_kg"] * 1e3, "phase_convention": "blade 1 tip from 12 o'clock, counterclockwise seen from the upper-hub side"}
    for blade in (1, 2):
        t45 = np.array([moments(inp, p, blade, (44.0, 45.0, 46.0)) for p in fine])
        k = np.nonzero((np.sign(t45[:, 1]) != np.sign(np.roll(t45[:, 1], -1))) & ((t45[:, 2] - t45[:, 0]) < 0))[0]
        pend = []
        for i in k:
            p0, p1 = fine[i], fine[(i + 1) % fine.size]
            f0, f1 = t45[i, 1], t45[(i + 1) % fine.size, 1]
            if p1 < p0:
                continue
            p = p0 + (p1 - p0) * f0 / (f0 - f1)
            tt = moments(inp, p, blade, (44.0, 45.0, 46.0))
            pend.append({"phase_deg": round(float(p), 1), "stiffness_nmm_per_rad": float(-(tt[2] - tt[0]) / math.radians(2.0))})
        whole = np.array([moments(inp, p, blade, tuple(np.arange(0.0, 95.01, 1.0))) for p in np.arange(0.0, 360.0, 1.0)])
        folds_all = [int(p) for p, r in zip(np.arange(0, 360, 1), whole) if (r > 0.02).all()]
        opens_all = [int(p) for p, r in zip(np.arange(0, 360, 1), whole) if (r < -0.02).all()]
        c0, c95 = (1, 3) if blade == 1 else (4, 6)
        out[f"blade{blade}"] = {"pendulum_about_45deg": pend, "gravity_folds_whole_travel_phases": g13.intervals(folds_all),
                                "gravity_opens_whole_travel_phases": g13.intervals(opens_all),
                                "max_opening_at_95_nmm": float(-min(x[c95] for x in rows)), "max_folding_at_0_nmm": float(max(x[c0] for x in rows))}
    (OUT / "tezgah_tablo_ozet.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
