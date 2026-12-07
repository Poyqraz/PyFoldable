"""Native SolidWorks rotor assembly of one design key: split hub clamping the collared root shanks, catalogue pivot, folding outer
blades, and a dynamics configuration with three freedoms (shaft angle, two fold angles).

    python sw_rotor.py --key B3                       build everything (the key's output folder is deleted and rebuilt)
    python sw_rotor.py --key B3 --motion              only the SOLIDWORKS Motion Analysis attempt, on the assembly already built
    python sw_rotor.py --key B3 --playback run.csv [--shaft-scale 0.05]
                                                      replay a calculated trajectory in the CAD model: columns t_s, shaft_deg and fold1_deg, fold2_deg
                                                      (or fold_blade1_deg, fold_blade2_deg); lines starting with # are carried into the caption

Windows Python with pywin32, numpy, Pillow; SolidWorks 2023. Nothing is installed; ffmpeg is used for MP4 only if it is on PATH.
Reads  <repo>/outputs/private/fold_dynamics_20261205/<KEY>/{alternative_full.json, hub_private.json, step/*.step}
       <repo>/reports/prototype_13in_20261118/fold_dynamics_20261205/hub_<KEY>.json
Writes <home>/Documents/PyFoldable_CAD/fold_dynamics_20261205/<KEY>/   (SolidWorks cannot save under the session's AppData or temp folders)
Touches only documents it opens itself; a document that was open before the run is left alone.
--keep-parts reuses the SLDPRT files of an earlier build; --leave-open keeps rotor.SLDASM open at the end.
"""
import argparse
import csv
import hashlib
import inspect
import json
import math
import shutil
import subprocess
import threading
import time
import traceback
from pathlib import Path

import numpy as np
import pythoncom
import win32com.client as wc
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--key", required=True)
ap.add_argument("--record", default="fold_dynamics_20261205", help="the record folder that holds the key (a later record reuses this tool)")
ap.add_argument("--fold-deg", type=float, help="the designed fold end, when the design record does not hold it yet; the clear angle is still searched below it")
ap.add_argument("--keep-parts", action="store_true")
ap.add_argument("--leave-open", action="store_true")
ap.add_argument("--motion", action="store_true")
ap.add_argument("--no-motion", action="store_true", help="a build without the Motion Analysis studies")
ap.add_argument("--motion-seconds", type=float)
ap.add_argument("--playback")
ap.add_argument("--shaft-scale", type=float, default=1.0)
ap.add_argument("--note", default="")
args = ap.parse_args()

REPO = Path(__file__).resolve().parents[4]
SRC = REPO / "outputs" / "private" / args.record / args.key
HUB_JSON = REPO / "reports" / "prototype_13in_20261118" / args.record / f"hub_{args.key}.json"
OUT = Path.home() / "Documents" / "PyFoldable_CAD" / args.record / args.key
IMG, FRAMES, STEPIN, PLAY, MOTION = OUT / "goruntuler", OUT / "kareler", OUT / "girdi_step", OUT / "oynatma_kareleri", OUT / "motion"
ASM_PATH, REPORT = OUT / "rotor.SLDASM", OUT / "sw_report.json"
N_FRAMES, SHOT = 30, (1920, 1200)
PLA, STEEL = 1240.0, 7850.0                                   # kg/m3
SOURCE_NOTE = "STEP içe aktarım (build123d/OCC üreticisi); unsur geçmişi yok"
PLAYBACK_CAPTION = ("numerical model trajectory played back in CAD (kinematic replay of a calculated curve); not a SolidWorks Motion solution, "
                    "not a measurement")
MOTION_WALL_LIMIT_S = 900.0                                    # a motion study still solving after this long is asked to stop
KINEMATIC_CAPTION = "kinematic sequence: the mates solved at each fold angle; no dynamics, no contact"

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


def rot_angle(R):
    return math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2))))


report = {"key": args.key, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": [], "failed_or_skipped": [], "captures": [], "notes": []}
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
        why = f"{type(exc).__name__}: {exc}"[:700]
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
hub = json.loads(HUB_JSON.read_text(encoding="utf-8"))
hub_private = json.loads((SRC / "hub_private.json").read_text(encoding="utf-8"))
pl, hwd = design["placement"], design["placement"]["hardware"]
P, E1, E2, N = (np.array(pl[k], float) for k in ("pin_point_P", "e1_chord", "e2_span", "n_pin_axis"))
SIGN, T = float(pl["fold_sign"]), float(pl["knuckle_thickness_mm"])
assert abs(N @ E1) < 1e-9 and np.allclose(np.cross(N, E1), E2, atol=1e-9), "placement frame is not e1 x e2 = n"
FOLD_DEG = args.fold_deg or (design.get("nominal_fold") or {}).get("clear_to_deg")
report["fold_end"] = {"deg": FOLD_DEG or 86.0, "source": "--fold-deg" if args.fold_deg else "alternative_full.json nominal_fold.clear_to_deg" if FOLD_DEG else
                      "fallback 86.0: nominal_fold.clear_to_deg was missing from alternative_full.json when this ran"}
FOLD_DEG = float(FOLD_DEG or 86.0)
SLEEVE_L = T + hwd["sleeve"]["length_over_knuckle_mm"]["nominal"]
WASH, SCREW, NUT = hwd["washer"], hwd["screw"], hwd["nut"]
M5 = SCREW["major_diameter_mm"]["nominal"]
SHANK_NEED = SLEEVE_L + 2 * WASH["thickness_mm"] + NUT["height_mm"] + 1.0
SHANK_L = min(L for L in SCREW["lengths_mm"] if L >= SHANK_NEED - 0.25)
# the hub clamp: simplified ISO 4762 M4 socket head cap screw and M4 hexagon nut (envelope sizes given with the task, not read on a source)
M4, M4_HEAD, M4_NUT = 4.0, (7.0, 4.0), (7.0, 3.2)
HUB_H, SHANK_X, MID_Z = hub["hub"]["height_mm"], hub_private["shank_axis_x_mm"], hub_private["shank_axis_z_mm"]
Z_TOP, Z_BOT = MID_Z + HUB_H / 2, MID_Z - HUB_H / 2
M4_NEED = HUB_H + M4_NUT[1] + 1.0
M4_L = min(L for L in (8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50) if L >= M4_NEED - 0.25)          # ISO 4762 stock lengths
CLAMP = hub["hub"]["clamp"]
CLAMP_XY = [CLAMP["circle_mm"] / 2 * np.array([math.cos(a), math.sin(a)])
            for a in (math.radians(CLAMP["angle_deg"] + 360.0 * i / CLAMP["count"]) for i in range(CLAMP["count"]))]


def tag(x):
    return f"{x:g}".replace(".", "p")


SLEEVE, WASHER = f"burc_{hwd['name']}", f"pul_{tag(WASH['bore_mm'])}x{tag(WASH['outer_diameter_mm'])}x{tag(WASH['thickness_mm'])}"
BOLT, NUTP, HBOLT, HNUT = f"civata_M5x{SHANK_L}_bombe", "somun_M5_ince", f"civata_M4x{M4_L}_silindir", "somun_M4"
IMPORTED = ("gobek_alt", "gobek_ust", "ic_kanat_kok", "dis_kanat")
NATIVE = (SLEEVE, WASHER, BOLT, NUTP, HBOLT, HNUT)
COLOUR = {"gobek_alt": (0.36, 0.38, 0.43), "gobek_ust": (0.50, 0.53, 0.60), "ic_kanat_kok": (0.80, 0.83, 0.88), "dis_kanat": (0.95, 0.62, 0.25),
          SLEEVE: (0.85, 0.68, 0.25), WASHER: (0.72, 0.76, 0.80), BOLT: (0.22, 0.22, 0.25), NUTP: (0.30, 0.48, 0.75), HBOLT: (0.20, 0.20, 0.22),
          HNUT: (0.30, 0.48, 0.75)}
S_HEAD_FACE, S_NUT_END = -T / 2, -T / 2 + SLEEVE_L           # along the pin axis from P; each pivot part's +z runs along n
STACK = {"civata": S_HEAD_FACE - WASH["thickness_mm"], "pul_bas": S_HEAD_FACE - WASH["thickness_mm"], "burc": S_HEAD_FACE, "pul_somun": S_NUT_END,
         "somun": S_NUT_END + WASH["thickness_mm"]}
PIVOT = (("civata", BOLT, "civata"), ("pul_bas", WASHER, "baş tarafı pulu"), ("burc", SLEEVE, "burç"), ("pul_somun", WASHER, "somun tarafı pulu"),
         ("somun", NUTP, "somun"))
RZ, RX = np.diag([-1.0, -1.0, 1.0]), np.diag([1.0, -1.0, -1.0])   # blade 2: 180 deg about z; a clamp screw points down: 180 deg about x
FRAME = np.column_stack([E1, E2, N])                           # pivot part axes x, y, z -> e1, e2, n
X, Y, Z = np.eye(3)


def fold_pose(k, deg):
    """Rotor-frame pose of outer blade k (1 or 2) folded by deg: rotation by fold_sign*deg about n through P."""
    R = rot(N, SIGN * deg)
    t = P - R @ P
    return (R, t) if k == 1 else (RZ @ R, RZ @ t)


def layout():
    """Every component: key -> (part, rotation, translation mm, role). The nominal open pose in the rotor frame."""
    L = {"gobek_alt": ("gobek_alt", np.eye(3), np.zeros(3), "göbek alt yarısı: dönen grubun tabanı"),
         "gobek_ust": ("gobek_ust", np.eye(3), np.zeros(3), "göbek üst yarısı (kök saplarını sıkar)")}
    for i, xy in enumerate(CLAMP_XY, 1):
        L[f"gobek_civata_{i}"] = (HBOLT, RX, np.array([*xy, Z_TOP]), f"göbek sıkma civatası {i} (baş üstte)")
        L[f"gobek_somun_{i}"] = (HNUT, RX, np.array([*xy, Z_BOT]), f"göbek sıkma somunu {i} (altta)")
    for k, Rk in ((1, np.eye(3)), (2, RZ)):
        L[f"ic_kanat_kok_{k}"] = ("ic_kanat_kok", Rk, np.zeros(3), f"kanat {k}: iç kanat, kök sapı ve bileziğiyle")
        L[f"dis_kanat_{k}"] = ("dis_kanat", Rk, np.zeros(3), f"kanat {k}: dış kanat (dil), katlanır")
        for key, part, what in PIVOT:
            L[f"{key}_{k}"] = (part, Rk @ FRAME, Rk @ (P + STACK[key] * N), f"kanat {k}: mafsal {what} (pim ekseninde s = {STACK[key]:+.3f} mm)")
    return L


LAYOUT = layout()
OUTER = ("dis_kanat_1", "dis_kanat_2")
GROUP = [k for k in LAYOUT if k not in OUTER and k != "gobek_alt"]          # locked to the hub lower half
SERVICE_HIDDEN = ["gobek_ust"] + [f"gobek_civata_{i}" for i in range(1, len(CLAMP_XY) + 1)]
HW1 = [f"{key}_1" for key, _, _ in PIVOT]
HUB_KEYS = ["gobek_alt", "gobek_ust"] + [k for k in LAYOUT if k.startswith(("gobek_civata", "gobek_somun"))]


def state_pose(key, shaft_deg=0.0, folds=(0.0, 0.0)):
    """Rotor-frame pose of a component with the hub group turned by shaft_deg about z and the outer blades folded."""
    R, t = fold_pose(int(key[-1]), folds[int(key[-1]) - 1]) if key in OUTER else LAYOUT[key][1:3]
    Rs = rot(Z, shaft_deg)
    return Rs @ R, Rs @ t


# ---------------------------------------------------------------- SolidWorks session
sw = wc.Dispatch("SldWorks.Application")
sw.Visible = True
mu = sw.GetMathUtility
mu._FlagAsMethod("CreateTransform")                            # late binding would read it as a property and hand back an identity transform
report["solidworks"] = {"revision": sw.RevisionNumber, "license_type": val(sw.GetCurrentLicenseType),
                        "license_type_meaning": {0: "Full", 5: "Office", 6: "Professional", 7: "Premium"}.get(val(sw.GetCurrentLicenseType), "other")}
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
                       for f in sorted(OUT.rglob("*")) if f.is_file() and f.name != REPORT.name and not f.name.startswith("~$")]
    report["ended"], report["seconds"] = time.strftime("%Y-%m-%d %H:%M:%S"), round(time.time() - t0, 1)
    REPORT.write_text(json.dumps(report, indent=1, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    print(json.dumps({k: report.get(k) for k in ("fatal", "failed_or_skipped", "seconds")}, indent=1, ensure_ascii=False))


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


def ref_plane(owner, i):
    """The i-th default plane (0 XY, 1 XZ, 2 YZ) of a document or of a component, whatever the interface language calls it."""
    f = owner.FirstFeature
    while f is not None:
        if f.GetTypeName2 == "RefPlane":
            if i == 0:
                return f
            i -= 1
        f = f.GetNextFeature
    raise RuntimeError("default plane not found")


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
    """Mass, centre of mass and volume of a document (or of its selected components) in one call."""
    st = byref()
    a = doc.Extension.GetMassProperties2(1, st, selected)
    if a is None or st.value != 0:
        raise RuntimeError(f"GetMassProperties2 status {st.value}")
    return {"mass_g": a[5] * 1e3, "centre_of_mass_mm": r4(np.array(a[:3]) * 1e3), "volume_mm3": a[3] * 1e9}


def inertia_props(doc):
    """(mass g, centre mm, inertia tensor about the centre in document axes, g mm2) from IMassProperty.
    GetMomentOfInertia lists products of inertia with a plus sign, so the tensor's off-diagonal terms are their negatives (the assembly's own
    principal moments confirm it in checks()). The principal moments themselves are not used: for a reopened part with an overridden mass they
    come back as zeros. Mass is read first: read after Volume it comes back at density 1."""
    mp = val(doc.Extension.CreateMassProperty)
    m = mp.Mass
    c = np.array(mp.CenterOfMass)
    L = np.array(mp.GetMomentOfInertia(0)).reshape(3, 3)
    return m * 1e3, c * 1e3, (2 * np.diag(np.diag(L)) - L) * 1e9


def about_axis(m, c, I, point, axis):
    """Moment of inertia about the axis through point: the tensor about the centre plus the parallel-axis term."""
    a = unit(axis)
    d = (c - point) - ((c - point) @ a) * a
    return float(a @ I @ a + m * (d @ d))


def part_facts(name):
    doc = docs[name]
    bodies = solid_bodies(doc)
    m, c, I = inertia_props(doc)
    out = {"solid_bodies": len(bodies), **mass_props(doc), "density_kg_m3": doc.Extension.GetUserPreferenceDouble(7, 0),
           "bounds_mm": [r4(b) for b in tight_box([(bodies, np.eye(3), np.zeros(3))])], "inertia_about_centre_g_mm2": [r4(row) for row in I]}
    rho = PLA if name in IMPORTED else STEEL
    if abs(out["mass_g"] - out["volume_mm3"] * rho * 1e-6) > 1e-6 * out["mass_g"] or abs(m - out["mass_g"]) > 1e-6 * m:
        raise RuntimeError(f"{name}: mass {out['mass_g']} g (IMassProperty {m} g) is not volume x the density that was set")
    if name in IMPORTED:
        ref = (hub["files"] | design["files"])[f"{name}.step"]
        cmp = {"volume_json_mm3": ref["volume_mm3"], "volume_difference_mm3": out["volume_mm3"] - ref["volume_mm3"],
               "volume_difference_percent": 100 * (out["volume_mm3"] / ref["volume_mm3"] - 1)}
        if "bounds_mm" in ref:
            cmp["bounds_difference_mm"] = [r4(d) for d in np.array(out["bounds_mm"]) - np.array(ref["bounds_mm"])]
            cmp["note"] = ("SolidWorks bounds are extreme points of the solid; where they are tighter than the JSON, the JSON box is the generator's "
                           "looser (not optimal) bounding box")
        out["compare_with_json"] = cmp
    return out


# ---------------------------------------------------------------- views and captures
def look(toward_viewer, up, fit=True, doc=None):
    """Orient the view: toward_viewer is the model direction pointing out of the screen, up the model direction pointing up."""
    doc = doc or asm
    w = unit(toward_viewer)
    u = unit(np.asarray(up, float) - (np.asarray(up, float) @ w) * w)
    doc.ActiveView.Orientation3 = xf(np.vstack([np.cross(u, w), u, w]))
    if fit:
        val(doc.ViewZoomtofit2)
    val(doc.GraphicsRedraw2)


def caption(path, text):
    """A white band with the text (a string, or several lines) along the bottom of an image."""
    lines = [text] if isinstance(text, str) else list(text)
    size = 30 if len(lines) == 1 else 22
    im = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(im)
    top = im.height - (size + 8) * len(lines) - 14
    d.rectangle([0, top, im.width, im.height], fill=(255, 255, 255))
    for i, line in enumerate(lines):
        d.text((18, top + 8 + i * (size + 8)), line, fill=(0, 0, 0), font=ImageFont.load_default(size=size))
    im.save(path)


def shot(name, folder=IMG, text=None):
    bmp = folder / f"{name}.bmp"
    if not asm.SaveBMP(str(bmp), *SHOT) or not bmp.exists():
        raise RuntimeError(f"capture {name} not written")
    Image.open(bmp).save(folder / f"{name}.png")
    bmp.unlink()
    if text:
        caption(folder / f"{name}.png", text)
    if folder is IMG:
        report["captures"].append(f"{IMG.name}/{name}.png")
    return folder / f"{name}.png"


def movie(frames, stem, frame_ms, hold=8, back=False):
    """An animated GIF (960 px wide) and, if ffmpeg is on PATH, an MP4 from PNG frames named <prefix>_000.png ..."""
    small = [Image.open(f).convert("RGB").resize((960, 600), Image.LANCZOS) for f in frames]
    seq = small[:1] * hold + small + small[-1:] * hold + (small[::-1] if back else [])
    seq[0].save(OUT / f"{stem}.gif", save_all=True, append_images=seq[1:], duration=frame_ms, loop=0)
    out = {"gif": f"{stem}.gif", "mp4": None, "frames": len(frames)}
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        pattern = str(frames[0].parent / (frames[0].stem[:-3] + "%03d.png"))
        r = subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-framerate", f"{1000.0 / frame_ms:.3f}", "-i", pattern, "-pix_fmt", "yuv420p",
                            str(OUT / f"{stem}.mp4")], capture_output=True, text=True)
        if r.returncode == 0:
            out["mp4"] = f"{stem}.mp4"
        else:
            report["failed_or_skipped"].append({"step": f"{stem}: mp4", "reason": r.stderr[-300:]})
    else:
        report["failed_or_skipped"].append({"step": f"{stem}: mp4", "reason": "no ffmpeg on PATH; nothing was installed"})
    return out


