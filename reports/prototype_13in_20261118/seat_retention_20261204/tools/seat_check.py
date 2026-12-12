"""What a round bearing element finds on the two knuckle faces, for three seat designs, measured on the clevis solids.

    ./venv/bin/python reports/prototype_13in_20261118/seat_retention_20261204/tools/seat_check.py

Reads the clevis STEP files of the radius-2 specimen (seats as issued: spot faces of 5 mm radius) and of the seat
revision (a whole ring of 6.5 mm radius), both in the hinge frame, and makes the third design from the first by a cut
(spot faces of 6.5 mm radius, nothing filled). For each: ``clevis.seat_support`` for a 12 mm and a 10 mm element,
centred; for the seat revision also with the pin 0.1 mm off centre in four directions (its radial clearance).

Writes ``seat_alternatives.json`` in this record: areas, shares, volumes and mean thicknesses only. These are nominal
CAD overlaps, not contact areas under load, and nothing here is measured on a printed part.
"""
import json
from pathlib import Path

from pyfoldable.prototype import cad, clevis

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
PRIV = REPO / "outputs/private/source/candidates"
BASE = "SB-h231-p8-t20-c18-fwd55-r73-rf2"
ELEMENTS = {"12 mm (S5 washer, H12 head and ring)": 6.0, "10 mm (ISO 7089 M5 washer)": 5.0}


def main():
    b3d = cad._b3d()
    out = {"kind": "pyfoldable.prototype.seat_alternatives/1", "physical_qualification": False,
           "what": "ring: the element's face between the hole and its own radius. supported: the part of the ring with cheek material up to the knuckle "
                   "plane. proud: cheek material above that plane inside the ring (the element lands on it instead of on its seat). thinnest wedge: the "
                   "smallest mean cheek thickness over 15 degree wedges of the ring. Nominal CAD overlap on the solids, not a contact area under load",
           "designs": {}}
    solids = {}
    for key, name in (("as issued: spot faces of 5 mm radius", BASE), ("seat revision: whole ring of 6.5 mm radius (filled land with a 45 degree skirt, pocket with a 1 mm cove)", BASE + "-s13")):
        fe = PRIV / name / f"fe_{name.lower()}"
        geo = json.loads((fe / "fe_geometry.json").read_text(encoding="utf-8"))
        solids[key] = (b3d.import_step(str(fe / f"{name}_catal_hinge.step")), geo, name)
    shape, geo, name = solids["as issued: spot faces of 5 mm radius"]
    T = geo["thickness_mm"]
    wide = clevis._bool("-", shape, b3d.Pos(0.0, 0.0, 0.5 * T) * b3d.Solid.make_cylinder(6.5, 20.0), b3d.Pos(0.0, 0.0, -0.5 * T - 20.0) * b3d.Solid.make_cylinder(6.5, 20.0))
    solids = {"as issued: spot faces of 5 mm radius": (shape, geo, name), "spot faces widened to 6.5 mm radius, nothing filled": (wide, geo, name + " (cut here)"),
              **{k: v for k, v in solids.items() if k.startswith("seat revision")}}
    for key, (shape, geo, name) in solids.items():
        spec = type("S", (), {"thickness_mm": geo["thickness_mm"], "hole_diameter_mm": geo["hole_diameter_mm"], "tongue_mm": geo["tongue_mm"],
                              "axial_gap_mm": geo["axial_gap_mm"]})
        joint = {"inner": shape, "spec": spec, "meta": {"location": b3d.Location()}}
        rows = {}
        for label, r in ELEMENTS.items():
            offsets = [(0.0, 0.0)]
            if key.startswith("seat revision"):
                c = 0.5 * (geo["hole_diameter_mm"] - geo["pin_diameter_mm"])
                offsets += [(c, 0.0), (-c, 0.0), (0.0, c), (0.0, -c)]
            got = [clevis.seat_support(joint, r, offset_uv_mm=o) for o in offsets]
            centred = got[0]
            rows[label] = {side: {k: round(float(v), 3) for k, v in centred[side].items()} for side in ("plus_w", "minus_w")}
            if len(got) > 1:
                rows[label]["off_centre_by_radial_clearance"] = {
                    "offsets_uv_mm": [list(o) for o in offsets[1:]],
                    "smallest_supported_share": round(min(g[s]["supported_share"] for g in got[1:] for s in ("plus_w", "minus_w")), 4),
                    "largest_proud_mm3": round(max(g[s]["proud_inside_ring_mm3"] for g in got[1:] for s in ("plus_w", "minus_w")), 4),
                    "smallest_thinnest_wedge_mm": round(min(g[s]["mean_cheek_thinnest_wedge_mm"] for g in got[1:] for s in ("plus_w", "minus_w")), 3)}
            print(key, "|", label, "|", {s: (rows[label][s]["supported_share"], rows[label][s]["proud_inside_ring_mm3"], rows[label][s]["mean_cheek_thinnest_wedge_mm"])
                                         for s in ("plus_w", "minus_w")}, rows[label].get("off_centre_by_radial_clearance"), flush=True)
        out["designs"][key] = {"solid": name, "elements": rows}
    (HERE / "seat_alternatives.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
