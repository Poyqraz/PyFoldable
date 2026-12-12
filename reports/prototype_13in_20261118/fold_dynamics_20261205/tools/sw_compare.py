"""Same-view captures of the joint of two rotors built by sw_rotor.py: before and after, and one sheet per view with both.

    python sw_compare.py --record joint_continuity_20261208 --key S2 --against tip_fold_refinement_20261206/C1
    python sw_compare.py --record joint_continuity_20261208 --key S3 --against tip_fold_refinement_20261206/C1 \
        --fill-reference joint_continuity_20261208/S2 --sequence 0 10 30 60 100

Both assemblies are opened read-only from <home>/Documents/PyFoldable_CAD (one at a time: they use the same file names), nothing is
saved. Each view is the same code for both: the view direction is set, then either the same model-space box around the pin point is
framed or the pivot hardware (identical in both) is zoomed on. Sections are cut normal to the span on a plane made in memory.
Writes <view>_<KEY>.png and <view>_yan_yana.png into the --key build's karsilastirma folder, and sw_compare.json beside it.
With --fill-reference (the build whose outer blade lacks the raised tongue fill) the two outer blades are subtracted in memory to
find the fill; views e (the zone along the pin axis from both sides) and sections f (normal to the chord and to the span through the
middle of the raised fill) are added for both builds. With --sequence the --key joint alone is captured from the nut side at those
fold angles (views g, the fold mates set in memory). With --root-round the round at the inboard end of the fold stop's bite is found
on the --key outer blade (a cylindrical face along the pin axis) and shown close, deployed and at the folded stop (views k).
PRIVATE output: a to-scale image shows hardware of known size.
"""
import argparse
import inspect
import json
import math
import time
import traceback
from pathlib import Path

import numpy as np
import pythoncom
import win32com.client as wc
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--record", required=True)
ap.add_argument("--key", required=True)
ap.add_argument("--against", required=True, help="<record>/<key> of the build shown as 'before'")
ap.add_argument("--fill-reference", help="<record>/<key> of the build without the raised tongue fill; adds the views e and f")
ap.add_argument("--sequence", type=float, nargs="*", default=[], help="fold angles in deg for captures of the --key joint alone (views g)")
ap.add_argument("--root-round", action="store_true", help="find the root round of the fold stop's bite on the --key outer blade; adds the views k")
args = ap.parse_args()

REPO = Path(__file__).resolve().parents[4]
BASE = Path.home() / "Documents" / "PyFoldable_CAD"
BEFORE, AFTER = args.against.split("/")[1], args.key
BUILDS = {BEFORE: (BASE / Path(args.against), REPO / "outputs" / "private" / Path(args.against)),
          AFTER: (BASE / args.record / args.key, REPO / "outputs" / "private" / args.record / args.key)}
OUT = BUILDS[AFTER][0]
CMP, SHOT = OUT / "karsilastirma", (1920, 1200)
I4 = pythoncom.VT_BYREF | pythoncom.VT_I4
PIVOT = ("civata_1", "pul_bas_1", "burc_1", "pul_somun_1", "somun_1")
out = {"before": args.against, "after": f"{args.record}/{args.key}", "started": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": [], "failed_or_skipped": [],
       "views": {}, "view_scale": {}, "privacy": "private: to-scale images; nothing of this belongs in the public record"}


def val(x):
    return x() if inspect.ismethod(x) else x


def unit(a):
    a = np.asarray(a, float)
    return a / np.linalg.norm(a)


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
        print(f"FAIL {name}: {why}\n{traceback.format_exc(limit=3)}", flush=True)
        return None


sw = wc.Dispatch("SldWorks.Application")
sw.Visible = True
mu = sw.GetMathUtility
mu._FlagAsMethod("CreateTransform")
before_docs = sorted(d.GetPathName or d.GetTitle for d in (val(sw.GetDocuments) or []))
CMP.mkdir(parents=True, exist_ok=True)
for old in CMP.glob("*.png"):
    old.unlink()
FILL = ROOT = None