# ---------------------------------------------------------------- parts
docs, parts = {}, {}


def extrude(doc, draw, depth_mm, name, reverse=False):
    """A sketch on the first plane (XY) drawn by draw(sketch manager), extruded along +z (or -z)."""
    if not ref_plane(doc, 0).Select2(False, 0):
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


def make_native(name, build, volume_mm3, props):
    doc = sw.NewDocument(TPL_PART, 0, 0.0, 0.0)
    save(doc, OUT / f"{name}.SLDPRT")                          # a path at once: a leftover is then recognisably ours
    docs[name] = doc
    build(doc)
    got = mass_props(doc)["volume_mm3"]
    if abs(got - volume_mm3) > 1e-6 * volume_mm3:
        raise RuntimeError(f"{name}: volume {got:.6f} mm3, expected {volume_mm3:.6f}")
    set_props(doc, name, STEEL, {"Kaynak": "SolidWorks unsurları (çizim + ekstrüzyon), sw_rotor.py", "Malzeme": "çelik, 7.85 g/cm3 (varsayım)", **props})
    val(doc.EditRebuild3)
    save(doc, OUT / f"{name}.SLDPRT")


def screw(shank_d, shank_l, head_d, head_h):
    """A screw as two cylinders: shank along +z from the under-head plane z = 0, head along -z."""
    def build(doc):
        extrude(doc, circles(shank_d), shank_l, "Govde_duz")
        extrude(doc, circles(head_d), head_h, "Bas", reverse=True)
    return build, math.pi / 4 * (shank_d ** 2 * shank_l + head_d ** 2 * head_h)


def datums(doc, sketch, lines, points, axes, planes, ref_point=None):
    """Reference geometry on an imported part: a fixed 3D sketch of lines and points (mm), axes on lines, planes normal to a line at a point."""
    sm = doc.SketchManager
    sm.Insert3DSketch(True)
    sm.AddToDB = True
    seg = {k: sm.CreateLine(*(np.asarray(a) * 1e-3), *(np.asarray(b) * 1e-3)) for k, (a, b) in lines.items()}
    pts = {k: sm.CreatePoint(*(np.asarray(p) * 1e-3)) for k, p in points.items()}
    sm.AddToDB = False
    doc.ClearSelection2(True)
    for s in list(seg.values()) + list(pts.values()):
        s.Select2(True, 0)
    doc.SketchAddConstraints("sgFIXED")
    sm.Insert3DSketch(True)
    last_feature(doc, sketch)
    for key, name in axes:
        doc.ClearSelection2(True)
        if not seg[key].Select2(False, 0) or not doc.InsertAxis2(True):
            raise RuntimeError(f"axis {name} not created")
        last_feature(doc, name)
    if ref_point:
        doc.ClearSelection2(True)
        seg[ref_point[0]].Select2(False, 0)
        seg[ref_point[1]].Select2(True, 0)
        if not doc.FeatureManager.InsertReferencePoint(6, 0, 0.0, 1):            # the intersection of two lines
            raise RuntimeError("reference point not created")
        last_feature(doc, ref_point[2])
    for line, point, name in planes:
        doc.ClearSelection2(True)
        seg[line].Select2(False, 0)
        pts[point].Select2(True, 1)
        if doc.FeatureManager.InsertRefPlane(2, 0.0, 4, 0.0, 0, 0.0) is None:
            raise RuntimeError(f"plane {name} not created")
        last_feature(doc, name).Select2(False, 0)
        val(doc.BlankRefGeom)                                  # hidden: the planes serve sections, they need not be drawn
    doc.ClearSelection2(True)


def hinge_datums(doc):
    datums(doc, "Mafsal_cizimi", {"pin": (P - 15 * N, P + 15 * N), "chord": (P, P + 20 * E1), "span": (P, P + 20 * E2)}, {"P": P},
           [("pin", "Mafsal_ekseni"), ("chord", "Kord_ekseni"), ("span", "Aciklik_ekseni")],
           [("pin", "P", "Mafsal_orta_duzlemi"), ("chord", "P", "Pim_kesit_duzlemi")], ref_point=("pin", "chord", "Mafsal_noktasi"))


def hub_datums(doc):
    s = np.array([SHANK_X, 0.0, MID_Z])
    datums(doc, "Gobek_cizimi", {"z": ((0, 0, Z_BOT - 8), (0, 0, Z_TOP + 8)), "shank": (s, s + 40 * Y), "x": (s, s + 20 * X)}, {"mid": (0, 0, MID_Z), "s": s},
           [("z", "Rotor_ekseni"), ("shank", "Sap_ekseni")], [("z", "mid", "Ayrim_duzlemi"), ("x", "s", "Sap_kesit_duzlemi")])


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
    if name == "gobek_alt":
        hub_datums(doc)
    elif name != "gobek_ust":
        hinge_datums(doc)
    val(doc.EditRebuild3)
    save(doc, OUT / f"{name}.SLDPRT")


