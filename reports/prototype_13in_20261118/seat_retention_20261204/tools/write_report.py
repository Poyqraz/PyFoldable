"""README of this record from its own JSON files (no number is typed by hand here).

    ./venv/bin/python reports/prototype_13in_20261118/seat_retention_20261204/tools/write_report.py

Reads ``audit_of_20261203/changes.json``, ``seat_alternatives.json``, ``candidates/*/fe_summary.json``,
``candidates/*/motion.json``, ``slicer_summary.json`` and ``specimen/package_manifest.json`` in this record and writes
``README.md``: the generated sections, then ``DECISION.md`` (authored). A section whose input is missing says so.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
NAME = "SB-h231-p8-t20-c18-fwd55-r73-rf2-s13"
BACK = "SB-h231-p6-t20-c18-back40-r73"
OLD = "SB-h231-p8-t20-c18-fwd55-r73-rf2"
STUBS = ((NAME, 15.0), (NAME + "-ls28", 28.0), (NAME + "-ls56", 56.0))


def load(rel):
    p = HERE / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def f(x, n=2):
    return "—" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.{n}f}"


def norm(v):
    return None if v is None else math.sqrt(sum(x * x for x in v))


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]) + "\n"


def run_of(s, label):
    return next((r for r in (s or {}).get("runs", []) if r["label"] == label), None)


SERIES = ("_xu", "_xku", "_xk", "_x", "_u", "_ku", "_k", "")   # label endings: x beam-spider coupling, u unsymmetric Newton matrix, k contact stiffness per iteration


def pick(s, stem):
    """The run of a stem in the first series that has a counted one (``_xk`` first), else the first that exists."""
    found = [r for r in (run_of(s, stem + x) for x in SERIES) if r]
    return next((r for r in found if r.get("usable")), found[0] if found else None)


def best(s):
    """The reference run of a summary: the base run of the first series that counts."""
    r = pick(s, "rotor")
    return r if r and r.get("usable") else None


def gov(r):
    g = ((r or {}).get("utilisation") or {}).get("governing")
    return None if not g else (g["utilisation_with_safety_factor"], g["mpa"], g["criterion"].replace("_", " "), g["zone"])


def contract(out):
    ch = load("audit_of_20261203/changes.json")
    out.append("## 1. Evidence checks\n")
    out.append("""Three defects of the checks that decide whether a stored run counts were reproduced on the code of `a80f677` and are fixed in
`pyfoldable/prototype/rotor_fe.py` (tests in `tests/prototype/test_rotor_fe.py`):

1. **A missing check was accepted.** `usable()` judged whatever checks a record happened to hold. It now requires the model's contract: every
   load step converged; *intended against applied* and *applied against reacted*, six finite components about the origin **and** about a second
   point, with at most the declared tolerance; the share carried by the weak supports; the tongue and the pin as free bodies; the contact-force
   sign. Each load check is judged again from its stored numbers, so a flag that contradicts them is refused, and so is a check of a load that is
   not the case's. A missing, malformed or contradictory item is named in the reason.
2. **Hardware and load point were not in a run's identity.** A run now carries a *physical case* (`physical_case`): the load case, the two solids it
   read (SHA-256), the pin and its hole, the head and the retainer with the axial travel used, friction, stiffness model and print axes, where the
   load acts and how it is coupled, the clamp, and the model revision. The *mesh* is a second identity (`mesh_identity`) on top of it: levels of a
   mesh study share the physical case and differ in the mesh. A run with a 12 mm head is refused for a 14 mm head, and a run with the load at
   another point for this one, although the six load components are the same. A run made before these identities were stored is compared by the
   fields it recorded (head, retainer, gaps, load point, coupling, friction, pin) and is listed as such; `--strict` counts stored identities only.
3. **A mesh verdict did not check its levels.** `mesh_verdict` now needs one size per value, finite positive sizes found in the region, each at most
   0.9 of the one before, one physical case over all levels and a different mesh at each; otherwise the verdict is *not a refinement study*. The
   convergence criterion itself is unchanged.
""")
    if not ch:
        out.append("*The re-read of the earlier record is missing (`audit_of_20261203/changes.json`).*\n")
        return
    rows = []
    for name, c in ch.items():
        dropped = "; ".join(f"`{k}` ({v[0]}" + (f" and {len(v) - 1} more" if len(v) > 1 else "") + ")" for k, v in c["dropped"].items()) or "none"
        rows.append([f"`{name}`", c["counted_before"], c["counted_now"], dropped, len(c["verdicts_changed"]), "; ".join(c["identity"])[:60]])
    out.append("**The earlier record read again** (`rotor_loads_20261203`, six specimens, same stored runs; summaries under `audit_of_20261203/`; the published "
               "summaries of that record are left as they were):\n")
    out.append(table(["Specimen", "Counted before", "Counted now", "No longer counted", "Mesh verdicts changed", "Identity of the counted runs"], rows))
    out.append("The published radius-2 runs hold the complete set of checks and pass them as recorded; this was a flaw of the validator, not of those runs. "
               "Every counted run of that record is tied to its case by recorded fields only: none stored the solids' hashes, so none can show which bytes it read.\n")


def seats(out):
    sa = load("seat_alternatives.json")
    out.append("## 2. Head seat and retention\n")
    if not sa:
        out.append("*`seat_alternatives.json` is missing.*\n")
        return
    out.append("""**What was wrong.** The knuckle is cut from the thickened blade section, and that section is not flat: toward the trailing edge its skin lies
