"""The revisions of this record, built from the frozen A1 with the tools of ``profile_assembly_20261205``.

    ./venv/bin/python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/rev.py profile
    ./venv/bin/python .../rev.py solids B3 [--workers 3]      (also: surface, specimen, aero: the stages of ``design.py``)
    ./venv/bin/python .../rev.py table                        (alternatives.json of this record: R0, A1, B1 to B5)

A1 stays as it is (joint ``cbc37af2a650``). Each revision changes named joint fields and gets its own name, joint
identity and private folder (``outputs/private/fold_dynamics_20261205/<KEY>/``). What each one is for:

B1  one thickness ramp over the knuckle (``blend="envelope"``) instead of two eased steps: the ripple past the hole
B2  the same law on a shorter thickened zone (28 and 18 mm instead of 36 and 26): a more local reinforcement
B3  B1 with the catalogue pivot S5C: a 14 mm seat ring that covers the washers' float, and annular face lands
    around the pin so the tongue rubs on the lands only
B4  B3 with the outer blade's fold-side shoulder corner cut back 10 degrees: what a corner relief buys in fold travel
B5  B3 with 0.25 mm chamfers at the hole entries and nothing else: what a relief does to the tongue-hole peak
"""
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "profile_assembly_20261205" / "tools"))
import alt  # noqa: E402

ENVELOPE = {"blend": "envelope", "zone_in_mm": 36.0, "zone_out_mm": 26.0}
CATALOGUE = {**ENVELOPE, "seat_radius_mm": 7.0, "face_land_mm": 8.1}
REVISIONS = {
    "B1": {"suffix": "-env36", "changes": dict(ENVELOPE),
           "what": "A1's joint with one thickness ramp over the knuckle (envelope law) instead of two eased steps; blends of 36 and 26 mm as in A1"},
    "B2": {"suffix": "-env28", "changes": {"blend": "envelope", "zone_in_mm": 28.0, "zone_out_mm": 18.0},
           "what": "the envelope law on a shorter thickened zone (blends of 28 and 18 mm): a more local reinforcement"},
    "B3": {"suffix": "-env36-s14-fl8", "changes": dict(CATALOGUE),
           "what": "B1 with the catalogue pivot S5C: flat seat rings of 14 mm, and annular lands of 8.1 mm radius on the cheeks' slot faces (0.15 mm relief outside them)"},
    "B4": {"suffix": "-env36-s14-fl8-fr10", "changes": {**CATALOGUE, "fold_relief_deg": 10.0},
           "what": "B3 with the outer blade's fold-side shoulder corner cut back by 10 degrees about the pin: what a corner relief buys in fold travel"},
    "B5": {"suffix": "-env36-s14-fl8-hr25", "changes": {**CATALOGUE, "hole_relief_mm": 0.25},
           "what": "B3 with the hole entries eased by 0.25 mm chamfers and nothing else: the one-variable test of what a relief does to the peak at the tongue hole's wall"},
}
PRIVATE = alt.REPO / "outputs/private/fold_dynamics_20261205"


def context(key: str) -> dict:
    """``alt.context`` for a key of either record: A1 and R0 keep their folders, the revisions get this record's."""
    if key in ("R0", "A1", "A2", "A3"):
        return _context(key)
    c = alt.cd.setup(alt.BASE)
    a = REVISIONS[key]
    spec = replace(c["spec"], name=c["spec"].name + "-rf2-s13" + a["suffix"], **{**alt.SEAT, **a["changes"]})
    priv = c["priv"].parent / spec.name
    (priv / "public_draft").mkdir(parents=True, exist_ok=True)
    return {**c, "key": key, "spec": spec, "priv": priv, "pub": priv / "public_draft", "base_priv": c["priv"], "out": PRIVATE / key}


_context = alt.context
alt.context = context
alt.ALTERNATIVES = {**{k: alt.ALTERNATIVES[k] for k in ("R0", "A1")}, **REVISIONS}
alt.PIVOT = "S5C"                                              # the same solids as S5; sizes read on sources


# the revisions' short specimen: the tongue's print flat at its far edge (its fold-side edge stays the rotor's) and the clevis
# edge its own flat cut off as a separate gauge body. A1's and R0's specimens keep the issued layout.
SPECIMEN_OPTIONS = {"tongue_flat": "far_side"}
SPECIMEN_LAYOUT = "clevis on its fold-side edge flat, tongue on a flat cut from its own far edge along the stub, clevis edge gauge separate"


def main(argv):
    import design
    design.HERE, design.PRIVATE = HERE, PRIVATE                # the profile stage writes this record's files
    if argv and argv[0] == "specimen" and any(k in REVISIONS for k in argv[1:]):
        sys.path.insert(0, str(HERE.parent / "real_profile_20261202" / "tools"))
        import specimen
        specimen.OPTIONS, specimen.LAYOUT = dict(SPECIMEN_OPTIONS), SPECIMEN_LAYOUT
    if argv and argv[0] == "table":                            # the comparison of R0, A1 and the revisions: alternatives.json of this record
        import table
        table.HERE, table.PRIVATE = HERE, PRIVATE
        table.main()
        # the table tool's sentence on the contact model belongs to the day it was written for: here each design has its own runs or none
        import json
        doc = json.loads((HERE / "alternatives.json").read_text(encoding="utf-8"))
        doc["matched_conditions"] = ("one parent blade, one rotor size, one pin place and lap radius, one pivot, the reference candidate's speed and aerodynamic "
                                     "resultant for the loads (mass and its place are each alternative's own), one strip model and polar route, one fold check. "
                                     "Contact solutions are each design's own (candidates/<name>/fe_summary.json of this record or of the record that solved it); "
                                     "a design without one says so")
        (HERE / "alternatives.json").write_text(json.dumps(doc, indent=1, default=float), encoding="utf-8", newline=chr(10))
        return
    design.main(argv)


if __name__ == "__main__":
    main(sys.argv[1:])
