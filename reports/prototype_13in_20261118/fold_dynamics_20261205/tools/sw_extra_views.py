"""Extra captures and STEP re-exports of a rotor built by sw_rotor.py, with the same views of an earlier build beside them.

    python sw_extra_views.py --record tip_fold_refinement_20261206 --key C1 --against fold_dynamics_20261205/B3

Opens the native files of both builds read-only under <home>/Documents/PyFoldable_CAD and saves none of them. Writes, into the --key
build's folder: goruntuler/uc_*.png, goruntuler/mafsal_*.png, katli/montaj copies, dis_kanat_sw.step, ic_kanat_kok_sw.step (AP214) and
sw_extra_views.json. Two builds use the same file names, so only one of them is open at a time; a comparison is made by framing the
same model-space box in the same view direction, not by zoom-to-fit.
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
ap.add_argument("--against", help="<record>/<key> of the build to show in the same views")
args = ap.parse_args()

REPO = Path(__file__).resolve().parents[4]
BASE = Path.home() / "Documents" / "PyFoldable_CAD"
BUILDS = {args.key: (BASE / args.record / args.key, REPO / "outputs" / "private" / args.record / args.key)}
if args.against:
    BUILDS[args.against.split("/")[1]] = (BASE / Path(args.against), REPO / "outputs" / "private" / Path(args.against))
OUT = BUILDS[args.key][0]
IMG, SHOT = OUT / "goruntuler", (1920, 1200)
I4 = pythoncom.VT_BYREF | pythoncom.VT_I4
X, Y, Z = np.eye(3)
out = {"key": args.key, "against": args.against, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": [], "failed_or_skipped": [], "files": []}


def val(x):
    return x() if inspect.ismethod(x) else x


def unit(a):
    a = np.asarray(a, float)
    return a / np.linalg.norm(a)


def rot(axis, deg):
    k, c, s = unit(axis), math.cos(math.radians(deg)), math.sin(math.radians(deg))
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


def step(name, fn):
    t = time.time()
    try:
        r = fn()
        out["steps"].append({"step": name, "ok": True, "seconds": round(time.time() - t, 1)})
        print(f"ok   {name}", flush=True)
        return r
    except Exception as exc:
        why = f"{type(exc).__name__}: {exc}"[:600]
        out["steps"].append({"step": name, "ok": False, "error": why})
        out["failed_or_skipped"].append({"step": name, "reason": why})
        print(f"FAIL {name}: {why}\n{traceback.format_exc(limit=3)}", flush=True)
        return None


sw = wc.Dispatch("SldWorks.Application")
sw.Visible = True
mu = sw.GetMathUtility
mu._FlagAsMethod("CreateTransform")
before = sorted(d.GetPathName or d.GetTitle for d in (val(sw.GetDocuments) or []))
mine = []


def open_ro(path, kind):
    """Open read-only and silent (kind 1 part, 2 assembly). A document of that name already open is somebody else's: stop."""
    if any((d.GetTitle or "").lower().startswith(path.stem.lower() + ".") or (d.GetTitle or "").lower() == path.stem.lower() for d in (val(sw.GetDocuments) or [])):
        raise RuntimeError(f"a document named {path.name} is already open; not touching it")
    e, w = wc.VARIANT(I4, 0), wc.VARIANT(I4, 0)
    doc = sw.OpenDoc6(str(path), kind, 1 | 2, "", e, w)
    if doc is None:
        raise RuntimeError(f"cannot open {path}: {e.value}")
    mine.append(doc.GetTitle)
    sw.ActivateDoc3(doc.GetTitle, False, 0, wc.VARIANT(I4, 0))
    doc.Extension.HideFeatureManager(True)
    doc.ActiveView.DisplayMode = 5                             # shaded with edges
    return doc


def close(doc):
    doc.Extension.HideFeatureManager(False)
    title = doc.GetTitle
    sw.CloseDoc(title)                                         # closes without saving
    mine.remove(title)


def frame(doc, toward_viewer, up, centre_mm, width_mm):
    """Show the model-space box of that width (and the capture's aspect) around a centre, seen from a direction: the same call frames two
    builds identically. ViewZoomTo2 takes the box in view axes (right, up) measured from the model origin, in metres."""
    w = unit(toward_viewer)
    u = unit(np.asarray(up, float) - (np.asarray(up, float) @ w) * w)
    M = np.vstack([np.cross(u, w), u, w])
    doc.ActiveView.Orientation3 = mu.CreateTransform(wc.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in list(M.T.ravel()) + [0, 0, 0, 1, 0, 0, 0]]))
    val(doc.GraphicsRedraw2)
    c, h = M @ np.asarray(centre_mm, float) * 1e-3, width_mm * 1e-3 * SHOT[1] / SHOT[0]
    doc.ViewZoomTo2(c[0] - width_mm * 5e-4, c[1] - h / 2, 0.0, c[0] + width_mm * 5e-4, c[1] + h / 2, 0.0)
    val(doc.GraphicsRedraw2)
    return doc.ActiveView.Scale2