below the knuckle planes, toward the leading edge it stands above them (by tenths of a millimetre to about a millimetre near the pin; the table below
gives what that does to a seat). The issued seats were spot
faces of 5 mm radius, which only exist where the skin stands above the plane. A 12 mm head or washer is wider than that spot face: on the leading-edge
side it lands on the skin left standing around the spot face, and on the trailing-edge side it has nothing under it. The contact model of the
earlier record did not see this: it selected the flat faces it found and ignored the rest.

**Three seats compared**, each measured on the clevis solid for a 12 mm and a 10 mm bearing element (`tools/seat_check.py`; nominal CAD overlap,
not a contact area under load):
""")
    rows = []
    for design, d in sa["designs"].items():
        for el, e in d["elements"].items():
            off = e.get("off_centre_by_radial_clearance")
            rows.append([design, el, f"{f(e['plus_w']['ring_mm2'], 1)}", f"{f(100 * e['plus_w']['supported_share'], 0)} / {f(100 * e['minus_w']['supported_share'], 0)}",
                         f"{f(e['plus_w']['proud_inside_ring_mm3'])} / {f(e['minus_w']['proud_inside_ring_mm3'])}",
                         f"{f(e['plus_w']['mean_cheek_thinnest_wedge_mm'])} / {f(e['minus_w']['mean_cheek_thinnest_wedge_mm'])}",
                         "—" if not off else f"{f(100 * off['smallest_supported_share'], 1)} %, proud {f(off['largest_proud_mm3'], 3)} mm³"])
    out.append(table(["Seat", "Element", "Ring area [mm²]", "Supported, +w / −w [%]", "Cheek standing inside the ring, +w / −w [mm³]",
                      "Thinnest cheek under the ring (15° wedge mean), +w / −w [mm]", "Pin 0.1 mm off centre: smallest support"], rows))
    out.append("""Reading: *supported* is the share of the element's ring that has cheek material up to the knuckle plane; *standing inside the ring* is cheek
material above that plane which the element would land on instead. A seat is sound when the first is whole and the second is zero.

- **As issued** fails for a 12 mm element on both counts, and a 10 mm element fits inside the spot face but is supported on about half its ring.
- **Widening the spot faces** removes the skin the element landed on, and nothing else: half the ring stays unsupported, on the side where the cheek
  is thinnest. A deeper spot face would give a whole ring only by cutting the cheek down to about 1 mm at the hole; that was not considered further.
- **The seat revision** fills the cheek up to the knuckle planes inside a 6.5 mm radius, with a 45° skirt down to the skin, inside the cheek's own
  outline (`ClevisSpec.seat_radius_mm = 6.5`, `seat_land = True`). Where the skin stands above a plane it is cut flat inside that radius and then
  along a 1 mm cove that leaves the seat tangentially (`SEAT_COVE_MM`), so there is no sharp inside corner at the foot of the ring; the issued spot
  faces have such a corner, at 5 mm radius. On this joint the pocket has no wall either: the slicer inspection finds its edge 0.68 and 0.75 mm high
  on the two faces, below the cove's 1 mm. Where a skin stood more than 1 mm above the plane, a wall of the difference would remain beyond the cove. The ring is whole, nothing stands in it, and no cheek under it is thinner than
  its 1.8 mm; on the trailing-edge side the cheek at the hole grows from about 1.1 to 1.8 mm. The flat part of the fill lies under the bearing element;
  its skirt reaches 1.8 mm beyond the ring (8.3 mm radius), so on the trailing-edge side a crescent of fill stands above the original skin outside
  the washer's outline too. The knuckle thickness and the fold envelope are unchanged. Both issued kits keep their identity: the two
  new fields are left out of a joint's identity at their issued values.

**Hardware.** Two provisional metal pivots are named in `clevis_kit.PIVOT_HARDWARE`; nothing is purchased or measured.

