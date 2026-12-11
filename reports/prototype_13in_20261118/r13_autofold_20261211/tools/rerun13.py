"""Bring an earlier matrix to the current pass definition (owner-private output): the rows of interrupted stops are run again
(the definition now requires the blade deployed again once the restart passes the lowest useful speed), and every row's
holding is re-read from its stored unseat count (an unseat between output samples now breaks it). Rows are replaced in place;
the value first written is kept as ``requirement_as_run``.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/rerun13.py <matrix name> [--workers N]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle13 as c13  # noqa: E402
import model13 as m13  # noqa: E402

CASE_KEYS = ("id", "group", "up_s", "shutdown", "level", "friction_scale", "contact", "orientation", "psi0", "restitution", "aero",
             "folded", "spring", "theta0_deg", "mass_scale")


def main(argv):
    name = argv[0]
    workers = int(argv[argv.index("--workers") + 1]) if "--workers" in argv else 6
    p = m13.PRIV / f"cycle_{name}.jsonl"
    rows = [json.loads(line) for line in p.open(encoding="utf-8")]
    redo = [i for i, r in enumerate(rows) if tuple(r["shutdown"])[0] == "restart"]
    cases = [{k: rows[i][k] for k in CASE_KEYS if k in rows[i]} for i in redo]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        new = list(pool.map(c13.run_one, cases, chunksize=2))
    changed = 0
    for i, r in zip(redo, new):
        if r["requirement"] != rows[i]["requirement"]:
            changed += 1
        rows[i] = {**r, "requirement_as_run": rows[i].get("requirement_as_run", rows[i]["requirement"])}
    held = 0
    for r in rows:
        if r.get("held_through_useful") and (r.get("unseated_in_useful") or 0) > 0:
            r.setdefault("requirement_as_run", r["requirement"])
            r["held_through_useful"] = False
            r["failure_reason"] = "; ".join(x for x in [r.get("failure_reason"), "left the open stop during useful operation"] if x)
            if r["requirement"].startswith("PASS"):
                r["requirement"] = "FAIL"
            held += 1
    p.write_text("".join(json.dumps(r, default=float) + "\n" for r in rows), encoding="utf-8")
    print(name, len(redo), "restart rows rerun,", changed, "changed status;", held, "rows lost their holding to an unseat between samples")


if __name__ == "__main__":
    main(sys.argv[1:])
