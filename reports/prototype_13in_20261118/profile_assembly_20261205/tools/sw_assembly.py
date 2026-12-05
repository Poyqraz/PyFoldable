"""Native SolidWorks assembly of the two-blade folding rotor from the STEP parts of one design key.

    python sw_assembly.py --key R0            (Windows Python with pywin32, numpy, Pillow; SolidWorks 2023)

Reads  <repo>/outputs/private/profile_assembly_20261205/<KEY>/{alternative_full.json, step/*.step}
Writes <home>/Documents/PyFoldable_CAD/profile_assembly_20261205/<KEY>/  (deleted and rebuilt on every run; SolidWorks could not save
under the automation session's AppData or temp folders, so the workspace is under Documents)
Touches only documents it opens itself; a document that was open before the run is left alone.
--keep-parts reuses the SLDPRT files of an earlier run (the assembly is still rebuilt); --leave-open keeps rotor.SLDASM open at the end.
"""
import argparse
import hashlib
import inspect
import json
import math
import shutil
import subprocess
import time
import traceback
from pathlib import Path

import numpy as np
import pythoncom
import win32com.client as wc
from PIL import Image, ImageChops

ap = argparse.ArgumentParser()
ap.add_argument("--key", required=True)
ap.add_argument("--keep-parts", action="store_true")
ap.add_argument("--leave-open", action="store_true")
args = ap.parse_args()

REPO = Path(__file__).resolve().parents[4]
SRC = REPO / "outputs" / "private" / "profile_assembly_20261205" / args.key
OUT = Path.home() / "Documents" / "PyFoldable_CAD" / "profile_assembly_20261205" / args.key
IMG, FRAMES, STEPIN = OUT / "goruntuler", OUT / "kareler", OUT / "girdi_step"
FOLD_DEG, N_FRAMES, SHOT = 87.0, 30, (1920, 1200)
PLA, STEEL = 1240.0, 7850.0                                   # kg/m3
IMPORTED = ("gobek", "ic_kanat", "dis_kanat")
SOURCE_NOTE = "STEP içe aktarım (build123d/OCC üreticisi); unsur geçmişi yok"

I4 = pythoncom.VT_BYREF | pythoncom.VT_I4
EMPTY = wc.VARIANT(pythoncom.VT_EMPTY, None)


def byref():
    return wc.VARIANT(I4, 0)


def val(x):
    """Late binding answers some zero-argument members as values and some as bound methods: take either."""
    return x() if inspect.ismethod(x) else x


def darr(a):
    return wc.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(x) for x in a])


def sarr(a):
    return wc.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_BSTR, list(a))


def unit(a):
    a = np.asarray(a, float)
    return a / np.linalg.norm(a)


def rot(axis, deg):
    k, c, s = unit(axis), math.cos(math.radians(deg)), math.sin(math.radians(deg))
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + s * K + (1 - c) * K @ K


def r4(a):
    return [round(float(x), 4) for x in np.asarray(a).ravel()]


