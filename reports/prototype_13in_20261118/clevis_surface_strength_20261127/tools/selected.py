"""Full verification of the selected derivative on the solids.

    ./venv/bin/python reports/prototype_13in_20261118/clevis_surface_strength_20261127/tools/selected.py <candidate> [stage ...]

Stages (default: all):

- ``base``: the checks CT1 received, through the same code (``clevis_development_20261126/tools/study.py::selected``):
  1 deg sweep refined to 0.25 deg, hub and opposite blade, body clearance, loads over speed, aerodynamic resultants as
  parameters, seating against pin error, the matched-load comparison with F1S-R1;
- ``play``: the fold limit for every pose the clearances allow together (``clevis.admissible_play``), found on the
  blade bodies;
- ``path``: the assembled joint, tongue, tab and tail included, with the pin and the clip, along the fold path for
  the extreme poses, from 1 deg (open, the stop bears with no gap: that contact is the stop, reported by ``base``).
  ``path:i/n`` computes one of n parts and ``pathmerge:n`` joins them, so that the parts can run side by side;
- ``specimen``: the short specimen's own sweep, kept apart from the full rotor's.

Results: ``clevis_study.json`` in the folder above this file, merged at every save. Geometry and screening only.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

from pyfoldable.prototype import clevis, clevis_kit

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import study  # noqa: E402

_spec = importlib.util.spec_from_file_location("ct1_study", OUT.parent / "clevis_development_20261126" / "tools" / "study.py")
ct1_study = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ct1_study)


def save(**update):
    path = OUT / "clevis_study.json"
    cur = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    sel = cur.setdefault("selected", {})
    new = (update.get("selected") or {}).get("identity")
    if new and sel.get("identity") not in (None, new):       # another joint's block: never mixed with this one's stages
        raise SystemExit(f"clevis_study.json holds the selected block of joint {sel['identity'][:12]}; move it away first")
    for k, v in update.items():
        if k == "selected":
            sel.update(v)
        else:
            cur[k] = v
    path.write_text(json.dumps(study._j(cur), indent=1), encoding="utf-8")


def main(name: str, stages):
    stages = stages or ["base", "play", "path", "specimen"]
    d = clevis.reference_design(ROOT)
    spec = study.spec_of(name)
    ident = clevis.identity(d, spec)
    t0 = time.time()
    if "base" in stages:
        ct1_study.SELECTED = spec                           # the same checks, on this joint
        sel = ct1_study.selected(d)
        assert sel["identity"] == ident
        j = clevis.build(d, spec)
        ld = clevis.loads(j, 6000.0)
        sel.update({"name": name, "surface": clevis.surface_report(d, spec), "seating": study.seating(ld, spec),
                    "sections_mm2": {"tongue_neck": j["meta"]["tongue_neck_mm2"], "cheek_net": j["meta"]["cheek_net_mm2"]},
                    "single_perturbation_play_limit": sel.pop("play_limit")})
        save(reference={"design_sha256": d.identity, "params": clevis.REFERENCE_PARAMS}, selected=sel)
        print("base", round(time.time() - t0), "s; clear to", sel["sweep"]["clear_to_deg"], "rotor clear", sel["rotor_sweep"]["clear"], flush=True)
    j = clevis.build(d, spec)
    # the nominal limit: this joint's base stage, or (so the stages can run side by side) its row of the candidate
    # study, which refines the first contact to the same 0.25 deg
    path = OUT / "clevis_study.json"
    poses = clevis.admissible_play(j)
    if "play" in stages:
        cur = (json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}).get("selected", {})
        if cur.get("identity") == ident and "sweep" in cur:
            limit = cur["sweep"]["clear_to_deg"]
        else:
            row = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))["candidates"][name]
            assert row["identity"] == ident and not row["reason"], "no nominal fold limit for this joint"
            limit = row["sweep"]["clear_to_deg"]
            save(selected={"identity": ident, "name": name})
        pl = clevis.play_limit(j, limit, poses)
        worst = min((v["clear_to_deg"] for v in pl.values() if v["clear_to_deg"] is not None), default=None)
        save(selected={"play_limit": pl, "play_limit_summary": {
            "poses": len(pl), "unresolved_or_blocked": [k for k, v in pl.items() if v["clear_to_deg"] is None],
            "lowest_deg": worst, "lowest_pose": next((k for k, v in pl.items() if v["clear_to_deg"] == worst), None),
            "nominal_deg": pl["nominal"]["clear_to_deg"], "step_deg": 0.5,
            "note": "extreme admissible combinations of axial float, rocking about two axes and the pin's radial float; "
                    "a sample of the admissible set's boundary, not a proof of its global minimum"}})
        print("play", round(time.time() - t0), "s; lowest", worst, flush=True)
    for stage in [s for s in stages if s.startswith("path")]:
        # "path": everything in this process. "path:2/6": the third of six parts (parts may run side by side, each pose
        # with all its angles takes minutes). "pathmerge:6": put the six parts together. Parts are kept in the temp folder.
        low = min(c["clear_to_deg"] for c in json.loads((OUT / "clevis_study.json").read_text(encoding="utf-8"))["selected"]["play_limit"].values())
        # open, the stop tail bears on its wall with no gap, by design: play that pushes the tail into the wall is taken
        # by the stop and shows as overlap there. That is the stop engaging, not interference (the base stage reports
        # it), so the played poses start one degree into the fold
        angles = [1.0] + [float(a) for a in np.arange(15.0, low - 1.0, 15.0)] + [float(np.floor(low - 1.0))]
        corner = {k: v for k, v in poses.items() if k == "nominal" or k.count("+0") == 0 and not k.startswith("radial")}
        rocking = {k: poses[k] for k in ("w+1 rx+0 ry+0", "w-1 rx+0 ry+0", "w+0 rx+1 ry+0", "w+0 rx-1 ry+0", "w+0 rx+0 ry+1", "w+0 rx+0 ry-1")}
        groups = {"with_pin_and_clip": {**corner, **rocking}, "radial_float": {k: v for k, v in poses.items() if k.startswith("radial")}}
        items = [(g, k) for g, ps in groups.items() for k in ps]
        parts = Path(tempfile.gettempdir()) / "pyfoldable_path_parts" / ident[:12]
        if stage.startswith("pathmerge"):
            n = int(stage.split(":")[1])
            got = [json.loads((parts / f"part_{i}_of_{n}.json").read_text(encoding="utf-8")) for i in range(n)]
            assert all(g["angles_deg"] == angles and g["identity"] == ident for g in got), "parts of another run"
            merged = {g: {"names": got[0][g]["names"], "poses": {}} for g in groups}
            for part in got:
                for g in groups:
                    merged[g]["poses"].update(part[g]["poses"])
            assert all(set(merged[g]["poses"]) == set(groups[g]) for g in groups), "a part is missing poses"
            with_hw, radial = merged["with_pin_and_clip"], merged["radial_float"]
            save(selected={"path_check": {
                "angles_deg": angles, "with_pin_and_clip": with_hw, "radial_float": radial,
                "blocked": {k: v["blocked_at_deg"] for part in (with_hw, radial) for k, v in part["poses"].items() if v["blocked_at_deg"]},
                "note": "whole outer body against the inner body along the path; the pin and the clip are fixed to the clevis, "
                        "so they are left out of the radial-float poses, in which the pin itself floats. The played poses "
                        "start at 1 deg: at the open pose the stop tail bears on its wall with no gap, so play toward the "
                        "wall is stop contact there (the nominal open pose and the stop are in the base stage)"}})
            print("path merged", n, "parts; blocked", {k: v["blocked_at_deg"] for part in (with_hw, radial)
                                                       for k, v in part["poses"].items() if v["blocked_at_deg"]}, flush=True)
            continue
        i, n = (0, 1) if stage == "path" else tuple(int(x) for x in stage.split(":")[1].split("/"))
        mine = items[i::n]
        hw = clevis_kit.hardware_posed(j)
        with_hw = clevis.path_check(j, {k: groups[g][k] for g, k in mine if g == "with_pin_and_clip"}, angles,
                                    extra=(("pin", hw["pin"]), ("clip", hw["clip"])))
        radial = clevis.path_check(j, {k: groups[g][k] for g, k in mine if g == "radial_float"}, angles)
        parts.mkdir(parents=True, exist_ok=True)
        (parts / f"part_{i}_of_{n}.json").write_text(json.dumps(study._j({"identity": ident, "angles_deg": angles, "with_pin_and_clip": with_hw,
                                                                         "radial_float": radial})), encoding="utf-8")
        print("path part", i, "of", n, round(time.time() - t0), "s;", len(mine), "poses; blocked",
              {k: v["blocked_at_deg"] for part in (with_hw, radial) for k, v in part["poses"].items() if v["blocked_at_deg"]}, flush=True)
        if n == 1:
            main(name, ["pathmerge:1"])
    if "specimen" in stages:
        sp = clevis.specimen(d, spec)
        sw = clevis.sweep_to_contact(sp, step_deg=2.0)
        save(selected={"specimen_sweep": {k: v for k, v in sw.items() if k != "rows"},
                       "specimen_note": "the short specimen has cut ends and a print flat; its fold limit is its own and is "
                                        "not the full rotor's"})
        print("specimen", round(time.time() - t0), "s; clear to", sw["clear_to_deg"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