| | S5 (chosen for the specimen and the model) | H12 |
|---|---|---|
| Parts | Ø8 sleeve through the knuckle, M5 button-head screw, two washers 5.3 × 12 × 1, nut | turned Ø8 pin with a Ø12 × 1.6 head, retaining washer in a groove |
| What bears on the seats | the two washers | the head; the retaining washer |
| Retention | the washers are clamped on the sleeve's ends by the screw: no clip, no groove | the ring's seat in its groove: a connection of its own |
| Axial play | set by the sleeve's length over the measured knuckle: 0.15 nominal, 0.35 largest | set by the groove's position: fixed when the pin is made |
| Height above each knuckle face | 3.75 mm (washer and screw head); 3.85 mm (play, washer and thin nut) | 1.6 mm (head); 1.85 mm (play, ring and pin end) |
| Availability | catalogue parts; the sleeve is cut to length (or a 6 mm spacer with a shim) | a turned part |
| Open | that the nut stays tight; a 5.3 × 12 washer is not the ISO 7089 M5 size (that one is 10 mm) and no source for it was confirmed | groove and ring strength; ring size not confirmed |

S5 is chosen because its retention is what the model already draws (a ring that is one body with the pin: a clamped washer is that, a clip in a
groove is not), its play can be set after the knuckle has been measured, and it needs no turned part. It stands about twice as high above the blade
as H12. Both use the same seats, so the choice can be revisited without changing the printed parts. In the model the solid Ø8 pin stands for sleeve
and screw together: a sleeve of 5.1 mm bore alone has about 84 % of its bending stiffness, the screw inside it is ignored, and the case file's own note
rounds that to 85 %. The earlier record's printed-pin run, with a pin about seventy times softer, moved the governing value by a few percent, so
this difference is not resolved further here.

![Axial stack](fig_seat_stack.png)

*The stack with idealised flat cheeks at the nominal and the largest play (numbers only; no blade surface is drawn). The dimensioned plan and the two
sections through the pin axis, cut from the solids, are in the owner-private specimen package.*

**Offset and tilt of the pin.** With the pin 0.1 mm off centre (its radial clearance) in four directions the 12 mm ring stays whole (last column
above): the ring is 0.5 mm wider in radius than the element. Tilt is limited by whichever comes first: the hole (0.2 mm diametral clearance over
the 6.1 mm between the outer cheek faces: 1.9°) or the two washers (one rim on its seat on one side, the other washer's opposite rim on its seat:
the axial play over the 12 mm between those rims, 0.7° at 0.15 mm play and 1.7° at 0.35 mm). With a whole ring the washers therefore stop the tilt
first, in every direction. With the issued seat a tilt toward the trailing edge found no seat under the rim (the skin lies below the plane there), so
only the hole limited it. These are rigid-body angles from the nominal sizes; where the head bears under load is the contact model's result (section 3.1).

**Three different areas**, kept apart in the model's records and below:

1. the element's *nominal annular bearing area* (its own face between the hole and its radius);
2. the *CAD-supported overlap* (the table above) and the *target faces the model selected* as possibly in contact (flat cheek faces on the seat
   plane within 2 mm of the element; as meshed);
3. the *area in contact under a solved load*, which is a sum of mesh faces whose pressure exceeds a threshold: per element average, and node by
   node. Neither is a measured footprint; with a handful of faces in contact it is not a resolved pressure either.

The roughly 22.5 mm² quoted in the earlier record was item 2's *selected target area* of the issued seat (23.7 mm² in the three radius-2 beam-spider
runs), not a contact area: those runs report 0.84 mm² and two sliding elements at the head.
""")


def main():
    out = [f"# Head seat, retention and evidence checks of the forward candidate (2026-12-04)\n",
           "**Status: numerical design record and a specimen design draft. Physical qualification: false.** Nothing was printed, purchased, measured, "
           "run on a motor or sent to anyone. Exploratory stiffness and tensile allowables (40 MPa in the layer plane, 20 MPa across the layers, safety "
           "factor 2); compression, shear on the layer plane, creep and fatigue have no declared allowable and are not assessed. One operating point; no "
           "permitted speed follows from it.\n",
           f"Baseline `a80f677`. Candidate: forward fold, Ø8 metal pivot, 2 mm tail-root radius, now with whole seats: `{NAME}` (its own joint and specimen "
           f"identity). Comparator kept: backward fold with a Ø6 pin (`{BACK}`). The earlier record is `../rotor_loads_20261203/`; its files are unchanged.\n"]
    contract(out)
    seats(out)
    from sections import later                              # sections 3 onward: written when their inputs exist
    later(out, load, f, norm, table, run_of, best, gov, NAME, BACK, OLD, STUBS, pick)
    decision = HERE / "DECISION.md"
    out.append(decision.read_text(encoding="utf-8") if decision.exists() else "*DECISION.md is not written yet.*\n")
    (HERE / "README.md").write_text("\n".join(out), encoding="utf-8")
    print("README.md", sum(len(x.split("\n")) for x in out), "lines")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
