"""The owner-private engineering bundle of this record: the source-derived candidates' own geometry, specimens, model
inputs and results, for an engineer who has to inspect and rerun the cases.

    ./venv/bin/python reports/prototype_13in_20261118/rotor_loads_20261203/tools/bundle.py [--work '<solver work root, Windows path>']
    ... bundle.py --name bundle_seat_retention --specimens a,b,c --extra outputs/private/seat_specimen_20261204 --record seat_retention_20261204 [--work ...]

``--name``, ``--specimens`` (comma separated), ``--extra`` (a private folder copied whole, e.g. a specimen package) and
``--record`` (the public record whose folder is copied for reference) make a second bundle beside the first; without
them this writes the bundle of this record exactly as before. An existing bundle of another name is never touched.

Writes ``outputs/private/bundle_rotor_loads/`` (git-ignored: it holds geometry derived from the owner's PE0 file) and
``outputs/private/bundle_rotor_loads.zip``. Per specimen: the two hinge STEP files, ``fe_geometry.json``,
``rotor_case.json``, ``fe_rotor.json`` (every run with its APDL text), the candidate's full-blade STEP files and its
full record where they exist, the specimen meshes for printing, and for the reference run the solver's input files
when ``--work`` points at the solver's work root. Then: SHA-256 of every file (``manifest.json``), every STEP file
reopened by the CAD kernel (``reopen_check.json``), the archive tested and its members' hashes compared.

Nothing here is published: the public record is ``README.md`` and ``candidates/*/fe_summary.json``.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
PRIV = REPO / "outputs/private/source/candidates"
PUB = HERE.parent / "real_profile_20261202" / "candidates"
OUT = REPO / "outputs/private/bundle_rotor_loads"
SPECIMENS = ("SB-h231-p8-t20-c18-fwd55-r73", "SB-h231-p8-t20-c18-fwd55-r73-rf2", "SB-h231-p8-t20-c18-fwd55-r73-rf4", "SB-h231-p8-t20-c18-fwd55-r73-ls28",
             "SB-h231-p6-t20-c18-back40-r73", "B-h231-interface")
TOOLS = (HERE / "tools", HERE.parent / "ct4_test_readiness_20261127/tools/fe_cases.py", HERE.parent / "clevis_development_20261126/tools/fe_mapdl.py",
         REPO / "pyfoldable/prototype/rotor_fe.py", REPO / "outputs/review/fe_rotor.ps1")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main(argv):
    global OUT

    def arg(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default
    work = arg("--work")                                                      # the solver's work root, as a Windows path
    OUT = REPO / "outputs/private" / arg("--name", OUT.name)
    specimens = tuple(arg("--specimens").split(",")) if arg("--specimens") else SPECIMENS
    record = HERE.parent / arg("--record", HERE.name)
    if OUT.exists():
        shutil.rmtree(OUT)
    notes = {}
    for name in specimens:
        src = next((b / name for b in (PRIV, PUB) if (b / name / f"fe_{name.lower()}" / "fe_rotor.json").exists()), PRIV / name)
        fe = src / f"fe_{name.lower()}"
        if not (fe / "fe_rotor.json").exists():
            notes[name] = "no contact-model-3 runs: not in the bundle"
            continue
        dst = OUT / name
        (dst / "fe").mkdir(parents=True)
        for f in sorted(fe.glob("*")):
            if f.is_file() and f.suffix in (".step", ".json"):
                shutil.copy2(f, dst / "fe" / f.name)
        for sub, pats in (("specimen", ("*.stl", "*.json")), ("step", ("*.step",))):
            for pat in pats:
                for f in sorted((src / sub).glob(pat)) if (src / sub).exists() else []:
                    (dst / sub).mkdir(exist_ok=True)
                    shutil.copy2(f, dst / sub / f.name)
        for f in ("candidate_full.json", "rotor.png"):
            if (src / f).exists():
                shutil.copy2(src / f, dst / f)
        runs = json.loads((fe / "fe_rotor.json").read_text(encoding="utf-8"))["runs"]
        for more in sorted(fe.glob("fe_rotor_*.json")):                # a second solver lane's run file of the same specimen
            runs.update(json.loads(more.read_text(encoding="utf-8"))["runs"])
        label = next((k for k in ("rotor_x", "rotor_h06_x", "rotor", "rotor_h06") if (runs.get(k) or {}).get("converged")), "rotor")
        ref = runs.get(label) or {}
        deck = dst / "deck_reference"
        deck.mkdir()
        (deck / "RUN.txt").write_text(f"reference run: {label}; input order: prep.inp (reads mesh.inp, contact.inp, coupling.inp, extras.inp), "
                                      "solve.inp, post.inp", encoding="utf-8")
        for part in ("prep", "solve", "post"):
            (deck / f"{part}.inp").write_text((ref.get("apdl") or {}).get(part, "! this run has no stored input\n"), encoding="utf-8")
        folder = (ref.get("apdl") or {}).get("work_folder")
        got = []
        if work and folder:
            # the solver's work folders are on the Windows side: copied through PowerShell, to the deck folder's Windows path
            target = subprocess.run(["wslpath", "-w", str(deck)], capture_output=True, text=True).stdout.strip()
            subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                            f"Get-ChildItem '{work}' -Directory | ForEach-Object {{ $d = Join-Path $_.FullName '{folder}'; if (Test-Path $d) {{ "
                            f"'mesh.inp','contact.inp','coupling.inp','extras.inp' | ForEach-Object {{ $f = Join-Path $d $_; if (Test-Path $f) {{ "
                            f"Copy-Item $f '{target}' }} }} }} }}"], capture_output=True, text=True)
            got = [f for f in ("mesh.inp", "contact.inp", "coupling.inp", "extras.inp") if (deck / f).exists()]
        notes[name] = {"runs": {k: bool(v.get("converged")) for k, v in runs.items()}, "reference_deck": sorted(got) or
                       "prep/solve/post text only: the mesh and contact input files are rebuilt by tools/fe_rotor.py (gmsh) from the STEP files"}
    tools = OUT / "tools"
    tools.mkdir(parents=True)
    for t in TOOLS:
        if t.is_dir():
            for f in sorted(t.glob("*.py")):
                shutil.copy2(f, tools / f.name)
        elif t.exists():
            shutil.copy2(t, tools / t.name)
    if record != HERE:                                             # the other record's own tools and its public files, for reference
        for f in sorted((record / "tools").glob("*.py")):
            shutil.copy2(f, tools / f.name)
        shutil.copytree(record, OUT / "public_record", ignore=shutil.ignore_patterns("__pycache__"))
    if arg("--extra"):
        extra = REPO / arg("--extra")
        shutil.copytree(extra, OUT / extra.name, ignore=shutil.ignore_patterns("__pycache__"))
        notes[extra.name] = "copied whole (its own MANIFEST.json and reopen_check.json are inside)"
    head = subprocess.run(["git", "-c", "safe.directory=*", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    (OUT / "README_BUNDLE.md").write_text(f"""# Private engineering bundle: {'rotor loads, pin retention, stop root' if record == HERE else record.name} (PyFoldable)

