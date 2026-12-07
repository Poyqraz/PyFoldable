"""The owner-private bundle of this record: one zip with a manifest. Nothing is sent anywhere.

    python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/bundle_private.py

Into ``outputs/private/bundle_tip_fold_refinement.zip`` (git-ignored) go: the private folder of this record
(``outputs/private/tip_fold_refinement_20261206/``: T1, T2 and C1 with their STEP files and hub parts, the tip tables and
figures, the fold-end and relief lengths, the SolidWorks package of C1 with its captures and STEP re-exports, the tip
samples and the slicing study without its scratch ``work`` folder), the private specimen draft of C1
(``outputs/private/source/candidates/<name>/``) and this public record for reference. ``manifest.json`` inside the zip
lists every file with size and SHA-256 and names the before/after image set; the zip is tested after writing. Earlier
bundles are not touched. The specimen files are a draft: no package was issued (the layout cannot show the stop).
"""
import hashlib
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
PRIVATE = REPO / "outputs/private/tip_fold_refinement_20261206"
SPECIMEN = "SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-env36-s14-fl8-tip4-fs100"
OUT = REPO / "outputs/private/bundle_tip_fold_refinement.zip"
SKIP_PARTS = {"work", "__pycache__", "run_to_run"}
SW = "private/solidworks_C1/goruntuler/"
IMAGE_SET = {                                                    # B3 and C1 in the same view and scale where both are named
    "full distal blade": [SW + "uc_tam_dis_kanat_B3.png", SW + "uc_tam_dis_kanat_C1.png"],
    "enlarged tip, plan": [SW + "uc_yakin_B3.png", SW + "uc_yakin_C1.png"],
    "enlarged tip, along the chord": [SW + "uc_yakin_onden_B3.png", SW + "uc_yakin_onden_C1.png"],
    "tip read back from the STEP solids (plan, leading edge, side; end view)": ["private/fig_tip_plan_edge_side.png", "private/fig_tip_end_view.png"],
    "contact region, cut at the knuckle's mid-height (B3 at its first contact, C1 on its stop)": ["private/fig_contact_B3_C1.png", SW + "mafsal_katli_kesit_B3.png",
                                                                                                  SW + "mafsal_katli_kesit_C1.png", SW + "mafsal_katli_kesit_genis_C1.png"],
    "open joint: bite, pad and facet": [SW + "mafsal_acik_C1.png", SW + "mafsal_acik_pabuc_C1.png", SW + "mafsal_acik_yuzey_C1.png"],
    "usable folded pose (the stop, 100.0 deg)": [SW + "katli_C1.png", SW + "13_katli_ust.png", SW + "14_katli_mafsal_ust.png"],
    "assembly": [SW + "montaj_C1.png", SW + "17_patlatilmis_genel.png"],
}


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    roots = [(PRIVATE, "private"), (HERE, "record"), (REPO / "outputs/private/source/candidates" / SPECIMEN, f"specimen_draft/{SPECIMEN}")]
    files = []
    for root, name in roots:
        for f in sorted(root.rglob("*")):
            if f.is_file() and not SKIP_PARTS & set(f.relative_to(root).parts) and not f.name.startswith("~$"):
                files.append((f, f"{name}/{f.relative_to(root).as_posix()}"))
    names = {arc for _, arc in files}
    missing = sorted(x for group in IMAGE_SET.values() for x in group if x not in names)
    if missing:
        raise SystemExit(f"image set: not in the bundle: {missing}")
    manifest = {"kind": "pyfoldable.prototype.private_bundle/1", "record": "tip_fold_refinement_20261206", "physical_qualification": False,
                "status": "owner-private: source-derived geometry; not for publication; nothing printed, nothing sent",
                "specimen": "a draft: its layout cannot show the folded-position stop (the facet falls on the edge gauge); no package issued",
                "left_out": sorted(SKIP_PARTS), "image_set": IMAGE_SET,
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
