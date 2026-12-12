"""The deployed skin of the exported STEP bodies themselves: thickness, slope, curvature and kinks along the span.

    ./venv/bin/python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/brep_skin.py R0 A1 B3

The blend law being smooth, and the built solid lying within microns of the defined sections, does not show that the
exported B-rep is smooth between the sections. Here the two blade STEP files of each design (inner and outer part, as
exported) are read back and cut by rays along the pin axis on spanwise lines at three chord positions. For each line:

- the outer-skin thickness T(v) (first to last hit), its slope and its second difference at two step sizes;
- the turn of the upper skin's normal between neighbouring stations (from the kernel's own face normals at the hits).

A kink (a tangent break, G1) shows as a second difference that doubles when the step is halved, a step in the surface
as one that quadruples; a curvature that is merely large stays the same. Two zones are kept apart. *Blade and blends*:
outside the wall radius, where the skin is the lofted aerofoil and its thickened blends; this is the deployed surface
the question is about. *Knuckle*: inside the wall radius, where the outer surface is made of designed faces (the cheek
band's edges, the recess beside the cheeks, the seat pockets); steps found there are counted, not judged as skin.

Private: ``outputs/private/fold_dynamics_20261205/brep_skin_full.json`` (millimetres). Public: ``brep_skin.json`` here,
with ratios to the reference and the dimensionless kink ratios only (absolute slopes and curvatures of the skin would
give the source section's thickness back).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rev  # noqa: E402
from pyfoldable.prototype import cad  # noqa: E402

LINES_U_MM = (-9.0, 0.0, 7.0)            # chord positions of the spanwise lines, from the pin (toward the trailing edge positive): mid chord,
#                                          so that a line stays clear of the swept leading edge over the whole span looked at
SPAN_MM = (-85.0, 65.0)                  # along the span from the pin: covers both blend zones and blade beyond them
STEP_MM = 0.25
SEAT_CLEAR_MM = 1.5                      # beyond the seat ring's radius: its cove
WALL_CLEAR_MM = (1.0, 1.5)               # inside / outside the wall radius: the shoulder and its gap


def private_dir(key):
    return (rev.PRIVATE if key in rev.REVISIONS else rev.alt.PRIVATE) / key


def lines(key):
    b3d = cad._b3d()
    full = json.loads((private_dir(key) / "alternative_full.json").read_text(encoding="utf-8"))
    pl, spec = full["placement"], full["spec"]
    P, e1, e2, n = (np.array(pl[k], dtype=float) for k in ("pin_point_P", "e1_chord", "e2_span", "n_pin_axis"))
    body = b3d.Compound([b3d.import_step(str(private_dir(key) / "step" / f)) for f in ("ic_kanat.step", "dis_kanat.step")])
    seat = (spec.get("seat_radius_mm") or 5.0) + SEAT_CLEAR_MM
    Rw = spec["lap_radius_mm"] + spec["radial_gap_mm"]             # the wall radius
    v = np.arange(SPAN_MM[0], SPAN_MM[1] + 0.5 * STEP_MM, STEP_MM)
    out = {}
    cache = private_dir(key) / "brep_skin_lines.npz"          # the rays are slow: kept beside the STEP files they were cast on
    z = dict(np.load(cache)) if cache.exists() else {}
    for u in LINES_U_MM:
        if f"T{u:+g}" in z:
            out[u] = {"v": v, "T": z[f"T{u:+g}"], "turn": z[f"turn{u:+g}"], "blade": z[f"blade{u:+g}"], "knuckle": z[f"knuckle{u:+g}"]}
            continue
        T, turn, prev = np.full(len(v), np.nan), np.full(len(v), np.nan), None
        blade, knuckle = np.zeros(len(v), dtype=bool), np.zeros(len(v), dtype=bool)
        for i, vi in enumerate(v):
            r = float(np.hypot(u, vi))
            o = P + u * e1 + vi * e2 - 60.0 * n
            hits = body.find_intersection_points(b3d.Axis(tuple(o), tuple(n)))
            if len(hits) < 2:
                prev = None
                continue
            s = [float((np.array(tuple(h[0])) - o) @ n) for h in hits]
            lo, hi = int(np.argmin(s)), int(np.argmax(s))
            T[i] = s[hi] - s[lo]
            nrm = np.array(tuple(hits[hi][1]), dtype=float)
            nrm = nrm / np.linalg.norm(nrm) * (1.0 if nrm @ n > 0 else -1.0)
            blade[i], knuckle[i] = r > Rw + WALL_CLEAR_MM[1], seat < r < Rw - WALL_CLEAR_MM[0]
            if prev is not None:
                turn[i] = np.degrees(np.arccos(np.clip(prev @ nrm, -1.0, 1.0)))
            prev = nrm
        out[u] = {"v": v, "T": T, "turn": turn, "blade": blade, "knuckle": knuckle}
    np.savez_compressed(cache, **{**z, **{f"{name}{u:+g}": line[name] for u, line in out.items() for name in ("T", "turn", "blade", "knuckle")}})
    return out


STEP_FEATURE_MM = 0.5                    # a change of the thickness between neighbouring stations above this is a step (the blends change it by 0.1 at most)


def stats(line, zone):
    """Largest slope, second difference at the step and at twice the step, and normal turn, over runs of valid stations."""
    T, ok, turn = line["T"], line[zone] & np.isfinite(line["T"]), line["turn"]
    res = {"stations": int(ok.sum())}
    if res["stations"] < 5:
        return res
    res["steps_over_0p5_mm"] = int(np.nansum(np.where(ok[1:] & ok[:-1], np.abs(np.diff(T)) > STEP_FEATURE_MM, False)))
    d1 = np.abs(np.diff(T)) / STEP_MM
    res["slope_max"] = float(np.nanmax(np.where(ok[1:] & ok[:-1], d1, np.nan)))
    for k, name in ((1, "second_difference_max_at_step"), (2, "second_difference_max_at_double_step")):
        d2 = np.abs(T[2 * k:] - 2.0 * T[k:-k] + T[:-2 * k]) / (k * STEP_MM) ** 2
        good = np.ones(len(d2), dtype=bool)
        for j in range(2 * k + 1):                      # every station of the stencil is valid
            good &= ok[j:len(ok) - 2 * k + j]
        res[name] = float(np.nanmax(np.where(good, d2, np.nan)))
        if k == 1:
            res["at_v_mm"] = float(line["v"][1:-1][int(np.nanargmax(np.where(good, d2, np.nan)))])
    res["kink_ratio"] = res["second_difference_max_at_step"] / res["second_difference_max_at_double_step"] if res["second_difference_max_at_double_step"] > 0 else None
    res["normal_turn_max_deg_per_step"] = float(np.nanmax(np.where(ok & np.roll(ok, 1), turn, np.nan)))
    return res


def main(keys):
    full, public = {}, {}
    for key in keys:
        ls = lines(key)
        full[key] = {zone: {f"u{u:+g}": stats(line, zone) for u, line in ls.items()} for zone in ("blade", "knuckle")}
        for zone, rows in full[key].items():
            print(key, zone, {k: {a: round(b, 5) if isinstance(b, float) else b for a, b in v.items()} for k, v in rows.items()}, flush=True)
    ref = keys[0]
    for key in keys:
        rows = {"blade_and_blends": {}, "knuckle": {}}
        for name, s in full[key]["blade"].items():
            r = full[ref]["blade"][name]
            rows["blade_and_blends"][name] = {"slope_max_over_reference": s["slope_max"] / r["slope_max"],
                                              "second_difference_max_over_reference": s["second_difference_max_at_step"] / r["second_difference_max_at_step"],
                                              "normal_turn_max_over_reference": s["normal_turn_max_deg_per_step"] / r["normal_turn_max_deg_per_step"],
                                              "kink_ratio": s["kink_ratio"], "steps_over_0p5_mm": s["steps_over_0p5_mm"], "stations": s["stations"]}
        for name, s in full[key]["knuckle"].items():
            rows["knuckle"][name] = {k: s.get(k) for k in ("stations", "steps_over_0p5_mm", "kink_ratio")}
        public[key] = rows
    doc = {"schema": "pyfoldable.prototype.brep_skin/1", "physical_qualification": False, "reference": ref,
           "what": "the exported inner and outer blade STEP bodies read back and cut by rays along the pin axis on spanwise lines; outer-skin thickness "
                   "and the upper skin's own normals at the hits",
           "lines": {"chord_positions_from_the_pin_mm": list(LINES_U_MM), "span_from_the_pin_mm": list(SPAN_MM), "step_mm": STEP_MM},
           "zones": {"blade_and_blends": "outside the wall radius (plus 1.5 mm): the lofted skin with its thickened blends, both parts",
                     "knuckle": "between the seat pocket and the wall radius: designed faces (cheek band edges, recess, seats); steps there are counted, not judged"},
           "kink_ratio": "largest second difference of the thickness at the step over that at twice the step: about 1 for a curvature the steps resolve, "
                         "about 2 for a tangent break, about 4 for a step",
           "private": "absolute values in millimetres: outputs/private/fold_dynamics_20261205/brep_skin_full.json",
           "designs": public,
           "limits": "three lines per design at one step size and its double; the thickness along the pin axis, not a full curvature map of the faces; "
                     "the file is the generator's STEP export, not a file re-exported by SolidWorks"}
    (rev.PRIVATE / "brep_skin_full.json").write_text(json.dumps({"step_mm": STEP_MM, "designs": full}, indent=1), encoding="utf-8", newline="\n")
    (rev.HERE / "brep_skin.json").write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:] or ["R0", "A1", "B3"])
