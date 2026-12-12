"""The 13-inch (330.2 mm deployed diameter) full-rotor derivative of S95R: new aerodynamic stations, the joint sized on its own.

    ./venv/bin/python reports/prototype_13in_20261118/full_rotor_13in_20261209/tools/r13.py probe A70 A60 A55
    ./venv/bin/python .../r13.py solids A70 [--workers 8]       full blades, mass, loads, fold sweep, reach, short joint (private)
    ./venv/bin/python .../r13.py tool fold_end A70              the three fold-end angles by bisection (public fold_end_<KEY>.json)
    ./venv/bin/python .../r13.py screen A70 A60                 family_study's solid-free hand screen at the exploratory speeds
    ./venv/bin/python .../r13.py played R13 --workers 10        the played-motion pose set of the selected key
    ./venv/bin/python .../r13.py hub R13                        the S95R root and split hub with only the dimensional interface changed
    ./venv/bin/python .../r13.py export R13                     full printed parts as STEP and closed STL, manifest (private)

Nothing of S95R's meshes is scaled. Family "A" of ``rotor_family`` places the printable source blade's stations at the 330.2 mm
diameter (``common.parent``); ``family_study.joint`` sizes the joint's in-plane dimensions with the local chord at the hinge,
the stack is ``STACK`` (absolute, first-party), the pivot is ``clevis_kit`` "S3C". S95R's lineage changes are carried over:
the values that are geometry of the 660.4 mm rotor (envelope zones, the face land beyond the washer, the tail's root fillet) are
scaled with the ratio of the local chords at the hinge (this blade's against S95R's), computed here and never published; the
manufacturing values (gaps, stop clearance and facet, the tip's chord floor, fills, the bite's root radius) are absolute.

Keys: A70, A60, A55 (hinge at that r/R; A55 only if both others fail) and the selected design R13. Private outputs:
``outputs/private/full_rotor_13in_20261209/<KEY>/``. Speeds here are exploratory, not an operating point; centrifugal loads only.
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
P13 = HERE.parent
sys.path.insert(0, str(P13 / "joint_continuity_20261208" / "tools"))
import jc  # noqa: E402  (patches ref/alt/rev for its own keys; this module patches them again for its keys)
from jc import alt, ref, rev  # noqa: E402

from pyfoldable.prototype import clevis, clevis_kit  # noqa: E402

PRIVATE = alt.REPO / "outputs/private/full_rotor_13in_20261209"
STACK = "p45-t16-c12"
alt.cd.fs.STACKS[STACK] = (4.5, 1.6, 1.2)          # pin, tongue, cheek [mm]: three and four extrusion widths of a 0.4 mm nozzle
PIVOT = "S3C"
SPEEDS_RPM = (3000.0, 4500.0, 6000.0)              # exploratory: no motor, thrust or operating point is known
S95R = jc.REVISIONS["S95R"]["changes"]
REFERENCE = ["B", "0.70", "p8-t20-c18", "fwd55-r73"]   # S95R's base: its chord at the hinge is the scale of the 660-specific geometry
LINEAGE = {"tip_loft": "stations", "fold_stop_deg": S95R["fold_stop_deg"], "tongue_fill_flush": True, "blend": "envelope", "seat_land": True}
KEYS = {
    "A70": {"fraction": "0.70", "variant": "fwd55-r73", "root_mm": 0.8, "cheek_fill_mm": 0.8, "tongue_fill_mm": 0.8,
            "what": "hinge at 0.70 R, the geometrically similar station of S95R: the reference"},
    "A60": {"fraction": "0.60", "variant": "fwd55-r73", "root_mm": 0.8, "cheek_fill_mm": 0.8, "tongue_fill_mm": 0.8,
            "what": "hinge at 0.60 R: a wider and thicker section for the same knuckle"},
    "A55": {"fraction": "0.55", "variant": "fwd55-r73", "root_mm": 0.8, "cheek_fill_mm": 0.8, "tongue_fill_mm": 0.8,
            "what": "hinge at 0.55 R: only if A70 and A60 both fail"},
}
# The selected design: A60's joint and blade under its own name. Its station planes end at 165.1 mm, and the tip section's chord lies
# off the span axis, so the tip reaches beyond 165.1 mm: the printed outer blade is trimmed to the 165.1 mm circle about
# the rotor axis at export (``parts.export``). Placing the stations at the radius that brings the tip to 165.1 (``swept_setup``) was
# tried first: its outer body comes back invalid from the kernel on the full blade (valid on the short joint and with the grid tip).
KEYS["R13"] = {**KEYS["A60"], "trim_tip_mm": 165.1,
               "what": "the selected design: A60's joint and blade, the outer blade's tip trimmed to the 165.1 mm circle for the print"}
SELECTION = {
    "selected": "R13 (A60's joint and blade under its own name and identity)",
    "why": ["both A70 and A60 build as valid single solids with the tab, the tail, both fills, the pad and the facet present, fold to the designed "
            "stop at 95 deg on the full blades and the short joint, and meet the stop before any incidental contact",
            "A70's thickened section exceeds the family screen's 25 % thickness ratio (the section polars are not attached-flow data there) and its "
            "knuckle stands higher over its own section than A60's (thickness order: A60 first): the deployed surface governs this print",
            "A60 carries more load per speed (lighter outer blade at A70): its exploratory hand rows reach 1 near 5500 rpm against A70's 0.76 at 6000 "
            "rpm; both are centrifugal-only exploratory numbers, not an operating limit, and the print is unpowered"],
    "not_built": "A55: only if A70 and A60 both failed (neither did)",
    "tip": "the stations end at 165.1 mm and the tip's chord lies off the span axis, so the built tip reaches beyond 165.1 mm; R13's printed outer "
           "blade is trimmed to the 165.1 mm circle (print manifest). Stations placed so that the tip ends at 165.1 mm gave an invalid outer body",
}
_ref_chord = {}
CHORD_SCALED_CHANGES = ("zone_in_mm", "zone_out_mm", "tail_root_fillet_mm", "face_land_mm")


def chord_ratio(d, spec) -> float:
    """This blade's chord at its hinge over S95R's at its hinge (S95R's parent is built here, not read from a stored number)."""
    if not _ref_chord:
        c = alt.cd.setup(REFERENCE)
        _ref_chord["mm"] = c["d"].section(c["spec"].hinge_radius_mm)[0]
    return d.section(spec.hinge_radius_mm)[0] / _ref_chord["mm"]


def changes(key: str, d, spec) -> dict:
    a, k = KEYS[key], chord_ratio(d, spec)
    s3c, s5c = clevis_kit.PIVOT_HARDWARE[PIVOT], clevis_kit.PIVOT_HARDWARE["S5C"]
    land_past_washer = rev.CATALOGUE["face_land_mm"] - 0.5 * s5c["washer"]["outer_diameter_mm"]
    return {**LINEAGE,
            "zone_in_mm": rev.CATALOGUE["zone_in_mm"] * k, "zone_out_mm": rev.CATALOGUE["zone_out_mm"] * k,
            "tail_root_fillet_mm": alt.SEAT["tail_root_fillet_mm"] * k,
            "seat_radius_mm": s3c["seat_radius_mm"],
            "face_land_mm": 0.5 * s3c["washer"]["outer_diameter_mm"] + land_past_washer * k,
            "fold_stop_root_mm": a["root_mm"], "cheek_fill_mm": a["cheek_fill_mm"], "tongue_fill_mm": a["tongue_fill_mm"]}


def suffix(key: str) -> str:
    a = KEYS[key]
    tag = lambda x: f"{round(10 * x):d}"            # noqa: E731
    return f"-r13{'sel' if key == 'R13' else ''}-s3c-tip4-fs95-rt{tag(a['root_mm'])}-cf{tag(a['cheek_fill_mm'])}-tf{tag(a['tongue_fill_mm'])}-fl"


def base(key: str) -> list:
    return ["A", KEYS[key]["fraction"], STACK, KEYS[key]["variant"]]


def farthest_mm(d) -> float:
    """The tip's farthest point from the rotor axis, read on the design's own sections over its last 3 mm (the loft ends on them)."""
    import numpy as np
    from pyfoldable.prototype import cad
    R = d.planform.tip_radius_mm
    return max(float(np.hypot(p[:, 0], p[:, 1]).max()) for p in (cad.section_points(d, float(r)) for r in np.linspace(R - 3.0, R, 13)))


_swept = {}


def swept_setup(key: str) -> dict:
    """``candidate.setup`` with the stations placed so that the deployed rotor measures the target across its tips: the station
    planes stand at a radius R' whose tip section's farthest point lies at the target radius (the tip section is offset along the
    chord, so a section at R reaches beyond R). R' is found by the secant rule on the design's own sections; it is source-derived,
    so it is not printed or published, and the parent's name does not carry it."""
    c = alt.cd.setup(base(key))
    target, rf = c["dims"].tip_radius_mm, alt.cd.rf
    if key not in _swept:
        def miss(R):
            dims = rf.RotorDimensions("A", R, float(KEYS[key]["fraction"]) * R, c["dims"].hub_radius_mm, "shaft")
            return farthest_mm(ref.tip_design(alt.cd.cm.parent(dims), ref.TIP_CHORD_MM)) - target
        r0, r1 = target, target * target / (target + miss(target))
        m0, m1 = miss(r0), miss(r1)
        for _ in range(8):
            if abs(m1) < 1e-6:
                break
            r0, r1, m0 = r1, r1 - m1 * (r1 - r0) / (m1 - m0), m1
            m1 = miss(r1)
        if abs(m1) > 1e-4:
            raise SystemExit(f"{key}: the swept tip radius did not converge on the target ({m1:.2e} mm off)")
        _swept[key] = r1
    R = _swept[key]
    dims = rf.RotorDimensions("A", R, float(KEYS[key]["fraction"]) * R, c["dims"].hub_radius_mm, "shaft")
    d = replace(alt.cd.cm.parent(dims), name=f"src-A-swept{2 * target:.1f}-print")
    return {**c, "dims": dims, "d": d, "spec": alt.cd.fs.joint(c["ct4"], d, dims, STACK, KEYS[key]["variant"])}


def context(key: str) -> dict:
    if key not in KEYS:
        return _context(key)
    c = swept_setup(key) if KEYS[key].get("swept_tip") else alt.cd.setup(base(key))
    d = ref.tip_design(c["d"], ref.TIP_CHORD_MM)
    spec = replace(c["spec"], name=c["spec"].name + suffix(key), **changes(key, c["d"], c["spec"]))
    out = PRIVATE / key
    (out / "public_draft").mkdir(parents=True, exist_ok=True)
    return {**c, "key": key, "d": d, "spec": spec, "priv": out, "pub": out / "public_draft", "base_priv": out, "out": out}


def base_record(c: dict) -> dict:
    """In place of a stored candidate: the exploratory speeds with no aerodynamic load (a zero resultant: centrifugal only)."""
    if c.get("key") not in KEYS:
        return _base_record(c)
    zero = {"force_n": [0.0, 0.0, 0.0], "moment_about_point_nmm": [0.0, 0.0, 0.0]}
    return {"loads": {f"{rpm:.0f} rpm, exploratory": {"rpm": rpm, "aero_resultant": zero} for rpm in SPEEDS_RPM}}


_context, _base_record = ref.context, alt.base_record
ref.context = alt.context = rev.context = context
alt.base_record = base_record
alt.ALTERNATIVES = {**alt.ALTERNATIVES, **KEYS}
ref.REVISIONS = {**ref.REVISIONS, **{k: {"suffix": suffix(k), "changes": {}, "tip_chord_mm": ref.TIP_CHORD_MM, "what": v["what"]} for k, v in KEYS.items()}}
alt.cd.cm.HERE = PRIVATE / "_candidates"            # cd.setup's public folder: kept out of the earlier record's tree


def probe(keys):
    """Spec, validation and the plan's angles of each key, without solids (private print)."""
    for key in keys:
        c = context(key)
        d, spec = c["d"], c["spec"]
        fr = clevis.frame(d, spec)
        print(key, spec.name, "\n  errors:", clevis.validate(d, spec), "\n  identity:", clevis.identity(d, spec))
        print("  chord ratio to S95R:", round(chord_ratio(c["d"], c["spec"]), 4), "| chord, section t at hinge:",
              round(d.section(spec.hinge_radius_mm)[0], 3), round(clevis.surface_report(d, spec).get("thickness_at_pin_mm", float("nan")), 3))
        print("  fold edge distance:", round(clevis.fold_edge_distance(fr, spec), 3), "tab", round(spec.tab_radius_mm, 3), "plan", clevis.fold_plan(d, spec))
        print("  spec:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in spec.__dict__.items()})
        print("  surface:", clevis.surface_report(d, spec))


def screen(keys):
    """``family_study.screen`` (solid-free hand rows, centrifugal only) at each exploratory speed: the earlier 13-inch criterion."""
    out = {}
    for key in keys:
        c = context(key)
        rows = {}
        for rpm in SPEEDS_RPM:
            r = alt.cd.fs.screen(c["d"], c["spec"], c["dims"], rpm)
            rows[f"{rpm:.0f}"] = r
            print(key, rpm, {k: r.get(k) for k in ("couple_pin_path_utilisation", "couple_face_path_utilisation", "max_utilisation_metal_pin",
                                                   "governing_metal_pin", "seating_ratio", "cf_force_n", "travel_deg")}, r.get("reasons"), flush=True)
        out[key] = rows
        (PRIVATE / key).mkdir(parents=True, exist_ok=True)
        (PRIVATE / key / "screen_full.json").write_text(json.dumps(rows, indent=1, default=float), encoding="utf-8")


def solids(keys, workers):
    import design
    alt.PIVOT = PIVOT
    for key in keys:
        design.stage_solids(key, workers)
        path = PRIVATE / key / "alternative_full.json"
        res = json.loads(path.read_text(encoding="utf-8"))
        for entry in res["loads"].values():
            entry["aero"] = "not included: centrifugal only, at an exploratory speed (no motor, thrust or operating point is known)"
        res.pop("seat_support", None)                 # 12 and 10 mm washers of the 660 rotor: S3C's washer is read by the played run's hardware stage
        c = context(key)
        res["chord_ratio_to_s95r"] = chord_ratio(c["d"], c["spec"])
        surf = res["surface"]
        res["knuckle_over_section_at_the_pin"] = surf["thickness_at_pin_mm"] / surf["reference_thickness_at_pin_mm"]   # private: gives the section back
        path.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


def played(argv):
    """``seat_retention_20261204/tools/motion.py`` on a key of this record with S3C and this record's denser angle list."""
    import importlib.util
    import time  # noqa: F401
    key = argv[0]
    source = importlib.util.spec_from_file_location("seat_motion", P13 / "seat_retention_20261204/tools/motion.py")
    m = importlib.util.module_from_spec(source)
    sys.modules["seat_motion"] = m                      # its worker jobs are pickled by module name
    source.loader.exec_module(m)
    c0 = context(key)
    m.HERE, m.PIVOT, m.BASE, m.SUFFIX = HERE, PIVOT, base(key), suffix(key)
    # motion.py publishes CHANGES (its setup is replaced below): the chord-scaled values are named, not given
    m.CHANGES = {**{k: v for k, v in changes(key, c0["d"], c0["spec"]).items() if k not in CHORD_SCALED_CHANGES},
                 "chord_scaled": f"{', '.join(CHORD_SCALED_CHANGES)}: S95R's scaled with the ratio of the chords at the hinge (owner-private)"}
    m.HW = clevis_kit.PIVOT_HARDWARE[PIVOT]
    m.PLAY, m.PIN_MM = m.HW["sleeve"]["length_over_knuckle_mm"], m.HW["sleeve"]["outer_diameter_mm"]
    m.POSITIONS = {"head washer on its seat, nominal play": (m.PLAY["nominal"], 0.0),
                   "nut washer on its seat, nominal play": (m.PLAY["nominal"], -m.PLAY["nominal"]),
                   "nut washer on its seat, largest play": (m.PLAY["largest"], -m.PLAY["largest"])}

    def setup(args):
        arg = lambda flag, default: next((args[i + 1] for i, a in enumerate(args) if a == flag), default)      # noqa: E731
        pub = HERE / "candidates" / c0["spec"].name
        pub.mkdir(parents=True, exist_ok=True)
        return {"d": c0["d"], "spec": c0["spec"], "priv": c0["out"], "pub": pub, "workers": int(arg("--workers", 3)),
                "minutes": float(arg("--minutes", 0)) or None, "stages": [a for a in args if a in m.STAGES] or list(m.STAGES)}
    m.setup = setup
    jc.dense_angles(m)
    m.main(argv[1:])


def features(keys):
    """What of the joint's features is left on the built full blades (private ``features.json``): the tab's ring inboard of the split
    and the stop tail as shares of their drawn volumes, the fills as the volume each adds (a build without fills beside it), the tongue
    fill's arms, the bite's removed volumes (pad and facet), and the build's own meta."""
    b3d = clevis.cad._b3d()
    for key in keys:
        c = context(key)
        d, s = c["d"], c["spec"]
        j = clevis.build(d, s)
        bare = clevis.build(d, replace(s, name=s.name + "-nofill", cheek_fill_mm=0.0, tongue_fill_mm=0.0, tongue_fill_flush=False))
        disc, box, sector = clevis._local(b3d)
        g = lambda shape: clevis._w(shape).Moved(j["meta"]["location"].wrapped)      # noqa: E731
        tt, dl = s.tongue_mm, s.tail_half_angle_deg
        ring = clevis._bool("-", disc(s.tab_radius_mm, -0.5 * tt, 0.5 * tt), disc(0.5 * s.hole_diameter_mm, -clevis.BIG, clevis.BIG))
        ring_in = clevis._bool("&", ring, box(-clevis.BIG, clevis.BIG, -clevis.BIG, -0.5 * s.face_gap_mm, -clevis.BIG, clevis.BIG))
        tail = sector(s.lap_radius_mm + 0.25 * s.tail_reach_mm, s.lap_radius_mm + s.tail_reach_mm, 270.0 - dl, 270.0 + dl, -0.5 * tt, 0.5 * tt)
        share = lambda body, zone: clevis.volume(clevis._bool("&", body, g(zone))) / clevis.volume(zone)      # noqa: E731
        m = j["meta"]
        out = {"key": key, "design": s.name, "tab_ring_inboard_share": share(j["outer"], ring_in), "stop_tail_share": share(j["outer"], tail),
               "tab_cut_to": m["tab_cut_to"], "tongue_fill_arms": (m["fill"] or {}).get("tongue_arms"),
               "cheek_fill_adds_mm3": clevis.volume(j["inner"]) - clevis.volume(bare["inner"]), "tongue_fill_adds_mm3": clevis.volume(j["outer"]) - clevis.volume(bare["outer"]),
               "fold_stop": m["fold_stop"], "tongue_neck_mm2": m["tongue_neck_mm2"], "cheek_net_mm2": m["cheek_net_mm2"], "cheek_root_wt_mm": m["cheek_root_wt_mm"],
               "tail_root_width_mm": m["tail_root_width_mm"], "stop_face_mm2": m["stop_face_mm2"], "design_travel_deg": m["design_travel_deg"],
               "outer_solids": len(j["outer"].solids()), "inner_solids": len(j["inner"].solids())}
        (PRIVATE / key).mkdir(parents=True, exist_ok=True)
        (PRIVATE / key / "features.json").write_text(json.dumps(out, indent=1, default=lambda o: str(o) if not isinstance(o, float) else o), encoding="utf-8")
        print(key, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items() if k != "fold_stop"},
              {k: (round(v, 3) if isinstance(v, float) else v) for k, v in (m["fold_stop"] or {}).items() if k in ("removed_outer_mm3", "removed_inner_mm3", "bite_arc_deg", "reach_mm")},
              flush=True)


def table(keys):
    """``candidates.json`` here: what the solids, the fold-end bisection and the screen of each key say, as angles, ratios, masses,
    counts and verdicts. Chord-scaled lengths, part extents, places in the joint and the knuckle-to-section ratio stay private."""
    r = lambda x, n=3: None if x is None else round(float(x), n)        # noqa: E731
    rows = []
    for key in keys:
        c = context(key)
        d, spec = c["d"], c["spec"]
        row = {"key": key, "what": KEYS[key]["what"], "design": spec.name, "joint_sha256": clevis.identity(d, spec), "parent_design_sha256": d.identity,
               "hinge_r_over_R": float(KEYS[key]["fraction"]), "fold": "forward" if spec.fold > 0 else "backward", "stack_pin_tongue_cheek_mm": list(alt.cd.fs.STACKS[STACK]),
               "knuckle_mm": spec.thickness_mm, "pivot": PIVOT, "fills_mm": {"cheek": spec.cheek_fill_mm, "tongue": spec.tongue_fill_mm, "tongue_flush": spec.tongue_fill_flush},
               "fold_stop_deg": spec.fold_stop_deg, "fold_stop_root_mm": spec.fold_stop_root_mm, "tip_chord_floor_mm": ref.TIP_CHORD_MM}
        path = PRIVATE / key / "alternative_full.json"
        if path.is_file():
            res = json.loads(path.read_text(encoding="utf-8"))
            m = res["mass"]
            row["solids"] = {"built": True, "checks_passed_in_the_build": ["tongue tab inboard of the split (at least half its ring)", "stop tail beyond the lap radius",
                                                                         "a section between the pin and the shoulder", "both cheeks at the pin",
                                                                         "every fill piece joined to the tongue", "the bite removes material and stays a bounded corner"],
                             "loft_skin_check_largest_mm": r(res["surface_check"]["largest_mm"]),
                             "nominal_fold_full_blades": {k: res["nominal_fold"].get(k) for k in ("clear_to_deg", "first_contact_deg", "failed_poses_deg", "stop_engages")},
                             "short_joint": {k: res["short_joint_sweep"].get(k) for k in ("clear_to_deg", "first_contact_deg", "failed_poses_deg")},
                             "rotor_reach_flags": {k: v.get("out_of_reach") for k, v in res["rotor_reach"].get("bodies", {}).items()},
                             "mass_g": {k: r(m[k], 2) for k in ("inner_g", "outer_g", "pivot_total_g", "blade_half_g", "rotor_g")},
                             "mass_note": "placeholder hub cylinder in rotor_g here; the fitted hub and the root are in hub_<KEY>.json and the print manifest",
                             "loads_centrifugal_only": {name: {"rpm": e["rpm"], "cf_force_n": r(e["cf_force_n"], 2), "pin_force_inplane_n": r(e["pin_force_inplane_n"], 2),
                                                               "seated": e["seated"], "stop_force_n": r(e["stop_force_n"], 2),
                                                               "largest_hand_utilisation": r(max((h["utilisation_with_safety_factor"] for h in e["hand_rows"]), default=None)),
                                                               "governing_hand_row": max(e["hand_rows"], key=lambda h: h["utilisation_with_safety_factor"])["key"] if e["hand_rows"] else None}
                                                        for name, e in res["loads"].items()}}
        else:
            row["solids"] = {"built": False}
        fe = HERE / f"fold_end_{key}.json"
        if fe.is_file():
            f = json.loads(fe.read_text(encoding="utf-8"))
            st = f.get("deliberate_stop", {})
            row["fold_end"] = {"designed_deg": st.get("designed_deg"), "last_clear_deg": r(st.get("last_clear_deg"), 4), "first_contact_deg": r(st.get("first_contact_deg"), 4),
                               "contact_pieces_just_past": (st.get("contact_just_past_the_stop") or {}).get("pieces"),
                               "incidental_contact_later_than_the_stop": f.get("incidental_contact", {}).get("later_than_the_stop"),
                               "stop_before_the_clearance_limit": f.get("stop_before_the_clearance_limit"), "kernel_failures_deg": f.get("kernel_failures_deg"),
                               "record": fe.name}
        ft = PRIVATE / key / "features.json"
        if ft.is_file():
            f = json.loads(ft.read_text(encoding="utf-8"))
            fs_ = f.get("fold_stop") or {}
            row["features_on_the_full_blades"] = {"tab_ring_inboard_share": r(f["tab_ring_inboard_share"]), "stop_tail_share": r(f["stop_tail_share"]),
                                                  "tab_cut_to": f["tab_cut_to"], "tongue_fill_arms": f["tongue_fill_arms"],
                                                  "cheek_fill_adds_material": f["cheek_fill_adds_mm3"] > 0.0, "tongue_fill_adds_material": f["tongue_fill_adds_mm3"] > 0.0,
                                                  "bite_removes_material": fs_.get("removed_outer_mm3", 0.0) > 0.0, "facet_cut": fs_.get("removed_inner_mm3", 0.0) > 0.0,
                                                  "bite_arc_deg": r(fs_.get("bite_arc_deg"), 2), "outer_and_inner_single_solids": f["outer_solids"] == f["inner_solids"] == 1}
            surf = json.loads(path.read_text(encoding="utf-8"))["surface"] if path.is_file() else {}
            row["thickened_section_within_the_screens_25_percent"] = None if not surf else surf["max_thickness_ratio"] <= alt.cd.fs.THICKNESS_LIMIT
        sc = PRIVATE / key / "screen_full.json"
        if sc.is_file():
            s = json.loads(sc.read_text(encoding="utf-8"))
            row["hand_screen_centrifugal_only"] = {rpm: {"couple_pin_path": r(v.get("couple_pin_path_utilisation")), "couple_face_path": r(v.get("couple_face_path_utilisation")),
                                                         "seating_over_friction_lever": r(v.get("seating_ratio"), 2), "reasons": v.get("reasons")} for rpm, v in s.items()}
        rows.append(row)
    doc = {"schema": "pyfoldable.prototype.full_rotor_13in/1", "physical_qualification": False, "diameter_mm": 330.2,
           "speeds": "exploratory: " + ", ".join(f"{x:.0f}" for x in SPEEDS_RPM) + " rpm, centrifugal only; no motor, thrust or operating point is known",
           "candidates": rows, "selection": SELECTION,
           "withheld": "chord-scaled joint lengths, part extents, places in the joint, the knuckle-to-section thickness ratio and the thickened section's ratios: "
                       "beside the published knuckle they give the source blade's chord and thickness back (owner-private records)"}
    (HERE / "candidates.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8", newline="\n")
    print("written", HERE / "candidates.json")


def main(argv):
    ref.HERE, ref.PRIVATE, ref.PLAYED_HOOK = HERE, PRIVATE, jc.dense_angles
    if argv[0] in ("table", "features"):
        return {"table": table, "features": features}[argv[0]]([a for a in argv[1:] if a in KEYS])
    workers = int(next((argv[i + 1] for i, a in enumerate(argv) if a == "--workers"), 3))
    keys = [a for a in argv[1:] if a in KEYS]
    if argv[0] == "probe":
        return probe(keys)
    if argv[0] == "screen":
        return screen(keys)
    if argv[0] == "solids":
        return solids(keys, workers)
    if argv[0] == "played":
        return played(argv[1:])
    if argv[0] == "tool":                               # a tool of tip_fold_refinement_20261206 on a key of this record, written here
        import importlib
        return importlib.import_module(argv[1]).main(*argv[2:])
    if argv[0] in ("hub", "export", "publish"):
        sys.path.insert(0, str(HERE / "tools"))
        import parts
        return getattr(parts, argv[0])(keys[0])
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