def raised_fill():
    """Where the --key outer blade has material that the reference's has not: copies of the two imported bodies, subtracted in memory."""
    design = json.loads((BUILDS[AFTER][1] / "alternative_full.json").read_text(encoding="utf-8"))
    pl, spec = design["placement"], design["spec"]
    P, N, E1, E2 = (np.array(pl[n], float) for n in ("pin_point_P", "n_pin_axis", "e1_chord", "e2_span"))
    if any((d.GetTitle or "").lower().startswith("dis_kanat") for d in (val(sw.GetDocuments) or [])):
        raise RuntimeError("a document named dis_kanat is already open; not touching it")
    copies = []
    for folder in (BASE / Path(args.fill_reference), OUT):
        e, w = wc.VARIANT(I4, 0), wc.VARIANT(I4, 0)
        part = sw.OpenDoc6(str(folder / "dis_kanat.SLDPRT"), 1, 1 | 2, "", e, w)   # silent, read-only
        if part is None:
            raise RuntimeError(f"cannot open {folder / 'dis_kanat.SLDPRT'}: {e.value}")
        try:
            bodies = part.GetBodies2(0, False)
            if len(bodies) != 1:
                raise RuntimeError(f"{len(bodies)} solid bodies in {folder.name}/dis_kanat")
            copies.append(val(bodies[0].Copy))
        finally:
            sw.CloseDoc(part.GetTitle)
    pieces = []
    for a, b, what in ((1, 0, "added"), (0, 1, "removed")):
        bodies, err = val(copies[a].Copy).Operations2(15902, val(copies[b].Copy), 0)                # SWBODYCUT; late binding returns the out value
        for body in bodies or []:
            m = wc.Dispatch(body).GetMassProperties(1.0)
            c = np.array(m[:3]) * 1000.0 - P
            pieces.append({"what": what, "volume_mm3": m[3] * 1e9, "along_chord_mm": float(c @ E1), "along_span_mm": float(c @ E2), "along_pin_mm": float(c @ N)})
        if err:
            raise RuntimeError(f"body subtraction ({what}) gave error {err}")
    # the raised part lies outside the tongue's own layer; slivers of the import tolerance are left out by volume
    raised = [x for x in pieces if x["what"] == "added" and abs(x["along_pin_mm"]) > 0.5 * spec["tongue_mm"] and x["volume_mm3"] > 0.5]
    if not raised:
        raise RuntimeError(f"no added piece outside the tongue layer: {pieces}")
    v = sum(x["volume_mm3"] for x in raised)
    mid = {k: sum(x[k] * x["volume_mm3"] for x in raised) / v for k in ("along_chord_mm", "along_span_mm", "along_pin_mm")}
    reach = spec["lap_radius_mm"] + spec["tail_reach_mm"]
    if not (mid["along_span_mm"] < 0.0 and math.hypot(mid["along_chord_mm"], mid["along_span_mm"]) < reach):
        raise RuntimeError(f"the raised fill is not inboard of the pin inside the lap radius: {mid}")
    out["raised_fill"] = {"reference": args.fill_reference, "pieces_of_the_difference": pieces, "raised_pieces": len(raised), "raised_volume_mm3": v,
                          "middle_of_the_raised_fill_from_the_pin_point": mid, "side": "nut side (+pin axis)" if mid["along_pin_mm"] > 0 else "head side (-pin axis)"}
    return mid


def root_round():
    """The round at the bite's inboard end: cylindrical faces along the pin axis with the specified radius on the --key outer blade."""
    design = json.loads((BUILDS[AFTER][1] / "alternative_full.json").read_text(encoding="utf-8"))
    pl, radius = design["placement"], design["spec"].get("fold_stop_root_mm")
    P, N, E1, E2 = (np.array(pl[n], float) for n in ("pin_point_P", "n_pin_axis", "e1_chord", "e2_span"))
    if not radius:
        raise RuntimeError("this design has no fold_stop_root_mm")
    if any((d.GetTitle or "").lower().startswith("dis_kanat") for d in (val(sw.GetDocuments) or [])):
        raise RuntimeError("a document named dis_kanat is already open; not touching it")
    e, w = wc.VARIANT(I4, 0), wc.VARIANT(I4, 0)
    part = sw.OpenDoc6(str(OUT / "dis_kanat.SLDPRT"), 1, 1 | 2, "", e, w)           # silent, read-only
    if part is None:
        raise RuntimeError(f"cannot open dis_kanat.SLDPRT: {e.value}")
    found = []
    try:
        for face in (val(part.GetBodies2(0, False)[0].GetFaces) or []):
            surface = val(face.GetSurface)
            if not val(surface.IsCylinder):
                continue
            c = val(surface.CylinderParams)                    # origin, axis, radius (m)
            if abs(c[6] * 1000.0 - radius) < 1e-4 and abs(abs(np.array(c[3:6]) @ N) - 1.0) < 1e-6:
                at, uv = np.array(c[:3]) * 1000.0 - P, val(face.GetUVBounds)
                found.append({"along_chord_mm": float(at @ E1), "along_span_mm": float(at @ E2), "radius_mm": c[6] * 1000.0,
                              "arc_deg": abs(math.degrees(uv[1] - uv[0])), "height_mm": abs(uv[3] - uv[2]) * 1000.0, "area_mm2": val(face.GetArea) * 1e6})
    finally:
        sw.CloseDoc(part.GetTitle)
    if not found:
        raise RuntimeError(f"no cylindrical face of radius {radius} mm along the pin axis on the outer blade")
    spots = sorted({(round(f["along_chord_mm"], 3), round(f["along_span_mm"], 3)) for f in found})
    out["root_round"] = {"specified_radius_mm": radius, "faces": found, "axes": len(spots), "what": "cylindrical faces of the imported body: analytic cylinders, not facets"}
    if len(spots) != 1:
        raise RuntimeError(f"{len(spots)} cylinder axes of that radius, one corner expected: {spots}")
    return {"along_chord_mm": spots[0][0], "along_span_mm": spots[0][1]}


