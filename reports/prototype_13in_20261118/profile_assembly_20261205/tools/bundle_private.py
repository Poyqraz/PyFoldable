"""The owner-private bundle of this record: one zip with a manifest. Nothing is sent anywhere.

    python reports/prototype_13in_20261118/profile_assembly_20261205/tools/bundle_private.py

Into ``outputs/private/bundle_profile_assembly.zip`` (git-ignored) go: the private folder of this record
(``outputs/private/profile_assembly_20261205/``: alternatives with their STEP files, the profile review and station
tables, the SolidWorks package of the selected design, the specimen package with its slicer projects, the slicing
studies without their scratch ``work`` folders), the private specimen folders of the alternatives
(``outputs/private/source/candidates/<name>/``) and this public record for reference. ``manifest.json`` inside the
zip lists every file with size and SHA-256; the zip is tested after writing. Earlier bundles are not touched.
"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
PRIVATE = REPO / "outputs/private/profile_assembly_20261205"
CANDIDATES = REPO / "outputs/private/source/candidates"
BASE = "SB-h231-p8-t20-c18-fwd55-r73-rf2-s13"
SUFFIXES = ("-q36", "-q36-c14-hr25", "-q36-t26c16-hr30")
OUT = REPO / "outputs/private/bundle_profile_assembly.zip"
SKIP_PARTS = {"work", "__pycache__", "run_to_run"}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    roots = [(PRIVATE, "private"), (HERE, "record")] + [(CANDIDATES / (BASE + s), f"specimens/{BASE + s}") for s in SUFFIXES]
    files = []
    for root, name in roots:
        for f in sorted(root.rglob("*")):
            if f.is_file() and not SKIP_PARTS & set(f.relative_to(root).parts) and not f.name.startswith("~$"):
                files.append((f, f"{name}/{f.relative_to(root).as_posix()}"))
    manifest = {"kind": "pyfoldable.prototype.private_bundle/1", "record": "profile_assembly_20261205", "physical_qualification": False,
                "status": "owner-private: source-derived geometry; not for publication", "left_out": sorted(SKIP_PARTS),
                "files": {arc: {"sha256": sha(f), "bytes": f.stat().st_size} for f, arc in files}}
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f, arc in files:
            z.write(f, arc)
        z.writestr("manifest.json", json.dumps(manifest, indent=1))
    with zipfile.ZipFile(OUT) as z:
        bad, n = z.testzip(), len(z.namelist())
    print("bundle", OUT.name, "| files", n, "| bytes", OUT.stat().st_size, "| sha256", sha(OUT), "| zip test", "ok" if bad is None else bad)


if __name__ == "__main__":
    main()
