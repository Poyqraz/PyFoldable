"""Trim the slicing pipeline's public summaries to what this record publishes: verdicts, the pose table, the checks, hashes.

    python reports/prototype_13in_20261118/profile_assembly_20261205/tools/slicer_public.py

The pipeline (``outputs/private/profile_assembly_20261205/slicer_<TAG>/tools/run_all.sh``, private with the specimen)
writes ``slicer_summary_<TAG>.json`` here with every candidate's full inspection. That per-candidate block is some
220 kB of toolpath statistics of a source-derived part; it stays in the private package (``pose_comparison.json``).
Running this again changes nothing.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DROP = {"candidates": "private: every candidate's full inspection is in the package's pose_comparison.json"}
AREAS, LAYERS, PATH = "not_on_own_layers_or_bed_mm2_of_area", "layers_printed_of_layer_slots", "support_path_between_the_slot_faces_mm"
BRIM, TEXTS = "brim_path_between_the_slot_faces_mm", "numbers_against_the_reference"
WITHHELD = {"keys": [f"{AREAS} (kept as not_on_own_layers_or_bed_percent_of_area)", f"{LAYERS} (kept as layers_printed_share_of_the_layer_slots_percent)",
                     f"{PATH} (kept as support_between_the_slot_faces)", f"{BRIM} (kept as brim_between_the_slot_faces)",
                     "surface_area_mm2 and area_not_on_own_layers_or_bed_mm2 of a check (its share is its value)", f"areas and the brim length inside {TEXTS}"],
            "reason": "a layer count beside the layer height is the specimen's height, and the areas of the slot, tongue and stop faces and the path between "
                      "the slot faces are sizes of chord-scaled faces of the joint: each gives the source blade's chord at the hinge back",
            "full_record": "pose_comparison.json in the private package (not committed)"}


def sizes_out(x):
    """In place, at any depth: shares instead of "a of b" areas and layer counts, a flag instead of the support path's length."""
    def share(a, b):
        return round(100.0 * float(a) / float(b), 2) if b and float(b) else None
    if isinstance(x, dict):
        if AREAS in x:
            x["not_on_own_layers_or_bed_percent_of_area"] = {k: share(*str(v).partition(" of ")[::2]) for k, v in x.pop(AREAS).items()}
        if LAYERS in x:
            x["layers_printed_share_of_the_layer_slots_percent"] = [share(a, b) for a, b in x.pop(LAYERS)]
        if PATH in x:
            x["support_between_the_slot_faces"] = bool(x.pop(PATH))
        if BRIM in x:
            x["brim_between_the_slot_faces"] = bool(x.pop(BRIM))
        if "surface_area_mm2" in x:                                # a check of a face: its share is in "value", the two areas are the face's size
            x.pop("surface_area_mm2"), x.pop("area_not_on_own_layers_or_bed_mm2", None)
        if isinstance(x.get(TEXTS), list):                         # the same areas written out: "a of b mm2" becomes a share, a brim length a yes or no
            x[TEXTS] = [re.sub(r"brim between the slot faces: ([\d.]+) mm (.*?), ([\d.]+) mm here",
                               lambda m: f"brim between the slot faces: {'yes' if float(m[1]) else 'none'} {m[2]}, {'yes' if float(m[3]) else 'none'} here",
                               re.sub(r"([\d.]+) of ([\d.]+)( mm2)?", lambda m: f"{share(m[1], m[2]) or 0.0:g} %", t)) for t in x[TEXTS]]
        for v in x.values():
            sizes_out(v)
    elif isinstance(x, list):
        for v in x:
            sizes_out(v)


for path in sorted(HERE.glob("slicer_summary_*.json")):
    s = json.loads(path.read_text(encoding="utf-8"))
    ids = sorted(s["candidates"]) if isinstance(s.get("candidates"), dict) else None
    for key, why in DROP.items():
        if isinstance(s.get(key), (dict, list)):
            s[key] = why
    if ids:
        s["candidate_ids"] = ids
    sizes_out(s)
    s["withheld"] = WITHHELD
    path.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(path.name, path.stat().st_size, "bytes", len(s.get("candidate_ids") or []), "candidates named")
