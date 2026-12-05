"""Section polar families for named span stations of private designs, through the project's pinned XFOIL route.

    ./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/section_polars.py <tasks.json> [workers]

``tasks.json`` (private): [{"design": "<name in outputs/private/source/designs>", "anchors": [[radius_mm, scale], ...]}].
One family per distinct section (its coordinate SHA-256 is the key, so geometrically similar blades share families),
written to ``outputs/private/source/polars.json`` after every family. Same route and rules as
``pyfoldable.prototype.aero.generate_family`` and ``ct4_test_readiness_20261127/aero/tools/rotor_polars.py``: the
pinned executable through ``XfoilProvider``, the declaration's solver settings, an angle grid of its own
(``ALPHA_DEG``, see there), one plan per Mach level, one attempt per cell, ``collect_all`` / ``complete_axes``. A cell with any non-converged angle is
dropped whole and recorded; nothing is repaired or retried. The Reynolds grid is the rotor route's, extended upward
(``REYNOLDS``) so that the larger rotors of families C, B and D are inside the data instead of "not covered".

A family already in the file is kept. 2-D numerical polars, unqualified, valid for attached flow only. The file
holds section coordinates derived from the vendor's station table: it is private.
"""
from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

from pyfoldable.core.airfoil import airfoil_coordinate_sha256
from pyfoldable.core.polar_family_generation import (PolarFamilyBatchPolicy, PolarFamilyGenerationPlan,
                                                     generate_polar_family_batch)
from pyfoldable.core.polar_orchestration import PolarRetryPolicy
from pyfoldable.core.providers import AirfoilDefinition, PolarGenerationRequest
from pyfoldable.prototype import aero, source_blade as sb

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as cm  # noqa: E402

SCENARIO = "real_profile_section_xfoil_v2"
REYNOLDS = aero.REYNOLDS + (400e3, 500e3, 650e3, 800e3, 1000e3)
MACH = aero.MACH
# A cell with one unsolved angle is dropped whole, so a Mach row can lose its lowest Reynolds numbers; the tip
# annuli of the 13-inch as-is blade then fall just below the data (65 000 against a row that starts at 75 000). A
# task marked "reynolds": "dense" adds points between the low ones, so that a lost cell has a neighbour.
REYNOLDS_DENSE = tuple(sorted({*REYNOLDS, 28e3, 45e3, 55e3, 65e3, 70e3, 80e3, 100e3, 125e3}))
# The angle grid of this scenario. Attempt 1 used the rotor route's grid (-6...12 deg) on sections resampled with
# straight lines between the table points: 950 of 1920 cells were dropped whole (kept privately as
# polars_attempt1_alpha_m6_12.json). Two things changed: the sections are now resampled through a smooth contour
# (``source_blade.smooth_profile``), and the grid keeps the range these thin, cambered sections can be solved in
# (probe of several grids: outputs/review/alpha_probe.py). -4 deg is needed by lightly loaded large rotors; beyond
# 10 deg and below -4 deg a rotor state is "not covered", never extrapolated.
ALPHA_DEG = tuple(range(-4, 11, 2))

def settings(decl) -> dict:
    return {"scenario_id": SCENARIO, "alpha_deg": ALPHA_DEG, "reynolds": REYNOLDS, "reynolds_dense": REYNOLDS_DENSE, "mach": MACH,
            **{k: decl[k] for k in ("n_crit", "xtr_upper", "xtr_lower", "max_iterations", "timeout_s", "options")},
            "attempts_per_cell": 1, "batch_policy": "one plan per Mach level, collect_all / complete_axes"}