report = {"key": args.key, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": [], "failed_or_skipped": [], "captures": []}
t0 = time.time()


def step(name, fn, optional=True):
    """Run one stage and record it. An optional stage that fails is reported and the run goes on; a required one ends the run with the report written."""
    t = time.time()
    try:
        out = fn()
        report["steps"].append({"step": name, "ok": True, "seconds": round(time.time() - t, 1)})
        print(f"[{time.time() - t0:6.0f}s] ok   {name}", flush=True)
        return out
    except Exception as exc:
        why = f"{type(exc).__name__}: {exc}"[:600]
        report["steps"].append({"step": name, "ok": False, "seconds": round(time.time() - t, 1), "error": why})
        report["failed_or_skipped"].append({"step": name, "reason": why})
        print(f"[{time.time() - t0:6.0f}s] FAIL {name}: {why}\n{traceback.format_exc(limit=4)}", flush=True)
        if not optional:
            report["fatal"] = name
            finalize()
            raise SystemExit(1)
        return None


# ---------------------------------------------------------------- design data
design = json.loads((SRC / "alternative_full.json").read_text(encoding="utf-8"))
pl, hwd = design["placement"], design["placement"]["hardware"]
P, E1, E2, N = (np.array(pl[k], float) for k in ("pin_point_P", "e1_chord", "e2_span", "n_pin_axis"))
SIGN, T = float(pl["fold_sign"]), float(pl["knuckle_thickness_mm"])
assert abs(N @ E1) < 1e-9 and np.allclose(np.cross(N, E1), E2, atol=1e-9), "placement frame is not e1 x e2 = n"
SLEEVE_L = T + hwd["sleeve"]["length_over_knuckle_mm"]["nominal"]
WASH, SCREW, NUT = hwd["washer"], hwd["screw"], hwd["nut"]
SHANK_NEED = SLEEVE_L + 2 * WASH["thickness_mm"] + NUT["height_mm"] + 1.0
SHANK_L = min(L for L in (6, 8, 10, 12, 16, 20, 25, 30, 35, 40) if L >= SHANK_NEED - 0.25)      # ISO 7380 stock lengths
M5 = 5.0


def tag(x):
    return f"{x:g}".replace(".", "p")


SLEEVE, WASHER, BOLT, NUTP = f"burc_{hwd['name']}", f"pul_{tag(WASH['bore_mm'])}x{tag(WASH['outer_diameter_mm'])}x{tag(WASH['thickness_mm'])}", "civata_M5_bombe", "somun_M5_ince"
# along the pin axis from P: where each hardware part's origin sits (its +z runs along n)
S_HEAD_FACE, S_NUT_END = -T / 2, -T / 2 + SLEEVE_L
STACK = {BOLT: S_HEAD_FACE - WASH["thickness_mm"], "pul_bas": S_HEAD_FACE - WASH["thickness_mm"], SLEEVE: S_HEAD_FACE, "pul_somun": S_NUT_END,
         NUTP: S_NUT_END + WASH["thickness_mm"]}
RZ = np.diag([-1.0, -1.0, 1.0])                                # the second blade: 180 deg about the rotor axis
FRAME = np.column_stack([E1, E2, N])                           # hardware part axes x, y, z -> e1, e2, n
COLOUR = {"gobek": (0.36, 0.38, 0.43), "ic_kanat": (0.80, 0.83, 0.88), "dis_kanat": (0.95, 0.62, 0.25), SLEEVE: (0.85, 0.68, 0.25), WASHER: (0.72, 0.76, 0.80),
          BOLT: (0.22, 0.22, 0.25), NUTP: (0.30, 0.48, 0.75)}


def fold_pose(k, deg):
    """Rotor-frame pose of outer blade k (1 or 2) folded by deg: rotation by fold_sign*deg about n through P."""
    R = rot(N, SIGN * deg)
    t = P - R @ P
    return (R, t) if k == 1 else (RZ @ R, RZ @ t)


# ---------------------------------------------------------------- SolidWorks session
sw = wc.Dispatch("SldWorks.Application")
sw.Visible = True
mu = sw.GetMathUtility
mu._FlagAsMethod("CreateTransform")                            # late binding would read it as a property and hand back an identity transform
report["solidworks"] = {"revision": sw.RevisionNumber, "executable": val(sw.GetExecutablePath)}
asm = None


def open_docs():
    return list(val(sw.GetDocuments) or [])


def is_mine(doc):
    p = doc.GetPathName
    return bool(p) and str(Path(p)).lower().startswith(str(OUT).lower() + "\\")


def close_mine():
    titles = sorted((-int(val(d.GetType)), d.GetTitle) for d in open_docs() if is_mine(d))      # the assembly before its parts
    for _, title in titles:                                    # titles first: closing the assembly closes parts and kills their pointers
        sw.CloseDoc(title)


def finalize():
    """Close our documents (unless asked to leave them), list the files, write the report."""
    if not (args.leave_open and "fatal" not in report):
        close_mine()
    still = sorted(d.GetPathName or d.GetTitle for d in open_docs() if not is_mine(d))
    report["documents_open_after_not_ours"] = still
    report["foreign_documents_untouched"] = still == report["documents_open_before_not_ours"]
    report["files"] = [{"file": str(f.relative_to(OUT)).replace("\\", "/"), "bytes": f.stat().st_size, "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
                       for f in sorted(OUT.rglob("*")) if f.is_file() and f.name != "sw_report.json" and not f.name.startswith("~$")]
    report["ended"], report["seconds"] = time.strftime("%Y-%m-%d %H:%M:%S"), round(time.time() - t0, 1)
    (OUT / "sw_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: report.get(k) for k in ("fatal", "failed_or_skipped", "seconds")}, indent=1, ensure_ascii=False))


close_mine()                                                   # leftovers of an earlier run of this script for this key
report["documents_open_before_not_ours"] = sorted(d.GetPathName or d.GetTitle for d in open_docs())
if not args.keep_parts and OUT.exists():
    shutil.rmtree(OUT)
for d in (OUT, IMG, FRAMES, STEPIN):
    d.mkdir(parents=True, exist_ok=True)
for old in list(OUT.glob("rotor*")) + list(OUT.glob("sw_report.json")) + list(IMG.glob("*")) + list(FRAMES.glob("*")):
    old.unlink()
TPL_PART, TPL_ASM = sw.GetUserPreferenceStringValue(8), sw.GetUserPreferenceStringValue(9)


def xf(R, t_mm=(0, 0, 0)):
    """A SolidWorks transform from a column-vector rotation and a translation in mm (its array lists the images of x, y, z)."""
    return mu.CreateTransform(darr(list(np.asarray(R).T.ravel()) + [v / 1000.0 for v in t_mm] + [1.0, 0.0, 0.0, 0.0]))


def read_xf(obj):
    a = obj.ArrayData
    return np.array(a[:9]).reshape(3, 3).T, np.array(a[9:12]) * 1000.0


def save(doc, path):
    code = doc.SaveAs3(str(path), 0, 1)
    if code != 0 or not Path(path).exists():
        raise RuntimeError(f"SaveAs3 {Path(path).name} error {code}")


def last_feature(doc, name):
    f = val(doc.Extension.GetLastFeatureAdded)
    f.Name = name
    return f


def set_props(doc, name, density, props):
    if not doc.Extension.SetUserPreferenceDouble(7, 0, density):                 # swMaterialPropertyDensity
        raise RuntimeError("density not set")
    doc.MaterialPropertyValues = darr(list(COLOUR[name]) + [1.0, 1.0, 0.3, 0.3, 0.0, 0.0])
    cpm = doc.Extension.CustomPropertyManager("")
    for k, v in props.items():
        cpm.Add3(k, 30, str(v), 2)


def solid_bodies(doc):
    return list(doc.GetBodies2(0, False) or [])


def tight_box(items):
    """Exact bounds [[min], [max]] in mm of bodies given as (bodies, R, t): extreme points, not the loose display box."""
    box = np.zeros((2, 3))
    for ax in range(3):
        for row, sgn in ((0, -1.0), (1, 1.0)):
            d = np.zeros(3)
            d[ax] = sgn
            best = -1e99
            for bodies, R, t in items:
                dl = R.T @ d
                for b in bodies:
                    ok, x, y, z = b.GetExtremePoint(float(dl[0]), float(dl[1]), float(dl[2]))
                    best = max(best, sgn * float((R @ (np.array([x, y, z]) * 1000.0) + t)[ax]))
            box[row, ax] = sgn * best
    return box


def mass_props(doc, selected=False):
    """Mass, centre of mass and volume of a document (or of its selected components) in one call.
    Not IMassProperty: that object answers density 1 and mass = volume when Volume is read before Mass."""
    st = byref()
    a = doc.Extension.GetMassProperties2(1, st, selected)
    if a is None or st.value != 0:
        raise RuntimeError(f"GetMassProperties2 status {st.value}")
    return {"mass_g": a[5] * 1e3, "centre_of_mass_mm": r4(np.array(a[:3]) * 1e3), "volume_mm3": a[3] * 1e9}


def part_facts(name):
    doc = docs[name]
    bodies = solid_bodies(doc)
    out = {"solid_bodies": len(bodies), **mass_props(doc), "density_kg_m3": doc.Extension.GetUserPreferenceDouble(7, 0),
           "bounds_mm": [r4(b) for b in tight_box([(bodies, np.eye(3), np.zeros(3))])]}
    if abs(out["mass_g"] - out["volume_mm3"] * (STEEL if name not in IMPORTED else PLA) * 1e-6) > 1e-6 * out["mass_g"]:
        raise RuntimeError(f"{name}: mass {out['mass_g']} g is not volume x the density that was set")
    if name in IMPORTED:
        ref = design["files"][f"{name}.step"]
        tri = np.vstack([np.array(f.GetTessTriangles(True), float).reshape(-1, 3) for b in bodies for f in val(b.GetFaces)]) * 1e3
        out["bounds_from_display_tessellation_mm"] = [r4(tri.min(0)), r4(tri.max(0))]
        out["compare_with_json"] = {
            "volume_json_mm3": ref["volume_mm3"], "volume_difference_mm3": out["volume_mm3"] - ref["volume_mm3"],
            "volume_difference_percent": 100 * (out["volume_mm3"] / ref["volume_mm3"] - 1), "bounds_json_mm": ref["bounds_mm"],
            "bounds_difference_mm": [r4(d) for d in np.array(out["bounds_mm"]) - np.array(ref["bounds_mm"])],
            "largest_bound_difference_mm": float(np.abs(np.array(out["bounds_mm"]) - np.array(ref["bounds_mm"])).max()),
            "largest_difference_extreme_points_to_tessellation_mm": float(np.abs(np.array(out["bounds_mm"]) - np.array([tri.min(0), tri.max(0)])).max()),
            "note": "SolidWorks bounds are extreme points of the solid, cross-checked with its display tessellation; where they are tighter than the JSON, "
                    "the JSON box is the generator's looser (not optimal) bounding box, not a change of geometry"}
    return out


# ---------------------------------------------------------------- views and captures (any of our documents)
def look(toward_viewer, up, fit=True, doc=None):
    """Orient the view: toward_viewer is the model direction pointing out of the screen, up the model direction pointing up."""
    doc = doc or asm
    w = unit(toward_viewer)
    u = unit(np.asarray(up, float) - (np.asarray(up, float) @ w) * w)
    doc.ActiveView.Orientation3 = xf(np.vstack([np.cross(u, w), u, w]))
    if fit:
        val(doc.ViewZoomtofit2)
    val(doc.GraphicsRedraw2)


def zoom_selected(doc, factor):
    val(doc.ViewZoomToSelection)
    doc.ClearSelection2(True)
    doc.ActiveView.ZoomByFactor(factor)
    val(doc.GraphicsRedraw2)


def shot(name, folder=IMG, doc=None):
    doc = doc or asm
    bmp = folder / f"{name}.bmp"
    if not doc.SaveBMP(str(bmp), *SHOT) or not bmp.exists():
        raise RuntimeError(f"capture {name} not written")
    Image.open(bmp).save(folder / f"{name}.png")
    bmp.unlink()
    if folder is IMG and not name.startswith("_"):
        report["captures"].append(f"{IMG.name}/{name}.png")
    return folder / f"{name}.png"


# ---------------------------------------------------------------- parts
docs, parts = {}, {}


def front_plane(doc):
    f = doc.FirstFeature
    while f is not None and f.GetTypeName2 != "RefPlane":
        f = f.GetNextFeature
    return f


def extrude(doc, draw, depth_mm, name, reverse=False):
    """A sketch on the first plane (XY) drawn by draw(sketch manager), extruded along +z (or -z)."""
    if not front_plane(doc).Select2(False, 0):
        raise RuntimeError("plane not selected")
    sm = doc.SketchManager
    sm.InsertSketch(True)
    sm.AddToDB = True                                          # exact coordinates, no snapping
    draw(sm)
    sm.AddToDB = False
    sm.InsertSketch(True)
    f = doc.FeatureManager.FeatureExtrusion3(True, False, reverse, 0, 0, depth_mm / 1000.0, 0.0, False, False, False, False, 0.0, 0.0, False, False, False,
                                             False, True, True, True, 0, 0.0, False)
    if f is None:
        raise RuntimeError(f"extrusion {name} failed")
    f.Name = name
    doc.ClearSelection2(True)


def circles(*diameters_mm):
    return lambda sm: [sm.CreateCircleByRadius(0.0, 0.0, 0.0, d / 2000.0) for d in diameters_mm]


def hexagon(across_flats_mm, bore_mm):
    def draw(sm):
        rc = across_flats_mm / 2000.0 / math.cos(math.radians(30))
        p = [(rc * math.cos(math.radians(60 * i)), rc * math.sin(math.radians(60 * i))) for i in range(7)]
        for a, b in zip(p[:-1], p[1:]):
            sm.CreateLine(a[0], a[1], 0.0, b[0], b[1], 0.0)
        sm.CreateCircleByRadius(0.0, 0.0, 0.0, bore_mm / 2000.0)
    return draw


def make_hardware(name, build, volume_mm3, props):
    doc = sw.NewDocument(TPL_PART, 0, 0.0, 0.0)
    save(doc, OUT / f"{name}.SLDPRT")                          # a path at once: a leftover is then recognisably ours
    docs[name] = doc
    build(doc)
    got = mass_props(doc)["volume_mm3"]
    if abs(got - volume_mm3) > 1e-6 * volume_mm3:
        raise RuntimeError(f"{name}: volume {got:.6f} mm3, expected {volume_mm3:.6f}")
    set_props(doc, name, STEEL, {"Kaynak": "SolidWorks unsurları (çizim + ekstrüzyon), sw_assembly.py", "Malzeme": "çelik, 7.85 g/cm3 (varsayım)",
                                 "Durum": hwd.get("status", ""), **props})
    val(doc.EditRebuild3)
    save(doc, OUT / f"{name}.SLDPRT")


def build_bolt(doc):
    extrude(doc, circles(M5), SHANK_L, "Govde_M5_duz")
    extrude(doc, circles(SCREW["head_diameter_mm"]), SCREW["head_height_mm"], "Bas", reverse=True)


def make_imported(name):
    local = STEPIN / f"{name}.step"
    shutil.copyfile(SRC / "step" / f"{name}.step", local)      # SolidWorks reads it from the local workspace, not from the WSL share
    err = byref()
    doc = sw.LoadFile4(str(local), "r", sw.GetImportFileData(str(local)), err)
    if doc is None:
        raise RuntimeError(f"LoadFile4 {name}: error {err.value}")
    save(doc, OUT / f"{name}.SLDPRT")
    docs[name] = doc
    if len(solid_bodies(doc)) != 1:
        raise RuntimeError(f"{name}: {len(solid_bodies(doc))} solid bodies after import, expected 1")
    set_props(doc, name, PLA, {"Kaynak": SOURCE_NOTE, "Kaynak_dosya": f"{name}.step", "Kaynak_sha256": hashlib.sha256(local.read_bytes()).hexdigest(),
                               "Malzeme": "PLA, 1.24 g/cm3, dolu gövde (varsayım)", "Tasarim_anahtari": args.key,
                               "Kutle_notu": "kütle = hacim x 1.24 g/cm3, 'kütle özelliklerini geçersiz kıl' ile sabitlendi: SolidWorks içe aktarılan "
                                             "gövdeyi montajda belge yoğunluğuyla değil 1.0 g/cm3 ile tartıyor"})
    mp = val(doc.Extension.CreateMassProperty)
    m = mp.Mass                                                # Mass before anything else: read after Volume it comes back at density 1
    mp.OverrideMass = True                                     # an assembly weighs an imported body at 1.0 g/cm3 whatever the part's density says
    if abs(m - mass_props(doc)["volume_mm3"] * PLA * 1e-9) > 1e-9 * m or not mp.SetOverrideMassValue(m, 2, None):
        raise RuntimeError(f"{name}: mass override not set (mass {m} kg)")
    if name != "gobek":
        hinge_datums(doc)
    val(doc.EditRebuild3)
    save(doc, OUT / f"{name}.SLDPRT")


def hinge_datums(doc):
    """The hinge frame as features the assembly mates to: a fixed 3D sketch (pin, chord and span lines through P), axes, the point P, two planes."""
    sm = doc.SketchManager
    sm.Insert3DSketch(True)
    sm.AddToDB = True
    m = 1e-3
    ends = {"pin": (P - 15 * N, P + 15 * N), "chord": (P, P + 20 * E1), "span": (P, P + 20 * E2)}
    seg = {k: sm.CreateLine(*(a * m), *(b * m)) for k, (a, b) in ends.items()}
    pt = sm.CreatePoint(*(P * m))
    sm.AddToDB = False
    doc.ClearSelection2(True)
    for s in list(seg.values()) + [pt]:
        s.Select2(True, 0)
    doc.SketchAddConstraints("sgFIXED")
    sm.Insert3DSketch(True)
    last_feature(doc, "Mafsal_cizimi")
    for key, name in (("pin", "Mafsal_ekseni"), ("chord", "Kord_ekseni"), ("span", "Aciklik_ekseni")):
        doc.ClearSelection2(True)
        if not seg[key].Select2(False, 0) or not doc.InsertAxis2(True):
            raise RuntimeError(f"axis {name} not created")
        last_feature(doc, name)
    doc.ClearSelection2(True)
    seg["pin"].Select2(False, 0)
    seg["chord"].Select2(True, 0)
    if not doc.FeatureManager.InsertReferencePoint(6, 0, 0.0, 1):                # the intersection of the pin and chord lines: P
        raise RuntimeError("reference point not created")
    last_feature(doc, "Mafsal_noktasi")
    for key, name in (("pin", "Mafsal_orta_duzlemi"), ("chord", "Pim_kesit_duzlemi")):   # normal to n at P (tongue mid plane); normal to e1 at P (holds n and e2)
        doc.ClearSelection2(True)
        seg[key].Select2(False, 0)
        pt.Select2(True, 1)
        if doc.FeatureManager.InsertRefPlane(2, 0.0, 4, 0.0, 0, 0.0) is None:
            raise RuntimeError(f"plane {name} not created")
        last_feature(doc, name).Select2(False, 0)
        val(doc.BlankRefGeom)                                  # hidden: the planes serve sections, they need not be drawn
    doc.ClearSelection2(True)


def build_parts():
    d_o, d_i, L = hwd["sleeve"]["outer_diameter_mm"], hwd["sleeve"]["bore_mm"], SLEEVE_L
    make_hardware(SLEEVE, lambda doc: extrude(doc, circles(d_o, d_i), L, "Burc"), math.pi / 4 * (d_o ** 2 - d_i ** 2) * L,
                  {"Olcu": f"dis cap {d_o}, delik {d_i}, boy {L:g} mm (mafsal kalinligi {T:g} + {L - T:g})"})
    d_o, d_i, L = WASH["outer_diameter_mm"], WASH["bore_mm"], WASH["thickness_mm"]
    make_hardware(WASHER, lambda doc: extrude(doc, circles(d_o, d_i), L, "Pul"), math.pi / 4 * (d_o ** 2 - d_i ** 2) * L,
                  {"Olcu": f"{d_i} x {d_o} x {L} mm", "Not": WASH.get("note", "")})
    af, h = NUT["across_flats_mm"], NUT["height_mm"]
    make_hardware(NUTP, lambda doc: extrude(doc, hexagon(af, M5), h, "Somun"), (math.sqrt(3) / 2 * af ** 2 - math.pi / 4 * M5 ** 2) * h,
                  {"Olcu": f"M5 ince somun, anahtar agzi {af}, yukseklik {h} mm", "Dis": "diş modellenmedi: delik anma çapı 5.0 mm düz silindir"})
    dh, hh = SCREW["head_diameter_mm"], SCREW["head_height_mm"]
    make_hardware(BOLT, build_bolt, math.pi / 4 * (M5 ** 2 * SHANK_L + dh ** 2 * hh),
                  {"Olcu": f"M5 x {SHANK_L} bombe baş (ISO 7380), baş {dh} x {hh} mm", "Dis": "diş modellenmedi: gövde 5.0 mm düz silindir",
                   "Bas": "baş silindirik zarf olarak modellendi (kubbe ve anahtar yuvası yok)"})
    for name in IMPORTED:
        make_imported(name)


def open_parts():
    for name in (SLEEVE, WASHER, NUTP, BOLT) + IMPORTED:
        e, w = byref(), byref()
        docs[name] = sw.OpenDoc6(str(OUT / f"{name}.SLDPRT"), 1, 1, "", e, w)
        if docs[name] is None:
            raise RuntimeError(f"cannot reopen {name}: {e.value}")


def surface_captures():
    """Zebra stripes and curvature colours on the blade surfaces around the knuckle: shown in the part windows (the assembly view ignores the switch)."""
    done = {}
    for name in ("ic_kanat", "dis_kanat"):
        doc = docs[name]
        sw.ActivateDoc3(doc.GetTitle, False, 0, byref())
        doc.Extension.HideFeatureManager(True)
        mv = doc.ActiveView
        mv.DisplayMode = 4                                     # shaded, no edges
        try:
            for side, w in (("ust", N), ("alt", -N)):
                look(w, -E1, fit=False, doc=doc)
                doc.FeatureByName("Mafsal_cizimi").Select2(False, 0)
                zoom_selected(doc, 0.2)
                base = Image.open(shot("_duz", doc=doc)).convert("RGB")
                for label, on, off in (("16_zebra", lambda: setattr(mv, "DisplayZebraStripes", True), lambda: setattr(mv, "DisplayZebraStripes", False)),
                                       ("17_egrilik", lambda: setattr(mv, "DisplayMode", 6), lambda: setattr(mv, "DisplayMode", 7))):
                    on()
                    val(doc.GraphicsRedraw2)
                    try:
                        f = shot(f"{label}_{name}_{side}", doc=doc)
                    finally:
                        off()
                    done[f.name] = ImageChops.difference(base, Image.open(f).convert("RGB")).getbbox() is not None
        finally:
            mv.DisplayMode = 5
            doc.Extension.HideFeatureManager(False)
            (IMG / "_duz.png").unlink(missing_ok=True)
    report["surface_display_captures"] = {"differs_from_plain_shading": done, "where": "part documents ic_kanat and dis_kanat, looking along +n (ust) and -n (alt)"}
    if not all(done.values()):
        raise RuntimeError(f"a zebra or curvature capture shows no change against plain shading: {done}")


step("parts: reopen" if args.keep_parts else "parts: build", open_parts if args.keep_parts else build_parts, optional=False)
step("captures: zebra stripes and curvature (parts)", surface_captures)
report["screw"] = {"shank_needed_mm": SHANK_NEED, "standard_length_used_mm": SHANK_L, "designation": f"ISO 7380 M5 x {SHANK_L}",
                   "end_beyond_nut_mm": SHANK_L - (SHANK_NEED - 1.0)}

# ---------------------------------------------------------------- assembly
asm = sw.NewDocument(TPL_ASM, 0, 0.0, 0.0)
ASM_PATH = OUT / "rotor.SLDASM"
step("assembly: first save", lambda: save(asm, ASM_PATH), optional=False)
roles = {}


class Fresh(dict):
    """key -> component, fetched anew by name on every use: a component pointer goes stale when the configuration changes."""
    def __getitem__(self, key):
        return asm.GetComponentByName(dict.__getitem__(self, key))


comps = Fresh()


def activate():
    sw.ActivateDoc3(asm.GetTitle, False, 0, byref())


def place(key, part, R, t, role, fixed=True):
    c = asm.AddComponent5(str(OUT / f"{part}.SLDPRT"), 0, "", False, "", 0.0, 0.0, 0.0)
    if c is None:
        raise RuntimeError(f"component {part} not added")
    c.Select2(False, 0)
    val(asm.UnfixComponent)                                    # the first component arrives fixed
    c.Transform2 = xf(R, t)
    Rg, tg = read_xf(c.Transform2)
    if np.abs(Rg - R).max() > 1e-9 or np.abs(tg - t).max() > 1e-6:
        raise RuntimeError(f"{key}: the transform did not take")
    if fixed:
        c.Select2(False, 0)
        val(asm.FixComponent)
    asm.ClearSelection2(True)
    c.ComponentReference = role
    comps[key], roles[key] = c.Name2, {"component": c.Name2, "part": part, "role": role, "placement": "exact transform, fixed" if fixed else "mates"}


def pick(pairs):
    asm.ClearSelection2(True)
    for i, (c, feat) in enumerate(pairs):
        f = comps[c].FeatureByName(feat)
        if f is None or not f.Select2(i > 0, 1):
            raise RuntimeError(f"cannot select {feat} of {c}")


def mate(kind, pairs, name, angle_deg=0.0, align=2, flip=False):
    pick(pairs)
    err, a = byref(), math.radians(angle_deg)
    m = asm.AddMate5(kind, align, flip, 0.0, 0.0, 0.0, 1.0, 1.0, a, a, a, False, False, 0, err)
    if m is None or err.value != 1:
        raise RuntimeError(f"mate {name}: error {err.value}")
    last_feature(asm, name)
    asm.ClearSelection2(True)


def angle_mate(k):
    return asm.FeatureByName(f"Katlama_acisi_{k}")             # by name each time, for the same reason as the components


def set_angle(k, deg, configs=None):
    dim = asm.Parameter(f"D1@Katlama_acisi_{k}")
    code = dim.SetSystemValue3(math.radians(deg), 3, sarr(configs)) if configs else dim.SetSystemValue3(math.radians(deg), 1, EMPTY)
    if code != 0:
        raise RuntimeError(f"angle {k} not set: {code}")


def pose(key):
    return read_xf(comps[key].Transform2)


def fold_error(k, deg):
    """How far outer blade k is from the pose 'fold_sign*deg about n through P': rotation error in degrees, translation error in mm."""
    R, t = pose(f"dis_kanat_{k}")
    Re, te = fold_pose(k, deg)
    return math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R @ Re.T) - 1) / 2)))), float(np.abs(t - te).max())