def pose(asm, component):
    a = asm.GetComponentByName(component).Transform2.ArrayData
    return np.array(a[:9]).reshape(3, 3).T, np.array(a[9:12]) * 1000.0


def normal_of(plane):
    """A reference plane's normal in assembly space (its offsets and the uncut side follow it)."""
    return unit(val(val(plane.GetSpecificFeature2).Transform).ArrayData[6:9])


def orient(asm, toward_viewer, up):
    w = unit(toward_viewer)
    u = unit(np.asarray(up, float) - (np.asarray(up, float) @ w) * w)
    M = np.vstack([np.cross(u, w), u, w])
    asm.ActiveView.Orientation3 = mu.CreateTransform(wc.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in list(M.T.ravel()) + [0, 0, 0, 1, 0, 0, 0]]))
    val(asm.GraphicsRedraw2)
    return M


def frame(asm, toward_viewer, up, centre_mm, width_mm):
    """The model-space box of that width (capture aspect) around a centre, seen from a direction."""
    M = orient(asm, toward_viewer, up)
    c, h = M @ np.asarray(centre_mm, float) * 1e-3, width_mm * 1e-3 * SHOT[1] / SHOT[0]
    asm.ViewZoomTo2(c[0] - width_mm * 5e-4, c[1] - h / 2, 0.0, c[0] + width_mm * 5e-4, c[1] + h / 2, 0.0)
    val(asm.GraphicsRedraw2)


def on_pivot(asm, comp, toward_viewer, up, factor):
    """sw_rotor.py's own close views: zoom on blade 1's pivot hardware, then out by a factor."""
    orient(asm, toward_viewer, up)
    asm.ClearSelection2(True)
    for key in PIVOT:
        asm.GetComponentByName(comp[key]).Select2(True, 0)
    val(asm.ViewZoomToSelection)
    asm.ClearSelection2(True)
    asm.ActiveView.ZoomByFactor(factor)
    val(asm.GraphicsRedraw2)


def shot(asm, view, key):
    bmp = CMP / f"{view}_{key}.bmp"
    if not asm.SaveBMP(str(bmp), *SHOT) or not bmp.exists():
        raise RuntimeError(f"capture {view} not written")
    Image.open(bmp).save(CMP / f"{view}_{key}.png")
    bmp.unlink()
    out["view_scale"][f"{view}_{key}"] = asm.ActiveView.Scale2
    out["views"].setdefault(view, []).append(f"{view}_{key}.png")


