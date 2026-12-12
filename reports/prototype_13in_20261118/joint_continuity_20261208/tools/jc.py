"""The designs of this record: C1 of the record before it, its same-tip comparisons, and the local surface revisions.

    ./venv/bin/python reports/prototype_13in_20261118/joint_continuity_20261208/tools/jc.py solids S1 [--workers 3]
    ./venv/bin/python .../jc.py specimen S2 --stop-layout        the functional short specimen (pad and facet on their own parts)
    ./venv/bin/python .../jc.py played S2 --workers 12           the fold with play, on this record's denser angle list
    ./venv/bin/python .../jc.py tool fold_end S2                 the earlier record's fold-end reading for a key of this record

C1 (``tip_fold_refinement_20261206``) stays as it is and is the baseline of every comparison here. Keys:

T2    the corrected tip on B3's joint (the earlier record's key): the baseline of the strength comparison, no stop
T95   the corrected tip with the folded-position stop at 95 deg: the comparison and fallback
C1    the corrected tip with the stop at 100 deg: the primary geometric candidate (the earlier record's key)
S1    C1 with ``cheek_fill_mm=0.8``: each cheek kept where it alone is thick enough (fixed, outside the swept volume)
S2    S1 with ``tongue_fill_mm=0.8``: the tongue's layer filled where a cheek is missing (turns with the outer blade)
S3    S2 with ``tongue_fill_flush``: the fill also in the pocket's ring beside the tail, and raised to the skin where its path is free
C1R   C1 with ``fold_stop_root_mm=1.0``: the bite's inboard end rounded by removal (the contact solutions' governing corner)
T95R  T95 with the same root radius
S3R   S3 with the same root radius, stop at 100 deg: the alternative with more fold (its bite root is just over the exploratory line)
S95R  the same with the stop at 95 deg: the design candidate (surfaces of S3, root radius, the stop angle the contact solutions support)

Private outputs: ``outputs/private/joint_continuity_20261208/<KEY>/``.
"""
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "tip_fold_refinement_20261206" / "tools"))
import ref  # noqa: E402
from ref import alt, rev  # noqa: E402,F401

PRIVATE = alt.REPO / "outputs/private/joint_continuity_20261208"
TIP = {"tip_loft": "stations"}
REVISIONS = {
    "T95": {"suffix": "-tip4-fs95", "changes": {**TIP, "fold_stop_deg": 95.0},
            "what": "the corrected tip with the folded-position stop at 95 deg: the comparison and fallback of C1"},
    "C1R": {"suffix": "-tip4-fs100-rt10", "changes": {**TIP, "fold_stop_deg": 100.0, "fold_stop_root_mm": 1.0},
            "what": "C1 with the bite's inboard end, where its plane leaves the tongue's rim, rounded to 1.0 mm by removal"},
    "T95R": {"suffix": "-tip4-fs95-rt10", "changes": {**TIP, "fold_stop_deg": 95.0, "fold_stop_root_mm": 1.0},
             "what": "T95 with the same root radius at the bite's inboard end"},
    "S1": {"suffix": "-tip4-fs100-cf8", "changes": {**TIP, "fold_stop_deg": 100.0, "cheek_fill_mm": 0.8},
           "what": "C1 with each cheek kept wherever it alone is at least 0.8 mm thick (fixed material outside the slot's layer)"},
    "S2": {"suffix": "-tip4-fs100-cf8-tf8", "changes": {**TIP, "fold_stop_deg": 100.0, "cheek_fill_mm": 0.8, "tongue_fill_mm": 0.8},
           "what": "S1 with the tongue's layer filled inboard of the split where a cheek is missing over it (turns with the outer blade)"},
    "S3": {"suffix": "-tip4-fs100-cf8-tf8-fl", "changes": {**TIP, "fold_stop_deg": 100.0, "cheek_fill_mm": 0.8, "tongue_fill_mm": 0.8, "tongue_fill_flush": True},
           "what": "S2 with the fill taken into the pocket's ring beside the tail and raised to the skin wherever no cheek lies over its way through the fold"},
    "S3R": {"suffix": "-tip4-fs100-rt10-cf8-tf8-fl", "changes": {**TIP, "fold_stop_deg": 100.0, "fold_stop_root_mm": 1.0, "cheek_fill_mm": 0.8, "tongue_fill_mm": 0.8,
                                                         "tongue_fill_flush": True},
            "what": "S3 with the bite's inboard end rounded to 1.0 mm by removal"},
    "S95R": {"suffix": "-tip4-fs95-rt10-cf8-tf8-fl", "changes": {**TIP, "fold_stop_deg": 95.0, "fold_stop_root_mm": 1.0, "cheek_fill_mm": 0.8, "tongue_fill_mm": 0.8,
                                                           "tongue_fill_flush": True},
             "what": "S3's surfaces with the folded stop at 95 deg and the bite's inboard end rounded to 1.0 mm"},
}