Owner-private. It holds solids and records derived from the owner's PE0 file; do not publish or forward it without the owner's decision.
Repository commit at bundling: `{head}` (the library code, `pyfoldable/prototype/`, is in the repository at that commit; `tools/` here
are the report tools as they were at bundling). Public report: `reports/prototype_13in_20261118/{record.name}/README.md`
(a copy of that record's public folder is under `public_record/` when this bundle belongs to a later record; a private
folder named with `--extra`, such as a specimen package, is copied whole).

Per specimen folder:
- `fe/*_catal_hinge.step` (clevis part) and `fe/*_dil_hinge.step` (tongue part): the specimen in the hinge frame (x chord toward the trailing
  edge, y span outboard, z pin axis; origin on the pin axis at the tongue mid-plane; mm). The pin, its head and its retainer are made by the tool.
- `fe/fe_geometry.json` (dimensions, identities, print axes), `fe/rotor_case.json` (external loads as six components about the origin, per load
  point; pin hardware; probe regions; load application point), `fe/fe_rotor.json` (every contact-model-3 run: case identity, APDL text, load
  checks, reactions, contact sharing, pin sections, zone and probe stresses), `fe/fe_cases.json` where present (the earlier single-tab model).
- `step/` (full blades, hub, pin, clip, rotor open and folded) and `candidate_full.json` where the candidate has them; `specimen/` (meshes in
  print orientation and the specimen record). A design model: not an issued kit, not sliced by the operator, not printed.
