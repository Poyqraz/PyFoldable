"""The functional joint specimen of a candidate assembled in SolidWorks: fork and tongue with the pivot stack, deployed and at the folded stop.

    python sw_specimen.py --record joint_continuity_20261208 --key S95R --fold-deg 95.0

Needs the rotor of that key built by sw_rotor.py: the pivot hardware parts and their places on the pin are taken from it. The two
specimen bodies are the generator's STEP files in the hinge frame (pin axis z through the origin), written with the STL files of the
specimen package; their volumes are compared with those STL files. Everything is placed by transform (no mates): deployed as
exported, then the tongue turned about the pin axis. Interference in both poses and at small angles around the stop, a section normal
to the pin axis at the height of the stop's contact. Writes <home>/Documents/PyFoldable_CAD/<record>/<KEY>/numune/ (parts, numune.SLDASM saved at the
stop pose, captures, sw_specimen.json). PRIVATE output: to-scale images and lengths of the joint.
"""
import argparse
import hashlib
import inspect
import json
import math
import shutil
import time
import traceback
from pathlib import Path

import numpy as np
import pythoncom
import win32com.client as wc
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--record", required=True)
ap.add_argument("--key", required=True)
ap.add_argument("--fold-deg", type=float, required=True)
args = ap.parse_args()

REPO = Path(__file__).resolve().parents[4]
OUT = Path.home() / "Documents" / "PyFoldable_CAD" / args.record / args.key
SP = OUT / "numune"
design = json.loads((REPO / "outputs" / "private" / args.record / args.key / "alternative_full.json").read_text(encoding="utf-8"))
NAME, pl = design["spec"]["name"], design["placement"]
P, N, E1, E2 = (np.array(pl[n], float) for n in ("pin_point_P", "n_pin_axis", "e1_chord", "e2_span"))
FRAME, SIGN = np.column_stack([E1, E2, N]), float(pl["fold_sign"])            # hinge axes in rotor coordinates
CAND = REPO / "outputs" / "private" / "source" / "candidates" / NAME
FE = CAND / f"fe_{NAME.lower()}"
BODIES = {"catal": "fork (the inner blade's knuckle on a stub)", "dil": "tongue (the outer blade's knuckle on a stub)"}
PIVOT = ("civata_1", "pul_bas_1", "burc_1", "pul_somun_1", "somun_1")
I4, R8, SHOT = pythoncom.VT_BYREF | pythoncom.VT_I4, pythoncom.VT_ARRAY | pythoncom.VT_R8, (1920, 1200)
Z = np.array([0.0, 0.0, 1.0])
out = {"key": args.key, "specimen": NAME, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "fold_deg": args.fold_deg, "steps": [], "failed_or_skipped": [],
       "privacy": "private: to-scale images and lengths of the joint", "frame": "hinge frame: x chord toward the trailing edge, y span outboard, z pin axis",
       "method": "components placed by transform, no mates; whole-assembly interference detection, coincidence not counted"}


def val(x):
    return x() if inspect.ismethod(x) else x


def unit(a):
    a = np.asarray(a, float)
    return a / np.linalg.norm(a)


def rot_z(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def step(name, fn):
    try:
        r = fn()
        out["steps"].append({"step": name, "ok": True})
        print(f"ok   {name}", flush=True)
        return r
    except Exception as exc:
        why = f"{type(exc).__name__}: {exc}"[:600]
        out["steps"].append({"step": name, "ok": False, "error": why})
        out["failed_or_skipped"].append({"step": name, "reason": why})
        print(f"FAIL {name}: {why}\n{traceback.format_exc(limit=4)}", flush=True)
        return None


def stl_volume(path):
    raw = np.fromfile(path, dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), offset=84)
    v = raw["v"].astype(float).reshape(-1, 3, 3)
    return float(abs(np.einsum("ij,ij->i", v[:, 0], np.cross(v[:, 1], v[:, 2])).sum()) / 6.0), len(v)


sw = wc.Dispatch("SldWorks.Application")
sw.Visible = True
mu = sw.GetMathUtility
mu._FlagAsMethod("CreateTransform")
before = sorted(d.GetPathName or d.GetTitle for d in (val(sw.GetDocuments) or []))
if any((d.GetTitle or "").lower().startswith(("rotor.", "numune", "catal", "dil")) for d in (val(sw.GetDocuments) or [])):
    raise SystemExit("a document with one of this script's names is already open; not touching it")
rep = json.loads((OUT / "sw_report.json").read_text(encoding="utf-8"))
if SP.exists():
    shutil.rmtree(SP)
(SP / "girdi_step").mkdir(parents=True)
mine, asm, names, base = [], None, {}, {}