def build_parts():
    d_o, d_i, L = hwd["sleeve"]["outer_diameter_mm"], hwd["sleeve"]["bore_mm"], SLEEVE_L
    make_native(SLEEVE, lambda doc: extrude(doc, circles(d_o, d_i), L, "Burc"), math.pi / 4 * (d_o ** 2 - d_i ** 2) * L,
                {"Olcu": f"dis cap {d_o}, delik {d_i}, boy {L:g} mm (mafsal kalinligi {T:g} + {L - T:g})", "Durum": hwd.get("status", "")})
    d_o, d_i, L = WASH["outer_diameter_mm"], WASH["bore_mm"], WASH["thickness_mm"]
    make_native(WASHER, lambda doc: extrude(doc, circles(d_o, d_i), L, "Pul"), math.pi / 4 * (d_o ** 2 - d_i ** 2) * L,
                {"Olcu": f"{d_i} x {d_o} x {L} mm", "Durum": hwd.get("status", "")})
    af, h = NUT["across_flats_mm"], NUT["height_mm"]
    make_native(NUTP, lambda doc: extrude(doc, hexagon(af, M5), h, "Somun"), (math.sqrt(3) / 2 * af ** 2 - math.pi / 4 * M5 ** 2) * h,
                {"Olcu": f"ISO 4035 M5 ince somun, anahtar agzi {af}, yukseklik {h} mm", "Basitlestirme": "diş yok: delik anma çapı 5.0 mm düz silindir"})
    build, vol = screw(M5, SHANK_L, SCREW["head_diameter_mm"], SCREW["head_height_mm"])
    make_native(BOLT, build, vol, {"Olcu": f"ISO 7380-1 M5 x {SHANK_L} bombe baş, baş {SCREW['head_diameter_mm']} x {SCREW['head_height_mm']} mm",
                                   "Basitlestirme": "diş, kubbe ve anahtar yuvası yok: gövde 5.0 mm düz silindir, baş silindirik zarf"})
    build, vol = screw(M4, M4_L, *M4_HEAD)
    make_native(HBOLT, build, vol, {"Olcu": f"ISO 4762 M4 x {M4_L} silindir baş, baş {M4_HEAD[0]} x {M4_HEAD[1]} mm",
                                    "Basitlestirme": "diş ve anahtar yuvası yok: gövde 4.0 mm düz silindir, baş silindirik zarf; ölçüler anma değeri"})
    af, h = M4_NUT
    make_native(HNUT, lambda doc: extrude(doc, hexagon(af, M4), h, "Somun"), (math.sqrt(3) / 2 * af ** 2 - math.pi / 4 * M4 ** 2) * h,
                {"Olcu": f"M4 altıgen somun, anahtar agzi {af}, yukseklik {h} mm", "Basitlestirme": "diş yok: delik anma çapı 4.0 mm düz silindir"})
    for name in IMPORTED:
        make_imported(name)


def open_parts():
    for name in NATIVE + IMPORTED:
        e, w = byref(), byref()
        docs[name] = sw.OpenDoc6(str(OUT / f"{name}.SLDPRT"), 1, 1, "", e, w)
        if docs[name] is None:
            raise RuntimeError(f"cannot reopen {name}: {e.value}")


# ---------------------------------------------------------------- assembly
roles = {}


class Fresh(dict):
    """key -> component, fetched anew by name on every use: a component pointer goes stale when the configuration changes."""
    def __getitem__(self, key):
        return asm.GetComponentByName(dict.__getitem__(self, key))


comps = Fresh()


def activate():
    sw.ActivateDoc3(asm.GetTitle, False, 0, byref())


def rebuild():
    val(asm.EditRebuild3)


def pose(key):
    return read_xf(comps[key].Transform2)


def place(key):
    part, R, t, role = LAYOUT[key]
    c = asm.AddComponent5(str(OUT / f"{part}.SLDPRT"), 0, "", False, "", 0.0, 0.0, 0.0)
    if c is None:
        raise RuntimeError(f"component {part} not added")
    c.Select2(False, 0)
    val(asm.UnfixComponent)                                    # nothing is fixed in space: mates hold everything
    c.Transform2 = xf(R, t)
    Rg, tg = read_xf(c.Transform2)
    if np.abs(Rg - R).max() > 1e-9 or np.abs(tg - t).max() > 1e-6:
        raise RuntimeError(f"{key}: the transform did not take")
    asm.ClearSelection2(True)
    c.ComponentReference = role
    comps[key], roles[key] = c.Name2, {"component": c.Name2, "part": part, "role": role}


def feat(key, name):
    """A named feature of a component, or of the assembly itself when key is None."""
    f = asm.FeatureByName(name) if key is None else comps[key].FeatureByName(name)
    if f is None:
        raise RuntimeError(f"feature {name} of {key or 'the assembly'} not found")
    return f


def mate(kind, a, b, name, angle_deg=0.0, align=2, flip=False):
    """A mate between two features (already fetched). kind: 0 coincident, 6 angle, 16 lock."""
    asm.ClearSelection2(True)
    if not a.Select2(False, 1) or not b.Select2(True, 1):
        raise RuntimeError(f"mate {name}: selection failed")
    err, ang = byref(), math.radians(angle_deg)
    m = asm.AddMate5(kind, align, flip, 0.0, 0.0, 0.0, 1.0, 1.0, ang, ang, ang, False, False, 0, err)
    if m is None or err.value != 1:
        raise RuntimeError(f"mate {name}: error {err.value}")
    last_feature(asm, name)
    asm.ClearSelection2(True)


def set_dim(mate_name, deg, configs=None):
    dim = asm.Parameter(f"D1@{mate_name}")
    code = dim.SetSystemValue3(math.radians(deg), 3, sarr(configs)) if configs else dim.SetSystemValue3(math.radians(deg), 1, EMPTY)
    if code != 0:
        raise RuntimeError(f"{mate_name} not set: {code}")


def suppress(mate_name, config, on=True):
    if not asm.FeatureByName(mate_name).SetSuppression2(0 if on else 1, 3, sarr([config])):
        raise RuntimeError(f"{mate_name}: suppression not changed in {config}")


def pose_errors(shaft_deg=0.0, folds=(0.0, 0.0), keys=None):
    """Largest rotation (deg) and translation (mm) difference between the components' poses and the state (shaft angle, fold angles)."""
    worst = [0.0, 0.0]
    for key in keys or LAYOUT:
        R, t = pose(key)
        Re, te = state_pose(key, shaft_deg, folds)
        worst = [max(worst[0], rot_angle(R @ Re.T)), max(worst[1], float(np.abs(t - te).max()))]
    return worst


def set_state(shaft_deg, folds, settle=True):
    """Put every component at the pose of (shaft angle, fold angles); with settle, let the mates solve and return how far the result is from it."""
    for key in LAYOUT:
        comps[key].Transform2 = xf(*state_pose(key, shaft_deg, folds))
    if not settle:
        return val(asm.GraphicsRedraw2)
    rebuild()
    return pose_errors(shaft_deg, folds)


def build_assembly():
    activate()
    for key in LAYOUT:
        place(key)
    rebuild()
    # ground: the shaft axis of the assembly, a revolute joint for the hub lower half, and the shaft angle held by one angle mate
    asm.ClearSelection2(True)
    ref_plane(asm, 1).Select2(False, 0)
    ref_plane(asm, 2).Select2(True, 0)
    if not asm.InsertAxis2(True):
        raise RuntimeError("assembly shaft axis not created")
    last_feature(asm, "Saft_ekseni")
    base = comps["gobek_alt"]
    mate(0, feat(None, "Saft_ekseni"), feat("gobek_alt", "Rotor_ekseni"), "Saft_yatagi")
    mate(0, ref_plane(asm, 0), ref_plane(base, 0), "Saft_eksenel")
    tries = []
    for align, flip in ((2, False), (0, False), (1, False), (0, True), (1, True)):
        mate(6, ref_plane(asm, 2), ref_plane(comps["gobek_alt"], 2), "Saft_acisi", 0.0, align, flip)
        errs = []
        for deg in (30.0, 0.0, 150.0, 0.0):                    # the hub must turn by exactly the mate's value, one way or the other, and come back
            set_dim("Saft_acisi", deg)
            rebuild()
            R, t = pose("gobek_alt")
            errs.append((deg, min(rot_angle(R @ rot(Z, s * deg).T) for s in (1, -1)), float(np.abs(t).max())))
        set_dim("Saft_acisi", 30.0)
        rebuild()
        sense = 1 if rot_angle(pose("gobek_alt")[0] @ rot(Z, 30.0).T) < 1e-6 else -1
        set_dim("Saft_acisi", 0.0)
        rebuild()
        worst = max(max(e[1:]) for e in errs)
        tries.append({"mate": "Saft_acisi", "align": align, "flip": flip, "kept": worst < 1e-3, "worst_error_deg_or_mm": worst,
                      "positive_value_turns_the_hub_about_plus_z": sense == 1})
        if worst < 1e-3:
            break
        asm.FeatureByName("Saft_acisi").Select2(False, 0)
        val(asm.EditDelete)
    else:
        raise RuntimeError(f"no shaft angle mate variant holds the hub: {tries}")
    # the hub group: every member locked to the hub lower half
    for key in GROUP:
        mate(16, ref_plane(comps["gobek_alt"], 0), ref_plane(comps[key], 0), f"Kilit_{key}")
    rebuild()
    for k in (1, 2):
        ic, dis = f"ic_kanat_kok_{k}", f"dis_kanat_{k}"
        mate(0, feat(ic, "Mafsal_ekseni"), feat(dis, "Mafsal_ekseni"), f"Pim_ekseni_{k}")
        mate(0, feat(ic, "Mafsal_noktasi"), feat(dis, "Mafsal_noktasi"), f"Pim_noktasi_{k}")
        for align, flip in ((2, False), (0, False), (1, False), (0, True), (1, True)):       # a flipped angle mate is caught here and the next variant tried
            comps[dis].Transform2 = xf(*fold_pose(k, FOLD_DEG))
            rebuild()
            mate(6, feat(ic, "Kord_ekseni"), feat(dis, "Kord_ekseni"), f"Katlama_acisi_{k}", FOLD_DEG, align, flip)
            errs = []
            for deg in (FOLD_DEG, 40.0, 0.0, 20.0, FOLD_DEG, 0.0):
                set_dim(f"Katlama_acisi_{k}", deg)
                rebuild()
                folds = (deg, 0.0) if k == 1 else (0.0, deg)
                errs.append((deg, *pose_errors(0.0, folds, [dis])))
            worst = max(max(e[1:]) for e in errs)
            tries.append({"mate": f"Katlama_acisi_{k}", "align": align, "flip": flip, "kept": worst < 1e-3, "worst_error_deg_or_mm": worst})
            if worst < 1e-3:
                break
            asm.FeatureByName(f"Katlama_acisi_{k}").Select2(False, 0)
            val(asm.EditDelete)
        else:
            raise RuntimeError(f"no angle mate variant reproduces the fold direction for blade {k}: {tries}")
    report["angle_mate_variants_tried"] = tries
    e = pose_errors()
    if max(e) > 1e-6:
        raise RuntimeError(f"with all mates in place the open pose is off by {e}")
    report["relationships"] = {
        "ground": "nothing is fixed. Hub lower half: Saft_yatagi (its Rotor_ekseni on the assembly axis Saft_ekseni) and Saft_eksenel (its XY plane on the "
                  "assembly's XY plane) leave one rotation about z; Saft_acisi (angle between the YZ planes, 0 deg) holds it and is suppressed only in Dinamik",
        "hub_group": f"{len(GROUP)} Lock mates (Kilit_<component>) tie the hub upper half, both inner blades, the clamp screws and nuts and both pivots' "
                     "sleeves, washers, screws and nuts to the hub lower half; each was placed by its exact transform first",
        "outer_blades": "Pim_ekseni_k (pin axes coincident), Pim_noktasi_k (points P coincident), Katlama_acisi_k (angle between the chord axes)",
        "open_pose_error_with_all_mates_deg_mm": e}
    save(asm, ASM_PATH)