def rebuild():
    val(asm.EditRebuild3)


def build_assembly():
    activate()
    place("gobek", "gobek", np.eye(3), np.zeros(3), "göbek (sabit, rotor ekseni z)")
    for k, Rk in ((1, np.eye(3)), (2, RZ)):
        place(f"ic_kanat_{k}", "ic_kanat", Rk, np.zeros(3), f"kanat {k}: iç kanat (çatal), sabit")
        place(f"dis_kanat_{k}", "dis_kanat", Rk, np.zeros(3), f"kanat {k}: dış kanat (dil), katlanır", fixed=False)
        for key, part, what in ((BOLT, BOLT, "civata"), ("pul_bas", WASHER, "baş tarafı pulu"), (SLEEVE, SLEEVE, "burç"), ("pul_somun", WASHER, "somun tarafı pulu"),
                                (NUTP, NUTP, "somun")):
            place(f"{key}_{k}", part, Rk @ FRAME, Rk @ (P + STACK[key] * N), f"kanat {k}: {what} (pim ekseni üzerinde s = {STACK[key]:+.3f} mm)")
    rebuild()
    tries = []
    for k in (1, 2):
        ic, dis = f"ic_kanat_{k}", f"dis_kanat_{k}"
        mate(0, [(ic, "Mafsal_ekseni"), (dis, "Mafsal_ekseni")], f"Pim_ekseni_{k}")
        mate(0, [(ic, "Mafsal_noktasi"), (dis, "Mafsal_noktasi")], f"Pim_noktasi_{k}")
        for align, flip in ((2, False), (0, False), (1, False), (0, True), (1, True)):       # a flipped angle mate is caught here and the next variant tried
            comps[dis].Transform2 = xf(*fold_pose(k, FOLD_DEG))
            rebuild()
            mate(6, [(ic, "Kord_ekseni"), (dis, "Kord_ekseni")], f"Katlama_acisi_{k}", FOLD_DEG, align, flip)
            errs = []
            for deg in (FOLD_DEG, 40.0, 0.0, 20.0, FOLD_DEG, 0.0):
                set_angle(k, deg)
                rebuild()
                errs.append((deg, *fold_error(k, deg)))
            worst = max(max(e[1:]) for e in errs)
            tries.append({"blade": k, "align": align, "flip": flip, "kept": worst < 1e-3, "worst_error_deg_or_mm": worst,
                          "angle_deg__rotation_error_deg__translation_error_mm": errs})
            if worst < 1e-3:
                break
            angle_mate(k).Select2(False, 0)
            val(asm.EditDelete)
        else:
            raise RuntimeError(f"no angle mate variant reproduces the fold direction for blade {k}: {tries}")
    report["angle_mate_variants_tried"] = tries
    save(asm, ASM_PATH)


