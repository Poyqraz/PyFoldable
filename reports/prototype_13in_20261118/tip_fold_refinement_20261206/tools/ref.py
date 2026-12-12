"""The refinements of B3 in this record, built with the tools of the two records before it.

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/ref.py solids T2 [--workers 3]
    ./venv/bin/python .../ref.py specimen C1

B3 (``fold_dynamics_20261205``, joint ``97581ea68d7a``) stays as it is. Each refinement changes named fields of B3's
joint, or the blade's tip, and gets its own name, identities and private folder
(``outputs/private/tip_fold_refinement_20261206/<KEY>/``). Rotor diameter, hinge place and axis, fold direction, the
blade's chord, twist and stacking inboard of 0.98 R, the S5C pivot, the seats and the root are B3's.

T1   B3 with ``tip_loft="stations"``: the same held tip section, now a prism instead of a ringing spline (numerical correction)
T2   T1 on a blade that follows the source table to the tip radius with a 4 mm chord floor (printable tip finish)
F90, F95, F100, F105
     B3 with a folded-position stop at that angle: a bounded bite of the outer blade's shoulder corner, a pad, a facet
C1   the selected combination: T2's tip and the stop at ``SELECTED_STOP_DEG``
"""
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "fold_dynamics_20261205" / "tools"))
import rev  # noqa: E402
from rev import alt  # noqa: E402
from pyfoldable.prototype import source_blade as sb  # noqa: E402

PRIVATE = alt.REPO / "outputs/private/tip_fold_refinement_20261206"
B3 = rev.REVISIONS["B3"]
TIP_CHORD_MM = 4.0                         # chord floor of the tip finish: ten extrusion widths long, at the print rule's 1.2 mm thickness
SELECTED_STOP_DEG = 100.0
STOPS = (90.0, 95.0, 100.0, 105.0)
REVISIONS = {
    "T1": {"suffix": "-tls", "changes": {"tip_loft": "stations"}, "tip_chord_mm": None,
           "what": "B3 with the outer loft ending on the planform's last station and the held tip section continued as a prism: the numerical correction"},
    "T2": {"suffix": "-tip4", "changes": {"tip_loft": "stations"}, "tip_chord_mm": TIP_CHORD_MM,
           "what": "B3 on a blade that follows the source table from 0.98 R to the tip radius with a 4 mm chord floor: the printable tip finish"},
    **{f"F{deg:g}": {"suffix": f"-fs{deg:g}", "changes": {"fold_stop_deg": deg}, "tip_chord_mm": None,
                     "what": f"B3 with a folded-position stop at {deg:g} deg: a bounded bite of the outer blade's fold-side shoulder corner, a pad and a facet"}
       for deg in STOPS},
    "C1": {"suffix": f"-tip4-fs{SELECTED_STOP_DEG:g}", "changes": {"tip_loft": "stations", "fold_stop_deg": SELECTED_STOP_DEG}, "tip_chord_mm": TIP_CHORD_MM,
           "what": f"the selected combination: the source-table tip with a 4 mm chord floor and the folded-position stop at {SELECTED_STOP_DEG:g} deg"},
}


def tip_design(d, chord_mm: float):
    """B3's blade with the table's own tip: the same source, size, print rule and hub, the stations run to the tip radius."""
    geo, first, second = alt.cd.cm.source()
    rule = replace(alt.cd.cm.RULE, min_chord_mm=chord_mm)
    return sb.design(geo, first, second, diameter_mm=d.planform.diameter_mm, printable=rule, outer_fraction=1.0, name=f"{d.name}-tip{chord_mm:g}",
                     **{"hub_radius_mm": d.hub_radius_mm, "hub_height_mm": d.hub_height_mm})


def context(key: str) -> dict:
    """``alt.context`` for a key of any of the three records: the earlier ones keep their folders."""
    if key not in REVISIONS:
        return _context(key)
    c = alt.cd.setup(alt.BASE)
    a = REVISIONS[key]
    d = c["d"] if a["tip_chord_mm"] is None else tip_design(c["d"], a["tip_chord_mm"])
    spec = replace(c["spec"], name=c["spec"].name + "-rf2-s13" + B3["suffix"] + a["suffix"], **{**alt.SEAT, **B3["changes"], **a["changes"]})
    priv = c["priv"].parent / spec.name
    (priv / "public_draft").mkdir(parents=True, exist_ok=True)
    return {**c, "key": key, "d": d, "spec": spec, "priv": priv, "pub": priv / "public_draft", "base_priv": c["priv"], "out": PRIVATE / key}


_context = alt.context                                             # rev's: B1 to B5, and through it A1 and R0
alt.context = context
alt.ALTERNATIVES = {**alt.ALTERNATIVES, **REVISIONS}


ENVELOPE_ANGLES = (0.0, 60.0, 80.0, 87.0, 90.0, 95.0, 100.0, 105.0, 110.0, 120.0)


def run(argv):
    """A tool of the record before this one on a key of this record, written here: ``ref.py run envelope C1``, ``run hub C1``."""
    import importlib.util
    source = importlib.util.spec_from_file_location(argv[0], Path(rev.__file__).parent / f"{argv[0]}.py")       # by path: older records have tools of the same names
    tool = importlib.util.module_from_spec(source)
    source.loader.exec_module(tool)
    rev.context, tool.HERE = context, HERE
    if hasattr(tool, "PRIVATE"):
        tool.PRIVATE = PRIVATE
    if argv[0] == "envelope":
        tool.ANGLES = ENVELOPE_ANGLES
    (tool.check if argv[2:] == ["check"] else tool.main)(argv[1])


def played(argv):
    """``played.py`` of the record before this one for a key of this record: its joint, its blade, this folder."""
    import importlib.util
    from pyfoldable.prototype import clevis_kit
    a = REVISIONS[argv[0]]
    source = importlib.util.spec_from_file_location("seat_motion", HERE.parent / "seat_retention_20261204/tools/motion.py")
    m = importlib.util.module_from_spec(source)
    sys.modules["seat_motion"] = m          # its worker jobs are pickled by module name
    source.loader.exec_module(m)
    m.CHANGES, m.SUFFIX, m.PIVOT, m.HERE = {**alt.SEAT, **B3["changes"], **a["changes"]}, "-rf2-s13" + B3["suffix"] + a["suffix"], "S5C", HERE
    m.HW = clevis_kit.PIVOT_HARDWARE[m.PIVOT]
    m.PLAY, m.PIN_MM = m.HW["sleeve"]["length_over_knuckle_mm"], m.HW["sleeve"]["outer_diameter_mm"]
    if a["tip_chord_mm"] is not None:
        setup = m.setup
        m.setup = lambda args: (lambda c: {**c, "d": tip_design(c["d"], a["tip_chord_mm"])})(setup(args))
    if PLAYED_HOOK is not None:              # a later record's own sampling (it sets this before calling ``main``)
        PLAYED_HOOK(m)
    m.main(argv[1:])


PLAYED_HOOK = None


def main(argv):
    if argv and argv[0] in ("run", "played"):
        return {"run": run, "played": played}[argv[0]](argv[1:])
    import design
    design.HERE, design.PRIVATE = HERE, PRIVATE
    if argv and argv[0] == "specimen" and any(k in REVISIONS for k in argv[1:]):
        sys.path.insert(0, str(HERE.parent / "real_profile_20261202" / "tools"))
        import specimen
        specimen.OPTIONS, specimen.LAYOUT = dict(rev.SPECIMEN_OPTIONS), rev.SPECIMEN_LAYOUT
    design.main(argv)


if __name__ == "__main__":
    main(sys.argv[1:])