def shot(doc, name):
    bmp = IMG / f"{name}.bmp"
    if not doc.SaveBMP(str(bmp), *SHOT) or not bmp.exists():
        raise RuntimeError(f"capture {name} not written")
    Image.open(bmp).save(IMG / f"{name}.png")
    bmp.unlink()
    out["files"].append(f"{IMG.name}/{name}.png")


def vertices(doc):
    """The display tessellation's vertices of a part's solid bodies, mm."""
    return np.vstack([np.array(f.GetTessTriangles(True), float).reshape(-1, 3) for b in (doc.GetBodies2(0, False) or []) for f in val(b.GetFaces)]) * 1e3


placement = {k: json.loads((src / "alternative_full.json").read_text(encoding="utf-8"))["placement"] for k, (_, src) in BUILDS.items()}
built = {k: json.loads((folder / "sw_report.json").read_text(encoding="utf-8")) for k, (folder, _) in BUILDS.items()}
scales = out["view_scale_by_capture"] = {}


# ---------------------------------------------------------------- the outer blade: whole and tip, both builds in one frame
def outer_blade():
    pts = {}
    for k, (folder, _) in BUILDS.items():                      # first the extents of both, then the captures in the frames they share
        doc = open_ro(folder / "dis_kanat.SLDPRT", 1)
        pts[k] = vertices(doc)
        close(doc)
    everything = np.vstack(list(pts.values()))
    tip = float(everything[:, 1].max())
    end = everything[everything[:, 1] > tip - 30.0]
    lo, hi, tlo, thi = everything.min(0), everything.max(0), end.min(0), end.max(0)
    views = {"uc_tam_dis_kanat": (Z, -X, (lo + hi) / 2, 1.12 * max(hi[1] - lo[1], 1.6 * (hi[0] - lo[0]))),      # plan: along the rotor axis, span to the right
             "uc_yakin": (Z, -X, (tlo + thi) / 2, 1.25 * max(thi[1] - tlo[1], 1.6 * (thi[0] - tlo[0]))),
             "uc_yakin_onden": (-X, Z, (tlo + thi) / 2, 1.25 * max(thi[1] - tlo[1], 1.6 * (thi[2] - tlo[2])))}  # from in front of the leading edge, along the chord
    out["outer_blade_frames"] = {n: {"toward_viewer": v[0].tolist(), "up": v[1].tolist(), "width_mm": float(v[3])} for n, v in views.items()}
    out["tip_region"] = "the outer 30 mm: everything beyond the tip radius minus 30 mm (the larger tip radius of the two builds)"
    for k, (folder, _) in BUILDS.items():
        doc = open_ro(folder / "dis_kanat.SLDPRT", 1)
        for n, v in views.items():
            scales[f"{n}_{k}"] = frame(doc, *v)
            shot(doc, f"{n}_{k}")
        if k == args.key:
            export(doc, "dis_kanat_sw.step")
        close(doc)


def export(doc, name):
    """STEP AP214 of a native part; the application's AP setting is put back afterwards."""
    was = sw.GetUserPreferenceIntegerValue(75)                 # swStepAP
    sw.SetUserPreferenceIntegerValue(75, 214)
    try:
        code = doc.SaveAs3(str(OUT / name), 0, 1)
    finally:
        sw.SetUserPreferenceIntegerValue(75, was)
    head = (OUT / name).read_bytes()[:3000].decode("latin-1") if (OUT / name).exists() else ""
    schema = "AP214 (AUTOMOTIVE_DESIGN)" if "AUTOMOTIVE_DESIGN" in head else "AP203 (CONFIG_CONTROL_DESIGN)" if "CONFIG_CONTROL_DESIGN" in head else "not recognised"
    out.setdefault("step_exports", {})[name] = {"save_code": code, "schema_in_the_file": schema, "step_ap_setting_before_and_restored": was}
    if code != 0 or "AP214" not in schema:
        raise RuntimeError(f"{name}: save code {code}, schema {schema}")
    out["files"].append(name)


def inner_blade():
    doc = open_ro(OUT / "ic_kanat_kok.SLDPRT", 1)
    try:
        export(doc, "ic_kanat_kok_sw.step")
    finally:
        close(doc)