step("assembly: components and mates", build_assembly, optional=False)
report["components"] = roles
report["placement_method"] = ("hub, inner blades and all hardware: exact transforms from the placement data, then fixed. Outer blades: three mates each "
                              "(Pim_ekseni: pin axes coincident; Pim_noktasi: points P coincident; Katlama_acisi: angle between the chord axes).")


def collect_parts():
    for name in docs:
        parts[name] = part_facts(name)
    report["parts"] = parts


step("parts: volume, mass, bounds against the JSON", collect_parts, optional=False)

CONFIGS = {"Acik": (0.0, 0.0), "Katli": (FOLD_DEG, FOLD_DEG), "Tek_katli": (FOLD_DEG, 0.0), "Serbest": None, "Patlatilmis": (0.0, 0.0)}


def free_state_check():
    """In the free state the outer blade must keep a hand-set fold angle and must be pulled back onto the pin when pushed off it."""
    key = "dis_kanat_1"
    comps[key].Transform2 = xf(*fold_pose(1, 30.0))
    rebuild()
    kept = fold_error(1, 30.0)
    R, t = fold_pose(1, 30.0)
    comps[key].Transform2 = xf(R, t + 5.0 * E2 + 3.0 * N)
    rebuild()
    Rg, tg = pose(key)
    out = {"set_to_30_deg_and_rebuilt__rotation_error_deg": kept[0], "translation_error_mm": kept[1],
           "pushed_5mm_along_span_and_3mm_along_pin__P_ends_this_far_from_P_mm": float(np.linalg.norm(Rg @ P + tg - P)),
           "pin_axis_tilt_after_push_deg": math.degrees(math.acos(min(1.0, float((Rg @ N) @ N))))}
    comps[key].Transform2 = xf(*fold_pose(1, 0.0))
    rebuild()
    return out