def xf(R, t_mm):
    return mu.CreateTransform(wc.VARIANT(R8, [float(v) for v in list(np.asarray(R).T.ravel()) + [x / 1000.0 for x in t_mm] + [1.0, 0.0, 0.0, 0.0]]))


def read_xf(obj):
    a = obj.ArrayData
    return np.array(a[:9]).reshape(3, 3).T, np.array(a[9:12]) * 1000.0


def hardware_places():
    """Where the pivot stack of blade 1 sits in the built rotor (deployed), brought into the hinge frame."""
    e, w = wc.VARIANT(I4, 0), wc.VARIANT(I4, 0)
    rotor = sw.OpenDoc6(str(OUT / "rotor.SLDASM"), 2, 1 | 2, "", e, w)         # silent, read-only
    if rotor is None:
        raise RuntimeError(f"cannot open rotor.SLDASM: {e.value}")
    try:
        if val(rotor.ConfigurationManager.ActiveConfiguration).Name != "Acik":
            rotor.ShowConfiguration2("Acik")
        places = {}
        for key in PIVOT:
            c = rep["components"][key]
            R, t = read_xf(rotor.GetComponentByName(c["component"]).Transform2)
            places[key] = (c["part"], FRAME.T @ R, FRAME.T @ (t - P))
    finally:
        sw.CloseDoc(rotor.GetTitle)                            # without saving
    out["pivot_stack"] = {k: {"part": p, "along_the_pin_axis_mm": float(t[2]), "off_the_pin_axis_mm": float(math.hypot(t[0], t[1]))} for k, (p, _, t) in places.items()}
    return places


def import_bodies():
    facts = json.loads((FE / "fe_geometry.json").read_text(encoding="utf-8"))
    out["bodies"] = {}
    for name, what in BODIES.items():
        src, local = FE / f"{NAME}_{name}_hinge.step", SP / "girdi_step" / f"{name}.step"
        shutil.copyfile(src, local)                            # SolidWorks reads it from the local workspace, not from the WSL share
        err, open_before = wc.VARIANT(I4, 0), {d.GetTitle for d in (val(sw.GetDocuments) or [])}
        doc = sw.LoadFile4(str(local), "r", sw.GetImportFileData(str(local)), err)
        if doc is None:
            raise RuntimeError(f"LoadFile4 {name}: error {err.value}")
        base[name] = (np.eye(3), np.zeros(3))
        if doc.GetType == 2:                                   # the file carries a product structure: an assembly of one part comes back
            comps = [c for c in (doc.GetComponents(False) or []) if val(c.GetModelDoc2).GetType == 1]
            if len(comps) != 1:
                raise RuntimeError(f"{name}: {len(comps)} parts in the imported file, one expected")
            base[name] = read_xf(comps[0].Transform2)          # where that part sits in the file's own frame, the hinge frame
            doc = val(comps[0].GetModelDoc2)
            if doc.SaveAs3(str(SP / f"{name}.SLDPRT"), 0, 1) != 0:
                raise RuntimeError(f"{name} not saved")
            wrappers = [d.GetTitle for d in (val(sw.GetDocuments) or []) if d.GetType == 2 and d.GetTitle not in open_before]
            for title in sorted(wrappers, key=lambda t: "." in t):                 # the unsaved top first, then the file's own assembly
                sw.CloseDoc(title)
            e, w = wc.VARIANT(I4, 0), wc.VARIANT(I4, 0)        # closing the wrappers closed their part with them
            doc = sw.OpenDoc6(str(SP / f"{name}.SLDPRT"), 1, 1, "", e, w)
            if doc is None:
                raise RuntimeError(f"{name}: the saved part does not open: {e.value}")
        elif doc.SaveAs3(str(SP / f"{name}.SLDPRT"), 0, 1) != 0:
            raise RuntimeError(f"{name} not saved")
        mine.append(doc.GetTitle)
        bodies = list(doc.GetBodies2(0, False) or [])
        volume = sum(b.GetMassProperties(1.0)[3] for b in bodies) * 1e9
        stl, triangles = stl_volume(CAND / "specimen" / f"{NAME}_{name}.stl")
        out["bodies"][name] = {"what": what, "source": src.name, "source_sha256": hashlib.sha256(local.read_bytes()).hexdigest(), "solid_bodies": len(bodies),
                               "placed_in_the_file_off_identity": bool(np.abs(base[name][0] - np.eye(3)).max() > 1e-12 or np.abs(base[name][1]).max() > 1e-9),
                               "volume_over_the_generators": volume / facts["volumes_mm3"][name], "stl_volume_over_this_solid": stl / volume, "stl_triangles": triangles,
                               "stl_sha256": hashlib.sha256((CAND / "specimen" / f"{NAME}_{name}.stl").read_bytes()).hexdigest()}
        package = json.loads((CAND / "specimen" / "specimen.json").read_text(encoding="utf-8"))["volume_mm3"][name]
        out["bodies"][name]["stl_volume_over_the_packages_record"] = stl / package
        # the two ratios are reported, not required to be 1: the hinge-frame STEP and the print STL need not carry the same stub and flats
        if len(bodies) != 1 or abs(stl / volume - 1.0) > 0.03:
            raise RuntimeError(f"{name}: not the body of the package: {out['bodies'][name]}")


