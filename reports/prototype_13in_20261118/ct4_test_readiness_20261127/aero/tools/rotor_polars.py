"""Section polar families for the joint zone's span stations, through the project's pinned XFOIL route.

    ./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/rotor_polars.py

One family per distinct (chord, thickness scale) among the anchors of ``zone_blades.VARIANTS``; written to
``zone_polars.json``. Same route and rules as ``pyfoldable.prototype.aero.generate_family``: the pinned executable
through ``XfoilProvider``, the declaration's solver settings, the rotor route's angle grid, one plan per Mach level,
one attempt per cell, ``collect_all`` / ``complete_axes``. A cell with any non-converged angle is dropped whole from
its Mach row and recorded with its partial points; nothing is repaired or retried. The grid is a subset of
``aero.REYNOLDS`` and ``aero.MACH`` sized for the exploratory speeds of ``rotor_compare.py`` (3000-7000 RPM).

A family already in the file is kept (generated once, like the stored rotor polars); delete the file to regenerate.
2-D numerical polars, unqualified, valid for attached flow only.
"""
from __future__ import annotations

import hashlib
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
from pyfoldable.core.providers import PolarGenerationRequest
from pyfoldable.prototype import aero

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zone_blades as zb  # noqa: E402

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parents[1]
PATH = OUT / "zone_polars.json"
SCENARIO = "ct4_zone_section_xfoil_v1"
REYNOLDS = tuple(r for r in aero.REYNOLDS if 33e3 <= r <= 200e3)
# the zone's first and last station also blend toward the stored anchors outside the zone; the root annuli between
# 33 mm and the zone see lower Reynolds numbers than the zone itself, so these two families start at the route's lowest
REYNOLDS_END = tuple(r for r in aero.REYNOLDS if r <= 200e3)
MACH = tuple(m for m in aero.MACH if m <= 0.30)
WORKERS = 5
SOURCES = {"declaration": aero.DECLARATION, "adapter": "pyfoldable/providers/xfoil.py",
           "route": "pyfoldable/prototype/aero.py", "sections": "pyfoldable/prototype/clevis.py",
           "profile": "pyfoldable/prototype/cad.py"}


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def settings(decl) -> dict:
    return {"scenario_id": SCENARIO, "alpha_deg": aero.ALPHA_DEG, "reynolds": REYNOLDS,
            "reynolds_zone_end_stations": REYNOLDS_END, "mach": MACH,
            **{k: decl[k] for k in ("n_crit", "xtr_upper", "xtr_lower", "max_iterations", "timeout_s", "options")},
            "attempts_per_cell": 1, "batch_policy": "one plan per Mach level, collect_all / complete_axes"}


def generate(task) -> dict:
    name, chord, scale, reynolds = task
    d = zb.design()
    foil = zb.airfoil(d, chord, scale)
    t0 = time.time()
    with aero.xfoil_provider(ROOT) as (provider, decl):
        template = PolarGenerationRequest(
            airfoil=foil, alpha_rad=tuple(math.radians(a) for a in aero.ALPHA_DEG), reynolds=reynolds[0], mach=MACH[0],
            n_crit=decl["n_crit"], xtr_upper=decl["xtr_upper"], xtr_lower=decl["xtr_lower"],
            max_iterations=decl["max_iterations"], timeout_s=decl["timeout_s"], scenario_id=SCENARIO, options=decl["options"])
        rows = tuple(generate_polar_family_batch(
            [provider], PolarFamilyGenerationPlan(replace(template, mach=m), tuple(reynolds), (m,)),
            policy=PolarFamilyBatchPolicy("collect_all", "complete_axes"), retry_policy=PolarRetryPolicy(max_attempts=1))
            for m in MACH)
        provider_id = provider.identity.as_mapping()
    family = aero.merged_family(rows)
    rec = {"key": name, "chord_mm": chord, "scale": scale, "thickness_ratio": zb.thickness_ratio(d, chord, scale),
           "airfoil_id": foil.id, "coordinate_sha256": airfoil_coordinate_sha256(foil), "coordinates": foil.coordinates,
           "provider": provider_id, "reynolds_planned": reynolds, "mach_planned": MACH, "planned_cells": sum(b.plan.cell_count for b in rows),
           "complete_cells": sum(len(b.cells) for b in rows),
           "reynolds_by_mach": {str(b.plan.mach_grid[0]): b.family_reynolds_grid for b in rows},
           "failures": [{"reynolds": f.request.reynolds, "mach": f.request.mach, "error_type": f.error_type,
                         "error": f.error_message,
                         "unusable_alpha_deg": [round(math.degrees(p.alpha_rad), 6) for p in f.failed_result.points
                                                if not p.usable] if f.failed_result else None,
                         "partial_points": [{"alpha_deg": round(math.degrees(p.alpha_rad), 6), "usable": bool(p.usable),
                                             "cl": p.cl, "cd": p.cd, "cm": p.cm} for p in f.failed_result.points]
                         if f.failed_result else None}
                        for b in rows for f in b.failures],
           "tables": [] if family is None else [vars(t) for t in family.tables], "elapsed_s": round(time.time() - t0, 1)}
    return json.loads(json.dumps(rec, default=dict))


