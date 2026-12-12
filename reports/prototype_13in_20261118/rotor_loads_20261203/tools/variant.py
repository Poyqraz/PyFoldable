"""A variant of a source-derived candidate's specimen: a tail-root fillet, whole seats, a longer blade stub. Its own specimen, loads, load case.

    .../variant.py B 0.70 p8-t20-c18 fwd55-r73 --fillet=2 --seat=6.5 --hw=S5      (seat ring of 6.5 mm radius, metal pivot S5: suffix -rf2-s13)

    ./venv/bin/python reports/prototype_13in_20261118/rotor_loads_20261203/tools/variant.py B 0.70 p8-t20-c18 fwd55-r73 --fillet=2
    ./venv/bin/python .../variant.py B 0.70 p8-t20-c18 fwd55-r73 --stub=12,28        (same joint, outboard stub of 28 mm: name suffix -ls28)

The variant is the candidate's joint with ``tail_root_fillet_mm`` set and the name suffix ``-rf<radius>``: a new joint
identity. Its specimen (``real_profile_20261202/tools/specimen.py``) and its load case (``load_case.py``: mass, centre
of mass and loads recomputed on the variant's own solids at the candidate's speed and aerodynamic resultant) are
written under ``outputs/private/source/candidates/<name>-rf<radius>/``. The blade surface is unchanged: the fillet lies
in the tongue layer inside the knuckle.
"""
import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "real_profile_20261202" / "tools"))
import candidate as cd  # noqa: E402
import load_case  # noqa: E402
import specimen  # noqa: E402


def main(argv):
    opt = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    argv = [a for a in argv if not (a.startswith("--") and "=" in a)]
    c = cd.setup(argv)
    if c["control"]:
        raise SystemExit("variants are made for source-derived candidates")
    spec = c["spec"]
    if "fillet" in opt:
        spec = replace(spec, name=f"{spec.name}-rf{float(opt['fillet']):g}", tail_root_fillet_mm=float(opt["fillet"]))
    if "seat" in opt:                                      # a whole flat ring of this radius under the head and the retainer: a new joint identity
        spec = replace(spec, name=f"{spec.name}-s{2.0 * float(opt['seat']):g}", seat_radius_mm=float(opt["seat"]), seat_land=True)
    if "stub" in opt:                                      # the same joint on a longer stub: the coupling moves further from the knuckle
        stub = tuple(float(v) for v in opt["stub"].split(","))
        spec = replace(spec, name=f"{spec.name}-ls{stub[1]:g}")
        specimen.STUBS = (stub,)
    priv = c["priv"].parent / spec.name
    (priv / "public_draft").mkdir(parents=True, exist_ok=True)
    record = json.loads((c["priv"] / "candidate_full.json").read_text(encoding="utf-8"))     # the candidate's stored speed and aerodynamic resultant
    record.pop("specimen", None)                           # its own specimen is built here, not the candidate's recorded one
    (priv / "candidate_full.json").write_text(json.dumps(record), encoding="utf-8")
    variant = {**c, "spec": spec, "priv": priv, "pub": priv / "public_draft"}
    cd.setup = lambda _argv: variant                                                   # the two tools below then work on the variant
    if opt.get("only") != "case":                         # --only=case: the specimen exists, its load case is written again
        specimen.main(argv)
    load_case.main(argv, check=False, hardware=opt.get("hw"))


if __name__ == "__main__":
    main(sys.argv[1:])