def generate(task) -> dict:
    key, foil_id, source, coordinates, meta, alpha, reynolds = task
    foil = AirfoilDefinition(foil_id, source, tuple(map(tuple, coordinates)), meta)
    t0 = time.time()
    with aero.xfoil_provider(cm.ROOT) as (provider, decl):
        template = PolarGenerationRequest(
            airfoil=foil, alpha_rad=tuple(math.radians(a) for a in alpha), reynolds=reynolds[0], mach=MACH[0],
            n_crit=decl["n_crit"], xtr_upper=decl["xtr_upper"], xtr_lower=decl["xtr_lower"],
            max_iterations=decl["max_iterations"], timeout_s=decl["timeout_s"], scenario_id=SCENARIO, options=decl["options"])
        rows = tuple(generate_polar_family_batch(
            [provider], PolarFamilyGenerationPlan(replace(template, mach=m), tuple(reynolds), (m,)),
            policy=PolarFamilyBatchPolicy("collect_all", "complete_axes"), retry_policy=PolarRetryPolicy(max_attempts=1))
            for m in MACH)
        provider_id = provider.identity.as_mapping()
    family = aero.merged_family(rows)
    rec = {"airfoil_id": foil.id, "coordinate_sha256": key, "coordinates": foil.coordinates, "metadata": meta, "provider": provider_id,
           "alpha_deg": list(alpha), "reynolds_planned": list(reynolds),
           "planned_cells": sum(b.plan.cell_count for b in rows), "complete_cells": sum(len(b.cells) for b in rows),
           "reynolds_by_mach": {str(b.plan.mach_grid[0]): b.family_reynolds_grid for b in rows},
           "failures": [{"reynolds": f.request.reynolds, "mach": f.request.mach, "error_type": f.error_type, "error": f.error_message[:200],
                         "unusable_alpha_deg": [round(math.degrees(p.alpha_rad), 6) for p in f.failed_result.points if not p.usable]
                         if f.failed_result else None} for b in rows for f in b.failures],
           "tables": [] if family is None else [vars(t) for t in family.tables], "elapsed_s": round(time.time() - t0, 1)}
    return json.loads(json.dumps(rec, default=dict))


def main(tasks_path: str, workers: int = 16):
    decl = json.loads((cm.ROOT / aero.DECLARATION).read_bytes())
    head = {"schema_version": 1, "artifact_class": "real_profile_section_polars", "physical_qualification": False,
            "evidence": "XFOIL 6.99 numerical polars, unqualified; attached-flow validity only. Rows near and beyond stall are "
                        "solver output, not data.",
            "pinned": {k: decl[k] for k in aero.PINS.values()}, "settings": json.loads(json.dumps(settings(decl)))}
    out = json.loads(cm.POLARS.read_text(encoding="utf-8")) if cm.POLARS.exists() else {**head, "families": {}}
    out["settings"].setdefault("reynolds_dense", head["settings"]["reynolds_dense"])       # files written before the dense grid existed
    if out["pinned"] != head["pinned"] or out["settings"] != head["settings"]:
        raise SystemExit(f"{cm.POLARS} was made with another bundle or other settings; move it away to regenerate.")
    todo = {}
    for t in json.loads(Path(tasks_path).read_text(encoding="utf-8")):
        d = cm.load_private(t["design"])
        alpha, reynolds = ALPHA_DEG, (REYNOLDS_DENSE if t.get("reynolds") == "dense" else REYNOLDS)
        for r, s in t["anchors"]:
            foil = sb.section_airfoil(d, float(r), float(s))
            key = airfoil_coordinate_sha256(foil)
            have = out["families"].get(key)
            if have is None or tuple(have.get("alpha_deg", ALPHA_DEG)) != alpha or tuple(have.get("reynolds_planned", REYNOLDS)) != tuple(reynolds):
                todo[key] = (key, foil.id, foil.source, foil.coordinates, dict(foil.metadata), alpha, reynolds)   # another grid: generated again
    print(f"{len(todo)} families to generate; {len(out['families'])} in the store", flush=True)
    with Pool(workers) as pool:
        for i, rec in enumerate(pool.imap_unordered(generate, list(todo.values())), 1):
            out["families"][rec["coordinate_sha256"]] = rec
            cm.POLARS.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
            print(f"{i}/{len(todo)} {rec['airfoil_id']}: {rec['complete_cells']}/{rec['planned_cells']} cells, {rec['elapsed_s']} s", flush=True)
    print("saved", cm.POLARS, sum(f["complete_cells"] for f in out["families"].values()), "/",
          sum(f["planned_cells"] for f in out["families"].values()), "cells complete")


if __name__ == "__main__":
    main(sys.argv[1], *(int(a) for a in sys.argv[2:3]))
