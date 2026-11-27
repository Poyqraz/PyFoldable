"""Section polars of the thickened joint zone against the reference section, through the project's pinned XFOIL route.

    ./venv/bin/python reports/prototype_13in_20261118/clevis_surface_strength_20261127/tools/aero_zone.py <candidate> [scale ...]

For the candidate's section at the hinge radius: the reference section (scale 1), the zone's full scale and the
scales in between (default: 1.25, 1.5, 1.75), at the Reynolds numbers and Mach number the joint station sees near the
6000 rpm reference case. Same solver settings as ``pyfoldable.prototype.aero`` (pinned executable, n_crit, free
transition, one attempt per cell). Output: ``aero_zone.json`` in the folder above this file.

What it is: 2-D numerical polars, unqualified, valid for attached flow only. What it is not: a rotor result. The
thick sections sit between thin ones over a short span; the three-dimensional flow there, the slot, the gaps and
the knuckle are not modelled. A non-converged cell is recorded as failed and never repaired.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from pyfoldable.core.providers import AirfoilDefinition, PolarGenerationRequest
from pyfoldable.prototype import aero, clevis

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import study  # noqa: E402

REYNOLDS = (60e3, 90e3, 115e3)
MACH = 0.15
ALPHA_DEG = tuple(range(-4, 13, 2))


def main(name: str, scales):
    d = clevis.reference_design(ROOT)
    spec = study.spec_of(name)
    fr = clevis.frame(d, spec)
    scale_of, pts = clevis.zone_scale(d, spec, fr)
    full = max(s for _, s in pts)
    chord = fr["chord_mm"]
    scales = sorted({1.0, round(full, 4), *scales} if scales else {1.0, 1.25, 1.5, 1.75, round(full, 4)})
    out = {"candidate": name, "joint_sha256": clevis.identity(d, spec), "hinge_radius_mm": spec.hinge_radius_mm, "chord_mm": chord,
           "zone_points": pts, "full_scale": full, "mach": MACH, "reynolds": REYNOLDS, "alpha_deg": ALPHA_DEG,
           "evidence": "XFOIL 2-D numerical polars through the pinned route, unqualified; attached-flow validity only",
           "physical_qualification": False, "sections": []}
    with aero.xfoil_provider(ROOT) as (provider, decl):
        out["provider"] = provider.identity.as_mapping()
        out["settings"] = {k: decl[k] for k in ("n_crit", "xtr_upper", "xtr_lower", "max_iterations", "timeout_s", "options")}
        for k in scales:
            prof = clevis.scaled_profile(d, chord, k)
            half = (prof[:(len(prof) + 1) // 2, 1] - prof[::-1][:(len(prof) + 1) // 2, 1])
            foil = AirfoilDefinition(f"{d.section_identity}@c{chord:.2f}mm*t{k:.4f}", f"clevis.scaled_profile, chord {chord:.4f} mm, scale {k:.4f}",
                                     tuple((float(x), float(z)) for x, z in prof), {"chord_mm": chord, "thickness_scale": k})
            sec = {"scale": k, "thickness_ratio": float(half.max()), "polars": []}
            for re in REYNOLDS:
                req = PolarGenerationRequest(airfoil=foil, alpha_rad=tuple(math.radians(a) for a in ALPHA_DEG), reynolds=re, mach=MACH,
                                             n_crit=decl["n_crit"], xtr_upper=decl["xtr_upper"], xtr_lower=decl["xtr_lower"],
                                             max_iterations=decl["max_iterations"], timeout_s=decl["timeout_s"],
                                             scenario_id="clevis_zone_section_v1", options=decl["options"])
                try:
                    res = provider.generate(req)
                    rows = [{"alpha_deg": round(math.degrees(p.alpha_rad), 6), "usable": bool(p.usable), "cl": p.cl, "cd": p.cd, "cm": p.cm}
                            for p in res.points]
                    sec["polars"].append({"reynolds": re, "points": rows, "failed_alpha_deg": [r["alpha_deg"] for r in rows if not r["usable"]]})
                except Exception as exc:                   # a failed run is a result, never a guess
                    sec["polars"].append({"reynolds": re, "error": f"{type(exc).__name__}: {exc}"[:300]})
                ok = [r for r in sec["polars"][-1].get("points", []) if r["usable"]]
                print(f"scale {k:.3f} t/c {sec['thickness_ratio']:.3f} Re {re:.0f}: {len(ok)}/{len(ALPHA_DEG)} usable; "
                      + "; ".join(f"a{r['alpha_deg']:.0f} cl {r['cl']:.3f} cd {r['cd']:.4f}" for r in ok if r["alpha_deg"] in (0.0, 4.0, 8.0)), flush=True)
            out["sections"].append(sec)
            (OUT / "aero_zone.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("saved", OUT / "aero_zone.json")


if __name__ == "__main__":
    main(sys.argv[1], [float(x) for x in sys.argv[2:]])