def assemble(places):
    global asm
    asm = sw.NewDocument(sw.GetUserPreferenceStringValue(9), 0, 0.0, 0.0)
    if asm.SaveAs3(str(SP / "numune.SLDASM"), 0, 1) != 0:
        raise RuntimeError("assembly not saved")
    layout = {name: (SP / f"{name}.SLDPRT", *base[name]) for name in BODIES}
    for key, (part, R, t) in places.items():
        path = OUT / f"{part}.SLDPRT"
        if not any((d.GetPathName or "").lower() == str(path).lower() for d in (val(sw.GetDocuments) or [])):
            e, w = wc.VARIANT(I4, 0), wc.VARIANT(I4, 0)
            doc = sw.OpenDoc6(str(path), 1, 1 | 2, "", e, w)   # the rotor's own hardware parts, read-only
            if doc is None:
                raise RuntimeError(f"cannot open {part}: {e.value}")
            mine.append(doc.GetTitle)
        layout[key] = (path, R, t)
    sw.ActivateDoc3(asm.GetTitle, False, 0, wc.VARIANT(I4, 0))
    for key, (path, R, t) in layout.items():
        c = asm.AddComponent5(str(path), 0, "", False, "", 0.0, 0.0, 0.0)
        if c is None:
            raise RuntimeError(f"component {key} not added")
        c.Select2(False, 0)
        val(asm.UnfixComponent)
        c.Transform2 = xf(R, t)
        asm.ClearSelection2(True)
        names[key] = c.Name2
    val(asm.EditRebuild3)
    for key, (_, R, t) in layout.items():
        Rg, tg = read_xf(asm.GetComponentByName(names[key]).Transform2)
        if np.abs(Rg - R).max() > 1e-9 or np.abs(tg - t).max() > 1e-6:
            raise RuntimeError(f"{key}: the transform did not take")
    out["components"] = names


def interference():
    mgr = asm.InterferenceDetectionManager
    mgr.TreatCoincidenceAsInterference = False
    hits = []
    for it in (val(mgr.GetInterferences) or []):
        box = np.array(val(val(it.GetInterferenceBody).GetBodyBox)) * 1e3
        c = (box[:3] + box[3:]) / 2
        hits.append({"components": sorted(k.Name2 for k in (val(it.Components) or [])), "volume_mm3": it.Volume * 1e9, "centre_mm": [float(x) for x in c],
                     "distance_from_the_pin_axis_mm": float(math.hypot(c[0], c[1])), "polar_deg": float(math.degrees(math.atan2(c[1], c[0])) % 360.0),
                     "box_extent_mm": [float(x) for x in box[3:] - box[:3]]})
    val(mgr.Done)
    return hits


def turn(deg):
    R, t = rot_z(SIGN * deg) @ base["dil"][0], rot_z(SIGN * deg) @ base["dil"][1]
    asm.GetComponentByName(names["dil"]).Transform2 = xf(R, t)
    val(asm.EditRebuild3)
    Rg, tg = read_xf(asm.GetComponentByName(names["dil"]).Transform2)
    if np.abs(Rg - R).max() > 1e-9 or np.abs(tg - t).max() > 1e-6:
        raise RuntimeError(f"the tongue is not at {deg} deg")


def orient(toward_viewer, up):
    w = unit(toward_viewer)
    u = unit(np.asarray(up, float) - (np.asarray(up, float) @ w) * w)
    M = np.vstack([np.cross(u, w), u, w])
    asm.ActiveView.Orientation3 = mu.CreateTransform(wc.VARIANT(R8, [float(v) for v in list(M.T.ravel()) + [0, 0, 0, 1, 0, 0, 0]]))
    return M


def shot(name, toward_viewer, up, centre_mm=None, width_mm=None):
    M = orient(toward_viewer, up)
    if width_mm is None:
        val(asm.ViewZoomtofit2)
    else:
        c, h = M @ np.asarray(centre_mm, float) * 1e-3, width_mm * 1e-3 * SHOT[1] / SHOT[0]
        asm.ViewZoomTo2(c[0] - width_mm * 5e-4, c[1] - h / 2, 0.0, c[0] + width_mm * 5e-4, c[1] + h / 2, 0.0)
    val(asm.GraphicsRedraw2)
    bmp = SP / f"{name}.bmp"
    if not asm.SaveBMP(str(bmp), *SHOT) or not bmp.exists():
        raise RuntimeError(f"capture {name} not written")
    Image.open(bmp).save(SP / f"{name}.png")
    bmp.unlink()
    out.setdefault("captures", []).append(f"{name}.png")