CONFIGS = {"Acik": (0.0, 0.0), "Katli": (FOLD_DEG, FOLD_DEG), "Tek_katli": (FOLD_DEG, 0.0), "Serbest": None, "Patlatilmis": (0.0, 0.0), "Servis": (0.0, 0.0),
           "Dinamik": None}
FOLD_MATES = ("Katlama_acisi_1", "Katlama_acisi_2")


def verify_fold_end():
    """The folded configurations take the largest angle, from the design's fold end downward in 0.1 deg steps, at which SolidWorks finds no
    outer blade interfering with anything (run in the first configuration, before the others exist)."""
    global FOLD_DEG
    tried = []
    for i in range(21):
        deg = round(FOLD_DEG - 0.1 * i, 3)
        for m in FOLD_MATES:
            set_dim(m, deg)
        rebuild()
        hits = [h for h in interferences() if any(c.startswith("dis_kanat") for c in h["components"])]
        tried.append({"deg": deg, "outer_blade_interference_mm3": sum(h["volume_mm3"] for h in hits), "pairs": [h["components"] for h in hits]})
        if not hits:
            break
    else:
        report["fold_end"]["interference_of_the_outer_blades_by_angle"] = tried            # the table is what there is to report then
        raise RuntimeError(f"no clear folded angle within 2 deg below {FOLD_DEG}: see fold_end in the report")
    for m in FOLD_MATES:
        set_dim(m, 0.0)
    rebuild()
    report["fold_end"].update({"design_value_deg": FOLD_DEG, "deg": deg, "interference_of_the_outer_blades_by_angle": tried,
                               "used": "Katli and Tek_katli are at the largest angle, stepping down by 0.1 deg from the design value, at which SolidWorks' "
                                       "interference detection finds no outer blade touching anything"})
    FOLD_DEG = deg
    CONFIGS.update({"Katli": (deg, deg), "Tek_katli": (deg, 0.0)})


def free_state_check():
    """In the free state an outer blade must keep a hand-set fold angle and must be pulled back onto the pin when pushed off it."""
    key = "dis_kanat_1"
    comps[key].Transform2 = xf(*fold_pose(1, 30.0))
    rebuild()
    kept = pose_errors(0.0, (30.0, 0.0), [key])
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


def on_pin(k, shaft_deg):
    """Outer blade k against its pin when the hub group is at shaft_deg: distance of its P from the pin point (mm), tilt of its pin axis (deg),
    and the fold angle it sits at (deg, in the fold's positive sense)."""
    R, t = pose(f"dis_kanat_{k}")
    Rh = rot(Z, shaft_deg) @ (np.eye(3) if k == 1 else RZ)
    v = (Rh.T @ R) @ E1
    return (float(np.linalg.norm(R @ P + t - Rh @ P)), math.degrees(math.acos(min(1.0, float((R @ N) @ (Rh @ N))))),
            SIGN * math.degrees(math.atan2(float(np.cross(E1, v) @ N), float(E1 @ v))))


def dynamics_check():
    """Dinamik must have exactly the shaft angle and the two fold angles free, with the whole hub group riding on the hub lower half."""
    out, group = {}, [k for k in LAYOUT if k not in OUTER]
    suppress("Saft_acisi", "Dinamik", on=False)                # a temporary driver: the shaft angle mate at 30 deg
    set_dim("Saft_acisi", 30.0, ["Dinamik"])
    rebuild()
    R, t = pose("gobek_alt")
    shaft = 30.0 if rot_angle(R @ rot(Z, 30.0).T) < rot_angle(R @ rot(Z, -30.0).T) else -30.0
    e, pins = pose_errors(shaft, keys=group), [on_pin(k, shaft) for k in (1, 2)]
    out["hub_driven_to_30_deg_by_the_shaft_angle_mate"] = {
        "hub_turned_about_z_deg": shaft, "hub_group_components_checked": len(group), "largest_rotation_error_deg": e[0], "largest_translation_error_mm": e[1],
        "largest_outer_blade_P_off_its_pin_mm": max(p[0] for p in pins), "largest_outer_blade_pin_axis_tilt_deg": max(p[1] for p in pins),
        "fold_angles_the_free_outer_blades_settled_at_deg": [p[2] for p in pins],
        "note": "the fold angles are free here, so the solver leaves the outer blades near where they were instead of carrying them round: they stay on "
                "their pins at whatever fold angle that gives"}
    suppress("Saft_acisi", "Dinamik")
    rebuild()
    e = pose_errors(shaft, keys=group)
    out["driver_suppressed_again__hub_group_pose_kept"] = {"largest_rotation_error_deg": e[0], "largest_translation_error_mm": e[1]}
    suppress("Katlama_acisi_1", "Dinamik", on=False)           # a temporary driver: blade 1's fold angle at 20 deg, about the pin axis that moved with the hub
    set_dim("Katlama_acisi_1", 20.0, ["Dinamik"])
    rebuild()
    e, g, p2 = pose_errors(shaft, (20.0, 0.0), ["dis_kanat_1"]), pose_errors(shaft, keys=group), on_pin(2, shaft)
    out["blade_1_driven_to_20_deg_with_the_hub_at_30"] = {
        "largest_rotation_error_deg": max(e[0], g[0]), "largest_translation_error_mm": max(e[1], g[1]),
        "largest_outer_blade_P_off_its_pin_mm": p2[0], "largest_outer_blade_pin_axis_tilt_deg": p2[1],
        "what": "outer blade 1 against (rotation about z by the hub angle) x (rotation by fold_sign*20 about n through P); the hub group must not have moved"}
    suppress("Katlama_acisi_1", "Dinamik")
    set_dim("Katlama_acisi_1", 0.0, ["Dinamik"])
    set_dim("Saft_acisi", 0.0, ["Dinamik"])
    rebuild()
    e = set_state(-77.0, (10.0, 50.0))                         # all three freedoms at once, by transforms: the playback mechanism
    out["state_set_by_transforms__shaft_-77_folds_10_50"] = {"largest_rotation_error_deg": e[0], "largest_translation_error_mm": e[1]}
    comps["gobek_ust"].Transform2 = xf(rot(Z, -77.0), np.array([0.0, 0.0, 9.0]))     # a locked member pushed 9 mm off must come back
    R2, t2 = state_pose("dis_kanat_2", -77.0, (10.0, 50.0))
    comps["dis_kanat_2"].Transform2 = xf(R2, t2 + 4.0 * Z)     # an outer blade pushed 4 mm off its pin must come back
    rebuild()
    e, p2 = pose_errors(-77.0, keys=group), on_pin(2, -77.0)
    out["hub_upper_half_pushed_9mm_and_blade_2_pushed_4mm__pulled_back"] = {
        "largest_rotation_error_deg": e[0], "largest_translation_error_mm": e[1], "largest_outer_blade_P_off_its_pin_mm": p2[0],
        "largest_outer_blade_pin_axis_tilt_deg": p2[1]}
    e = set_state(0.0, (0.0, 0.0))
    out["returned_to_shaft_0_folds_0"] = {"largest_rotation_error_deg": e[0], "largest_translation_error_mm": e[1]}
    out["largest_error_over_all_checks_deg_or_mm"] = max(x for v in out.values() for k, x in v.items() if k.startswith("largest"))
    out["suppressed_in_Dinamik"] = {m: bool(val(asm.FeatureByName(m).IsSuppressed)) for m in ("Saft_acisi",) + FOLD_MATES}
    out["freedoms"] = "shaft angle about z and the two fold angles: every other motion tried above was removed by the mates"
    return out


def build_configs():
    val(asm.GetActiveConfiguration).Name = "Acik"
    for name in list(CONFIGS)[1:]:
        if asm.AddConfiguration3(name, "", "", 0) is None:
            raise RuntimeError(f"configuration {name} not added")
    for name, angles in CONFIGS.items():
        asm.ShowConfiguration2(name)
        for k, m in enumerate(FOLD_MATES):
            if angles is None:
                suppress(m, name)
            else:
                set_dim(m, angles[k], [name])
        set_dim("Saft_acisi", 0.0, [name])
        if name == "Dinamik":
            suppress("Saft_acisi", name)
        if name == "Servis":
            for key in SERVICE_HIDDEN:
                comps[key].SetSuppression2(0)
        rebuild()
    out = {}
    for name, angles in CONFIGS.items():                       # a second pass: each state must survive the others having been set
        asm.ShowConfiguration2(name)
        rebuild()
        hidden = [key for key in LAYOUT if val(comps[key].GetSuppression2) == 0]
        c = out[name] = {"components_suppressed": hidden, "mates_suppressed": [m for m in ("Saft_acisi",) + FOLD_MATES if val(asm.FeatureByName(m).IsSuppressed)]}
        if hidden != (SERVICE_HIDDEN if name == "Servis" else []):
            raise RuntimeError(f"{name}: suppressed components are {hidden}")
        if name == "Serbest":
            c["free_state"] = free_state_check()
        elif name == "Dinamik":
            c["dynamics_check"] = dynamics_check()
        else:
            e = pose_errors(0.0, angles, [k for k in LAYOUT if k not in hidden])
            c.update({"fold_angles_deg": angles, "largest_rotation_error_deg": e[0], "largest_translation_error_mm": e[1]})
    posed = [v for v in out.values() if "fold_angles_deg" in v]
    report["configurations"] = out
    report["fold_check"] = {"what": "every component's transform read from SolidWorks against its nominal pose; the outer blades against the rotation by "
                                    "fold_sign*angle about n through P",
                            "largest_rotation_error_deg": max(v["largest_rotation_error_deg"] for v in posed),
                            "largest_translation_error_mm": max(v["largest_translation_error_mm"] for v in posed)}
    bad = (max(report["fold_check"]["largest_rotation_error_deg"], report["fold_check"]["largest_translation_error_mm"]) > 1e-3
           or max(out["Serbest"]["free_state"].values()) > 1e-3 or out["Dinamik"]["dynamics_check"]["largest_error_over_all_checks_deg_or_mm"] > 1e-3
           or out["Dinamik"]["mates_suppressed"] != ["Saft_acisi", *FOLD_MATES] or out["Serbest"]["mates_suppressed"] != list(FOLD_MATES)
           or any(out[n]["mates_suppressed"] for n in out if n not in ("Serbest", "Dinamik")))
    if bad:
        raise RuntimeError(f"configuration states are wrong: {json.dumps(out)[:1500]}")


# ---------------------------------------------------------------- checks
def half_keys(k):
    return [f"ic_kanat_kok_{k}", f"dis_kanat_{k}"] + [f"{key}_{k}" for key, _, _ in PIVOT]


