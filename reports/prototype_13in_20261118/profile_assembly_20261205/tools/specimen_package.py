"""The owner-private specimen package of the selected design, made by the seat record's package tool on another specimen.

    ./venv/bin/python reports/prototype_13in_20261118/profile_assembly_20261205/tools/specimen_package.py A3 [geometry | verify]

``seat_retention_20261204/tools/package.py`` is run with this record's names: the specimen of ``alt.context(KEY)``
(``design.py specimen KEY``), the package folder ``outputs/private/profile_assembly_20261205/specimen_<KEY>/`` and this
record's ``specimen/`` documents. One revision: the parts are the specimen's own files, checked against its record.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alt  # noqa: E402


def main(key: str, stage: str = "geometry"):
    c = alt.context(key)
    spec = importlib.util.spec_from_file_location("seat_package", alt.HERE.parent / "seat_retention_20261204/tools/package.py")
    pkg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pkg)
    pkg.NAME, pkg.SRC, pkg.OUT, pkg.HERE, pkg.HARDWARE = c["spec"].name, c["priv"], alt.PRIVATE / f"specimen_{key}", alt.HERE, alt.PIVOT
    (alt.HERE / "specimen").mkdir(exist_ok=True)
    {"geometry": pkg.geometry, "verify": pkg.verify}[stage]()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "geometry")