def captures(key):
    folder, src = BUILDS[key]
    design = json.loads((src / "alternative_full.json").read_text(encoding="utf-8"))
    pl, spec = design["placement"], design["spec"]
    P, N, E1, E2 = (np.array(pl[n], float) for n in ("pin_point_P", "n_pin_axis", "e1_chord", "e2_span"))
    rep = json.loads((folder / "sw_report.json").read_text(encoding="utf-8"))
    comp = {k: c["component"] for k, c in rep["components"].items()}
    if any((d.GetTitle or "").lower().startswith("rotor.") for d in (val(sw.GetDocuments) or [])):
        raise RuntimeError("a document named rotor is already open; not touching it")
    e, w = wc.VARIANT(I4, 0), wc.VARIANT(I4, 0)
    asm = sw.OpenDoc6(str(folder / "rotor.SLDASM"), 2, 1 | 2, "", e, w)        # silent, read-only
    if asm is None:
        raise RuntimeError(f"cannot open {folder / 'rotor.SLDASM'}: {e.value}")
    try:
        sw.ActivateDoc3(asm.GetTitle, False, 0, wc.VARIANT(I4, 0))
        asm.Extension.HideFeatureManager(True)
        asm.ActiveView.DisplayMode = 5                         # shaded with edges
        info = out.setdefault("builds", {})[key] = {"rebuild_errors_whats_wrong_count_when_opened": val(asm.Extension.GetWhatsWrongCount),
                                                    "folded_angle_deg": rep["fold_end"]["deg"]}
        asm.ShowConfiguration2("Acik")
        val(asm.EditRebuild3)
        on_pivot(asm, comp, N + 0.9 * E1 - 0.5 * E2, N, 0.22), shot(asm, "a_acik_mafsal_somun_tarafi", key)       # the view of 08_mafsal_yakin_somun_tarafi.png
        on_pivot(asm, comp, -N + 0.9 * E1 - 0.5 * E2, N, 0.22), shot(asm, "b_acik_mafsal_bas_tarafi", key)       # ... of 09_mafsal_yakin_bas_tarafi.png
        # the slot's mouths: from behind the trailing edge and from in front of the leading edge, along the chord and a little from outboard
        frame(asm, E1, N, P, 80.0), shot(asm, "d1_acik_agiz_firar_kenarindan", key)
        frame(asm, -E1, N, P, 80.0), shot(asm, "d2_acik_agiz_hucum_kenarindan", key)
        frame(asm, E1 + 0.6 * E2, N, P, 80.0), shot(asm, "d3_acik_agiz_firar_kenarindan_egik", key)
        frame(asm, -E1 + 0.6 * E2, N, P, 80.0), shot(asm, "d4_acik_agiz_hucum_kenarindan_egik", key)
        frame(asm, E1 - 0.6 * E2, N, P, 80.0), shot(asm, "d5_acik_agiz_firar_kenarindan_icten_egik", key)
        frame(asm, -E1 - 0.6 * E2, N, P, 80.0), shot(asm, "d6_acik_agiz_hucum_kenarindan_icten_egik", key)
        lap = spec["lap_radius_mm"]
        if FILL:
            # the inboard zone of the joint along the pin axis: from the nut side (the suction side) and from the head side; span up
            mid = P + FILL["along_chord_mm"] * E1 + FILL["along_span_mm"] * E2
            frame(asm, N, E2, P - 0.3 * lap * E2, 3.0 * lap), shot(asm, "e1_acik_emme_tarafi_pim_ekseninden", key)
            frame(asm, N, E2, mid, 1.5 * lap), shot(asm, "e2_acik_emme_tarafi_dolgu_bolgesi", key)
            frame(asm, -N, E2, mid, 1.5 * lap), shot(asm, "e4_acik_basinc_tarafi_dolgu_bolgesi", key)
            frame(asm, N + 0.8 * E1 - 0.8 * E2, N, mid, 1.5 * lap), shot(asm, "e5_acik_emme_tarafi_dolgu_bolgesi_egik", key)
            asm.ClearSelection2(True)
            for k in PIVOT:                                      # the same zone with the pivot hardware hidden (in memory)
                asm.GetComponentByName(comp[k]).Select2(True, 0)
            val(asm.HideComponent2)
            asm.ClearSelection2(True)
            frame(asm, N, E2, mid, 1.5 * lap), shot(asm, "e3_acik_emme_tarafi_dolgu_bolgesi_donanimsiz", key)
            for k in PIVOT:
                asm.GetComponentByName(comp[k]).Select2(True, 0)
            val(asm.ShowComponent2)
            asm.ClearSelection2(True)
        if ROOT:
            # the corner of the fold stop's bite with its root round: along the pin axis from the nut side, and from outside the corner
            R0, t0 = pose(asm, comp["dis_kanat_1"])
            corner = P + ROOT["along_chord_mm"] * E1 + ROOT["along_span_mm"] * E2
            frame(asm, N, E2, corner, 14.0), shot(asm, "k1_acik_isirik_koku", key)
            frame(asm, N + 0.8 * unit(corner - P), N, corner, 14.0), shot(asm, "k2_acik_isirik_koku_egik", key)
        # chordwise sections: planes normal to the span, inboard of the pin through the tail and pocket zone, at the pin, outboard of it
        inner = asm.GetComponentByName(comp["ic_kanat_kok_1"])
        asm.ClearSelection2(True)
        inner.FeatureByName("Aciklik_ekseni").Select2(False, 0)
        inner.FeatureByName("Mafsal_noktasi").Select2(True, 1)
        plane = asm.FeatureManager.InsertRefPlane(2, 0.0, 4, 0.0, 0, 0.0)     # in memory only: normal to the span axis through P
        asm.ClearSelection2(True)
        if plane is None:
            raise RuntimeError("the section plane could not be made")
        plane.Select2(False, 0)
        val(asm.BlankRefGeom)
        asm.ClearSelection2(True)
        stations = {"c1_kesit_pimin_icinde_kuyruk_cep": -0.75 * spec["lap_radius_mm"], "c2_kesit_pimde": 0.0, "c3_kesit_pimin_disinda": 0.5 * spec["lap_radius_mm"]}
        info["section_stations_along_the_span_from_the_pin"] = "at -0.75, 0 and +0.5 of the lap radius (the same three planes in both builds)"
        cuts = [(view, plane, E2, s, P + s * E2, 70.0) for view, s in stations.items()]
        if FILL:
            # through the middle of the raised fill: a plane normal to the chord and one normal to the span, wide and close
            asm.ClearSelection2(True)
            inner.FeatureByName("Kord_ekseni").Select2(False, 0)
            inner.FeatureByName("Mafsal_noktasi").Select2(True, 1)
            chord_plane = asm.FeatureManager.InsertRefPlane(2, 0.0, 4, 0.0, 0, 0.0)
            asm.ClearSelection2(True)
            if chord_plane is None:
                raise RuntimeError("the section plane normal to the chord could not be made")
            chord_plane.Select2(False, 0)
            val(asm.BlankRefGeom)
            asm.ClearSelection2(True)
            mid = P + FILL["along_chord_mm"] * E1 + FILL["along_span_mm"] * E2
            for wide, tag in ((70.0, ""), (32.0, "_yakin")):
                cuts.append((f"f1_kesit_korda_dik_dolgu_ortasi{tag}", chord_plane, E1, FILL["along_chord_mm"], mid, wide))
                cuts.append((f"f2_kesit_acikliga_dik_dolgu_ortasi{tag}", plane, E2, FILL["along_span_mm"], mid, wide))
        info["section_plane_normals_against_the_design_axes"] = {}
        for view, pl_, axis, s, centre, wide in cuts:
            nrm = normal_of(pl_)
            info["section_plane_normals_against_the_design_axes"][view] = float(nrm @ axis)
            if abs(abs(nrm @ axis) - 1.0) > 1e-6:
                raise RuntimeError(f"the plane of {view} is not normal to its axis ({nrm @ axis})")
            for reverse, tag in ((False, ""), (True, "_karsi")):
                d = val(asm.ModelViewManager.CreateSectionViewData)
                d.FirstPlane = pl_
                d.FirstOffset = s * float(nrm @ axis) * 1e-3
                d.FirstReverseDirection = reverse
                if not asm.ModelViewManager.CreateSectionView(d):
                    raise RuntimeError(f"section {view} not created")
                try:
                    frame(asm, -nrm if reverse else nrm, N, centre, wide)
                    shot(asm, view + tag, key)
                finally:
                    val(asm.ModelViewManager.RemoveSectionView)
        asm.ShowConfiguration2("Katli")
        val(asm.EditRebuild3)
        on_pivot(asm, comp, N, -E1, 0.12), shot(asm, "c_katli_mafsal_ust", key)                                  # the view of 14_katli_mafsal_ust.png
        on_pivot(asm, comp, -N, -E1, 0.12), shot(asm, "c_katli_mafsal_alt", key)
        if ROOT:
            R, t = pose(asm, comp["dis_kanat_1"])              # the corner goes with the outer blade
            now = R @ (R0.T @ (corner - t0)) + t
            frame(asm, N, E2, now, 14.0), shot(asm, "k3_dayanakta_isirik_koku", key)
            frame(asm, N + 0.8 * unit(now - P), N, now, 14.0), shot(asm, "k4_dayanakta_isirik_koku_egik", key)
            frame(asm, -N, E2, now, 14.0), shot(asm, "k5_dayanakta_isirik_koku_bas_tarafi", key)
        if key == AFTER and args.sequence:
            # the joint alone while folding, from the nut side: the whole lap disc, and close on the raised fill, which is followed
            asm.ShowConfiguration2("Acik")
            val(asm.EditRebuild3)
            R0, t0 = pose(asm, comp["dis_kanat_1"])
            mid = P + (FILL["along_chord_mm"] * E1 + FILL["along_span_mm"] * E2 if FILL else -0.5 * lap * E2)
            info["sequence"] = []
            for deg in args.sequence:
                asm.ShowConfiguration2("Katli" if deg else "Acik")
                if deg:
                    for m in ("Katlama_acisi_1", "Katlama_acisi_2"):
                        asm.Parameter(f"D1@{m}").SetSystemValue3(math.radians(deg), 1, None)     # this configuration, in memory
                val(asm.EditRebuild3)
                R, t = pose(asm, comp["dis_kanat_1"])
                turned = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R @ R0.T) - 1.0) / 2.0))))
                info["sequence"].append({"asked_deg": deg, "outer_blade_turned_deg": turned})
                if abs(turned - deg) > 0.01:
                    raise RuntimeError(f"the outer blade is at {turned} deg, asked {deg}")
                now = R @ (R0.T @ (mid - t0)) + t
                frame(asm, N, E2, P, 3.6 * lap), shot(asm, f"g1_katlama_emme_tarafi_{deg:03.0f}", key)
                frame(asm, N, E2, now, 1.5 * lap), shot(asm, f"g2_katlama_emme_tarafi_dolgu_{deg:03.0f}", key)
                frame(asm, N + 0.8 * E1 - 0.8 * E2, N, now, 1.5 * lap), shot(asm, f"g3_katlama_emme_tarafi_dolgu_egik_{deg:03.0f}", key)
    finally:
        asm.Extension.HideFeatureManager(False)
        sw.CloseDoc(asm.GetTitle)                              # without saving