def summed(keys):
    """Mass, centre of mass and inertia about the shaft axis of components, summed from each part's own SolidWorks mass properties and the transforms."""
    m_tot, mc, izz = 0.0, np.zeros(3), 0.0
    for key in keys:
        R, t = pose(key)
        m, c, I = part_inertia[roles[key]["part"]]
        cw = R @ c + t
        m_tot, mc = m_tot + m, mc + m * cw
        izz += about_axis(m, cw, R @ I @ R.T, np.zeros(3), Z)
    return {"mass_g": m_tot, "centre_of_mass_mm": r4(mc / m_tot), "inertia_about_shaft_axis_g_mm2": izz}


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
    out, every = {}, {}
    for name in CONFIGS:
        asm.ShowConfiguration2(name)
        rebuild()
        hits = step(f"interference: {name}", interferences)
        every[name] = {"detected": hits, "count": None if hits is None else len(hits), "total_volume_mm3": None if hits is None else sum(h["volume_mm3"] for h in hits),
                       "pose": "as the configuration stands: " + ("fold angles %g / %g deg" % CONFIGS[name] if CONFIGS[name] else "fold angles free, here at 0 / 0 deg")}
    report["interference_by_configuration"] = every
    for name in ("Acik", "Katli", "Tek_katli"):
        asm.ShowConfiguration2(name)
        rebuild()
        c = out[name] = {"interference": every[name]}
        c["rotor_solidworks"] = step(f"mass: {name}", sw_mass)
        m, cg, I = inertia_props(asm)
        lam = np.sort(np.array(val(asm.Extension.CreateMassProperty).PrincipleMomentsOfInertia)) * 1e9
        if np.abs(np.sort(np.linalg.eigvalsh(I)) - lam).max() > 1e-6 * lam.max():
            raise RuntimeError(f"the tensor built from GetMomentOfInertia has other principal moments than SolidWorks reports: {np.linalg.eigvalsh(I)} against {lam}")
        c["rotor_solidworks"]["inertia_about_shaft_axis_g_mm2"] = about_axis(m, cg, I, np.zeros(3), Z)
        c["rotor_solidworks"]["inertia_about_shaft_axis_kg_m2"] = c["rotor_solidworks"]["inertia_about_shaft_axis_g_mm2"] * 1e-9
        c["rotor_summed_from_parts"] = summed(list(LAYOUT))
        for k in (1, 2):
            c[f"blade_{k}_solidworks_selection"] = step(f"mass of blade {k}: {name}", lambda: sw_mass(half_keys(k)))
            c[f"blade_{k}_summed_from_parts"] = summed(half_keys(k))
        box = tight_box([(list(comps[key].GetBodies2(0) or []), *pose(key)) for key in LAYOUT])
        c["bounding_box_mm"] = {"min": r4(box[0]), "max": r4(box[1]), "size": r4(box[1] - box[0]), "method": "extreme points of every solid body (exact)"}
    report["checks"] = out
    m, cg, I = part_inertia["dis_kanat"]
    report["outer_blade_inertia_about_pin_axis"] = {
        "g_mm2": about_axis(m, cg, I, P, N), "kg_m2": about_axis(m, cg, I, P, N) * 1e-9, "mass_g": m, "centre_of_mass_mm": r4(cg),
        "centre_of_mass_distance_from_pin_axis_mm": float(np.linalg.norm((cg - P) - ((cg - P) @ N) * N)),
        "same_for_both_blades": "blade 2 is the same part turned 180 deg about z",
        "how": "part dis_kanat in SolidWorks: IMassProperty.GetMomentOfInertia about the centre of mass (density 1.24 g/cm3, mass overridden to "
               "volume x 1.24 g/cm3: SolidWorks scales the inertia with the density, the override leaves it alone), taken along n, plus "
               "mass x (distance of the centre of mass from the pin axis)^2"}
    report["inertia_method"] = ("rotor about the shaft axis: SolidWorks' assembly mass properties (IMassProperty.GetMomentOfInertia about the centre of "
                                "mass, zz component, plus mass x offset^2 of the centre of mass from z), with the imported parts' override masses; cross-checked "
                                "against the sum over components of each part's own tensor turned by the component transform")
    report["interference_settings"] = {"tool": f"IInterferenceDetectionMgr on the whole assembly, all {len(LAYOUT)} components (Servis: without the five suppressed)",
                                       "treat_coincidence_as_interference": False,
                                       "blade": "inner blade with root + outer blade + screw, two washers, sleeve, nut"}
    dm = design.get("mass", {})
    report["design_mass_model_for_comparison"] = {k: dm[k] for k in ("rotor_g", "blade_half_g", "rotor_polar_inertia_kg_m2", "outer_inertia_about_pin_axis_g_mm2",
                                                                    "method") if k in dm} | {"hub_json_mass_g": hub.get("mass_g")}
    for name, c in out.items():                                # SolidWorks' assembly figures must be the sums over the separately measured parts
        a, b = c["rotor_solidworks"], c["rotor_summed_from_parts"]
        if (a is None or abs(a["mass_g"] - b["mass_g"]) > 1e-6 * b["mass_g"] or np.abs(np.array(a["centre_of_mass_mm"]) - b["centre_of_mass_mm"]).max() > 1e-3
                or abs(a["inertia_about_shaft_axis_g_mm2"] - b["inertia_about_shaft_axis_g_mm2"]) > 1e-4 * b["inertia_about_shaft_axis_g_mm2"]):
            raise RuntimeError(f"{name}: SolidWorks' rotor figures {a} disagree with the sum over parts {b}")


# ---------------------------------------------------------------- assembly captures
ISO = (0.55 * X - 0.45 * Y + 0.7 * Z, Z)


def zoom_on(keys, factor):
    asm.ClearSelection2(True)
    for c in keys:
        comps[c].Select2(True, 0)
    val(asm.ViewZoomToSelection)
    asm.ClearSelection2(True)
    asm.ActiveView.ZoomByFactor(factor)
    val(asm.GraphicsRedraw2)


def section(key, plane):
    d = val(asm.ModelViewManager.CreateSectionViewData)
    d.FirstPlane = feat(key, plane)
    if not asm.ModelViewManager.CreateSectionView(d):
        raise RuntimeError(f"section on {plane} not created")


def show(config):
    asm.ShowConfiguration2(config)
    rebuild()


def captures():
    activate()
    asm.Extension.HideFeatureManager(True)                     # otherwise the fit is centred on the part of the window beside the tree
    asm.ActiveView.DisplayMode = 5                             # shaded with edges
    show("Acik")
    look(*ISO), shot("01_acik_izometrik")
    look(Z, -X), shot("02_acik_ust")                           # along the rotor axis, span to the right
    look(X, Z), shot("03_acik_yan")                            # along the chord direction: span and thickness
    look(0.5 * X - 0.55 * Y + 0.67 * Z, Z, fit=False), zoom_on(HUB_KEYS, 0.45), shot("04_gobek_yakin_kapali")
    look(-0.5 * X + 0.45 * Y - 0.74 * Z, -Z, fit=False), zoom_on(HUB_KEYS, 0.45), shot("05_gobek_yakin_alttan")
    look(N + 0.9 * E1 - 0.5 * E2, N, fit=False), zoom_on(HW1, 0.22), shot("08_mafsal_yakin_somun_tarafi")
    look(-N + 0.9 * E1 - 0.5 * E2, N, fit=False), zoom_on(HW1, 0.22), shot("09_mafsal_yakin_bas_tarafi")
    show("Servis")
    look(0.5 * X - 0.55 * Y + 0.67 * Z, Z, fit=False), zoom_on(["gobek_alt"], 0.45), shot("06_gobek_servis_acik")
    look(Z, -X, fit=False), zoom_on(["gobek_alt"], 0.5), shot("07_gobek_servis_ustten")
    show("Katli")
    look(*ISO), shot("12_katli_izometrik")
    look(Z, -X), shot("13_katli_ust")
    look(N, -E1, fit=False), zoom_on(HW1, 0.12), shot("14_katli_mafsal_ust")
    show("Tek_katli")
    look(Z, -X), shot("15_tek_katli_ust")
    look(*ISO), shot("16_tek_katli_izometrik")
    show("Acik")


def section_captures():
    for cfg, name, owner, plane, toward, up, keys, factor in (
            ("Acik", "10_kesit_kok_sapi", "gobek_alt", "Sap_kesit_duzlemi", X, Z, HUB_KEYS, 0.5),
            ("Acik", "11_kesit_pim_ekseni", "ic_kanat_kok_1", "Pim_kesit_duzlemi", E1, N, HW1, 0.28),
            ("Acik", "11b_kesit_dil_orta_duzlemi", "ic_kanat_kok_1", "Mafsal_orta_duzlemi", N, -E1, HW1, 0.16),
            ("Katli", "11c_kesit_dil_orta_duzlemi_katli", "ic_kanat_kok_1", "Mafsal_orta_duzlemi", N, -E1, HW1, 0.16)):
        def one():
            show(cfg)
            section(owner, plane)
            try:
                look(toward, up, fit=False), zoom_on(keys, factor), shot(name)
                look(-toward, up, fit=False), zoom_on(keys, factor), shot(name + "_karsi")
            finally:
                val(asm.ModelViewManager.RemoveSectionView)
        step(f"capture: section {plane} ({cfg})", one)


def exploded():
    show("Patlatilmis")
    before = {c: pose(c)[1] for c in LAYOUT}
    if not val(asm.CreateExplodedView):
        raise RuntimeError("CreateExplodedView returned false")
    cfg = asm.ConfigurationManager.ActiveConfiguration
    for auto in [cfg.GetExplodeStep(i).Name for i in range(val(cfg.GetNumberOfExplodeSteps))]:        # it arrives with an automatic explosion of everything
        cfg.DeleteExplodeStep(auto)
    n_bolts = len(CLAMP_XY)
    blade1 = half_keys(1)
    # the service sequence: clamp screws out, hub upper half off, (nuts drop), blade 1 drawn out by its root, its pivot taken apart, outer blade off
    moves = (("civatalar", [f"gobek_civata_{i}" for i in range(1, n_bolts + 1)], "gobek_alt", "Rotor_ekseni", 95.0, Z),
             ("gobek_ust", ["gobek_ust"], "gobek_alt", "Rotor_ekseni", 45.0, Z),
             ("somunlar", [f"gobek_somun_{i}" for i in range(1, n_bolts + 1)], "gobek_alt", "Rotor_ekseni", -22.0, Z),
             ("kanat_1_kok", blade1, "gobek_alt", "Sap_ekseni", 45.0, Y),
             ("dis_kanat_1", ["dis_kanat_1"], "ic_kanat_kok_1", "Aciklik_ekseni", 60.0, E2),
             ("civata_1", ["civata_1"], "ic_kanat_kok_1", "Mafsal_ekseni", -40.0, N), ("pul_bas_1", ["pul_bas_1"], "ic_kanat_kok_1", "Mafsal_ekseni", -22.0, N),
             ("somun_1", ["somun_1"], "ic_kanat_kok_1", "Mafsal_ekseni", 40.0, N), ("pul_somun_1", ["pul_somun_1"], "ic_kanat_kok_1", "Mafsal_ekseni", 26.0, N),
             ("burc_1", ["burc_1"], "ic_kanat_kok_1", "Mafsal_ekseni", 12.0, N))
    wanted = {c: np.zeros(3) for c in LAYOUT}
    for label, keys, owner, axis, dist, direction in moves:
        asm.ClearSelection2(True)
        for key in keys:
            comps[key].Select2(True, 1)
            wanted[key] = wanted[key] + dist * direction
        feat(owner, axis).Select2(True, 2)                     # the direction: an axis of the hub or of the inner blade
        err = byref()
        st = cfg.AddExplodeStep2(abs(dist) / 1000.0, 2, dist < 0, 0.0, -1, False, False, False, err)
        if st is None:
            raise RuntimeError(f"explode step {label}: error {err.value}")
        st.Name = f"Patlat_{label}"
    asm.ClearSelection2(True)
    rebuild()
    moved = {c: pose(c)[1] - before[c] for c in LAYOUT}
    worst = max(float(np.abs(moved[c] - wanted[c]).max()) for c in LAYOUT)
    views = list(val(asm.GetExplodedViewNames) or [])
    report["exploded_view"] = {"configuration": "Patlatilmis", "view": views, "steps_in_order": [m[0] for m in moves],
                               "displacements_mm": {k: {"wanted": r4(wanted[k]), "moved": r4(moved[k])} for k in LAYOUT if np.abs(wanted[k]).max() > 0},
                               "components_that_must_not_move": sum(1 for k in LAYOUT if np.abs(wanted[k]).max() == 0),
                               "largest_difference_over_all_components_mm": worst,
                               "saved_state": "collapsed: in SolidWorks activate configuration Patlatilmis and choose Explode on the view"}
    look(*ISO), shot("17_patlatilmis_genel")
    look(0.5 * X - 0.55 * Y + 0.67 * Z, Z, fit=False), zoom_on(HUB_KEYS, 0.3), shot("18_patlatilmis_gobek")
    look(E1 + 0.3 * N - 0.25 * E2, N, fit=False), zoom_on(HW1, 0.4), shot("19_patlatilmis_mafsal")
    look(E1 + 0.15 * N + 0.6 * E2, N, fit=False), zoom_on(HW1, 0.55), shot("20_patlatilmis_mafsal_yakin")
    for v in views:
        asm.ShowExploded2(False, v)
    if worst > 0.01:
        raise RuntimeError(f"exploded positions differ from the intended ones by {worst:.3f} mm (captures kept)")


