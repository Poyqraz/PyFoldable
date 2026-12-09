"""The STEP assembly that sw_rotor.py exported, opened again in SolidWorks: do its bodies have the volumes the generator gave?

    python sw_step_reopen.py --record joint_continuity_20261208 --key S2 [--file rotor_acik.step]

Imports <home>/Documents/PyFoldable_CAD/<record>/<key>/<file> into new in-memory documents, reads every component's solid bodies,
closes them without saving. Printed parts are compared with the generator's volumes (alternative_full.json, hub_<KEY>.json), hardware
with the native parts' volumes in sw_report.json. Writes sw_step_reopen.json beside the report (volume ratios and counts only).
"""
import argparse
import inspect
import json
import time
from pathlib import Path

import pythoncom
import win32com.client as wc

ap = argparse.ArgumentParser()
ap.add_argument("--record", required=True)
ap.add_argument("--key", required=True)
ap.add_argument("--file", default="rotor_acik.step")
args = ap.parse_args()

REPO = Path(__file__).resolve().parents[4]
OUT = Path.home() / "Documents" / "PyFoldable_CAD" / args.record / args.key
I4 = pythoncom.VT_BYREF | pythoncom.VT_I4


def val(x):
    return x() if inspect.ismethod(x) else x


design = json.loads((REPO / "outputs" / "private" / args.record / args.key / "alternative_full.json").read_text(encoding="utf-8"))
hub = json.loads((REPO / "reports" / "prototype_13in_20261118" / args.record / f"hub_{args.key}.json").read_text(encoding="utf-8"))
built = json.loads((OUT / "sw_report.json").read_text(encoding="utf-8"))
generator = {k[:-5]: v["volume_mm3"] for k, v in (design["files"] | hub["files"]).items()}          # dis_kanat, ic_kanat_kok, gobek_alt, gobek_ust (and the unused ones)
native = {name: p["volume_mm3"] for name, p in built["parts"].items()}
expected = {c["component"]: (c["part"], generator.get(c["part"]), native[c["part"]]) for c in built["components"].values()}

sw = wc.Dispatch("SldWorks.Application")
sw.Visible = True
before = {d.GetTitle for d in (val(sw.GetDocuments) or [])}
t0, err = time.time(), wc.VARIANT(I4, 0)
path = OUT / args.file
asm = sw.LoadFile4(str(path), "r", sw.GetImportFileData(str(path)), err)
out = {"key": args.key, "file": args.file, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "loaded": asm is not None, "load_error": err.value, "components": []}
try:
    if asm is None:
        raise SystemExit(f"{args.file} did not load: error {err.value}")
    out["document_type"] = {1: "part", 2: "assembly"}.get(int(val(asm.GetType)), "other")
    comps = list(asm.GetComponents(False) or []) if out["document_type"] == "assembly" else []
    for c in comps:
        bodies = list(c.GetBodies2(0) or [])
        if not bodies:                                         # a sub-assembly node
            continue
        vol = sum(b.GetMassProperties(1.0)[3] for b in bodies) * 1e9
        label = c.Name2.split("/")[-1]
        part, gen, nat = expected.get(label, (None, None, None))
        if part is None:                                       # the import may rename: match by the part name the component name starts with
            hit = [v for k, v in expected.items() if label.lower().startswith(v[0].lower())]
            part, gen, nat = hit[0] if hit else (None, None, None)
        out["components"].append({"component": label, "part": part, "solid_bodies": len(bodies), "volume_mm3": vol,
                                  "ratio_to_the_generators_volume": None if not gen else vol / gen,
                                  "ratio_to_the_native_parts_volume": None if not nat else vol / nat})
    printed = [c for c in out["components"] if c["ratio_to_the_generators_volume"]]
    out["summary"] = {"components_with_a_solid": len(out["components"]), "components_in_the_native_assembly": len(expected),
                      "all_single_solids": all(c["solid_bodies"] == 1 for c in out["components"]),
                      "unmatched_components": [c["component"] for c in out["components"] if c["part"] is None],
                      "printed_parts_largest_deviation_from_the_generator_ratio": max((abs(c["ratio_to_the_generators_volume"] - 1) for c in printed), default=None),
                      "all_parts_largest_deviation_from_the_native_ratio": max((abs(c["ratio_to_the_native_parts_volume"] - 1) for c in out["components"]
                                                                               if c["ratio_to_the_native_parts_volume"]), default=None),
                      "seconds": round(time.time() - t0, 1)}
finally:
    titles = sorted((-int(val(d.GetType)), d.GetTitle) for d in (val(sw.GetDocuments) or []) if d.GetTitle not in before)
    for _, title in titles:                                    # the assembly first; the imported documents were never saved
        sw.CloseDoc(title)
    out["documents_left_open_by_this_check"] = sorted(d.GetTitle for d in (val(sw.GetDocuments) or []) if d.GetTitle not in before)
    for c in out["components"]:                                # the report keeps ratios and counts, not sizes
        c.pop("volume_mm3", None)
    (OUT / "sw_step_reopen.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out.get("summary"), indent=1))