def sheet(view):
    """Both captures of a view side by side under one title line each."""
    ims = [Image.open(CMP / f"{view}_{k}.png").convert("RGB") for k in (BEFORE, AFTER)]
    band = 70
    s = Image.new("RGB", (ims[0].width + ims[1].width + 12, ims[0].height + band), (255, 255, 255))
    d = ImageDraw.Draw(s)
    for i, (k, im) in enumerate(zip((BEFORE, AFTER), ims)):
        x = i * (ims[0].width + 12)
        s.paste(im, (x, band))
        d.text((x + 20, 14), f"{k}   {view}", fill=(0, 0, 0), font=ImageFont.load_default(size=36))
    s.save(CMP / f"{view}_yan_yana.png")


def strip(prefix):
    """The captures of one sequence in a row, at half size."""
    names = sorted(v for v in out["views"] if v.startswith(prefix))
    ims = [Image.open(CMP / f"{v}_{AFTER}.png").convert("RGB").resize((SHOT[0] // 2, SHOT[1] // 2)) for v in names]
    s = Image.new("RGB", (sum(i.width + 8 for i in ims), ims[0].height + 50), (255, 255, 255))
    d = ImageDraw.Draw(s)
    for i, (v, im) in enumerate(zip(names, ims)):
        s.paste(im, (i * (im.width + 8), 50))
        d.text((i * (im.width + 8) + 14, 8), f"{AFTER}   {v[-3:]} deg", fill=(0, 0, 0), font=ImageFont.load_default(size=30))
    s.save(CMP / f"{prefix}dizi_{AFTER}.png")


if args.fill_reference:
    FILL = step("raised fill: located", raised_fill)
if args.root_round:
    ROOT = step("root round: located", root_round)
for k in BUILDS:
    step(f"captures: {k}", lambda: captures(k))
if args.sequence:
    for prefix in ("g1_katlama_emme_tarafi_", "g2_katlama_emme_tarafi_dolgu_", "g3_katlama_emme_tarafi_dolgu_egik_"):
        step(f"strip: {prefix}", lambda: strip(prefix))
for v, files in out["views"].items():
    if len(files) == 2:
        step(f"sheet: {v}", lambda: sheet(v))
out["same_scale_in_both"] = {v: bool(abs(out["view_scale"].get(f"{v}_{BEFORE}", 0) - out["view_scale"].get(f"{v}_{AFTER}", 1)) < 1e-9)
                             for v, files in out["views"].items() if len(files) == 2}
after_docs = sorted(d.GetPathName or d.GetTitle for d in (val(sw.GetDocuments) or []))
out["nothing_saved_or_left_open"] = before_docs == after_docs
out["files"] = sorted(p.name for p in CMP.glob("*.png"))
(OUT / "sw_compare.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
print(json.dumps({"failed_or_skipped": out["failed_or_skipped"], "files": len(out["files"]), "same_scale": all(out["same_scale_in_both"].values())}, indent=1))
