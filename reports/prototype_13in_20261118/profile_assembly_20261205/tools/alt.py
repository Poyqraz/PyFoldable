"""The reference joint of the profile-and-assembly record and its alternatives, as joint specs on the source-derived blade.

Every alternative is the same rotor (660.4 mm, hinge at 0.70 R, forward fold, pin at 55 % chord, Ø8 pivot S5, whole seat
rings of 13 mm, 2 mm tail-root fillets) with a different treatment of the blade surface around the knuckle and of the
tongue/cheek stack. A changed field is a new joint identity and a new name; nothing here alters an earlier record.
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "reports/prototype_13in_20261118/real_profile_20261202/tools"))
import candidate as cd  # noqa: E402

BASE = ["B", "0.70", "p8-t20-c18", "fwd55-r73"]
SEAT = {"tail_root_fillet_mm": 2.0, "seat_radius_mm": 6.5, "seat_land": True}      # ``variant.py``'s -rf2-s13
PRIVATE = REPO / "outputs/private/profile_assembly_20261205"
PIVOT = "S5"
# R0's blend lengths are the issued joint's, scaled with the local chord of the source-derived blade: station-level, so private
SMOOTH = {"blend": "quintic", "zone_in_mm": 36.0, "zone_out_mm": 26.0}
ALTERNATIVES = {
    "R0": {"suffix": "", "changes": {},
           "what": "the reference: the seat revision of 2026-12-04 as it stands (cosine blends, tongue 2.0, cheeks 1.8, sharp hole rims)"},
    "A1": {"suffix": "-q36", "changes": dict(SMOOTH),
           "what": "smoother skin only: curvature-continuous (quintic) blends, longer than the reference's (36 mm inboard, 26 mm outboard); the stack unchanged"},
    "A2": {"suffix": "-q36-c14-hr25", "changes": {**SMOOTH, "cheek_mm": 1.4, "hole_relief_mm": 0.25},
           "what": "lowest bump: A1's skin on a knuckle 0.8 mm thinner (cheeks 1.4), hole entries eased by 0.25 mm"},
    "A3": {"suffix": "-q36-t26c16-hr30", "changes": {**SMOOTH, "tongue_mm": 2.6, "cheek_mm": 1.6, "hole_relief_mm": 0.30},
           "what": "material moved to the tongue: A1's skin, tongue 2.6 and cheeks 1.6 (knuckle 0.2 mm thicker), hole entries eased by 0.30 mm "
                   "so the tongue keeps 2.0 mm of straight bore"},
}


def context(key: str) -> dict:
    """``candidate.setup``'s context for one alternative: the parent blade, its joint spec, where its records go."""
    c = cd.setup(BASE)
    a = ALTERNATIVES[key]
    spec = replace(c["spec"], name=c["spec"].name + "-rf2-s13" + a["suffix"], **SEAT, **a["changes"])
    priv = c["priv"].parent / spec.name
    (priv / "public_draft").mkdir(parents=True, exist_ok=True)
    return {**c, "key": key, "spec": spec, "priv": priv, "pub": priv / "public_draft", "base_priv": c["priv"], "out": PRIVATE / key}


def base_record(c: dict) -> dict:
    """The stored record of the candidate the alternatives derive from: its speed and its aerodynamic resultant."""
    return json.loads((c["base_priv"] / "candidate_full.json").read_text(encoding="utf-8"))
