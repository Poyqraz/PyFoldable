"""The revised joint with its provisional metal pivot through the fold: nominal fold, hardware, access, played motion.

    ./venv/bin/python reports/prototype_13in_20261118/seat_retention_20261204/tools/motion.py [stage ...] [--workers N] [--minutes M]

Run from the repository root. Joint: the forward candidate with the tail-root fillet of 2 mm and the whole seats of
6.5 mm radius (``rotor_loads_20261203/tools/variant.py --fillet=2 --seat=6.5``), pivot S5
(``clevis_kit.PIVOT_HARDWARE``). The solids are built here from the source-derived blade: nothing is read from the base
candidate's stored sweep, play or reach, which belong to the sharp-root joint with the earlier seats.

Stages (default: all, in this order; each stores into the private record and the later ones read it):
  nominal   full blades, hub to tip, at 1 deg against the blade's own inner body; the reach test against the rest of
            the rotor; the short joint's own sweep (short-specimen travel, not the rotor's)
  hardware  the S5 solids against the folding body, the stack at three positions in its axial play
  access    the screw's and the nut's approach along the pin axis, open and folded
  played    81 combined poses (``clevis_motion.combined_poses`` with the sleeve's float), each sampled angle on its
            own (``clevis_motion.account``). ``--minutes M``: stop the stage after M minutes; the poses not finished
            are listed as missing, and a later run of this stage solves only those
  export    the public record

Records: ``outputs/private/source/candidates/<name>/motion_full.json`` (complete) and ``candidates/<name>/motion.json``
here (angles, counts, contact names, rounded clearances and volumes). Rigid nominal solids at sampled states: not a
proof over a continuous range and no measured part. Physical qualification is false.
"""
import hashlib
import json
import math
import sys
import time
from dataclasses import replace
from multiprocessing import Pool, TimeoutError as PoolTimeout
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "reports/prototype_13in_20261118/real_profile_20261202/tools"))
import candidate as cd  # noqa: E402
from pyfoldable.prototype import cad, clevis, clevis_kit, clevis_motion as motion  # noqa: E402

BASE = ["B", "0.70", "p8-t20-c18", "fwd55-r73"]
CHANGES = {"tail_root_fillet_mm": 2.0, "seat_radius_mm": 6.5, "seat_land": True}
SUFFIX = "-rf2-s13"                                      # ``variant.py``'s name for these two changes
PIVOT = "S5"
HW = clevis_kit.PIVOT_HARDWARE[PIVOT]
PLAY = HW["sleeve"]["length_over_knuckle_mm"]
PIN_MM = HW["sleeve"]["outer_diameter_mm"]
# (axial play of the stack, shift of the stack): ``pivot_solids`` draws shift 0 with the head washer on its seat and
# moves the stack along +w, into the cheek, for a positive shift: the stack's play is the range -play .. 0
POSITIONS = {"head washer on its seat, nominal play": (PLAY["nominal"], 0.0),
             "nut washer on its seat, nominal play": (PLAY["nominal"], -PLAY["nominal"]),
             "nut washer on its seat, largest play": (PLAY["largest"], -PLAY["largest"])}
STAGES = ("nominal", "hardware", "access", "played", "export")
ACCESS_MM = 30.0                                         # free length asked for beyond the screw head and the nut
ACCESS_OFF_MM = 0.02                                     # the access cylinders start this far off the knuckle planes (no coincident faces)
G = cd.G                                                 # solids shared with forked workers
LIMITS = ["rigid bodies: no deflection of the cheeks, the tongue or the pivot under load or in the hand",
          "nominal geometry of the design model: no print tolerance, no measured hole, sleeve, washer or knuckle thickness",
          "sampled states: the listed angles, poses and stack positions; a clear sample is not a proof over a continuous range of angle or play",
          "the pivot is drawn as plain cylinders (sleeve, washers, screw head) and the hexagon nut as its circumscribed cylinder; no thread, no chamfer, "
          "no washer bore; the sizes are provisional, nothing is purchased",
          "played poses are solved on the short joint (stubs of 12 and 15 mm); the full blades are covered by the nominal fold and by the reach test",
          "the opposite blade is assumed to carry the same joint; both blades folded is covered by the reach test, not by a solid sweep",
          "no physical qualification: nothing here is a measured fit, a fold test or a retention test"]