# ---------------------------------------------------------------- the joint in the assembly
def joint(k):
    folder, _ = BUILDS[k]
    pl, rep = placement[k], built[k]
    P, N, E1 = (np.array(pl[n], float) for n in ("pin_point_P", "n_pin_axis", "e1_chord"))
    sign, fold = float(pl["fold_sign"]), float(rep["fold_end"]["deg"])
    comp = {key: c["component"] for key, c in rep["components"].items()}
    asm = open_ro(folder / "rotor.SLDASM", 2)
    info = out.setdefault("joint", {})[k] = {"folded_angle_deg": fold, "rebuild_errors_whats_wrong_count_when_opened": val(asm.Extension.GetWhatsWrongCount)}
    try:
        asm.ShowConfiguration2("Katli")
        val(asm.EditRebuild3)
        # where do outer and inner blade 1 first meet? fold a little past the end (in memory only) and ask for the interference body
        probes, centre = [], None
        for extra in (0.3, 0.6, 1.0, 2.0):
            for m in ("Katlama_acisi_1", "Katlama_acisi_2"):
                asm.Parameter(f"D1@{m}").SetSystemValue3(math.radians(fold + extra), 1, None)
            val(asm.EditRebuild3)
            mgr = asm.InterferenceDetectionManager
            mgr.TreatCoincidenceAsInterference = False
            for it in (val(mgr.GetInterferences) or []):
                names = sorted(c.Name2 for c in (val(it.Components) or []))
                if names == sorted([comp["dis_kanat_1"], comp["ic_kanat_kok_1"]]):
                    box = np.array(val(val(it.GetInterferenceBody).GetBodyBox)) * 1e3
                    centre = (box[:3] + box[3:]) / 2
                    probes.append({"folded_past_the_end_by_deg": extra, "volume_mm3": it.Volume * 1e9, "extent_mm": [round(float(v), 3) for v in box[3:] - box[:3]]})
            val(mgr.Done)
            if centre is not None:
                break
            probes.append({"folded_past_the_end_by_deg": extra, "volume_mm3": 0.0})
        for m in ("Katlama_acisi_1", "Katlama_acisi_2"):
            asm.Parameter(f"D1@{m}").SetSystemValue3(math.radians(fold), 1, None)
        val(asm.EditRebuild3)
        info["first_contact_probe"] = probes
        if centre is None:
            raise RuntimeError(f"{k}: outer and inner blade 1 do not meet within 2 deg past {fold} deg: no corner to look at")
        info["first_contact_distance_from_pin_axis_mm"] = float(np.linalg.norm((centre - P) - ((centre - P) @ N) * N))
        # the folded joint cut at the knuckle's mid height, normal to the pin axis, close on that corner
        d = val(asm.ModelViewManager.CreateSectionViewData)
        d.FirstPlane = asm.GetComponentByName(comp["ic_kanat_kok_1"]).FeatureByName("Mafsal_orta_duzlemi")
        if not asm.ModelViewManager.CreateSectionView(d):
            raise RuntimeError("section not created")
        try:
            scales[f"mafsal_katli_kesit_{k}"] = frame(asm, N, -E1, centre, 26.0)
            shot(asm, f"mafsal_katli_kesit_{k}")
            scales[f"mafsal_katli_kesit_genis_{k}"] = frame(asm, N, -E1, (centre + P) / 2, 90.0)
            shot(asm, f"mafsal_katli_kesit_genis_{k}")
        finally:
            val(asm.ModelViewManager.RemoveSectionView)
        if k == args.key:                                      # the open joint: the corner of the outer blade and the nose of the inner one it will meet
            asm.ShowConfiguration2("Acik")
            val(asm.EditRebuild3)
            on_outer = rot(N, -sign * fold) @ (centre - P) + P  # where that corner of the outer blade is when open
            scales[f"mafsal_acik_{k}"] = frame(asm, N, -E1, (centre + on_outer) / 2, 1.5 * float(np.linalg.norm(centre - on_outer)) + 24.0)
            shot(asm, f"mafsal_acik_{k}")
            for label, c in (("pabuc", on_outer), ("yuzey", centre)):
                scales[f"mafsal_acik_{label}_{k}"] = frame(asm, N, -E1, c, 26.0)
                shot(asm, f"mafsal_acik_{label}_{k}")
    finally:
        close(asm)


step("outer blade: whole and tip, both builds; STEP of the outer blade", outer_blade)
step("STEP of the inner blade", inner_blade)
for key in BUILDS:
    step(f"joint: {key}", lambda: joint(key))
for name, src in ((f"katli_{args.key}.png", "12_katli_izometrik.png"), (f"montaj_{args.key}.png", "01_acik_izometrik.png")):
    if (IMG / src).exists():                                   # the build's own standard views already show these: copies under the asked names
        shutil.copyfile(IMG / src, IMG / name)
        out["files"].append(f"{IMG.name}/{name}")
        out.setdefault("copies_of_standard_views", {})[name] = src
    else:
        out["failed_or_skipped"].append({"step": name, "reason": f"{src} is not in {IMG.name}"})
for title in list(mine):                                       # anything a failed step left open
    sw.CloseDoc(title)
after = sorted(d.GetPathName or d.GetTitle for d in (val(sw.GetDocuments) or []))
out["documents_open_before"], out["documents_open_after"], out["nothing_saved_or_left_open"] = before, after, before == after
out["files"] = [{"file": f, "bytes": (OUT / f).stat().st_size, "sha256": hashlib.sha256((OUT / f).read_bytes()).hexdigest()} for f in out["files"]]
(OUT / "sw_extra_views.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
print(json.dumps({"failed_or_skipped": out["failed_or_skipped"], "files": len(out["files"])}, indent=1))
