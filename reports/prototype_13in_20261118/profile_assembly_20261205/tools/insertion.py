"""Can the outer blade's tongue be put into the clevis, and taken out again, without the pivot? Checked on the solids.

    ./venv/bin/python reports/prototype_13in_20261118/profile_assembly_20261205/tools/insertion.py A1

The outer body is moved out of its open pose along the span (the hinge frame's v) in steps and, at each step, tested
for overlap with the inner body: a straight insertion path in the open pose. The same is done at the folded end of
the checked range. Rigid nominal solids on the short joint (stubs of 12 and 15 mm); no play, no print deviation.
Writes ``insertion.json``.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alt  # noqa: E402
from alt import cd  # noqa: E402
from pyfoldable.prototype import cad, clevis  # noqa: E402

STEPS_MM = (0.25, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 6.0, 8.0, 12.0, 16.0, 20.0, 25.0, 30.0, 35.0, 40.0, 45.0)


def main(key: str):
    b3d = cad._b3d()
    c = alt.context(key)
    spec = c["spec"]
    joint = clevis.build(c["d"], spec, stub_mm=cd.STUB_MM)
    e2 = np.array(joint["meta"]["frame"]["e2"])
    v_inner = clevis.volume(joint["inner"])
    out = {"schema": "pyfoldable.prototype.insertion_path/1", "physical_qualification": False, "design": spec.name, "key": key,
           "bodies": "the short joint (stubs of 12 and 15 mm), nominal solids, no pivot in the hole", "direction": "outboard along the span (hinge frame v)",
           "poses": {}}
    for label, fold in (("open", 0.0), ("folded 87 deg", 87.0)):
        outer = clevis.outer_at(joint, spec.fold * fold)
        rows = []
        for d in STEPS_MM:
            moved = outer.moved(b3d.Location(tuple(float(x) for x in d * e2)))
            hit = clevis.contact(joint["inner"], moved, v_inner)
            rows.append({"out_by_mm": d, "overlap_mm3": None if hit is None else float(hit), "state": "unresolved" if hit is None else ("overlap" if clevis.blocked([hit]) else "clear")})
        free = all(r["state"] == "clear" for r in rows)
        out["poses"][label] = {"rows": rows, "straight_path_clear": free,
                               "first_blocked_at_mm": next((r["out_by_mm"] for r in rows if r["state"] != "clear"), None)}
        print(label, "clear" if free else f"blocked at {out['poses'][label]['first_blocked_at_mm']} mm", [(r["out_by_mm"], r["state"]) for r in rows if r["state"] != "clear"][:6], flush=True)
    (alt.HERE / "insertion.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1])