- `deck_reference/`: the reference run named in `RUN.txt`: its `prep.inp`, `solve.inp`, `post.inp` and, where listed in `manifest.json`, the
  `mesh.inp`, `contact.inp`, `coupling.inp` and `extras.inp` they read.

To rerun a case (Windows Python with gmsh and PyMAPDL, ANSYS MAPDL 25.1):
`python tools/fe_rotor.py <specimen>/fe <work folder> list` then `... <label>[,<label>] port=50700 nproc=6`.
The runs took 10 to 15 minutes each on a 16 GB machine at the 0.9 mm study mesh. Units mm, N, MPa. Exploratory stiffness and allowables;
physical qualification is false. `reopen_check.json`: every STEP file reopened by the CAD kernel, with solid count, volume and bounding box.
""", encoding="utf-8")
    # ---- every STEP file reopened by the kernel
    from pyfoldable.prototype import cad
    b3d = cad._b3d()
    reopened = {}
    for f in sorted(OUT.rglob("*.step")):
        try:
            shape = b3d.import_step(str(f))
            solids = shape.solids()
            bb = shape.bounding_box()
            reopened[str(f.relative_to(OUT))] = {"solids": len(solids), "volume_mm3": float(sum(s.volume for s in solids)),
                                                 "size_mm": [float(bb.size.X), float(bb.size.Y), float(bb.size.Z)], "valid": bool(all(s.is_valid for s in solids))}
        except Exception as exc:                                    # a file that does not reopen is said, not dropped
            reopened[str(f.relative_to(OUT))] = {"error": f"{type(exc).__name__}: {exc}"[:200]}
    (OUT / "reopen_check.json").write_text(json.dumps(reopened, indent=1) + "\n", encoding="utf-8")
    files = {str(f.relative_to(OUT)): {"sha256": sha(f), "bytes": f.stat().st_size} for f in sorted(OUT.rglob("*")) if f.is_file()}
    manifest = {"kind": "pyfoldable.prototype.private_bundle/1", "commit": head, "physical_qualification": False, "specimens": notes, "files": files}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    zpath = OUT.with_suffix(".zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(OUT.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(OUT.parent))
    with zipfile.ZipFile(zpath) as z:
        bad = z.testzip()
        mismatch = [n for n, meta in files.items() if hashlib.sha256(z.read(f"{OUT.name}/{n}")).hexdigest() != meta["sha256"]]
    broken = [k for k, v in reopened.items() if "error" in v or not v.get("solids") or not v.get("valid")]
    print("bundle", zpath, f"{zpath.stat().st_size / 1e6:.1f} MB", "| files", len(files), "| archive test", "ok" if bad is None else bad,
          "| hash mismatches", mismatch or "none", "| STEP reopened", len(reopened) - len(broken), "of", len(reopened), "| not reopened", broken or "none")
    print("archive sha256", sha(zpath))
    for k, v in notes.items():
        print(" ", k, v if isinstance(v, str) else v["reference_deck"])
    return zpath


if __name__ == "__main__":
    main(sys.argv[1:])
