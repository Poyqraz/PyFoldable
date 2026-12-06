"""The owner-private specimen package of a revision, made by the seat record's package tool on this record's specimen.

    ./venv/bin/python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/specimen_package.py B3

``seat_retention_20261204/tools/package.py`` is run with this record's names: the specimen of ``rev.context(KEY)``
(``rev.py specimen KEY``), the catalogue pivot S5C, the package folder
``outputs/private/fold_dynamics_20261205/specimen_<KEY>/`` and this record's ``specimen/`` documents. Added here: the
edge gauge body of the far-side layout (STEP in the assembly frame, STL) and the slicing study of the revision
(``slicer_<KEY>/`` without its scratch folders). Then the package is verified (hashes, reopen check) and
``specimen/package_manifest.json`` lists what it holds: names, sizes and hashes only.
"""
import importlib.util
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rev  # noqa: E402
from rev import alt  # noqa: E402


def main(key: str):
    c = rev.context(key)
    spec = importlib.util.spec_from_file_location("seat_package", alt.HERE.parent / "seat_retention_20261204/tools/package.py")
    pkg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pkg)
    name, out = c["spec"].name, rev.PRIVATE / f"specimen_{key}"
    pkg.NAME, pkg.SRC, pkg.OUT, pkg.HERE, pkg.HARDWARE = name, c["priv"], out, rev.HERE, "S5C"
    (rev.HERE / "specimen").mkdir(exist_ok=True)
    pkg.geometry()
    gauge = c["priv"] / f"fe_{name.lower()}" / f"{name}_kenar_mastari_hinge.step"
    if gauge.exists():                                             # the far-side layout's third body
        shutil.copy2(gauge, out / "step" / f"{name}_kenar_mastari_assembly_frame.step")
        shutil.copy2(c["priv"] / "specimen" / f"{name}_kenar_mastari.stl", out / "stl" / f"{name}_kenar_mastari_assembly_frame.stl")
    study = rev.PRIVATE / f"slicer_{key}"
    if not study.exists():
        raise SystemExit(f"no slicing study at {study}: the package would have no print projects")
    shutil.rmtree(out / "slicer", ignore_errors=True)
    shutil.copytree(study, out / "slicer", ignore=shutil.ignore_patterns("work", "tools", "__pycache__"))
    pkg.verify()
    # the package tool also writes its stack schematic into the record; its title names the provisional S5, so it is not published here
    (rev.HERE / "fig_seat_stack.png").unlink(missing_ok=True)


if __name__ == "__main__":
    main(sys.argv[1])
