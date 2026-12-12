"""Reopen the selected design's STEP files with the CAD kernel: units, solid count, volume, bounds. Numbers only.

    ./venv/bin/python reports/prototype_13in_20261118/profile_assembly_20261205/tools/step_check.py A1

The three part files the generator exported (rotor frame) and the two assembly files SolidWorks exported
(``sw_assembly.py``: open and folded) are imported again. A part must come back as one valid solid with the volume
and the bounds its record names; an assembly must hold fifteen solids whose volumes add up to the parts'. Lengths
are compared in millimetres: a file read in another unit would miss by a factor of a thousand. Writes ``step_reopen.json``.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alt  # noqa: E402
from pyfoldable.prototype import cad, clevis  # noqa: E402


def read(b3d, path: Path) -> dict:
    shape = b3d.import_step(str(path))
    solids = shape.solids()
    bb = shape.bounding_box()
    return {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size, "solids": len(solids),
            "valid": bool(all(s.is_valid for s in solids)), "volume_mm3": float(sum(clevis.volume(s) for s in solids)),      # the accurate integral: the default one is 0.2 % low on these skins
            "size_mm": [float(bb.size.X), float(bb.size.Y), float(bb.size.Z)]}


def main(key: str):
    b3d = cad._b3d()
    c = alt.context(key)
    a = json.loads((c["out"] / "alternative_full.json").read_text(encoding="utf-8"))
    sw_dir = alt.PRIVATE / f"solidworks_{key}"
    sw = json.loads((sw_dir / "sw_report.json").read_text(encoding="utf-8"))
    out = {"schema": "pyfoldable.prototype.step_reopen/1", "physical_qualification": False, "design": a["name"], "key": key, "kernel": "OCC through build123d",
           "parts": {}, "assemblies": {}}
    for name, meta in a["files"].items():
        r = read(b3d, c["out"] / "step" / name)
        size = [hi - lo for lo, hi in zip(*meta["bounds_mm"])]
        r |= {"recorded_volume_mm3": meta["volume_mm3"], "volume_difference_mm3": r["volume_mm3"] - meta["volume_mm3"], "same_bytes_as_recorded": r["sha256"] == meta["sha256"],
              "size_difference_mm": [x - y for x, y in zip(r["size_mm"], size)], "size_mm": "private: a blade part's extents (compared with the record, difference beside this)",
              "ok": bool(r["solids"] == 1 and r["valid"] and abs(r["volume_mm3"] - meta["volume_mm3"]) < 1e-3 * meta["volume_mm3"])}
        out["parts"][name] = r
    count = {"gobek": 1, "ic_kanat": 2, "dis_kanat": 2, "burc_S5": 2, "pul_5p3x12x1": 4, "civata_M5_bombe": 2, "somun_M5_ince": 2}
    expected = sum(n * sw["parts"][p]["volume_mm3"] for p, n in count.items())
    for name in ("rotor_acik.step", "rotor_katli.step"):
        r = read(b3d, sw_dir / name)
        r |= {"expected_solids": sum(count.values()), "expected_volume_mm3": expected, "volume_difference_mm3": r["volume_mm3"] - expected,
              "ok": bool(r["solids"] == sum(count.values()) and r["valid"] and abs(r["volume_mm3"] - expected) < 1e-3 * expected)}
        if name == "rotor_acik.step":                                  # the unit check the size gave, without the size: the open rotor is as long as its diameter
            r["length_minus_rotor_diameter_mm"] = r["size_mm"][1] - c["d"].planform.diameter_mm
        r["size_mm"] = "private: the extents of the open and packed rotor give the source blade's chord at the joint back"
        out["assemblies"][name] = r
    out["all_ok"] = all(r["ok"] for g in ("parts", "assemblies") for r in out[g].values())
    (alt.HERE / "step_reopen.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    for g in ("parts", "assemblies"):
        for n, r in out[g].items():
            print(n, "ok" if r["ok"] else "NOT OK", r["solids"], "solids", f"{r['volume_mm3']:.1f} mm3 (difference {r['volume_difference_mm3']:+.2f})",
                  r.get("size_difference_mm") or r.get("length_minus_rotor_diameter_mm") or "")


if __name__ == "__main__":
    main(sys.argv[1])