def kinematic_sequence():
    show("Katli")
    for m in FOLD_MATES:
        set_dim(m, 0.0, ["Katli"])
    rebuild()
    look(Z, -X)                                                # fitted on the open rotor, the widest state
    asm.ActiveView.ZoomByFactor(0.9)
    worst, frames = 0.0, []
    for i in range(N_FRAMES + 1):
        deg = FOLD_DEG * i / N_FRAMES
        for m in FOLD_MATES:
            set_dim(m, deg, ["Katli"])
        rebuild()
        worst = max([worst] + pose_errors(0.0, (deg, deg)))
        frames.append(shot(f"kare_{i:03d}", FRAMES, f"{KINEMATIC_CAPTION}   |   fold {deg:5.1f} deg"))
    report["kinematic_sequence"] = {"angles_deg": [0.0, FOLD_DEG], "both_blades": True, "largest_pose_error_over_frames_deg_or_mm": worst,
                                    "frame_folder": FRAMES.name, "what": KINEMATIC_CAPTION, **movie(frames, "rotor_katlanma_kinematik", 90, back=True)}


def exports():
    for cfg, name in (("Acik", "rotor_acik.step"), ("Katli", "rotor_katli.step")):
        show(cfg)
        if max(pose_errors(0.0, CONFIGS[cfg])) > 1e-6:
            raise RuntimeError(f"{cfg} is not at its pose at export time")
        save(asm, OUT / name)


def save_assembly():
    show("Acik")
    look(*ISO)
    e, w = byref(), byref()
    if not asm.Save3(1, e, w):
        raise RuntimeError(f"Save3 error {e.value}")


def reopen_check():
    global asm
    saved, n_before = sw_mass(), asm.GetComponentCount(True)
    asm.Extension.HideFeatureManager(False)
    save_assembly()
    close_mine()
    e, w = byref(), byref()
    asm = sw.OpenDoc6(str(ASM_PATH), 2, 1, "", e, w)
    if asm is None:
        raise RuntimeError(f"reopen failed: {e.value}")
    asm.ForceRebuild3(False)
    mass = mass_props(asm)["mass_g"]
    rc = report["reopen_check"] = {
        "open_errors": e.value, "open_warnings": w.value, "components": asm.GetComponentCount(True), "components_when_saved": n_before,
        "rebuild_errors_whats_wrong_count": val(asm.Extension.GetWhatsWrongCount), "configurations": list(asm.GetConfigurationNames or []),
        "active_configuration": val(asm.GetActiveConfiguration).Name, "mass_g": mass, "mass_when_saved_g": saved["mass_g"],
        "mass_difference_g": mass - saved["mass_g"], "mass_difference_to_sum_of_parts_g": mass - sum(parts[r["part"]]["mass_g"] for r in roles.values()),
        "motion_studies": motion_study_names()}
    if rc["components"] != n_before or rc["rebuild_errors_whats_wrong_count"] or abs(rc["mass_difference_g"]) > 1e-9 or abs(rc["mass_difference_to_sum_of_parts_g"]) > 1e-6:
        raise RuntimeError(f"the reopened assembly differs from the saved one: {rc}")


# ---------------------------------------------------------------- SOLIDWORKS Motion
def motion_study_names():
    try:
        return list(val(asm.Extension.GetMotionStudyManager).GetMotionStudyNames or [])
    except Exception as exc:
        return f"not read: {exc}"[:120]


MOTOR_RPM, START_FOLD, DENSE_S = 1750.0, 60.0, 0.3
MOTOR_HISTORY = ((0.0, 0.0), (1.0, 1.0), (2.0, 1.0), (5.0, 0.0))            # time s, fraction of the full speed: up in 1 s, hold 1 s, down in 3 s
# Contact of an outer blade on its inner blade (the stop). The API takes SI values (a trial with mm-based numbers let the blade pass through).
# None of these is measured: friction is an assumed PLA-on-PLA pair, the elastic terms are of the order of a rigid plastic.
CONTACT = {"stiffness_N_per_m_to_the_exponent": 1.15137e9, "exponent": 2.0, "max_damping_N_s_per_m": 683.0, "penetration_for_max_damping_m": 1.0e-4,
           "friction_option": 1, "static_coefficient": 0.35, "dynamic_coefficient": 0.30, "static_transition_velocity_m_s": 1.016e-4,
           "dynamic_transition_velocity_m_s": 1.016e-2}
LOAD_ADDIN = {-1: "unknown error", 0: "success", 1: "add-in not loaded", 2: "already loaded", 3: "file not found", 4: "add-ins disabled", 5: "load conflict",
              6: "registration error", 7: "licence error"}
STUDY_TYPES = {1: "Animation", 2: "Basic Motion", 4: "Motion Analysis"}
STUDY_LABELS = ("Dinamik_acilma", "Dinamik_ilk", "Dinamik_akrilik", "Yercekimi_denemesi")


def motor_rpm(t):
    return float(np.interp(t, [p[0] for p in MOTOR_HISTORY], [p[1] for p in MOTOR_HISTORY])) * MOTOR_RPM


def registered_addins():
    import winreg
    found = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\SolidWorks\AddIns") as k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                with winreg.OpenKey(k, winreg.EnumKey(k, i)) as s:
                    try:
                        found.append(winreg.QueryValueEx(s, "Title")[0])
                    except OSError:
                        pass
    except OSError as exc:
        return f"registry not read: {exc}"
    return sorted(found)


def objs(a):
    return wc.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, list(a))


def faces_of(key):
    return [f for b in (comps[key].GetBodies2(0) or []) for f in val(b.GetFaces)]


def shaft_bore_face():
    """The shaft bore of the hub lower half: a cylindrical face on the rotor axis, in the assembly's context."""
    for f in faces_of("gobek_alt"):
        s = val(f.GetSurface)
        if val(s.IsCylinder):
            p = np.array(s.CylinderParams) * 1e3
            if abs(p[6] - hub["motor_interface"]["shaft_bore_mm"] / 2) < 1e-3 and np.abs(p[:2]).max() < 1e-6:
                return f
    raise RuntimeError("shaft bore face not found")


def quiet_study(mgr):
    """Every study's time bar back to 0, an Animation study (if there is one) activated last: the model is then safe to move."""
    studies = [mgr.GetMotionStudy(n) for n in (mgr.GetMotionStudyNames or [])]
    for old in sorted(studies, key=lambda st: st.StudyType == 1):
        val(old.Activate)
        old.SetTime(0.0)


def new_study(mgr, label, duration, motor=True, contact="explicit", gravity_reversed=True):
    """A Motion Analysis study on the active configuration. Found by trial: a new study starts at the time bar of the active study and then
    calculates nothing unless that is at 0; a study re-created under the name of a deleted one is not fresh; and moving the components with the
    new Motion Analysis study active (to set its start state) made the solve crawl. Hence the reset, the stamp, and the start state set before."""
    quiet_study(mgr)
    start_error = set_state(0.0, (START_FOLD, START_FOLD))     # a new study starts from where the model stands (an earlier study leaves it where it ended)
    study = val(mgr.CreateMotionStudy)
    study.Name = f"{label}_{time.strftime('%H%M%S')}"
    types = byref()
    study.GetSupportedStudyTypes(types)
    study.StudyType = 4
    if study.StudyType != 4:
        raise RuntimeError(f"the study is of type {study.StudyType} ({STUDY_TYPES.get(study.StudyType, '?')}), not Motion Analysis; supported bitmask {types.value}")
    val(study.Activate)
    study.SetDuration(duration)
    props = study.GetProperties(4)
    props.UsePreciseContact, props.ContactResolution3D = False, 100
    g = study.CreateDefinition(74)
    g.Axis, g.Strength, g.ReverseDirection = 2, 9.80665, gravity_reversed
    study.CreateFeature(g)
    expression = "0"
    if motor:
        face = shaft_bore_face()
        m = study.CreateDefinition(78)
        m.DirectionReference, m.Location = face, face
        w = MOTOR_RPM * 6.0                                    # deg/s: the expression is in degrees per second (checked against the solved hub speed)
        for (ta, fa), (tb, fb) in reversed(list(zip(MOTOR_HISTORY[:-1], MOTOR_HISTORY[1:]))):       # piecewise linear, as nested IFs from the last piece back
            expression = f"IF(TIME-{tb:g}:{w * fa:g}+({w * (fb - fa) / (tb - ta):g})*(TIME-{ta:g}),{w * fb:g},{expression})"
        m.MotionType, m.DriveType, m.Expression = 3, 1, expression                               # an expression driving the velocity
        study.CreateFeature(m)
    for k in (1, 2) if contact else ():
        c = study.CreateDefinition(85)
        c.SpecifyMaterial = contact == "acrylic"               # True: SolidWorks' own Acrylic on Acrylic table entry (material id 1, the default)
        if contact == "explicit":
            c.Stiffness, c.Exponent, c.MaxDamping, c.Penetration = (CONTACT[n] for n in ("stiffness_N_per_m_to_the_exponent", "exponent", "max_damping_N_s_per_m",
                                                                                         "penetration_for_max_damping_m"))
            c.FrictionOption, c.StaticFrictionCoefficient, c.DynamicFrictionCoefficient = (CONTACT[n] for n in ("friction_option", "static_coefficient",
                                                                                                            "dynamic_coefficient"))
            c.StaticFrictionVelocity, c.DynamicFrictionVelocity = CONTACT["static_transition_velocity_m_s"], CONTACT["dynamic_transition_velocity_m_s"]
        c.ContactComponents = objs([comps[f"dis_kanat_{k}"], comps[f"ic_kanat_kok_{k}"]])
        study.CreateFeature(c)
    t, done, name = time.time(), threading.Event(), study.Name

    def watchdog():                                            # from its own thread and connection: SolidWorks answers it while it solves
        if not done.wait(MOTION_WALL_LIMIT_S):
            pythoncom.CoInitialize()
            other = next(d for d in (val(wc.Dispatch("SldWorks.Application").GetDocuments) or []) if is_mine(d) and int(val(d.GetType)) == 2)
            val(val(other.Extension.GetMotionStudyManager).GetMotionStudy(name).Stop)

    threading.Thread(target=watchdog, daemon=True).start()
    returned = val(study.Calculate)
    done.set()
    reached = val(study.GetTime)
    info = {"name": study.Name, "solved_to_s": reached,
            "stopped_by_the_wall_time_limit": bool(time.time() - t >= MOTION_WALL_LIMIT_S and reached < duration - 1e-9), "wall_time_limit_s": MOTION_WALL_LIMIT_S, "type_read_back": study.StudyType, "type_meaning": STUDY_TYPES[study.StudyType], "supported_types_bitmask": types.value,
            "duration_s": duration, "calculate_returned": bool(returned), "wall_seconds": round(time.time() - t, 1),
            "start_state_set_before_solving": {"shaft_deg": 0.0, "fold_deg": [START_FOLD, START_FOLD], "pose_error_deg_mm": start_error},
            "features": [f.Name for f in (val(study.GetMotionFeatures) or [])], "motor_expression_deg_per_s": expression if motor else None,
            "solver_settings": {n: getattr(props, n) for n in ("IntegratorType", "MaxIterations", "MinStepSize", "MaxStepSize", "ErrorTolerance", "JacobianEval",
                                                               "IntegratorAdaptivity", "UsePreciseContact", "ContactResolution3D", "DeleteRedundantConstraints",
                                                               "MakeAllMatesFlexible")}}
    info["solver_settings"]["IntegratorType_meaning"] = {1: "GSTIFF", 2: "WSTIFF", 3: "SI2_GSTIFF"}.get(props.IntegratorType)
    return study, info