def build_configs():
    val(asm.GetActiveConfiguration).Name = "Acik"
    for name in list(CONFIGS)[1:]:
        if asm.AddConfiguration3(name, "", "", 0) is None:
            raise RuntimeError(f"configuration {name} not added")
    for name, angles in CONFIGS.items():
        asm.ShowConfiguration2(name)
        for k in (1, 2):
            if angles is None:
                if not angle_mate(k).SetSuppression2(0, 3, sarr([name])):
                    raise RuntimeError("angle mate not suppressed")
            else:
                set_angle(k, angles[k - 1], [name])
        rebuild()
    out = {}
    for name, angles in CONFIGS.items():                       # a second pass: each state must survive the others having been set
        asm.ShowConfiguration2(name)
        rebuild()
        if angles is None:
            out[name] = {"angle_mates_suppressed": [bool(val(angle_mate(k).IsSuppressed)) for k in (1, 2)], "free_state": free_state_check()}
        else:
            e = [fold_error(k, angles[k - 1]) for k in (1, 2)]
            out[name] = {"angles_deg": angles, "rotation_error_deg": [x[0] for x in e], "translation_error_mm": [x[1] for x in e]}
    report["fold_check"] = {"what": "outer blade transform read from SolidWorks against the rotation by fold_sign*angle about n through P",
                            "configurations": out,
                            "largest_rotation_error_deg": max(max(v["rotation_error_deg"]) for v in out.values() if "angles_deg" in v),
                            "largest_translation_error_mm": max(max(v["translation_error_mm"]) for v in out.values() if "angles_deg" in v)}
    free = out["Serbest"]["free_state"]
    if report["fold_check"]["largest_rotation_error_deg"] > 1e-3 or not all(out["Serbest"]["angle_mates_suppressed"]) or max(free.values()) > 1e-3:
        raise RuntimeError(f"configuration states are wrong: {out}")