def poses():
    asm.Extension.HideFeatureManager(True)
    asm.ActiveView.DisplayMode = 5                             # shaded with edges
    turn(0.0)
    out["deployed"] = {"interference": interference()}
    shot("01_acik_izometrik", Z + 0.8 * np.array([1.0, -1.0, 0.0]), Z)
    shot("02_acik_ustten", Z, np.array([0.0, 1.0, 0.0]))
    scan = {}
    for d in (-1.0, -0.1, 0.0, 0.02, 0.05, 0.1, 0.3, 1.0):
        turn(args.fold_deg + d)
        scan[f"{d:+.2f}"] = interference()
        print(f"   stop {d:+.2f} deg:", [(h["components"], round(h["volume_mm3"], 4)) for h in scan[f"{d:+.2f}"]], flush=True)
    out["around_the_stop_by_deg_past_it"] = scan
    out["at_the_stop"] = {"interference": scan["+0.00"]}
    pair = sorted([names["catal"], names["dil"]])
    first = next((d for d, hits in scan.items() if float(d) > 0 and any(h["components"] == pair for h in hits)), None)
    probe = [h for h in scan.get(first, []) if h["components"] == pair]
    out["stop_contact"] = {"first_angle_past_the_stop_with_the_two_bodies_in_each_other_deg": None if first is None else float(first), "pieces_there": len(probe),
                           "pieces_at_0.3_deg": [h for h in scan["+0.30"] if h["components"] == pair]}
    turn(args.fold_deg)
    shot("03_dayanakta_izometrik", Z + 0.8 * np.array([1.0, -1.0, 0.0]), Z)
    shot("04_dayanakta_ustten", Z, np.array([0.0, 1.0, 0.0]))
    at = np.array(out["stop_contact"]["pieces_at_0.3_deg"][0]["centre_mm"]) if out["stop_contact"]["pieces_at_0.3_deg"] else None
    plane = asm.FirstFeature
    while plane is not None and plane.GetTypeName2 != "RefPlane":              # the first default plane: z = 0, the tongue's mid-plane
        plane = plane.GetNextFeature
    # the pad and the facet lie in a cheek's layer, not in the tongue's: the cut is made at the height of the contact found past the stop
    level = 0.0 if at is None else float(at[2])
    out["section"] = {"plane": "normal to the pin axis", "height_along_the_pin_axis_mm": level, "why": "the middle of the contact piece found 0.3 deg past the stop"}
    for reverse, tag, toward in ((False, "", Z), (True, "_karsi", -Z)):
        d = val(asm.ModelViewManager.CreateSectionViewData)
        d.FirstPlane = plane
        d.FirstOffset = level * 1e-3
        d.FirstReverseDirection = reverse
        if not asm.ModelViewManager.CreateSectionView(d):
            raise RuntimeError("section not created")
        try:
            shot(f"05_dayanakta_kesit_pabuc_yuksekliginde{tag}", toward, np.array([0.0, 1.0, 0.0]), np.zeros(3), 110.0)
            if at is not None:
                shot(f"06_dayanakta_kesit_pabuc_ve_yuzey{tag}", toward, np.array([0.0, 1.0, 0.0]), at, 14.0)
                shot(f"07_dayanakta_kesit_pabuc_ve_yuzey_yakin{tag}", toward, np.array([0.0, 1.0, 0.0]), at, 5.0)
        finally:
            val(asm.ModelViewManager.RemoveSectionView)
    asm.Extension.HideFeatureManager(False)
    if asm.SaveAs3(str(SP / "numune.SLDASM"), 0, 1) != 0:
        raise RuntimeError("assembly not saved at the stop pose")
    out["saved_pose"] = f"the tongue at {args.fold_deg} deg (the stop)"


places = step("pivot stack: places read from the rotor", hardware_places)
if places is not None and step("specimen bodies: imported", import_bodies) is None and not out["failed_or_skipped"]:
    if step("assembly: placed", lambda: assemble(places)) is None and not out["failed_or_skipped"]:
        step("poses: deployed, the stop, section", poses)
if asm is not None:
    sw.CloseDoc(asm.GetTitle)
for title in mine:
    sw.CloseDoc(title)
after = sorted(d.GetPathName or d.GetTitle for d in (val(sw.GetDocuments) or []))
out["documents_as_before"] = before == after
(SP / "sw_specimen.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
print(json.dumps({k: out.get(k) for k in ("failed_or_skipped", "bodies", "stop_contact", "documents_as_before")}, indent=1, default=str)[:3000])
print("deployed", [(h["components"], round(h["volume_mm3"], 4)) for h in (out.get("deployed") or {}).get("interference", [])])
