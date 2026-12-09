"""Height profiles of the deployed joint's inboard zone, by rays along the pin axis through the two blade parts of a build of sw_rotor.py.

    python sw_zone_profile.py --record joint_continuity_20261208 --key S3
    python sw_zone_profile.py --record tip_fold_refinement_20261206 --key C1 --fill-from joint_continuity_20261208/S3

Reads the middle of the raised fill from the build's sw_compare.json (sw_compare.py --fill-reference) and the hinge frame from the
generator's alternative_full.json. Opens ic_kanat_kok.SLDPRT and dis_kanat.SLDPRT read-only (their coordinates are the deployed
pose), shoots rays along the pin axis on lines through that point and reads where each ray enters and leaves material. Per line:
every step of the surface seen from the nut side (the suction side), its height against the local thickness between the two outer
skins, and which part lies on each side. Then the same on a grid over the zone: how much of it shows which part from the nut side,
how much is open through both parts, and where the piece on top is thinner than a printed line. With --fill-from the lines and the
grid of another build are used, so that two builds are read at the same places. Pivot hardware is not in these parts. Nothing is saved.
PRIVATE output: sw_zone_profile.json and karsilastirma/h_bolge_haritasi_<KEY>.png in the build's folder hold lengths of the joint.
"""
import argparse
import inspect
import json
from pathlib import Path

import numpy as np
import pythoncom
import win32com.client as wc
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--record", required=True)
ap.add_argument("--key", required=True)
ap.add_argument("--step-mm", type=float, default=0.05)
ap.add_argument("--grid-mm", type=float, default=0.2)
ap.add_argument("--fill-from", help="<record>/<key> of the build whose raised fill places the lines and the grid (default: this build)")
args = ap.parse_args()

REPO = Path(__file__).resolve().parents[4]
OUT = Path.home() / "Documents" / "PyFoldable_CAD" / args.record / args.key
design = json.loads((REPO / "outputs" / "private" / args.record / args.key / "alternative_full.json").read_text(encoding="utf-8"))
pl, spec = design["placement"], design["spec"]
P, N, E1, E2 = (np.array(pl[n], float) for n in ("pin_point_P", "n_pin_axis", "e1_chord", "e2_span"))
mid = json.loads(((OUT.parents[1] / Path(args.fill_from) if args.fill_from else OUT) / "sw_compare.json").read_text(encoding="utf-8"))["raised_fill"]["middle_of_the_raised_fill_from_the_pin_point"]
U, V, LAP = mid["along_chord_mm"], mid["along_span_mm"], spec["lap_radius_mm"]
PARTS, I4, R8 = ("ic_kanat_kok", "dis_kanat"), pythoncom.VT_BYREF | pythoncom.VT_I4, pythoncom.VT_ARRAY | pythoncom.VT_R8
RISER_MM = 0.08                                    # a jump of the surface between two samples: far above what a skin's slope gives


def val(x):
    return x() if inspect.ismethod(x) else x


# lines through the zone: along the chord at three span stations of the raised fill and in the tail's ring, along the span at two chord stations
span = np.arange(-(LAP + spec["tail_reach_mm"] + 4.0), -4.0, args.step_mm)
chord = np.arange(U - 14.0, U + 22.0, args.step_mm)
LINES = {"along the chord through the middle of the raised fill": [(u, V) for u in chord],
         "along the chord, a quarter lap radius outboard of that": [(u, V + 0.25 * LAP) for u in chord],
         "along the chord, a quarter lap radius inboard of that": [(u, V - 0.25 * LAP) for u in chord],
         "along the chord through the tail's ring": [(u, -(LAP + 0.5 * spec["tail_reach_mm"])) for u in chord],
         "along the span through the middle of the raised fill": [(U, v) for v in span],
         "along the span, a tenth lap radius aft of that": [(U + 0.1 * LAP, v) for v in span]}
points = [p for line in LINES.values() for p in line]
# the grid: from under the cheek's aft edge to behind the trailing edge, from inboard of the tail's pocket to the split
GU, GV = np.arange(U - 4.0, U + 16.0, args.grid_mm), np.arange(-(LAP + spec["tail_reach_mm"] + 3.0), -2.0, args.grid_mm)
n_lines = len(points)
points += [(u, v) for v in GV for u in GU]