step("configurations", build_configs, optional=False)


# ---------------------------------------------------------------- checks
def half_keys(k):
    return [f"{p}_{k}" for p in ("ic_kanat", "dis_kanat", BOLT, "pul_bas", SLEEVE, "pul_somun", NUTP)]


def summed_mass(keys):
    """Mass and centre of mass of components from each part's own SolidWorks mass properties and the component transforms."""
    m = np.array([parts[roles[c]["part"]]["mass_g"] for c in keys])
    cg = np.array([pose(c)[0] @ np.array(parts[roles[c]["part"]]["centre_of_mass_mm"]) + pose(c)[1] for c in keys])
    return {"mass_g": float(m.sum()), "centre_of_mass_mm": r4(m @ cg / m.sum())}


def sw_mass(keys=None):
    asm.ClearSelection2(True)
    for c in keys or []:
        comps[c].Select2(True, 0)
    try:
        return mass_props(asm, selected=bool(keys))
    finally:
        asm.ClearSelection2(True)


def interferences():
    mgr = asm.InterferenceDetectionManager
    mgr.TreatCoincidenceAsInterference = False
    found = []
    for it in (val(mgr.GetInterferences) or []):
        found.append({"components": sorted(c.Name2 for c in (val(it.Components) or [])), "volume_mm3": it.Volume * 1e9})
    val(mgr.Done)
    return sorted(found, key=lambda f: -f["volume_mm3"])