def study_series(study, c_in, c_out):
    """Time histories read from a solved study: hub speed (the hub lower half's angular velocity about z), shaft angle and fold angles.
    The angles are not SolidWorks plot quantities: they are worked out from the centres of mass SolidWorks reports for inner blade 1 (shaft
    angle about z within a turn; whole turns from the integrated hub speed, since 25 frames a second cannot follow 29 turns a second) and for
    each outer blade (its turn about the pin axis, in the hub's frame)."""
    res = study.GetResults(4)

    def series(kind, axis, face):
        x, y = val(res.CreatePlotXAxisFeatureData), val(res.CreatePlotYAxisFeatureData)
        x.Type, y.Type, y.Component = 0, kind, axis          # x: time; y: 10 angular velocity, 2 centre of mass position; component 0, 1, 2 = x, y, z
        y.Entities = objs([face])
        o = res.GetValues(val(res.CreatePlotFeatureData), x, objs([y]))
        if o is None:
            raise RuntimeError("the study holds no results: Calculate returned without solving")
        return np.array(val(o.GetXAxis)), np.array(o.GetYAxis(y))

    def cm(key):
        return np.column_stack([series(2, ax, faces_of(key)[0])[1] for ax in (0, 1, 2)]) * 1e3

    t, w = series(10, 2, shaft_bore_face())
    q_in = cm("ic_kanat_kok_1")
    shaft = np.arctan2(q_in[:, 1], q_in[:, 0]) - math.atan2(c_in[1], c_in[0])          # the hub's angle, known only within a turn
    turned = np.concatenate([[0.0], np.cumsum(np.diff(t) * (w[1:] + w[:-1]) / 2)])     # deg: the hub speed integrated, to count the whole turns
    shaft = shaft + 2 * math.pi * np.round((np.radians(turned) - shaft) / (2 * math.pi))
    folds = []
    for k in (1, 2):
        q, fold = cm(f"dis_kanat_{k}"), []
        for a, c in zip(shaft, q):
            ch = rot(Z, -math.degrees(a)) @ c                  # into the hub's frame
            ch = ch if k == 1 else RZ @ ch                     # blade 2 seen as blade 1
            v, v0 = ch - P, c_out - P
            v, v0 = v - (v @ N) * N, v0 - (v0 @ N) * N
            fold.append(SIGN * math.degrees(math.atan2(float(np.cross(v0, v) @ N), float(v0 @ v))))
        folds.append(np.array(fold))
    if abs(math.degrees(shaft[0])) > 0.5 or max(abs(f[0] - START_FOLD) for f in folds) > 0.5:
        raise RuntimeError(f"the study did not start from shaft 0 and folds {START_FOLD}: its first sample is shaft {math.degrees(shaft[0]):.3f}, "
                           f"folds {folds[0][0]:.3f} / {folds[1][0]:.3f} deg")
    return {"t_s": t, "hub_speed_rpm": w / 6.0, "shaft_deg": np.degrees(shaft), "fold1_deg": folds[0], "fold2_deg": folds[1]}


def series_summary(s):
    out = {"samples": len(s["t_s"]), "largest_time_step_s": float(np.diff(s["t_s"]).max()), "smallest_time_step_s": float(np.diff(s["t_s"]).min()),
           "largest_hub_speed_rpm": float(s["hub_speed_rpm"].max()),
           "largest_difference_hub_speed_to_motor_history_rpm": float(np.abs(s["hub_speed_rpm"] - np.array([motor_rpm(t) for t in s["t_s"]])).max()),
           "shaft_angle_at_end_deg": float(s["shaft_deg"][-1])}
    for k in (1, 2):
        f, t = s[f"fold{k}_deg"], s["t_s"]
        opened = np.nonzero(f < 0.5)[0]
        o = {"start_deg": float(f[0]), "end_deg": float(f[-1]), "smallest_deg": float(f.min()), "time_of_smallest_s": float(t[f.argmin()]),
             "first_sample_below_0p5_deg_s": float(t[opened[0]]) if len(opened) else None,
             "largest_after_first_reaching_the_stop_deg": float(f[opened[0]:].max()) if len(opened) else None}
        if len(opened):
            again = np.nonzero(f[opened[0]:] > 5.0)[0]
            o["largest_in_the_0p2_s_after_first_reaching_the_stop_deg"] = float(f[opened[0]:][t[opened[0]:] <= t[opened[0]] + 0.2].max())
            o["first_sample_above_5_deg_after_opening_s"] = float(t[opened[0] + again[0]]) if len(again) else None
            o["hub_speed_then_rpm"] = float(s["hub_speed_rpm"][opened[0] + again[0]]) if len(again) else None
        out[f"fold{k}"] = o
    return out


def write_series(s, path):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "hub_speed_rpm", "motor_history_rpm", "shaft_deg", "fold1_deg", "fold2_deg"])
        for i, t in enumerate(s["t_s"]):
            w.writerow([f"{t:.6f}", f"{s['hub_speed_rpm'][i]:.4f}", f"{motor_rpm(t):.4f}", f"{s['shaft_deg'][i]:.4f}", f"{s['fold1_deg'][i]:.4f}", f"{s['fold2_deg'][i]:.4f}"])


def motion_analysis():
    out = report["motion_analysis"] = {"facts": {}}
    dll = Path(val(sw.GetExecutablePath)) / "cmotionsw.dll"
    code = sw.LoadAddIn(str(dll)) if dll.exists() else 3
    out["facts"] = {"solidworks_license": report["solidworks"], "addin_file": dll.name, "addin_file_present_in_the_solidworks_folder": dll.exists(),
                    "LoadAddIn_return": code, "LoadAddIn_meaning": LOAD_ADDIN.get(code, "?"),
                    "LoadAddIn_second_call_return": sw.LoadAddIn(str(dll)) if dll.exists() else 3,
                    "addins_registered_under_HKLM_SOFTWARE_SolidWorks_AddIns": registered_addins(),
                    "note": "SOLIDWORKS Motion is not in that registry key (it lists third-party and optional add-ins); it is loaded from its file"}
    if code not in (0, 2):
        raise RuntimeError(f"SOLIDWORKS Motion did not load: LoadAddIn returned {code} ({LOAD_ADDIN.get(code, '?')})")
    MOTION.mkdir(exist_ok=True)
    for f in MOTION.glob("*"):
        f.unlink()
    show("Dinamik")
    e = set_state(0.0, (START_FOLD, START_FOLD))
    mgr = val(asm.Extension.GetMotionStudyManager)
    for n in list(mgr.GetMotionStudyNames or []):              # earlier runs' studies go; their names are never used again
        if n.startswith(STUDY_LABELS):
            mgr.DeleteMotionStudy(n)
    c_in = np.array(mass_props(comps["ic_kanat_kok_1"].GetModelDoc2)["centre_of_mass_mm"])
    m_out, c_out, I_out = inertia_props(comps["dis_kanat_1"].GetModelDoc2)
    duration = args.motion_seconds or MOTOR_HISTORY[-1][0]
    out["setup"] = {
        "configuration": "Dinamik (three freedoms: shaft angle, two fold angles); it is left at the study's start state",
        "start_state": {"shaft_deg": 0.0, "fold_deg": [START_FOLD, START_FOLD], "pose_error_deg_mm": e},
        "gravity": "9.80665 m/s2 along -z (direction checked below)",
        "motor": {"on": "hub lower half, about the rotor axis z (direction and location: its shaft bore face)", "drives": "velocity",
                  "history_time_s__rpm": [[t, f * MOTOR_RPM] for t, f in MOTOR_HISTORY], "interpolation": "linear between the points (an IF expression)"},
        "contact": {"pairs": [["dis_kanat_1", "ic_kanat_kok_1"], ["dis_kanat_2", "ic_kanat_kok_2"]], "kind": "solid bodies (3D contact)", **CONTACT,
                    "friction_option_meaning": "1 = static and dynamic friction",
                    "values_are": "set explicitly and read back; assumptions, not measurements (PLA on PLA is not in SolidWorks' material table)"},
        "mate_friction": "none: the pin (two coincident mates) is frictionless; friction acts only in the contact pairs",
        "masses_and_inertias": "SolidWorks' part mass properties (imported parts: density 1.24 g/cm3 inertia, mass overridden to volume x 1.24 g/cm3)",
        "angles_in_the_csv": "worked out from the centres of mass SolidWorks reports (see the CSV note), not from a SolidWorks angle plot",
        "messages": "the API used here returns no solver messages or warnings; a study counts as solved when Calculate returned and result series exist"}
    # 1. which way does gravity point? gravity alone, no motor, no contact: the fold angle must start to change the way the hand calculation says
    def gravity_trial(reversed_flag):
        study, info = new_study(mgr, "Yercekimi_denemesi", 0.3, motor=False, contact=None, gravity_reversed=reversed_flag)
        s = study_series(study, c_in, c_out)
        i = int(np.searchsorted(s["t_s"], 0.1))
        return info, 2 * math.radians(s["fold1_deg"][i] - s["fold1_deg"][0]) / s["t_s"][i] ** 2
    R60 = rot(N, SIGN * START_FOLD)
    arm = R60 @ (c_out - P)
    expected = SIGN * float(N @ np.cross(arm * 1e-3, m_out * 1e-3 * 9.80665 * -Z)) / (about_axis(m_out, c_out, I_out, P, N) * 1e-9)
    info, measured = gravity_trial(True)
    gravity_reversed = bool(measured * expected > 0)
    out["gravity_check"] = {"study": info["name"], "what": "gravity only, both blades released at 60 deg: fold 1's angular acceleration over the first 0.1 s",
                            "measured_rad_s2_with_ReverseDirection_true": measured, "hand_value_for_gravity_along_minus_z_rad_s2": expected,
                            "ReverseDirection_used_for_minus_z": gravity_reversed,
                            "note": "the hand value holds the hub still; in the study the hub is free to turn, so only sign and rough size are compared"}
    if not gravity_reversed:
        info, measured = gravity_trial(False)
        out["gravity_check"]["measured_rad_s2_with_ReverseDirection_false"] = measured
        if measured * expected <= 0:
            raise RuntimeError(f"gravity direction not established: {out['gravity_check']}")
    # 2. the full history, 3. its first 0.3 s with dense output, 4. the same 0.3 s with SolidWorks' own Acrylic contact, for sensitivity
    runs = out["runs"] = {}
    keep = None
    for label, seconds, contact, name in (("Dinamik_acilma", duration, "explicit", f"hareket_analizi_{duration:g}s"),
                                          ("Dinamik_ilk", min(DENSE_S, duration), "explicit", "hareket_analizi_ilk_bolum"),
                                          ("Dinamik_akrilik", min(DENSE_S, duration), "acrylic", "hareket_analizi_ilk_bolum_akrilik_temas")):
        def one():
            study, info = new_study(mgr, label, seconds, contact=contact, gravity_reversed=gravity_reversed)
            runs[label] = info
            s = study_series(study, c_in, c_out)
            write_series(s, MOTION / f"{name}.csv")
            info.update({"contact": contact, "csv": f"{MOTION.name}/{name}.csv", "summary": series_summary(s)})
            return study, s
        got = step(f"motion study {label} ({seconds:g} s)", one)
        keep = keep or got
    if keep is None:
        raise RuntimeError("the main Motion Analysis study did not solve")
    study, s = keep
    out["output_sampling"] = ("SolidWorks wrote 25 frames per second for the long study and about 125 frames for the short ones (plus extra frames at contact "
                              "events); no frame-rate setting of a Motion Analysis study was found in this API, so the first part was solved again as a short study")
    # frames of the main study
    val(study.Activate)
    look(Z, -X)
    asm.ActiveView.ZoomByFactor(0.62)
    shots = []
    for t in (0.0, 0.04, 0.08, 0.2, 1.0, 2.0, 3.5, duration):
        if t <= duration and study.SetTime(float(t)) or t == 0.0:
            i = int(np.abs(s["t_s"] - t).argmin())
            text = (f"SOLIDWORKS Motion Analysis ({runs['Dinamik_acilma']['name']})   |   t {t:.2f} s   hub {s['hub_speed_rpm'][i]:.0f} rpm   "
                    f"folds {s['fold1_deg'][i]:.1f} / {s['fold2_deg'][i]:.1f} deg")
            shots.append(shot(f"hareket_t{tag(t)}", MOTION, text).name)
    study.SetTime(0.0)
    out["frames"] = [f"{MOTION.name}/{n}" for n in shots]
    out["tried_and_not_used"] = ("precise contact (UsePreciseContact): during development a 0.1 s trial took 175 s of wall time against about 5 s for 0.3 s with the "
                                 "faceted 3D contact used here (resolution 100), and gave the same first impact (smallest fold -0.099 against -0.096 deg, "
                                 "0.2 ms apart)")
    return out