def context(key: str) -> dict:
    """``ref.context`` for a key of any earlier record; this record's keys get this record's private folder."""
    if key not in REVISIONS:
        saved, ref.PRIVATE = ref.PRIVATE, _REF_PRIVATE          # an earlier key keeps the folder of the record that made it
        try:
            return _context(key)
        finally:
            ref.PRIVATE = saved
    c = alt.cd.setup(alt.BASE)
    a = REVISIONS[key]
    d = ref.tip_design(c["d"], ref.TIP_CHORD_MM)
    spec = replace(c["spec"], name=c["spec"].name + "-rf2-s13" + ref.B3["suffix"] + a["suffix"], **{**alt.SEAT, **ref.B3["changes"], **a["changes"]})
    priv = c["priv"].parent / spec.name
    (priv / "public_draft").mkdir(parents=True, exist_ok=True)
    return {**c, "key": key, "d": d, "spec": spec, "priv": priv, "pub": priv / "public_draft", "base_priv": c["priv"], "out": PRIVATE / key}


_context, _REF_PRIVATE = ref.context, ref.PRIVATE   # ref's: T1, T2, F.., C1, and through it B1 to B5, A1, R0
ref.context = context
alt.context = context
alt.ALTERNATIVES = {**alt.ALTERNATIVES, **REVISIONS}
ref.REVISIONS = {**ref.REVISIONS, **{k: {**v, "tip_chord_mm": ref.TIP_CHORD_MM} for k, v in REVISIONS.items()}}


def dense_angles(m):
    """The played stage's angles with the gaps of the earlier records closed: 1 to 12.5 deg between the open stop and the
    first coarse step, 5 deg steps instead of 15, and half a degree before the end of the nominal range. The tool's own
    list (open stop, 0.25 deg off it, 1 deg over the last 6 deg, the end, the nominal first contact) stays in it, and it
    still halves an interval in which a pose changes its class."""
    own = m.played_angles

    def angles(res):
        base, contact = own(res)
        end = base[-1]
        more = [1.0, 2.0, 3.0, 5.0, 7.5, 10.0, 12.5, end - 0.5] + [5.0 * k for k in range(3, int(end // 5.0) + 1)]
        return sorted({*base, *(a for a in more if 0.0 < a < end)}), contact
    m.played_angles = angles


# the functional short specimen (``specimen <KEY> --stop-layout``): both print flats at the far edges, so the fold-side edges, the
# folded-position stop's pad (tongue part) and its facet (clevis part) are the joint's own and no gauge is made. Without the
# flag a specimen keeps B3's layout (tongue far side, clevis fold side, gauge), which the contact solutions are compared on.
STOP_OPTIONS = {"tongue_flat": "far_side", "clevis_flat": "far_side"}
STOP_LAYOUT = "both parts on flats cut from their own far edges; fold-side edges, stop pad and stop facet are the joint's own; no gauge"


def main(argv):
    ref.HERE, ref.PRIVATE, ref.PLAYED_HOOK = HERE, PRIVATE, dense_angles
    if "--stop-layout" in argv:
        argv = [a for a in argv if a != "--stop-layout"]
        rev.SPECIMEN_OPTIONS, rev.SPECIMEN_LAYOUT = dict(STOP_OPTIONS), STOP_LAYOUT
    if argv and argv[0] == "tool":            # a tool of tip_fold_refinement_20261206 on a key of this record, written here: tool fold_end S2
        import importlib
        return importlib.import_module(argv[1]).main(*argv[2:])
    ref.main(argv)


if __name__ == "__main__":
    main(sys.argv[1:])