def checks():
    out = {}
    for name in ("Acik", "Katli", "Tek_katli"):
        asm.ShowConfiguration2(name)
        rebuild()
        c = out[name] = {}
        hits = step(f"interference: {name}", interferences)
        c["interference"] = {"detected": hits, "count": None if hits is None else len(hits),
                             "total_volume_mm3": None if hits is None else sum(h["volume_mm3"] for h in hits)}
        c["rotor_mass_solidworks"] = step(f"mass: {name}", sw_mass)
        c["rotor_mass_summed_from_parts"] = summed_mass(list(comps))
        for k in (1, 2):
            c[f"blade_half_{k}_solidworks_selection"] = step(f"mass of blade half {k}: {name}", lambda: sw_mass(half_keys(k)))
            c[f"blade_half_{k}_summed_from_parts"] = summed_mass(half_keys(k))
        box = tight_box([(list(comps[key].GetBodies2(0) or []), *pose(key)) for key in comps])
        c["bounding_box_mm"] = {"min": r4(box[0]), "max": r4(box[1]), "size": r4(box[1] - box[0]), "method": "extreme points of every solid body (exact)"}
        c["bounding_box_solidworks_display_mm"] = r4(np.array(asm.GetBox(0)) * 1e3)
    report["checks"] = out
    report["interference_settings"] = {"tool": "IInterferenceDetectionMgr on the whole assembly, all 15 components", "treat_coincidence_as_interference": False,
                                       "blade_half": "inner blade + outer blade + screw, two washers, sleeve, nut; the hub is not in a half"}
    report["design_mass_model_for_comparison"] = {k: design["mass"][k] for k in ("rotor_g", "blade_half_g", "blade_half_cg_mm", "pivot_total_g", "method")}
    for name, c in out.items():                                # SolidWorks' assembly figure must be the sum of the separately weighed parts
        for a, b in (("rotor_mass_solidworks", "rotor_mass_summed_from_parts"), ("blade_half_1_solidworks_selection", "blade_half_1_summed_from_parts")):
            if c[a] is None or abs(c[a]["mass_g"] - c[b]["mass_g"]) > 1e-6 * c[b]["mass_g"] or np.abs(np.array(c[a]["centre_of_mass_mm"]) - c[b]["centre_of_mass_mm"]).max() > 1e-3:
                raise RuntimeError(f"{name}: {a} {c[a]} disagrees with {b} {c[b]}")


step("checks: interference, mass, bounds", checks)

# ---------------------------------------------------------------- assembly captures
X, Y, Z = np.eye(3)
HW1 = [f"{p}_1" for p in (BOLT, "pul_bas", SLEEVE, "pul_somun", NUTP)]
ISO = (0.55 * X - 0.45 * Y + 0.7 * Z, Z)


def zoom_on(keys, factor):
    asm.ClearSelection2(True)
    for c in keys:
        comps[c].Select2(True, 0)
    zoom_selected(asm, factor)


def section(plane):
    d = val(asm.ModelViewManager.CreateSectionViewData)
    d.FirstPlane = comps["ic_kanat_1"].FeatureByName(plane)
    if not asm.ModelViewManager.CreateSectionView(d):
        raise RuntimeError(f"section on {plane} not created")


def captures():
    activate()
    asm.Extension.HideFeatureManager(True)                     # otherwise the fit is centred on the part of the window beside the tree
    asm.ActiveView.DisplayMode = 5                             # shaded with edges
    asm.ShowConfiguration2("Acik")
    rebuild()
    look(*ISO), shot("01_acik_izometrik")
    look(Z, -X), shot("02_acik_ust")                           # along the rotor axis, span to the right
    look(X, Z), shot("03_acik_yan")                            # along the chord direction: span and thickness
    look(-Y, Z), shot("04_acik_profil")                        # along the span, from blade 2's tip toward blade 1
    look(N + 0.9 * E1 - 0.5 * E2, N, fit=False), zoom_on(HW1, 0.22), shot("05_mafsal_yakin_somun_tarafi")
    look(-N + 0.9 * E1 - 0.5 * E2, N, fit=False), zoom_on(HW1, 0.22), shot("06_mafsal_yakin_bas_tarafi")
    asm.ShowConfiguration2("Katli")
    rebuild()
    look(*ISO), shot("07_katli_izometrik")
    look(Z, -X), shot("08_katli_ust")
    look(N, -E1, fit=False), zoom_on(HW1, 0.12), shot("09_katli_mafsal_ust")
    asm.ShowConfiguration2("Tek_katli")
    rebuild()
    look(Z, -X), shot("10_tek_katli_ust")
    asm.ShowConfiguration2("Acik")
    rebuild()


step("captures: views", captures)


def section_captures():
    for cfg, name, plane, toward, up, factor in (("Acik", "11_kesit_pim_ekseni", "Pim_kesit_duzlemi", E1, N, 0.28),
                                                 ("Acik", "12_kesit_dil_orta_duzlemi", "Mafsal_orta_duzlemi", N, -E1, 0.16),
                                                 ("Katli", "13_kesit_dil_orta_duzlemi_katli", "Mafsal_orta_duzlemi", N, -E1, 0.16)):
        def one():
            asm.ShowConfiguration2(cfg)
            rebuild()
            section(plane)
            try:
                look(toward, up, fit=False), zoom_on(HW1, factor), shot(name)
                look(-toward, up, fit=False), zoom_on(HW1, factor), shot(name + "_karsi")
            finally:
                val(asm.ModelViewManager.RemoveSectionView)
        step(f"capture: section {plane} ({cfg})", one)


step("captures: sections", section_captures)