def setup(argv):
    c = cd.setup(BASE)
    spec = replace(c["spec"], name=c["spec"].name + SUFFIX, **CHANGES)
    arg = lambda flag, default: next((argv[i + 1] for i, a in enumerate(argv) if a == flag), default)      # noqa: E731
    pub = HERE / "candidates" / spec.name
    pub.mkdir(parents=True, exist_ok=True)
    return {"d": c["d"], "spec": spec, "priv": c["priv"].parent / spec.name, "pub": pub, "workers": int(arg("--workers", 3)),
            "minutes": float(arg("--minutes", 0)) or None, "stages": [a for a in argv if a in STAGES] or list(STAGES)}


def load(c):
    path = c["priv"] / "motion_full.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def store(c, res):
    (c["priv"] / "motion_full.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float), encoding="utf-8")


def played_angles(res):
    """The open stop, 0.25 deg off it, 15 deg steps, 1 deg over the last 6 deg, the end of the nominal range; and the
    nominal first-contact angle (at most 0.25 deg past the end), which ``account`` adds as its last angle."""
    short = res["short_joint_sweep"]
    end = min(res["nominal_fold"]["clear_to_deg"], short["clear_to_deg"])
    contact = None if short["first_contact_deg"] is None else min(short["first_contact_deg"], end + 0.25)
    return [0.0] + motion.fold_angles(end, coarse_deg=15.0, first_deg=motion.OPEN_OFFSET_DEG), contact


# --------------------------------------------------------------------------------------------------- nominal
def _stub_job(a):
    j = G["stub"]
    return a, [clevis.contact(j["inner"], clevis.outer_at(j, a), G["stub_inner_v"])]      # the fixed body first: see ``clevis_motion.state``


def stage_nominal(c, res, full, stub):
    spec, workers = c["spec"], c["workers"]
    turn = lambda s: s.rotate(cad._b3d().Axis.Z, 180.0)          # noqa: E731
    G.update(full=full, full_v=clevis.volume(full["outer"]))
    sw = cd.parallel_sweep("full", workers)                      # as ``candidate.stage_fold``
    res["nominal_fold"] = {**sw, "bodies": "the blade's own inner body; full blades, hub to tip"}
    store(c, res)
    pivot = clevis_kit.pivot_solids(full, PIVOT)
    fixed = (("hub", full["hub"]), ("opposite inner blade", turn(full["inner"]))) + tuple((f"opposite {k}", turn(s)) for k, s in pivot.items())
    reach = res["rotor_reach"] = motion.rotor_reach(full, fixed, PIN_MM)
    res.pop("rotor_sweep", None)
    if reach["within_reach"]:                                    # as ``candidate.stage_fold``: bodies within reach are swept
        near = tuple((n, s) for n, s in fixed if n in reach["within_reach"])
        if "opposite outer blade" in reach["within_reach"]:
            near += (("opposite outer blade (open)", turn(full["outer"])),)
        rs = cd.parallel_sweep("full", workers, others=near)
        res["rotor_sweep"] = {k: rs[k] for k in ("names", "rows", "failed_poses_deg", "clear_to_deg", "first_contact_deg")} | {
            "note": "bodies within reach, solved at 1 deg; the opposite outer blade in its open pose only: both blades folded is unresolved"}
    G.update(stub=stub, stub_inner_v=clevis.volume(stub["inner"]))
    with Pool(workers) as pool:
        pre = dict(pool.map(_stub_job, clevis.sweep_angles(stub, 1.0), chunksize=1))
    ssw = clevis.sweep(stub, step_deg=1.0, precomputed=pre)
    res["short_joint_sweep"] = {**ssw, "stub_mm": list(cd.STUB_MM), "stub_tab_cut_to": stub["meta"]["tab_cut_to"],
                                "label": "short-specimen travel: the joint on blade stubs, against its own inner body. Not the full rotor's travel"}
    print(f"nominal fold (full blades): first contact {sw['first_contact_deg']}, clear to {sw['clear_to_deg']:.2f} deg, failed {sw['failed_poses_deg']}; "
          f"reach {reach['reach_mm']:.1f} mm, within reach {reach['within_reach']}; short joint: first contact {ssw['first_contact_deg']}, "
          f"clear to {ssw['clear_to_deg']:.2f} deg, failed {ssw['failed_poses_deg']}", flush=True)


# --------------------------------------------------------------------------------------------------- hardware
def gap(joint, a, b):
    """Smallest distance between two solids [mm] and where it is on ``a``: (radius from the pin axis, height along the
    pin). (None, None): not resolved."""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    x = BRepExtrema_DistShapeShape(clevis._w(a), clevis._w(b))
    if not x.IsDone() or x.NbSolution() < 1:
        return None, None
    fr, p = joint["meta"]["frame"], x.PointOnShape1(1)
    r = np.array([p.X(), p.Y(), p.Z()]) - fr["P"]
    return float(x.Value()), [math.hypot(float(r @ fr["e1"]), float(r @ fr["e2"])), float(r @ fr["n"])]


def measure(joint, body, part):
    """Clearance of a hardware part to a body. Touching, overlapping or unresolved: the overlap volume as well
    (``clevis.contact``; None is unresolved, never clear)."""
    dist, at = gap(joint, body, part)
    out = {"clearance_mm": dist, "at_radius_w_mm": at}
    if dist is None or dist <= 1e-6:
        out["overlap_mm3"] = clevis.contact(part, body, clevis.volume(part))
    return out


def _hardware_job(job):
    which, name, angle, pos = job
    j, pose = G[which], G["poses"][name]
    f = j["spec"].fold
    o = clevis.outer_at(j, f * angle, clevis.outer_played(j, pose["tilt"], pose["shift_w_mm"], shift_uv_mm=pose["shift_uv_mm"]))
    # the stack is one clamped body on the sleeve: it takes the pose's pin position, as the pin shank of the played stage does
    return job, {part: measure(j, o, motion._moved(j, s, pose["pin_shift_uv_mm"], f * angle)) for part, s in G["hw:" + which][pos].items()}


def stage_hardware(c, res, full, stub):
    spec, workers = c["spec"], c["workers"]
    angles, _ = played_angles(res)
    end = angles[-1]
    poses = motion.combined_poses(stub, PIN_MM)
    solids = {which: {pos: clevis_kit.pivot_solids(j, PIVOT, play, shift) for pos, (play, shift) in POSITIONS.items()}
              for which, j in (("full", full), ("stub", stub))}
    G.update(full=full, stub=stub, poses=poses, **{"hw:" + k: v for k, v in solids.items()})
    turned = list(poses)[::5]                                    # a clearance to a body of revolution about the fold axis cannot change with the fold: checked on these
    jobs = ([("full", "nominal", a, pos) for pos in POSITIONS for a in angles] + [("stub", k, 0.0, pos) for pos in POSITIONS for k in poses]
            + [("stub", k, a, pos) for pos in POSITIONS for k in turned for a in (round(0.5 * end), end)])
    with Pool(workers) as pool:
        got = pool.map(_hardware_job, jobs, chunksize=4)
    rows = [{"solids": which, "pose": k, "fold_deg": a, "position": pos, "parts": parts} for (which, k, a, pos), parts in got]
    parts = list(next(iter(solids["stub"].values())))
    slot = 0.5 * spec.tongue_mm + spec.axial_gap_mm

    def least(sel, pos, part):
        hit = [r for r in rows if sel(r) and r["position"] == pos]
        lost = [r for r in hit if r["parts"][part]["clearance_mm"] is None or r["parts"][part].get("overlap_mm3", 0.0) is None]
        over = [r for r in hit if (r["parts"][part].get("overlap_mm3") or 0.0) > clevis.OVERLAP_MM3]
        known = [r for r in hit if r["parts"][part]["clearance_mm"] is not None]
        low = min(known, key=lambda r: r["parts"][part]["clearance_mm"], default=None)
        m = low and low["parts"][part]
        return {"states": len(hit), "smallest_clearance_mm": m and m["clearance_mm"], "at_pose": low and low["pose"], "at_fold_deg": low and low["fold_deg"],
                "nearest_on": m and m["at_radius_w_mm"] and ("the tongue between the cheeks" if abs(m["at_radius_w_mm"][1]) <= slot + 1e-6 else "the blade outside the cheeks"),
                "largest_clearance_mm": max((r["parts"][part]["clearance_mm"] for r in known), default=None),
                "touching_states": sum(1 for r in known if r["parts"][part]["clearance_mm"] <= 1e-6),
                "largest_overlap_mm3": max((r["parts"][part].get("overlap_mm3") or 0.0 for r in hit), default=0.0),
                "overlapping": [[r["pose"], r["fold_deg"], r["parts"][part]["overlap_mm3"]] for r in over],
                "unresolved": [[r["pose"], r["fold_deg"]] for r in lost]}
    table = lambda sel: {pos: {part: least(sel, pos, part) for part in parts} for pos in POSITIONS}      # noqa: E731
    at0 = {(r["pose"], r["position"]): r["parts"] for r in rows if r["solids"] == "stub" and r["fold_deg"] == 0.0}
    drift = [abs(r["parts"][p]["clearance_mm"] - at0[(r["pose"], r["position"])][p]["clearance_mm"]) for r in rows
             if r["solids"] == "stub" and r["fold_deg"] != 0.0 for p in parts
             if r["parts"][p]["clearance_mm"] is not None and at0[(r["pose"], r["position"])][p]["clearance_mm"] is not None]
    seat = clevis.seat_support(stub, 0.5 * HW["washer"]["outer_diameter_mm"])
    res["hardware"] = {
        "pivot": PIVOT, "status": HW["status"], "positions": {k: {"axial_play_mm": v[0], "shift_mm": v[1]} for k, v in POSITIONS.items()},
        "nominal_fold": {"solids": "full blades, nominal pose", "angles_deg": angles, "by_position": table(lambda r: r["solids"] == "full")},
        "played": {"solids": "short joint", "poses": len(poses), "fold_deg": 0.0, "by_position": table(lambda r: r["solids"] == "stub" and r["fold_deg"] == 0.0)},
        "fold_angle_check": {"poses": turned, "angles_deg": [round(0.5 * end), end], "states": len(drift),
                             "largest_change_of_a_clearance_with_the_fold_mm": max(drift) if drift else None,
                             "by_position": table(lambda r: r["solids"] == "stub" and r["fold_deg"] != 0.0)},
        "against_clevis": {pos: {part: measure(stub, stub["inner"], s) for part, s in solids["stub"][pos].items()} for pos in POSITIONS},
        "washer_seat_support": {side: {k: seat[side][k] for k in ("ring_mm2", "supported_share", "proud_inside_ring_mm3", "mean_cheek_thinnest_wedge_mm")}
                                for side in ("plus_w", "minus_w")},
        "rows": rows,
        "basis": "the washers, the screw head and the nut are bodies of revolution about the fold axis and the folding body turns about that "
                 "axis after its play is applied, so a clearance to them is the same at every fold angle: each played pose is measured open, "
                 "and the statement is checked at two more angles on every fifth pose. The stack takes the pose's pin position (half of the "
                 "in-plane float), as one clamped body on the sleeve. Smallest distance between the solids; where they touch, the overlap volume"}
    for pos in POSITIONS:
        print(pos, {p: (res["hardware"]["nominal_fold"]["by_position"][pos][p]["smallest_clearance_mm"],
                        res["hardware"]["played"]["by_position"][pos][p]["smallest_clearance_mm"]) for p in parts}, flush=True)
    print("clearance change with the fold:", res["hardware"]["fold_angle_check"]["largest_change_of_a_clearance_with_the_fold_mm"], "seat:",
          res["hardware"]["washer_seat_support"], flush=True)


# --------------------------------------------------------------------------------------------------- access
def _access_job(job):
    side, body = job
    return job, clevis.contact(G["access"][side], G["access_bodies"][body], G["access_v"][side])


def stage_access(c, res, full):
    b3d, s = cad._b3d(), c["spec"]
    T, tw, r = s.thickness_mm, HW["washer"]["thickness_mm"], 0.5 * HW["washer"]["outer_diameter_mm"]
    end = res["nominal_fold"]["clear_to_deg"]
    turn = lambda x: x.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
    folded = clevis.outer_at(full, s.fold * end)
    spans = {"screw side (-w)": (-(0.5 * T + tw + HW["screw"]["head_height_mm"] + ACCESS_MM), -(0.5 * T + ACCESS_OFF_MM)),
             "nut side (+w)": (0.5 * T + ACCESS_OFF_MM, 0.5 * T + PLAY["largest"] + tw + HW["nut"]["height_mm"] + ACCESS_MM)}
    cyl = {k: full["meta"]["location"] * (b3d.Pos(0.0, 0.0, w0) * b3d.Solid.make_cylinder(r, w1 - w0)) for k, (w0, w1) in spans.items()}
    bodies = {"own inner blade": full["inner"], "hub": full["hub"], "opposite inner blade": turn(full["inner"]),
              "own outer blade, open": full["outer"], "opposite outer blade, open": turn(full["outer"]),
              "own outer blade, folded": folded, "opposite outer blade, folded": turn(folded)}
    # the check must be able to see material: the same cylinder laid 1 mm into the +w cheek overlaps the clevis
    probe = full["meta"]["location"] * (b3d.Pos(0.0, 0.0, 0.5 * T - 1.0) * b3d.Solid.make_cylinder(r, 1.0))
    seen = clevis.contact(probe, full["inner"], clevis.volume(probe))
    if seen is None or not seen > 1.0:
        raise RuntimeError(f"access check: a cylinder inside the cheek gave an overlap of {seen} mm³ with the clevis; the check cannot be trusted")
    G.update(access=cyl, access_bodies=bodies, access_v={k: clevis.volume(v) for k, v in cyl.items()})
    with Pool(c["workers"]) as pool:
        got = dict(pool.map(_access_job, [(side, b) for side in cyl for b in bodies], chunksize=1))
    out = {}
    for side in cyl:
        for pose in ("open", "folded"):
            vols = {b: got[(side, b)] for b in bodies if "," not in b or b.endswith(", " + pose)}
            out[f"{side}, blades {pose}"] = {"overlap_mm3": vols, "unresolved": [b for b, v in vols.items() if v is None],
                                             "free": not clevis.blocked(vols.values())}
    res["access"] = {"cylinder_radius_mm": r, "from_knuckle_plane_mm": ACCESS_OFF_MM, "free_length_beyond_hardware_mm": ACCESS_MM,
                     "length_mm": {k: w1 - w0 for k, (w0, w1) in spans.items()}, "folded_at_deg": end, "by_side_and_pose": out,
                     "self_check_cylinder_1mm_inside_the_cheek_overlap_mm3": seen,
                     "basis": "a cylinder of the washers' radius about the pin axis, from just off each knuckle plane to 30 mm beyond the screw head "
                              "(-w) and beyond the nut at the largest play (+w), against each body of the rotor; 'folded' is both blades at the end "
                              "of the nominal range, and each body is checked on its own, so one blade folded and the other open is covered too"}
    print("access:", {k: (v["free"], v["unresolved"]) for k, v in out.items()}, flush=True)


# --------------------------------------------------------------------------------------------------- played
def _account_job(job):
    name, pose, angles, contact = job
    return name, motion.account(G["stub"], pose, angles, (("pin", G["stub_pin"]),), contact_deg=contact)


def stage_played(c, res, stub):
    spec = c["spec"]
    angles, contact = played_angles(res)
    poses = motion.combined_poses(stub, PIN_MM)
    # the face states, the float alone, then both; of those first the directions in which the earlier check of the sharp-root
    # joint reduced its float or stayed unresolved, so that a run stopped at its time limit has solved them
    first = ("225", "135", "180", "270", "315", "000", "045", "090")
    order = sorted(poses, key=lambda k: (("in-plane" in k) + ("," in k), first.index(k[9:12]) if "," in k else 0))
    key = {"joint_sha256": clevis.identity(c["d"], spec), "angles_deg": angles, "nominal_contact_deg": contact, "pin_diameter_mm": PIN_MM}
    old = res.get("played", {})
    done = dict(old.get("accounts", {})) if old.get("key") == key else {}
    G.update(stub=stub, stub_pin=motion.pin_shank(stub, PIN_MM))
    todo = [(k, poses[k], angles, contact) for k in order if k not in done]
    t0, stopped = time.time(), False

    def record():
        missing = [k for k in order if k not in done]
        res["played"] = {
            "key": key, "pin": f"Ø{PIN_MM:g} sleeve in the Ø{spec.hole_diameter_mm:g} hole", "fit": motion.pin_fit(spec, PIN_MM),
            "float_fraction": motion.FRACTION, "angles_deg": angles, "nominal_contact_deg": contact, "poses_in_the_set": len(poses),
            "missing_poses": missing, "complete": not missing, "accounts": {k: done[k] for k in order if k in done},
            "summary": motion.account_summary({k: done[k] for k in order if k in done}) if done else None,
            "bodies": ["inner", f"pin shank Ø{PIN_MM:g} (moved by half of the pose's float, turned with the fold)"],
            "sampling": "poses: nine face-bounded states (nominal, axial float, rocking about each axis, the two all-sign corners), each alone and "
                        "with the sleeve's in-plane float (95 % of the diametral clearance) in eight directions. Angles: the open stop, 0.25 deg "
                        "off it, 15 deg apart up to 6 deg before the end of the nominal range, 1 deg from there, and the nominal first-contact "
                        "angle; where the class of a pose changes between two of them the interval is halved until the change lies within "
                        "0.25 deg. Each angle is solved with the whole pose; a blocked state is solved again without the in-plane float and, "
                        "where that is clear, the float is bisected in 4 steps (not at the open stop)"}
        store(c, res)
    with Pool(c["workers"]) as pool:                              # a long stage: one line per pose as it ends, stored as it ends
        it = pool.imap_unordered(_account_job, todo, chunksize=1)
        for _ in todo:
            try:
                k, p = it.next(timeout=None if c["minutes"] is None else max(1.0, 60.0 * c["minutes"] - (time.time() - t0)))
            except PoolTimeout:
                stopped = True
                pool.terminate()
                break
            done[k] = p
            record()
            print(f"  pose {len(done)}/{len(poses)} {k}: {p['states_solved']} states, {[(s['fold_deg'], s['class']) for s in p['states'] if s['class'] != motion.CLEAR]}, "
                  f"unresolved {len(p['unresolved'])} ({(time.time() - t0) / 60.0:.0f} min)", flush=True)
    record()
    sm = res["played"]["summary"] or {}
    print(f"played: {len(done)} of {len(poses)} poses{' (stopped at the time limit)' if stopped else ''}; whole pose set clear {sm.get('whole_pose_set_clear_deg')}, "
          f"passable with reduced float to {sm.get('passable_with_reduced_float_to_deg')}, first not passable {sm.get('first_not_passable')}, "
          f"binding {len(sm.get('binding', []))}, unresolved {len(sm.get('unresolved', []))}, states {sm.get('states_solved')}", flush=True)


# --------------------------------------------------------------------------------------------------- export
REACH_WITHHELD = {"keys": ["rotor_reach.reach_mm", "rotor_reach.bodies.*.distance_from_pin_point_mm", "rotor_reach.bodies.*.margin_mm"],
                  "reason": "the reach is the farthest point of the folding blade from its pin: with the published outer span it is the outer part's chordwise "
                            "extent, and a margin beside the published place of the hub gives the reach back. The out-of-reach flags are kept",
                  "full_record": "motion_full.json in the owner's private engineering package (not committed)"}


def public(c, res):
    r3 = lambda x: cd.rounded(x, 3)                              # noqa: E731
    pick = lambda d, keys: {k: d[k] for k in keys if k in d}     # noqa: E731
    sweep_keys = ("step_deg", "first_contact_deg", "clear_to_deg", "first_blocked_unresolved", "failed_poses_deg", "limit_checked_deg",
                  "open_overlap_mm3", "stop_engages", "stop_overlap_at_1deg_mm3", "law_travel_deg")
    out = {"kind": "pyfoldable.prototype.played_motion/2", "physical_qualification": False, "name": c["spec"].name,
           "joint_sha256": clevis.identity(c["d"], c["spec"]), "built_with": res.get("built_with"), "changes_to_the_candidate": CHANGES,
           "pivot": {"name": PIVOT, "kind": HW["kind"], "status": HW["status"], "axial_play_mm": PLAY}}
    if "nominal_fold" in res:
        out["nominal_fold"] = r3(pick(res["nominal_fold"], sweep_keys + ("bodies",)))
        out["rotor_reach"] = cd.drop_private(cd.rounded(res["rotor_reach"], 1))      # flags stay; the reach and its margins are a blade part's extent (private)
        out["withheld"] = REACH_WITHHELD
        if "rotor_sweep" in res:
            out["rotor_sweep"] = r3(pick(res["rotor_sweep"], ("names", "failed_poses_deg", "clear_to_deg", "first_contact_deg", "note")))
        out["short_specimen_sweep"] = {"short_joint": r3(pick(res["short_joint_sweep"], sweep_keys + ("stub_mm", "label")))}
        stored = c["priv"] / "specimen/specimen.json"
        sp = json.loads(stored.read_text(encoding="utf-8")) if stored.is_file() else {}
        if sp.get("joint_sha256") == out["joint_sha256"]:       # the issued specimen of this joint: its own stored sweep, not solved here
            out["short_specimen_sweep"]["specimen_as_stored"] = {
                **r3(pick(sp["sweep"], sweep_keys)), "stub_mm": sp["stub_mm"], "specimen_sha256": sp["specimen_sha256"],
                "label": "short-specimen travel of the specimen with its clamp block, load tab and print flat (stored by specimen.py, "
                         "3 deg steps refined to 0.25 deg). Not the full rotor's travel"}
    if "hardware" in res:
        h = res["hardware"]
        cut = lambda t: {pos: {part: r3(row) for part, row in by.items()} for pos, by in t.items()}      # noqa: E731
        out["hardware"] = {**pick(h, ("pivot", "status", "positions", "basis")),
                           "nominal_fold": {**pick(h["nominal_fold"], ("solids", "angles_deg")), "by_position": cut(h["nominal_fold"]["by_position"])},
                           "played": {**pick(h["played"], ("solids", "poses", "fold_deg")), "by_position": cut(h["played"]["by_position"])},
                           "fold_angle_check": {**r3(pick(h["fold_angle_check"], ("angles_deg", "states", "largest_change_of_a_clearance_with_the_fold_mm"))),
                                                "poses": len(h["fold_angle_check"]["poses"])},
                           "against_clevis": {pos: {part: r3({k: v for k, v in m.items() if k != "at_radius_w_mm"}) for part, m in by.items()}
                                              for pos, by in h["against_clevis"].items()},
                           "washer_seat_support": r3(h["washer_seat_support"])}
        washers = [(row["smallest_clearance_mm"], pos, part, row) for pos, by in h["played"]["by_position"].items() for part, row in by.items()
                   if part.startswith("washer")]
        known = [w for w in washers if w[0] is not None]
        low = min(known, default=None, key=lambda w: w[0])
        out["retention_in_hand_motion"] = {
            "poses": h["played"]["poses"], "stack_positions": len(POSITIONS),
            "smallest_clearance_tongue_to_a_washer_mm": low and round(low[0], 3), "at": low and {"position": low[1], "washer": low[2], "pose": low[3]["at_pose"]},
            "states_touching_or_overlapping_a_washer": sum(w[3]["touching_states"] + len(w[3]["overlapping"]) for w in washers),
            "unresolved": [[w[1], w[2], *u] for w in washers for u in w[3]["unresolved"]],
            "why": "the washers lie on the cheeks' outer faces, outside the knuckle planes; the tongue lies in the slot between the cheeks, and its "
                   "play (axial float, rocking, in-plane float) is bounded by the cheeks' inner faces and the sleeve. A whole cheek is therefore "
                   "between a tongue face or its hole edge and a washer in every pose, and the washer is wider than the hole, so it cannot enter "
                   "it; the seat ring carries it all round (washer_seat_support). The clearance does not depend on the fold angle (hardware.basis)"}
    if "access" in res:
        out["access"] = r3({k: v for k, v in res["access"].items()})
    if res.get("played", {}).get("summary"):
        p, sm = res["played"], res["played"]["summary"]
        whole, stop = sm["whole_pose_set_clear_deg"], sm["first_not_passable"]
        brief = lambda e: r3({k: e[k] for k in ("pose", "fold_deg", "class", "in_plane_fraction", "body", "contact", "reading", "without_float",   # noqa: E731
                                                "overlap_mm3", "refinement") if e.get(k) is not None and e.get(k) is not False})
        out["played"] = {
            **pick(p, ("pin", "float_fraction", "angles_deg", "nominal_contact_deg", "poses_in_the_set", "missing_poses", "complete", "bodies", "sampling")),
            "in_plane_float_mm": round(p["fit"]["tongue_in_plane_float_mm"], 3), "poses_solved": sm["poses"], "states_solved": sm["states_solved"],
            "class_changes": sm["class_changes"], "changes_located_within_deg": r3(sm["changes_located_within_deg"]),
            "a_whole_pose_set_clear": {"from_deg": whole and whole[0], "to_deg": whole and whole[1],
                                       "meaning": "the first run of sampled angles at which every solved pose is clear with its whole float; none "
                                                  "when no such angle lies before the first angle that is not passable"},
            "b_passable_with_reduced_float": {"to_deg": sm["passable_with_reduced_float_to_deg"],
                                              "reduced_states": sum(1 for e in sm["reduced"] if not e["refinement"]),
                                              "poses_with_a_reduced_state": len({e["pose"] for e in sm["reduced"]}),
                                              "meaning": "the last sampled angle up to which every solved pose is clear, seated on the stop or clear "
                                                         "with part of its in-plane float at every sampled angle"},
            "c_stopped_or_unresolved": {"first_angle_not_passable": stop, "binding_states": len(sm["binding"]), "unresolved_states": len(sm["unresolved"]),
                                        "poses_at_the_nominal_fold_end": sum(1 for e in sm["fold_end"] if not e["refinement"]),
                                        "meaning": "what ends (b): the count of each class at the first sampled angle where a pose binds, is at the "
                                                   "fold's own end contact or is unresolved. Not a clear angle"},
            "by_angle": sm["by_angle"], "reduced_float": [brief(e) for e in sm["reduced"]], "binding": [brief(e) for e in sm["binding"]],
            "nominal_fold_end": [brief(e) for e in sm["fold_end"]], "unresolved": r3(sm["unresolved"]),
            "changes": [{"pose": k, "from": ch["from"], "to": ch["to"], "sampled_deg": ch["sampled_deg"], "between_deg": r3(ch["between_deg"])}
                        for k, a in p["accounts"].items() for ch in a["changes"]]}
        if not p["complete"]:
            out["played"]["incomplete"] = (f"{len(p['missing_poses'])} of {p['poses_in_the_set']} poses were not solved (missing_poses): (a), (b) and (c) "
                                           "are statements about the solved poses only")
    out["limits"] = LIMITS
    return out


def main(argv):
    c = setup(argv)
    res = load(c)
    d, spec = c["d"], c["spec"]
    # the joint identity is the spec's: it does not change when ``clevis.build`` cuts the same spec differently. The record
    # is therefore tied to the source that built its solids, and a record of another source is not resumed or exported
    built = {"clevis_py_sha256": hashlib.sha256(Path(clevis.__file__).read_bytes()).hexdigest(), "seat_cove_mm": getattr(clevis, "SEAT_COVE_MM", None)}
    if res and res.get("built_with") != built:
        print("the stored record was made with another clevis.py: it is not used", flush=True)
        res = {}
    res["built_with"] = built
    res["identity"] = {"name": spec.name, "joint_sha256": clevis.identity(d, spec), "parent": d.name}
    print(spec.name, res["identity"]["joint_sha256"], c["stages"], f"workers {c['workers']}", flush=True)
    full = clevis.build(d, spec) if {"nominal", "hardware", "access"} & set(c["stages"]) else None
    stub = clevis.build(d, spec, stub_mm=cd.STUB_MM) if {"nominal", "hardware", "played"} & set(c["stages"]) else None
    for name in STAGES[:-1]:
        if name in c["stages"]:
            t0 = time.time()
            {"nominal": lambda: stage_nominal(c, res, full, stub), "hardware": lambda: stage_hardware(c, res, full, stub),
             "access": lambda: stage_access(c, res, full), "played": lambda: stage_played(c, res, stub)}[name]()
            store(c, res)
            print(f"stage {name}: {(time.time() - t0) / 60.0:.1f} min", flush=True)
    if "export" in c["stages"]:
        (c["pub"] / "motion.json").write_text(json.dumps(public(c, res), indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
        print("written", c["pub"] / "motion.json", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
