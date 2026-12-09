"""Does an outer blade touch its inner blade when the pin's in-plane float is taken up? A check on a rotor built by sw_rotor.py.

    python sw_float_check.py --record tip_fold_refinement_20261206 --key C1 [--float-mm 0.19] [--angles 95 99]

Opens rotor.SLDASM read-only and saves nothing. In memory only: both blades are folded to each angle by their fold mates, then outer
blade 1's three mates are suppressed and the blade is put at the folded pose shifted by the float in the plane normal to its pin axis
(toward the hub, away from it, and the two directions across), and SolidWorks' interference detection is run. Writes sw_float_check.json
into the build's folder.
"""
import argparse
import inspect
import json
import math
import time
from pathlib import Path

import numpy as np
import pythoncom
import win32com.client as wc

ap = argparse.ArgumentParser()
ap.add_argument("--record", required=True)
ap.add_argument("--key", required=True)
ap.add_argument("--float-mm", type=float, default=0.19)
ap.add_argument("--angles", type=float, nargs="+", default=[95.0, 99.0])
ap.add_argument("--report", help="where to write the result instead of sw_float_check.json in the build's folder (a baseline run of another build)")
args = ap.parse_args()

REPO = Path(__file__).resolve().parents[4]
OUT = Path.home() / "Documents" / "PyFoldable_CAD" / args.record / args.key
I4 = pythoncom.VT_BYREF | pythoncom.VT_I4
MATES = ("Pim_ekseni_1", "Pim_noktasi_1", "Katlama_acisi_1")
KATLI = wc.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_BSTR, ["Katli"])


def val(x):
    return x() if inspect.ismethod(x) else x


def unit(a):
    a = np.asarray(a, float)
    return a / np.linalg.norm(a)


def rot(axis, deg):
    k, c, s = unit(axis), math.cos(math.radians(deg)), math.sin(math.radians(deg))
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


pl = json.loads((REPO / "outputs" / "private" / args.record / args.key / "alternative_full.json").read_text(encoding="utf-8"))["placement"]
P, N = np.array(pl["pin_point_P"], float), np.array(pl["n_pin_axis"], float)
SIGN = float(pl["fold_sign"])
built = json.loads((OUT / "sw_report.json").read_text(encoding="utf-8"))
name = {k: c["component"] for k, c in built["components"].items()}
inward = -np.array([P[0], P[1], 0.0])                          # from the pin point straight to the rotor axis
hub = unit(inward - (inward @ N) * N)                          # the same, laid into the plane normal to the pin axis
DIRECTIONS = {"toward_the_hub": hub, "away_from_the_hub": -hub, "across_plus": np.cross(N, hub), "across_minus": -np.cross(N, hub)}

sw = wc.Dispatch("SldWorks.Application")
sw.Visible = True
mu = sw.GetMathUtility
mu._FlagAsMethod("CreateTransform")
before = sorted(d.GetPathName or d.GetTitle for d in (val(sw.GetDocuments) or []))
if any((d.GetTitle or "").lower().startswith("rotor.") for d in (val(sw.GetDocuments) or [])):
    raise SystemExit("a document named rotor is already open; not touching it")
e, w = wc.VARIANT(I4, 0), wc.VARIANT(I4, 0)
asm = sw.OpenDoc6(str(OUT / "rotor.SLDASM"), 2, 1 | 2, "", e, w)             # silent, read-only
if asm is None:
    raise SystemExit(f"cannot open rotor.SLDASM: {e.value}")
out = {"key": args.key, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "float_mm": args.float_mm, "cases": [],
       "method": "in memory, on the assembly opened read-only: both blades folded by their mates, then outer blade 1's mates suppressed and the blade set "
                 "to the folded pose plus the shift in the plane normal to its pin axis; whole-assembly interference detection, coincidence not counted"}


def interference():
    mgr = asm.InterferenceDetectionManager
    mgr.TreatCoincidenceAsInterference = False
    hits = []
    for it in (val(mgr.GetInterferences) or []):
        box = np.array(val(val(it.GetInterferenceBody).GetBodyBox)) * 1e3
        c = (box[:3] + box[3:]) / 2 - P                        # where the piece is, seen from the pin point (private: joint dimensions)
        hits.append((sorted(k.Name2 for k in (val(it.Components) or [])), it.Volume * 1e9,
                     {"distance_from_the_pin_axis_mm": float(np.linalg.norm(c - (c @ N) * N)), "along_the_pin_axis_from_P_mm": float(c @ N),
                      "toward_the_hub_mm": float(c @ hub), "across_mm": float(c @ np.cross(N, hub)), "largest_extent_mm": float((box[3:] - box[:3]).max())}))
    val(mgr.Done)
    return hits


def case(deg, label, R, t):
    comp = asm.GetComponentByName(name["dis_kanat_1"])
    comp.Transform2 = mu.CreateTransform(wc.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in list(R.T.ravel()) + list(t / 1000.0) + [1, 0, 0, 0]]))
    val(asm.EditRebuild3)
    a = asm.GetComponentByName(name["dis_kanat_1"]).Transform2.ArrayData
    took = float(max(np.abs(np.array(a[:9]).reshape(3, 3).T - R).max(), np.abs(np.array(a[9:12]) * 1000.0 - t).max()))
    hits = interference()
    pair = sorted([name["dis_kanat_1"], name["ic_kanat_kok_1"]])
    with_inner = [v for names, v, _ in hits if names == pair]
    out["cases"].append({"fold_deg": deg, "shift": label, "pose_set_error": took, "outer_blade_1_against_its_inner_blade": bool(with_inner),
                         "pieces": len(with_inner), "volume_mm3": sum(with_inner), "where": [w for names, _, w in hits if names == pair],
                         "other_pairs_with_outer_blade_1": [{"components": n, "volume_mm3": v} for n, v, _ in hits if name["dis_kanat_1"] in n and n != pair]})
    print(out["cases"][-1], flush=True)


try:
    asm.ShowConfiguration2("Katli")
    for deg in list(args.angles) + [built["fold_end"]["deg"] + 0.3]:
        for m in MATES:                                        # mates on: fold both blades to the angle
            asm.FeatureByName(m).SetSuppression2(1, 3, KATLI)
        for m in ("Katlama_acisi_1", "Katlama_acisi_2"):
            asm.Parameter(f"D1@{m}").SetSystemValue3(math.radians(deg), 1, None)
        val(asm.EditRebuild3)
        R = rot(N, SIGN * deg)
        t = P - R @ P
        for m in MATES:                                        # mates off for blade 1 (in memory): it can now sit off its pin
            asm.FeatureByName(m).SetSuppression2(0, 3, KATLI)
        val(asm.EditRebuild3)
        case(deg, "none", R, t)
        if deg in args.angles:
            for label, d in DIRECTIONS.items():
                case(deg, label, R, t + args.float_mm * d)
    out["last_block"] = "the last angle (fold end + 0.3 deg, no shift) is a control: it must find the stop contact that the build's probe finds"
finally:
    sw.CloseDoc(asm.GetTitle)                                  # without saving
after = sorted(d.GetPathName or d.GetTitle for d in (val(sw.GetDocuments) or []))
out["nothing_saved_or_left_open"] = before == after
(Path(args.report) if args.report else OUT / "sw_float_check.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