def exploded():
    asm.ShowConfiguration2("Patlatilmis")
    rebuild()
    before = {c: pose(c)[1] for c in comps}
    if not val(asm.CreateExplodedView):
        raise RuntimeError("CreateExplodedView returned false")
    cfg = asm.ConfigurationManager.ActiveConfiguration
    for auto in [cfg.GetExplodeStep(i).Name for i in range(val(cfg.GetNumberOfExplodeSteps))]:        # it arrives with an automatic explosion of everything
        cfg.DeleteExplodeStep(auto)
    moves = (("dis_kanat_1", "Aciklik_ekseni", 60.0, E2), (f"{BOLT}_1", "Mafsal_ekseni", -40.0, N), ("pul_bas_1", "Mafsal_ekseni", -22.0, N),
             (f"{NUTP}_1", "Mafsal_ekseni", 40.0, N), ("pul_somun_1", "Mafsal_ekseni", 26.0, N), (f"{SLEEVE}_1", "Mafsal_ekseni", 12.0, N))
    for key, axis, dist, _ in moves:
        asm.ClearSelection2(True)
        comps[key].Select2(True, 1)
        comps["ic_kanat_1"].FeatureByName(axis).Select2(True, 2)                 # the direction: a hinge axis of the inner blade
        err = byref()
        st = cfg.AddExplodeStep2(abs(dist) / 1000.0, 2, dist < 0, 0.0, -1, False, False, False, err)
        if st is None:
            raise RuntimeError(f"explode step for {key}: error {err.value}")
        st.Name = f"Patlat_{key}"
    asm.ClearSelection2(True)
    rebuild()
    wanted = {c: np.zeros(3) for c in comps}
    wanted.update({key: dist * direction for key, _, dist, direction in moves})
    moved = {c: pose(c)[1] - before[c] for c in comps}
    worst = max(float(np.abs(moved[c] - wanted[c]).max()) for c in comps)
    views = list(val(asm.GetExplodedViewNames) or [])
    report["exploded_view"] = {"configuration": "Patlatilmis", "view": views, "steps": {k: {"wanted_mm": r4(wanted[k]), "moved_mm": r4(moved[k])} for k, *_ in moves},
                               "components_that_must_not_move": len(comps) - len(moves), "largest_difference_over_all_components_mm": worst,
                               "saved_state": "collapsed: in SolidWorks activate configuration Patlatilmis and choose Explode on ExplView1"}
    look(E1 + 0.3 * N - 0.25 * E2, N, fit=False), zoom_on(HW1, 0.4), shot("14_patlatilmis_donanim")
    look(E1 + 0.15 * N + 0.6 * E2, N, fit=False), zoom_on(HW1, 0.55), shot("15_patlatilmis_donanim_yakin")
    look(*ISO), shot("15b_patlatilmis_genel")
    for v in views:
        asm.ShowExploded2(False, v)
    if worst > 0.01:
        raise RuntimeError(f"exploded positions differ from the intended ones by {worst:.3f} mm (captures kept)")


step("exploded view", exploded)


def motion():
    asm.ShowConfiguration2("Katli")
    for k in (1, 2):
        set_angle(k, 0.0, ["Katli"])
    rebuild()
    look(Z, -X)                                                # fitted on the open rotor, the widest state
    asm.ActiveView.ZoomByFactor(0.9)
    worst, frames = 0.0, []
    for i in range(N_FRAMES + 1):
        deg = FOLD_DEG * i / N_FRAMES
        for k in (1, 2):
            set_angle(k, deg, ["Katli"])
        rebuild()
        worst = max([worst] + [max(fold_error(k, deg)) for k in (1, 2)])
        frames.append(shot(f"kare_{i:03d}", FRAMES))
    small = [Image.open(f).convert("RGB").resize((960, 600), Image.LANCZOS) for f in frames]
    seq = small[:1] * 8 + small + small[-1:] * 8 + small[::-1]
    seq[0].save(OUT / "rotor_katlanma.gif", save_all=True, append_images=seq[1:], duration=90, loop=0)
    report["motion"] = {"frames": len(frames), "angles_deg": [0.0, FOLD_DEG], "both_blades": True, "largest_pose_error_over_frames_deg_or_mm": worst,
                        "gif": "rotor_katlanma.gif", "frame_folder": FRAMES.name, "mp4": None,
                        "what": "each frame is a rebuilt mate solution at that fold angle (kinematics only: no dynamics, no contact)"}
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        r = subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-framerate", "12", "-i", str(FRAMES / "kare_%03d.png"), "-pix_fmt", "yuv420p",
                            str(OUT / "rotor_katlanma.mp4")], capture_output=True, text=True)
        if r.returncode == 0:
            report["motion"]["mp4"] = "rotor_katlanma.mp4"
        else:
            report["failed_or_skipped"].append({"step": "motion: mp4", "reason": r.stderr[-300:]})
    else:
        report["failed_or_skipped"].append({"step": "motion: mp4", "reason": "no ffmpeg on PATH and no imageio-ffmpeg; nothing was installed"})


step("motion sequence", motion)


def exports():
    for cfg, name in (("Acik", "rotor_acik.step"), ("Katli", "rotor_katli.step")):
        asm.ShowConfiguration2(cfg)
        rebuild()
        if cfg == "Katli" and max(max(fold_error(k, FOLD_DEG)) for k in (1, 2)) > 1e-6:
            raise RuntimeError("Katli is not at the folded pose at export time")
        save(asm, OUT / name)


step("STEP export", exports)


# ---------------------------------------------------------------- save, close, reopen
def finish():
    asm.ShowConfiguration2("Acik")
    rebuild()
    look(*ISO)
    asm.Extension.HideFeatureManager(False)
    saved = sw_mass()
    e, w = byref(), byref()
    if not asm.Save3(1, e, w):
        raise RuntimeError(f"Save3 error {e.value}")
    n_before = asm.GetComponentCount(True)
    close_mine()
    e, w = byref(), byref()
    again = sw.OpenDoc6(str(ASM_PATH), 2, 1, "", e, w)
    if again is None:
        raise RuntimeError(f"reopen failed: {e.value}")
    again.ForceRebuild3(False)
    mass = mass_props(again)["mass_g"]
    report["reopen_check"] = {"open_errors": e.value, "open_warnings": w.value, "components": again.GetComponentCount(True), "components_when_saved": n_before,
                              "rebuild_errors_whats_wrong_count": val(again.Extension.GetWhatsWrongCount), "configurations": list(again.GetConfigurationNames or []),
                              "active_configuration": val(again.GetActiveConfiguration).Name,
                              "mass_g": mass, "mass_when_saved_g": saved["mass_g"], "mass_difference_g": mass - saved["mass_g"]}
    rc = report["reopen_check"]
    rc["mass_difference_to_sum_of_parts_g"] = mass - sum(parts[r["part"]]["mass_g"] for r in roles.values())
    if rc["components"] != n_before or rc["rebuild_errors_whats_wrong_count"] or abs(rc["mass_difference_g"]) > 1e-9 or abs(rc["mass_difference_to_sum_of_parts_g"]) > 1e-6:
        raise RuntimeError(f"the reopened assembly differs from the saved one: {rc}")


step("save, close, reopen", finish)
finalize()