sw = wc.Dispatch("SldWorks.Application")
before = sorted(d.GetPathName or d.GetTitle for d in (val(sw.GetDocuments) or []))
if any((d.GetTitle or "").lower().startswith(PARTS) for d in (val(sw.GetDocuments) or [])):
    raise SystemExit("a document named like a blade part is already open; not touching it")
hits = [[] for _ in points]                        # per ray: (height along the pin axis from the pin point in mm, entering, part)
for name in PARTS:
    e, w = wc.VARIANT(I4, 0), wc.VARIANT(I4, 0)
    part = sw.OpenDoc6(str(OUT / f"{name}.SLDPRT"), 1, 1 | 2, "", e, w)                       # silent, read-only
    if part is None:
        raise SystemExit(f"cannot open {name}: {e.value}")
    try:
        bodies = part.GetBodies2(0, False)
        base = [float(x) for u, v in points for x in (P + u * E1 + v * E2 + 60.0 * N) * 1e-3]
        n = part.RayIntersections(wc.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, list(bodies)), wc.VARIANT(R8, base),
                                  wc.VARIANT(R8, [float(x) for x in -N] * len(points)), 4, 0.0, 0.0)      # entries and exits
        data = np.array(val(part.GetRayIntersectionsPoints) or [], float).reshape(-1, 9)
        if n != len(data):
            raise SystemExit(f"{name}: {n} intersections announced, {len(data)} returned")
        for _, ray, kind, x, y, z, *_ in data:
            hits[int(ray)].append((float((np.array([x, y, z]) * 1000.0 - P) @ N), bool(int(kind) & 16), name))
    finally:
        sw.CloseDoc(part.GetTitle)                 # without saving
after = sorted(d.GetPathName or d.GetTitle for d in (val(sw.GetDocuments) or []))


def stack(ray):
    """Material along a ray from the nut side down: (top, bottom, part) per piece, paired entry with the next exit of the same part."""
    out = []
    for name in PARTS:
        h = sorted((x for x in ray if x[2] == name), reverse=True)
        if len(h) % 2 or any(a[1] is not True or b[1] is not False for a, b in zip(h[::2], h[1::2])):
            return None                            # a grazing ray (an edge or a wall along the pin axis): no clean pairs
        out += [(a[0], b[0], name) for a, b in zip(h[::2], h[1::2])]
    return sorted(out, reverse=True)


report, k = {}, 0
for label, line in LINES.items():
    along = "along_chord_mm" if label.startswith("along the chord") else "along_span_mm"
    samples = []
    for u, v in line:
        s = stack(hits[k])
        k += 1
        if s:                                      # top surface, the part that carries it, the two outer skins, the gaps between pieces
            samples.append({"at": float(u if along == "along_chord_mm" else v), "top": s[0][0], "part": s[0][2], "thickness": s[0][0] - s[-1][1],
                            "pieces": len(s), "first_piece_thickness": s[0][0] - s[0][1], "gap_under_the_first_piece": (s[0][1] - s[1][0]) if len(s) > 1 else None})
        else:
            samples.append({"at": float(u if along == "along_chord_mm" else v), "top": None})
    risers = []
    for a, b in zip(samples, samples[1:]):
        if (a["top"] is None) != (b["top"] is None):
            risers.append({"at": b["at"], "what": "the blade's outline or a wall along the pin axis", "into_material": a["top"] is None})
        elif a["top"] is not None and abs(b["top"] - a["top"]) > RISER_MM:
            high = a if a["top"] > b["top"] else b
            risers.append({"at": b["at"], "what": "step", "from_part": a["part"], "to_part": b["part"], "height_mm": b["top"] - a["top"],
                           "local_thickness_mm": high["thickness"], "height_over_local_thickness": abs(b["top"] - a["top"]) / high["thickness"]})
    report[label] = {"coordinate": along, "samples_with_material": sum(1 for s in samples if s["top"] is not None), "samples": len(samples), "steps": risers,
                     "profile_every_half_mm": [s for s in samples[::max(1, round(0.5 / args.step_mm))]]}

