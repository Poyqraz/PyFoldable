"""The selected revision through its fold with play: the seat record's motion tool run on this record's joint and pivot.

    ./venv/bin/python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/played.py B3 [stage ...] [--workers N] [--minutes M]

``seat_retention_20261204/tools/motion.py`` (nominal fold of the full blades, the pivot's solids against the folding
body, access along the pin axis, 81 combined play poses each sampled along the fold, export) is run with this record's
joint (``rev.REVISIONS[KEY]``), the catalogue pivot S5C and this record's folder. Nothing of the seat record's own
result is read or carried over: the solids are built here. Records: the private ``motion_full.json`` of the joint's
candidate folder and ``candidates/<name>/motion.json`` here. Rigid nominal solids at sampled states: not a proof
over a continuous range and no measured part.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rev  # noqa: E402
from rev import alt  # noqa: E402
from pyfoldable.prototype import clevis_kit  # noqa: E402


def main(argv):
    key = argv[0]
    spec = importlib.util.spec_from_file_location("seat_motion", alt.HERE.parent / "seat_retention_20261204/tools/motion.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules["seat_motion"] = m          # its worker jobs are pickled by module name
    spec.loader.exec_module(m)
    a = rev.REVISIONS[key]
    m.CHANGES, m.SUFFIX, m.PIVOT, m.HERE = {**alt.SEAT, **a["changes"]}, "-rf2-s13" + a["suffix"], "S5C", rev.HERE
    m.HW = clevis_kit.PIVOT_HARDWARE[m.PIVOT]
    m.PLAY, m.PIN_MM = m.HW["sleeve"]["length_over_knuckle_mm"], m.HW["sleeve"]["outer_diameter_mm"]
    # the stack's play is S5's (0.15 nominal, 0.35 largest), so the tool's three stack positions hold as they are
    m.main(argv[1:])


if __name__ == "__main__":
    main(sys.argv[1:])