# ---------------------------------------------------------------- modes
part_inertia = {}


def start(keep_report=False):
    close_mine()                                               # leftovers of an earlier run of this script for this key
    report["documents_open_before_not_ours"] = sorted(d.GetPathName or d.GetTitle for d in open_docs())
    if keep_report:
        old = json.loads(REPORT.read_text(encoding="utf-8"))
        roles.update(old["components"])
        for key, r in roles.items():
            dict.__setitem__(comps, key, r["component"])
        return old
    return None


def merge(old, mode):
    """A later mode adds to the build's report: its own steps go under later_runs, its failures join the list nothing is dropped from."""
    old.setdefault("later_runs", []).append({"mode": mode, "started": report["started"], "steps": report["steps"]})
    redone = {st["step"] for st in report["steps"] if st["ok"]}                        # a step that now succeeded supersedes its earlier failure
    old["superseded_failures"] = old.get("superseded_failures", []) + [f for f in old["failed_or_skipped"] if f["step"] in redone]
    old["failed_or_skipped"] = [f for f in old["failed_or_skipped"] if f["step"] not in redone] + report["failed_or_skipped"]
    report.update({k: v for k, v in old.items() if k not in ("started", "documents_open_before_not_ours")})


def open_assembly():
    global asm
    e, w = byref(), byref()
    asm = sw.OpenDoc6(str(ASM_PATH), 2, 1, "", e, w)
    if asm is None:
        raise RuntimeError(f"cannot open {ASM_PATH.name}: {e.value}")
    activate()


def collect_parts():
    for name in docs:
        parts[name] = part_facts(name)
        part_inertia[name] = inertia_props(docs[name])
    if abs(parts["gobek_ust"]["bounds_mm"][1][2] - Z_TOP) > 1e-3 or abs(parts["gobek_alt"]["bounds_mm"][0][2] - Z_BOT) > 1e-3:
        raise RuntimeError("the hub halves do not end at mid-plane +- height/2: the clamp screws would be misplaced")
    report["parts"] = parts


def build():
    global asm, TPL_PART
    start()
    if not args.keep_parts and OUT.exists():
        shutil.rmtree(OUT)
    for d in (OUT, IMG, FRAMES, STEPIN):
        d.mkdir(parents=True, exist_ok=True)
    for old in [f for pat in ("rotor*", "sw_report.json", "sayisal_model_oynatma*") for f in OUT.glob(pat)] + list(IMG.glob("*")) + list(FRAMES.glob("*")):
        old.unlink()
    for folder in (PLAY, MOTION):                              # replays and motion results of an earlier assembly do not belong to this one
        shutil.rmtree(folder, ignore_errors=True)
    TPL_PART = sw.GetUserPreferenceStringValue(8)
    report["hardware"] = {
        "pivot_screw": {"shank_needed_mm": SHANK_NEED, "length_used_mm": SHANK_L, "designation": f"ISO 7380-1 M5 x {SHANK_L}",
                        "end_beyond_nut_mm": SHANK_L - (SHANK_NEED - 1.0)},
        "hub_clamp_screw": {"through_mm": HUB_H, "nut_mm": M4_NUT[1], "needed_mm": M4_NEED, "length_used_mm": M4_L, "designation": f"ISO 4762 M4 x {M4_L}",
                            "end_beyond_nut_mm": M4_L - HUB_H - M4_NUT[1], "head": "on the upper half's top face (the STEP has no counterbore)",
                            "nut": "on the lower half's bottom face (the STEP has no pocket)", "simplified": "cylinders; sizes are nominal envelopes"}}
    step("parts: reopen" if args.keep_parts else "parts: build", open_parts if args.keep_parts else build_parts, optional=False)
    asm = sw.NewDocument(sw.GetUserPreferenceStringValue(9), 0, 0.0, 0.0)
    step("assembly: first save", lambda: save(asm, ASM_PATH), optional=False)
    step("assembly: components and mates", build_assembly, optional=False)
    report["components"] = roles
    step("parts: volume, mass, inertia, bounds against the JSON", collect_parts, optional=False)
    step("folded angle: the largest that SolidWorks finds clear", verify_fold_end, optional=False)
    step("configurations, fold and dynamics checks", build_configs, optional=False)
    step("checks: interference, mass, inertia, bounds", checks)
    step("captures: views", captures)
    step("captures: sections", section_captures)
    step("exploded view", exploded)
    step("kinematic sequence", kinematic_sequence)
    step("STEP export", exports)
    step("save before the motion study", save_assembly)
    if args.no_motion:
        report["failed_or_skipped"].append({"step": "SOLIDWORKS Motion Analysis", "reason": "skipped on request (--no-motion)"})
    else:
        step("SOLIDWORKS Motion Analysis", motion_analysis)
    step("save, close, reopen", reopen_check)
    finalize()


def motion_only():
    old = start(keep_report=True)
    step("open the built assembly", open_assembly, optional=False)
    ok = step("SOLIDWORKS Motion Analysis", motion_analysis)
    old["motion_analysis"] = report.get("motion_analysis")
    if ok is not None:
        step("save with the motion study", save_assembly)
    merge(old, "--motion")
    finalize()


def playback(csv_path):
    """Replay a calculated trajectory in the Dinamik configuration: every row sets the shaft angle and the two fold angles; nothing is solved."""
    old = start(keep_report=True)
    lines = csv_path.read_text(encoding="utf-8-sig").splitlines()
    notes = [ln.lstrip("# ").strip() for ln in lines if ln.startswith("#")] + ([args.note] if args.note else [])
    table = list(csv.DictReader(ln for ln in lines if ln.strip() and not ln.startswith("#")))
    try:
        rows = [{"t_s": float(r["t_s"]), "shaft_deg": float(r["shaft_deg"]), "fold1_deg": float(r.get("fold1_deg", r.get("fold_blade1_deg"))),
                 "fold2_deg": float(r.get("fold2_deg", r.get("fold_blade2_deg")))} for r in table]
    except (KeyError, TypeError) as exc:
        raise SystemExit(f"the CSV needs the columns t_s, shaft_deg and fold1_deg, fold2_deg (or fold_blade1_deg, fold_blade2_deg): {exc}")
    stride = max(1, math.ceil(len(rows) / 240))                # at most 240 frames
    used, scale, stem = rows[::stride], args.shaft_scale, f"sayisal_model_oynatma_{csv_path.stem}"
    dt = (used[-1]["t_s"] - used[0]["t_s"]) / max(1, len(used) - 1)
    frame_ms = max(40, min(200, round(dt * 1000)))
    shaft_note = "shaft angle as calculated" if scale == 1.0 else f"shaft angle drawn at {scale:g} x the calculated angle (for readability)"
    out = {"csv": csv_path.name, "csv_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(), "csv_comment_lines": notes, "rows": len(rows),
           "every_nth_row_used": stride, "frames": len(used), "caption_on_every_frame": [PLAYBACK_CAPTION] + notes, "shaft_angle": shaft_note,
           "frame_folder": f"{PLAY.name}/{csv_path.stem}", "shown_at_times_real_time": dt * 1000 / frame_ms,
           "what": "the three freedoms of configuration Dinamik set row by row from the CSV by component transforms; SolidWorks solved no dynamics"}

    def run():
        folder = PLAY / csv_path.stem
        folder.mkdir(parents=True, exist_ok=True)
        for f in list(folder.glob("*")) + list(OUT.glob(f"{stem}.*")):
            f.unlink()
        asm.ShowConfiguration2("Dinamik")                      # no motion study is activated: with a Motion Analysis study active the poses cannot be set
        asm.Extension.HideFeatureManager(True)
        asm.ActiveView.DisplayMode = 5
        set_state(0.0, (0.0, 0.0))
        look(0.25 * X - 0.3 * Y + 0.92 * Z, Z)
        asm.ActiveView.ZoomByFactor(0.62)                      # room for the blades to sweep the whole disc
        worst, frames, settled = [0.0, 0.0], [], 0
        for i, r in enumerate(used):
            settle = i % 25 == 0 or i == len(used) - 1         # the mates are let solve on these frames, to show they agree with the set poses
            e = set_state(scale * r["shaft_deg"], (r["fold1_deg"], r["fold2_deg"]), settle)
            if settle:
                worst, settled = [max(a, b) for a, b in zip(worst, e)], settled + 1
            state = (f"t {r['t_s']:.3f} s   folds {r['fold1_deg']:.1f} / {r['fold2_deg']:.1f} deg   calculated shaft angle {r['shaft_deg']:.1f} deg   "
                     f"({shaft_note}; shown at {out['shown_at_times_real_time']:.2g} x real time)")
            frames.append(shot(f"oynatma_{i:03d}", folder, [PLAYBACK_CAPTION] + notes + [state]))
        out.update({"frames_on_which_the_mates_were_solved_and_checked": settled, "largest_rotation_error_deg": worst[0],
                    "largest_translation_error_mm": worst[1], "csv_time_per_frame_s": dt, **movie(frames, stem, frame_ms, hold=4)})
        asm.Extension.HideFeatureManager(False)
        if max(worst) > 1e-3:
            raise RuntimeError(f"a frame's pose differs from the CSV state by {worst} (deg, mm)")

    step("open the built assembly", open_assembly, optional=False)
    step(f"playback {csv_path.name}", run)
    old.setdefault("playback", {})[csv_path.name] = out
    merge(old, "--playback")
    close_mine()                                               # without saving: the played poses are not kept in the assembly
    finalize()


if args.playback:
    playback(Path(args.playback))
elif args.motion:
    motion_only()
else:
    build()