# self-check: the ray through the middle of the raised fill meets the outer blade first, above the tongue's own layer
centre = stack(hits[min(range(n_lines), key=lambda i: (points[i][0] - U) ** 2 + (points[i][1] - V) ** 2)])
if not args.fill_from and (not centre or centre[0][2] != "dis_kanat" or centre[0][0] <= 0.5 * spec["tongue_mm"]):
    raise SystemExit(f"the ray through the middle of the raised fill does not meet the raised fill first: {centre}")

# the grid seen from the nut side: which part is on top, how thick that piece is, where nothing is hit at all
THIN = (0.2, 0.4)                                  # a layer height and a line width of the print
cells = [stack(h) if h else [] for h in hits[n_lines:]]                # [] nothing hit; None a grazing ray
kinds = {"open through both parts": 0, "grazing ray (an edge or a wall)": 0, "inner blade on top": 0, "outer blade on top": 0}
thin = {f"{name} on top and that piece thinner than {t} mm": 0 for name in PARTS for t in THIN}
top = np.full(len(cells), np.nan)
img = Image.new("RGB", (len(GU), len(GV)))
for i, s in enumerate(cells):
    if s is None:
        kinds["grazing ray (an edge or a wall)"] += 1
        colour = (0, 0, 0)
    elif not s:
        kinds["open through both parts"] += 1
        colour = (255, 255, 255)
    else:
        kinds["inner blade on top" if s[0][2] == "ic_kanat_kok" else "outer blade on top"] += 1
        top[i] = s[0][0]
        shade = int(max(0.0, min(1.0, (s[0][0] + 3.0) / 6.0)) * 150) + 60                    # height -3..+3 mm as brightness
        colour = (shade, shade, 60) if s[0][2] == "ic_kanat_kok" else (60, shade, shade)     # inner blade yellow, outer blade cyan
        for t in THIN:
            if s[0][0] - s[0][1] < t:
                thin[f"{s[0][2]} on top and that piece thinner than {t} mm"] += 1
                colour = (255, 0, 0) if t == THIN[0] else (255, 140, 0) if colour[0] != 255 else colour
    img.putpixel((i % len(GU), len(GV) - 1 - i // len(GU)), colour)                           # outboard up, aft to the right
top = top.reshape(len(GV), len(GU))
with np.errstate(invalid="ignore"):
    steps = int((np.abs(np.diff(top, axis=0)) > RISER_MM).sum() + (np.abs(np.diff(top, axis=1)) > RISER_MM).sum())
(OUT / "karsilastirma").mkdir(exist_ok=True)
img.resize((len(GU) * 6, len(GV) * 6), Image.NEAREST).save(OUT / "karsilastirma" / f"h_bolge_haritasi_{args.key}.png")
grid = {"box": "from 4 mm ahead of the middle of the raised fill to 16 mm behind it along the chord; from 3 mm inboard of the tail's pocket to 2 mm inboard of the pin along the span",
        "cell_mm": args.grid_mm, "cells": len(cells), "cells_by_what_the_ray_meets_first": kinds, "thin_on_top": thin,
        "neighbouring_cells_with_a_step_between_them": steps,
        "image": f"karsilastirma/h_bolge_haritasi_{args.key}.png: inner blade yellow, outer blade cyan, brighter is higher, white open, orange and red a top piece under {THIN[1]} and {THIN[0]} mm"}
out = {"key": args.key, "what": __doc__.split("\n")[0], "privacy": "private: lengths of the joint", "frame": "heights along the pin axis from the pin point, nut side positive",
       "sample_step_mm": args.step_mm, "a_step_is_a_jump_over_mm": RISER_MM, "rays": len(points), "stack_at_the_middle_of_the_raised_fill": centre,
       "nothing_saved_or_left_open": before == after, "grid": grid, "lines": report}
(OUT / "sw_zone_profile.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
for label, r in report.items():
    print(label, r["samples_with_material"], "/", r["samples"])
    for s in r["steps"]:
        print("   ", {x: (round(y, 3) if isinstance(y, float) else y) for x, y in s.items()})
print("centre", centre, "clean", before == after)
print(json.dumps({k: grid[k] for k in ("cells", "cells_by_what_the_ray_meets_first", "thin_on_top", "neighbouring_cells_with_a_step_between_them")}, indent=1))