def main():
    d = zb.design()
    decl = json.loads((ROOT / aero.DECLARATION).read_bytes())
    anchors = {}
    for n in zb.VARIANTS:
        rows = zb.variant(d, n)["anchors"]
        for a in rows:
            anchors[zb.key(a)] = (zb.key(a), a["chord_mm"], a["scale"], REYNOLDS_END if a in (rows[0], rows[-1]) else REYNOLDS)
    head = {"schema_version": 1, "artifact_class": "ct4_zone_section_polars", "physical_qualification": False,
            "evidence": "XFOIL 6.99 numerical polars, unqualified; attached-flow validity only. Rows near and beyond "
                        "stall, and rows of sections whose boundary layer is separated, are solver output, not data.",
            "section_identity": d.section_identity, "reference_design_sha256": d.identity,
            "pinned": {k: decl[k] for k in aero.PINS.values()}, "preflight_bundle": str(aero.PREFLIGHT),
            "source_files": SOURCES, "source_sha256": {k: _sha((ROOT / p).read_bytes()) for k, p in SOURCES.items()},
            "settings": settings(decl)}
    out = json.loads(PATH.read_text(encoding="utf-8")) if PATH.exists() else {**head, "families": {}}
    if PATH.exists():
        # a kept family must come from the same pinned bundle, adapter and settings, still be the current section
        # (the coordinates' SHA-256 is the section's identity, not clevis.py's bytes) and have its planned grid
        fixed = [k for k in head["settings"] if not k.startswith("reynolds")]
        same = (json.loads(json.dumps(head["pinned"])) == out["pinned"]
                and all(json.loads(json.dumps(head["settings"][k])) == out["settings"][k] for k in fixed)
                and all(head["source_sha256"][k] == out["source_sha256"][k] for k in ("declaration", "adapter")))
        stale = [k for k, f in out["families"].items()
                 if k in anchors and airfoil_coordinate_sha256(zb.airfoil(d, f["chord_mm"], f["scale"])) != f["coordinate_sha256"]]
        if not same or stale:
            raise SystemExit(f"{PATH.name} was made with another bundle, adapter, settings or section ({stale[:3]}); move it away to regenerate.")
        for k, f in list(out["families"].items()):
            f.setdefault("reynolds_planned", out["settings"]["reynolds"])     # files written before the grid was per family
            f.setdefault("mach_planned", out["settings"]["mach"])
            if k in anchors and tuple(f["reynolds_planned"]) != tuple(anchors[k][3]):
                del out["families"][k]                                         # planned grid changed: generated again
        out.update(json.loads(json.dumps(head)))
    todo = [t for k, t in sorted(anchors.items()) if k not in out["families"]]
    print(f"{len(anchors)} families, {len(todo)} to generate, {len(REYNOLDS) * len(MACH)} cells each "
          f"({len(REYNOLDS_END) * len(MACH)} at the zone's end stations)", flush=True)
    with Pool(WORKERS) as pool:
        for i, rec in enumerate(pool.imap_unordered(generate, todo), 1):
            out["families"][rec["key"]] = rec
            PATH.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")   # compact: about 100 families
            print(f"{i}/{len(todo)} {rec['key']} t/c {rec['thickness_ratio']:.3f}: {rec['complete_cells']}/{rec['planned_cells']} "
                  f"cells, {rec['elapsed_s']} s", flush=True)
    out["families"] = {k: out["families"][k] for k in sorted(out["families"])}
    out["planned_cells"] = sum(f["planned_cells"] for f in out["families"].values())
    out["complete_cells"] = sum(f["complete_cells"] for f in out["families"].values())
    PATH.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")   # compact: about 100 families
    print("saved", PATH, out["complete_cells"], "/", out["planned_cells"], "cells complete")


if __name__ == "__main__":
    main()
