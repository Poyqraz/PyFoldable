"""R13B, the R13 closure's joint key (2026-12-10): R13's joint with its pivot stack as installed, and its fold end read contact by contact.

    ./venv/bin/python reports/prototype_13in_20261118/r13_closure_20261210/tools/r13b.py played R13B --workers 6 [stage ...]
    ./venv/bin/python .../r13b.py contacts R13B --workers 6     first contact of every played pose, finer, the stop's pad and the rest apart
    ./venv/bin/python .../r13b.py sweep R13B --workers 6        the binding poses at 0.05 deg from 94 to 95.3 deg, pad and rest apart
    ./venv/bin/python .../r13b.py solids R13B --workers 6       full blades (private STEP), mass, loads, the nominal fold
    ./venv/bin/python .../r13b.py tool fold_end R13B            the fold end by bisection (public fold_end_R13B.json)

``tools/r13.py`` of ``full_rotor_13in_20261209`` is imported and keeps every key it has; this module adds R13B and sends every key's
outputs to this record (public: this folder; private: ``outputs/private/r13_closure_20261210/<KEY>/``). R13's archived record is
not written. The played and solids stages run with the S3C stack turned over, as the operator note installs it
(``clevis_kit.pivot_solids(..., turned_over=True)``: head on the suction side +w, nut on -w); R13's record drew it the other way round.
"""
import functools
import hashlib
import json
import sys
import time
import types
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "full_rotor_13in_20261209" / "tools"))
import r13  # noqa: E402  (patches ref/alt/rev for its keys)
from r13 import alt, jc, ref  # noqa: E402

from pyfoldable.prototype import cad, clevis, clevis_kit, clevis_motion as motion  # noqa: E402

PRIVATE = alt.REPO / "outputs/private/r13_closure_20261210"
r13.HERE, r13.PRIVATE = HERE, PRIVATE                 # every key's outputs go to this record, R13's archived one is left as it is
alt.cd.cm.HERE = PRIVATE / "_candidates"
KEY = "R13B"
r13.KEYS[KEY] = {**r13.KEYS["R13"], "what": "R13's joint and blade with the S3C stack as installed (head on the suction side); "
                                            "the fold end read contact by contact (the stop's pad and the rest apart)"}
_suffix = r13.suffix
r13.suffix = lambda key: _suffix("R13" if key == KEY else key)   # R13B's printed parts are R13's: the same spec, name and joint identity
alt.ALTERNATIVES = {**alt.ALTERNATIVES, KEY: r13.KEYS[KEY]}
ref.REVISIONS = {**ref.REVISIONS, KEY: {"suffix": r13.suffix(KEY), "changes": {}, "tip_chord_mm": ref.TIP_CHORD_MM, "what": r13.KEYS[KEY]["what"]}}
STACK_NOTE = ("S3C installed turned over from the drawn stack, as the operator note has it: screw head (NBK SSH-M3, 6.0 x 1.3, hex 1.5) and "
              "its washer on the suction side +w, ISO 4035 thin nut (1.8) and its washer on the pressure side -w; washers, sleeve and "
              "seats are the same on both ends. Drawn with clevis_kit.pivot_solids(turned_over=True) in the hardware, access and reach checks")
OFF_W = 0.02                                          # motion.ACCESS_OFF_MM: the access cylinders start this far off the knuckle planes
# ``clevis_kit`` as the played and solids tools see it: the same hardware table, the stack drawn as installed
INSTALLED = types.SimpleNamespace(PIVOT_HARDWARE=clevis_kit.PIVOT_HARDWARE, pivot_solids=functools.partial(clevis_kit.pivot_solids, turned_over=True))


# --------------------------------------------------------------------------------------------------- the stack as installed
def installed(m):
    """The played-motion module ``m`` (seat_retention's motion.py, set up by ``r13.played``) with the stack turned over: the pivot's
    solids in the nominal (reach) and hardware stages, the access stage's two approaches, and this record's extra sections."""
    _dense(m)
    m.clevis_kit = INSTALLED
    m.stage_access = functools.partial(stage_access, m)
    public = m.public
    m.public = lambda c, res: relabel({**public(c, res), "stack_as_installed": STACK_NOTE, **stack_verdict(res), **contacts_public(c, res),
                                       **({"played_accounts_from": res["seeded_from"]} if "seeded_from" in res else {})}, c)


_dense = jc.dense_angles
jc.dense_angles = installed                           # ``r13.played`` calls it on the module just before running it


def stack_verdict(res: dict) -> dict:
    """Each part of the installed stack against the folding blade over every hardware table (full blades at every played angle, the short
    joint's played poses open and at two more angles), all three stack positions: smallest clearance and the states that touch, overlap
    or are unresolved."""
    if "hardware" not in res:
        return {}
    h, out = res["hardware"], {}
    tables = [t["by_position"] for t in (h["nominal_fold"], h["played"], h["fold_angle_check"])]
    for part in next(iter(tables[0].values())):
        rows = [t[pos][part] for t in tables for pos in t]
        known = [r["smallest_clearance_mm"] for r in rows if r["smallest_clearance_mm"] is not None]
        out[part] = {"states": sum(r["states"] for r in rows), "smallest_clearance_mm": round(min(known), 3) if known else None,
                     "touching_states": sum(r["touching_states"] for r in rows), "overlapping_states": sum(len(r["overlapping"]) for r in rows),
                     "unresolved_states": sum(len(r["unresolved"]) for r in rows), "largest_overlap_mm3": max(r["largest_overlap_mm3"] for r in rows)}
    return {"stack_against_the_folding_blade": {
        "parts": out, "stack": "as installed: head +w, nut -w",
        "reading": "touching: smallest distance zero with an overlap under the 0.01 mm³ threshold. The sleeve is the pin: it bears in the tongue's hole "
                   "where a pose takes the in-plane float up, which is the joint's bearing, not an interference. Every other part stays clear"
                   if all(v["touching_states"] + v["overlapping_states"] + v["unresolved_states"] == 0 for k, v in out.items() if k != "sleeve")
                   else "a part other than the sleeve touches, overlaps or is unresolved: see parts"}}


def stage_access(m, c, res, full):
    """``motion.stage_access`` with the installed stack's two approaches: the 1.5 mm hex key from +w beyond the screw head, the nut's
    tool from -w beyond the nut at the largest play. The same cylinder (the washers' radius), bodies and self-check."""
    b3d, s, HW = cad._b3d(), c["spec"], m.HW
    T, tw, r = s.thickness_mm, HW["washer"]["thickness_mm"], 0.5 * HW["washer"]["outer_diameter_mm"]
    end = res["nominal_fold"]["clear_to_deg"]
    turn = lambda x: x.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
    folded = clevis.outer_at(full, s.fold * end)
    spans = {"screw head side (+w), 1.5 mm hex key": (0.5 * T + OFF_W, 0.5 * T + tw + HW["screw"]["head_height_mm"] + m.ACCESS_MM),
             "nut side (-w)": (-(0.5 * T + m.PLAY["largest"] + tw + HW["nut"]["height_mm"] + m.ACCESS_MM), -(0.5 * T + OFF_W))}
    cyl = {k: full["meta"]["location"] * (b3d.Pos(0.0, 0.0, w0) * b3d.Solid.make_cylinder(r, w1 - w0)) for k, (w0, w1) in spans.items()}
    bodies = {"own inner blade": full["inner"], "hub": full["hub"], "opposite inner blade": turn(full["inner"]),
              "own outer blade, open": full["outer"], "opposite outer blade, open": turn(full["outer"]),
              "own outer blade, folded": folded, "opposite outer blade, folded": turn(folded)}
    probe = full["meta"]["location"] * (b3d.Pos(0.0, 0.0, 0.5 * T - 1.0) * b3d.Solid.make_cylinder(r, 1.0))
    seen = clevis.contact(probe, full["inner"], clevis.volume(probe))
    if seen is None or not seen > 1.0:
        raise RuntimeError(f"access check: a cylinder inside the cheek gave an overlap of {seen} mm³ with the clevis; the check cannot be trusted")
    m.G.update(access=cyl, access_bodies=bodies, access_v={k: clevis.volume(v) for k, v in cyl.items()})
    with Pool(c["workers"]) as pool:
        got = dict(pool.map(m._access_job, [(side, b) for side in cyl for b in bodies], chunksize=1))
    out = {}
    for side in cyl:
        for pose in ("open", "folded"):
            vols = {b: got[(side, b)] for b in bodies if "," not in b or b.endswith(", " + pose)}
            out[f"{side}, blades {pose}"] = {"overlap_mm3": vols, "unresolved": [b for b, v in vols.items() if v is None], "free": not clevis.blocked(vols.values())}
    res["access"] = {"stack": "as installed: head +w, nut -w", "cylinder_radius_mm": r, "from_knuckle_plane_mm": OFF_W, "free_length_beyond_hardware_mm": m.ACCESS_MM,
                     "length_mm": {k: w1 - w0 for k, (w0, w1) in spans.items()}, "folded_at_deg": end, "by_side_and_pose": out,
                     "self_check_cylinder_1mm_inside_the_cheek_overlap_mm3": seen,
                     "basis": "a cylinder of the washers' radius (3.5 mm: wider than the 1.5 mm hex key and its socket) about the pin axis, from just off "
                              "each knuckle plane to 30 mm beyond the screw head (+w) and beyond the nut at the largest play (-w), against each body of "
                              "the rotor; 'folded' is both blades at the end of the nominal range, each body on its own. A nut driver wider than the "
                              "washer is not covered"}
    print("access:", {k: (v["free"], v["unresolved"]) for k, v in out.items()}, flush=True)


# --------------------------------------------------------------------------------------------------- the fold end, contact by contact
G = {}
START_DEG, STEP_DEG, LAST_DEG, HALVINGS, MARGINS_DEG = 94.0, 0.1, 97.0, 3, (0.25, 0.5)
AT_DEG = (94.5, 95.0, 95.25, 96.0)                     # the played stage's angles at its end, and one degree past the designed stop


def stop_parts(c, stub):
    """The outer body of the short joint split into the stop's pad and the rest: the pad is what the bite leaves standing (the bite
    of the same spec without a pad, less the bite with it), so the two parts add up to the body."""
    b3d, d, s = cad._b3d(), c["d"], c["spec"]
    fr, loc = stub["meta"]["frame"], stub["meta"]["location"]
    with_pad, _, _ = clevis._fold_stop_tools(b3d, d, s, fr)
    without, _, _ = clevis._fold_stop_tools(b3d, d, replace(s, fold_stop_pad_mm=0.0), fr)
    zone = b3d.Compound(clevis._w(clevis._bool("-", without, with_pad)).Moved(loc.wrapped))
    pad, rest = b3d.Compound(clevis._bool("&", stub["outer"], zone)), b3d.Compound(clevis._bool("-", stub["outer"], zone))
    v = {k: clevis.volume(x) for k, x in (("outer", stub["outer"]), ("pad", pad), ("rest", rest))}
    if not (v["pad"] > 0.0 and abs(v["pad"] + v["rest"] - v["outer"]) <= 1e-3 * v["outer"]):
        raise clevis.KernelFailure(f"the outer body did not split into the pad and the rest: {v}")
    return pad, rest, v


def facet_plane(c, stub):
    """The stop facet's plane in the inner blade's hinge frame: unit normal N in (u, v) toward the outer blade, the plane N.x = level, the
    unit direction T along it and the facet's span on T. ``clevis._fold_stop_tools``'s own line (the inner outline over the pad's
    stretch at the stop pose), turned back from the stop; checked on that function's facet solid: all of it on the far side of the
    plane, its face on the plane."""
    b3d, d, s = cad._b3d(), c["d"], c["spec"]
    fr, Rw = stub["meta"]["frame"], s.wall_radius_mm
    rot = lambda deg: np.array([[np.cos(np.radians(deg)), np.sin(np.radians(deg))], [-np.sin(np.radians(deg)), np.cos(np.radians(deg))]])  # noqa: E731  x @ rot(a): x turned by a
    q = clevis.fold_outline(d, s, -(Rw + 22.0), -6.0, fr, step=0.1) @ rot(-s.fold * s.fold_stop_deg)
    rq = np.hypot(q[:, 0], q[:, 1])
    zone = q[(rq >= Rw + clevis.FOLD_STOP_PAD_FROM_MM) & (rq <= Rw + clevis.FOLD_STOP_PAD_FROM_MM + max(s.fold_stop_pad_mm, 1.0))]
    t = (zone[-1] - zone[0]) / np.linalg.norm(zone[-1] - zone[0])
    nrm = np.array([-t[1], t[0]])
    if (np.array([0.0, Rw + 15.0]) - zone[0]) @ nrm < 0:
        nrm = -nrm
    level = float((zone @ nrm).max()) - clevis.FOLD_STOP_FACET_MM
    span = sorted((float(zone[0] @ t), float(zone[-1] @ t)))
    _, facet, _ = clevis._fold_stop_tools(b3d, d, s, fr)
    h = np.array([[p.X, p.Y] for p in b3d.Compound(facet).vertices()]) @ nrm - level
    if not (h.min() > -1e-6 and (np.abs(h) < 1e-6).sum() >= 2):
        raise RuntimeError(f"the facet's plane does not match clevis' facet solid ({h.min():.2e}, {(np.abs(h) < 1e-6).sum()} vertices on it)")
    back = rot(s.fold * s.fold_stop_deg)
    return {"N": nrm @ back, "T": t @ back, "level": level, "span": [span[0] - clevis.FOLD_STOP_FACET_MARGIN_MM, span[1] + clevis.FOLD_STOP_FACET_MARGIN_MM]}


def on_facet(common) -> dict:
    """Where an overlap of the pad with the inner body lies against the facet: its edges sampled, in the hinge frame; depth under the
    facet's plane (inside the inner body) and position along the facet. On the facet: inside its span and not beyond its plane."""
    fr, fp, b3d = G["stub"]["meta"]["frame"], G["facet"], cad._b3d()
    pts = np.array([[p.X, p.Y, p.Z] for e in b3d.Compound(common).edges() for p in (e.position_at(x) for x in np.linspace(0.0, 1.0, 12))])
    x = (pts - np.asarray(fr["P"])) @ np.array([fr["e1"], fr["e2"], fr["n"]]).T
    depth, along = fp["level"] - x[:, :2] @ fp["N"], x[:, :2] @ fp["T"]
    return {"depth_mm": [float(depth.min()), float(depth.max())], "along_mm": [float(along.min()), float(along.max())], "w_mm": [float(x[:, 2].min()), float(x[:, 2].max())],
            "on_the_facet": bool(depth.min() > -0.01 and along.min() >= fp["span"][0] - 0.01 and along.max() <= fp["span"][1] + 0.01)}


def _overlap(shape, pose, deg, facet=False):
    j = G["stub"]
    o = clevis.outer_at(j, j["spec"].fold * deg, clevis.outer_played(j, pose["tilt"], pose["shift_w_mm"], shape=shape, shift_uv_mm=pose["shift_uv_mm"]))
    try:
        v = clevis.contact(j["inner"], o, G["inner_v"])
    except Exception:                                        # the kernel threw: unresolved, never clear
        v = None
    where = None
    if v is not None and v > clevis.OVERLAP_MM3:
        try:
            where = motion.locate(j, o, j["inner"])
            if facet:
                where = {"centre_r_psi_w": where, **on_facet(clevis._bool("&", j["inner"], o))}
        except Exception as exc:
            where = {"unresolved": repr(exc)} if facet else None
    return v, where


def _first_contact_job(name):
    """One pose: the whole outer body from START_DEG in STEP_DEG steps to its first blocked angle, that step halved HALVINGS times;
    at the first blocked angle the pad and the rest on their own; the rest again MARGINS_DEG past it and at each of AT_DEG past it."""
    pose, rows = G["poses"][name], []
    t0 = time.time()
    blocked = lambda v: v is None or v > clevis.OVERLAP_MM3     # noqa: E731
    lo = hi = None
    a = START_DEG
    while a <= LAST_DEG + 1e-9:
        v, _ = _overlap(G["outer"], pose, a)
        rows.append([round(a, 4), v])
        if blocked(v):
            hi = a
            break
        lo, a = a, round(a + STEP_DEG, 6)
    out = {"pose": name, "start_clear": lo is not None, "first_blocked_deg": hi, "last_clear_deg": lo}
    if hi is None or lo is None:
        return {**out, "rows": rows, "seconds": time.time() - t0}
    for _ in range(HALVINGS):
        mid = 0.5 * (lo + hi)
        v, _ = _overlap(G["outer"], pose, mid)
        rows.append([round(mid, 6), v])
        lo, hi = (lo, mid) if blocked(v) else (mid, hi)
    lo, hi = round(lo, 6), round(hi, 6)
    pad, rest = _overlap(G["pad"], pose, hi, facet=True), _overlap(G["rest"], pose, hi)
    # the rest again past the first contact, and at every angle where the played stage found this pose blocked
    later = {round(hi + m, 6) for m in MARGINS_DEG} | {a for a in AT_DEG if a > hi} | {a for a in G["blocked_at"].get(name, ()) if a > hi}
    out.update(last_clear_deg=lo, first_blocked_deg=hi, pad_mm3=pad[0], pad_at=pad[1], rest_mm3=rest[0], rest_at=rest[1],
               first=("unresolved" if pad[0] is None or rest[0] is None else "pad and rest" if blocked(pad[0]) and blocked(rest[0])
                      else "pad" if blocked(pad[0]) else "rest" if blocked(rest[0]) else "neither part alone"),
               rest_past=[[a, *_overlap(G["rest"], pose, a)] for a in sorted(later)])
    return {**out, "rows": rows, "seconds": time.time() - t0}


def _setup(key):
    """The played stage's short joint and poses, the outer body split into the pad and the rest, the facet's plane, and the angles at which
    the played stage (its private record, when it is this joint's) found each pose blocked."""
    c = r13.context(key)
    d, s = c["d"], c["spec"]
    t0 = time.time()
    stub = clevis.build(d, s, stub_mm=alt.cd.STUB_MM)
    pad, rest, vols = stop_parts(c, stub)
    pin = clevis_kit.PIVOT_HARDWARE[r13.PIVOT]["sleeve"]["outer_diameter_mm"]
    mf = c["out"] / "motion_full.json"
    rec = json.loads(mf.read_text(encoding="utf-8")) if mf.is_file() else {}
    acc = rec.get("played", {}).get("accounts", {}) if rec.get("identity", {}).get("joint_sha256") == clevis.identity(d, s) else {}
    G.update(stub=stub, outer=stub["outer"], pad=pad, rest=rest, inner_v=clevis.volume(stub["inner"]), poses=motion.combined_poses(stub, pin),
             blocked_at={k: sorted({x["fold_deg"] for x in a["states"] if x["class"] != motion.CLEAR and x["fold_deg"] >= START_DEG}) for k, a in acc.items()})
    G["facet"] = facet_plane(c, stub)
    print(f"{key} {s.name} {clevis.identity(d, s)}: short joint, pad split and facet in {time.time() - t0:.0f} s, {len(G['poses'])} poses, "
          f"played record {'read' if acc else 'not found'}", flush=True)
    return c, {"key": key, "design": s.name, "joint_sha256": clevis.identity(d, s), "clevis_py_sha256": hashlib.sha256(Path(clevis.__file__).read_bytes()).hexdigest(),
               "volumes_mm3": vols, "stub_mm": list(alt.cd.STUB_MM), "pin_diameter_mm": pin, "fit": motion.pin_fit(s, pin), "float_fraction": motion.FRACTION,
               "overlap_threshold_mm3": clevis.OVERLAP_MM3, "wall_radius_mm": s.wall_radius_mm, "fold_stop": stub["meta"]["fold_stop"],
               "facet_plane": {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in G["facet"].items()}}


def contacts(key, workers):
    """Where each played pose first meets the inner body near the fold end, finer than the played stage: the bodies and poses of
    the played stage (short joint, ``combined_poses`` with the sleeve's in-plane float), private ``contacts_full.json``."""
    c, head = _setup(key)
    path = c["out"] / "contacts_full.json"
    res = {**head, "start_deg": START_DEG, "step_deg": STEP_DEG, "halvings": HALVINGS, "last_deg": LAST_DEG, "margins_deg": list(MARGINS_DEG),
           "at_deg": list(AT_DEG), "poses": {}}
    with Pool(workers) as pool:
        for p in pool.imap_unordered(_first_contact_job, list(G["poses"]), chunksize=1):
            res["poses"][p["pose"]] = p
            path.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
            print(f"  {len(res['poses'])}/{len(G['poses'])} {p['pose']}: first blocked {p['first_blocked_deg']} ({p.get('first')}), "
                  f"pad {p.get('pad_mm3')}, rest {p.get('rest_mm3')}, rest past {[(x[0], x[1]) for x in p.get('rest_past', [])]} ({p['seconds']:.0f} s)", flush=True)
    print(json.dumps(contacts_summary(res), indent=1), flush=True)


SWEEP_DEG = (94.0, 95.3, 0.05)                         # from, to, step: the binding poses' fine sweep


def _sweep_job(job):
    name, a = job
    pose = G["poses"][name]
    pad, rest = _overlap(G["pad"], pose, a, facet=True), _overlap(G["rest"], pose, a)
    return {"pose": name, "fold_deg": a, "pad_mm3": pad[0], "pad_at": pad[1], "rest_mm3": rest[0], "rest_at": rest[1]}


def sweep(key, workers):
    """The poses the played stage found binding, and the nominal pose, at every SWEEP_DEG step: the pad and the rest of the outer body on
    their own, and where the pad's overlap lies against the facet (private ``sweep_full.json``)."""
    c, head = _setup(key)
    played = json.loads((c["out"] / "motion_full.json").read_text(encoding="utf-8"))["played"]
    names = sorted({e["pose"] for e in played["summary"]["binding"]}) + ["nominal"]
    a0, a1, da = SWEEP_DEG
    angles = [round(a0 + i * da, 6) for i in range(int(round((a1 - a0) / da)) + 1)]
    with Pool(workers) as pool:
        rows = pool.map(_sweep_job, [(n, a) for n in names for a in angles], chunksize=1)
    res = {**head, "sweep_deg": list(SWEEP_DEG), "poses": names, "rows": rows}
    (c["out"] / "sweep_full.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    print(json.dumps(sweep_summary(res), indent=1), flush=True)


def sweep_summary(res: dict) -> dict:
    """Per pose of the fine sweep: the first angle the pad meets the inner body, the overlap volumes at the sweep's angles, and whether the
    rest of the outer body met anything or the pad's overlap lay off the facet at any of them (public: angles, volumes, counts)."""
    thr, out = res["overlap_threshold_mm3"], {}
    for name in res["poses"]:
        rows = sorted((r for r in res["rows"] if r["pose"] == name), key=lambda r: r["fold_deg"])
        hit = [r for r in rows if r["pad_mm3"] is None or r["pad_mm3"] > thr]
        out[name] = {"states": len(rows), "first_pad_contact_deg": hit[0]["fold_deg"] if hit else None,
                     "pad_overlap_mm3_by_deg": {f"{r['fold_deg']:g}": r["pad_mm3"] for r in rows if r["fold_deg"] >= (hit[0]["fold_deg"] if hit else 99.0)},
                     "rest_blocked_states": sum(1 for r in rows if r["rest_mm3"] is None or r["rest_mm3"] > thr),
                     "largest_rest_overlap_mm3": max((r["rest_mm3"] for r in rows if r["rest_mm3"] is not None), default=None),
                     "pad_states_on_the_facet": sum(1 for r in hit if isinstance(r["pad_at"], dict) and r["pad_at"].get("on_the_facet")),
                     "pad_states_off_the_facet_or_unresolved": sum(1 for r in hit if not (isinstance(r["pad_at"], dict) and r["pad_at"].get("on_the_facet")))}
    return out


def contacts_summary(res: dict) -> dict:
    """Angles, counts and verdicts of ``contacts_full.json`` (public: no places, no lengths)."""
    ps = list(res["poses"].values())
    firsts = [p["first_blocked_deg"] for p in ps if p["first_blocked_deg"] is not None]
    by = {}
    for p in ps:
        by[p.get("first") or "no contact in the window"] = by.get(p.get("first") or "no contact in the window", 0) + 1
    rest_hit = [p["pose"] for p in ps for x in p.get("rest_past", []) if x[1] is None or x[1] > clevis.OVERLAP_MM3]
    rest = [p["rest_mm3"] for p in ps if p.get("first_blocked_deg") is not None and "rest_mm3" in p] + [x[1] for p in ps for x in p.get("rest_past", [])]
    nominal = res["poses"].get("nominal", {})
    return {"poses": len(ps), "start_clear_in_every_pose": all(p["start_clear"] for p in ps),
            "first_contact_part": by, "first_contact_deg": {"earliest": min(firsts, default=None), "latest": max(firsts, default=None),
                                                            "nominal_pose": nominal.get("first_blocked_deg")},
            "first_contact_on_the_facet": sum(1 for p in ps if p.get("first") == "pad" and (p.get("pad_at") or {}).get("on_the_facet") is True),
            "rest_states_checked": len(rest), "rest_states_clear": sum(1 for v in rest if v is not None and v <= res["overlap_threshold_mm3"]),
            "rest_clear_where_checked_in_every_pose": not rest_hit, "rest_blocked_in": sorted(set(rest_hit)),
            "unresolved": sorted(p["pose"] for p in ps if p.get("first") == "unresolved" or any(r[1] is None for r in p["rows"]))}


def on_the_pad(res: dict, played: dict) -> list:
    """The played stage's classes at its last angles read again: a pose blocked there whose rest (the outer body without the pad) is clear
    at that angle is blocked by the pad alone."""
    rows = []
    for a in res["at_deg"]:
        n = {}
        for name, acc in played["accounts"].items():
            st = next((x for x in acc["states"] if x["fold_deg"] == a and not x.get("refinement")), None)
            if st is None:
                continue
            p = res["poses"][name]
            rest = next((x[1] for x in p.get("rest_past", []) if x[0] == a), p.get("rest_mm3") if p["first_blocked_deg"] == a else None)
            k = ("clear" if st["class"] == motion.CLEAR else f"{st['class']}: on the pad alone" if rest is not None and rest <= clevis.OVERLAP_MM3
                 else f"{st['class']}: the rest not shown clear")
            n[k] = n.get(k, 0) + 1
        if n:
            rows.append({"fold_deg": a, "classes": n})
    return rows


def _contacts(c) -> dict:
    """The private contacts record of this joint; R13B's public fold-end and relabelled lists rest on it, so a missing or
    other joint's record stops the export (it is not left out silently)."""
    path = c["priv"] / "contacts_full.json"
    if not path.is_file():
        raise SystemExit(f"{path} is missing: run 'r13b.py contacts {KEY}' first")
    res = json.loads(path.read_text(encoding="utf-8"))
    if res["joint_sha256"] != clevis.identity(c["d"], c["spec"]):
        raise SystemExit(f"{path} is another joint's record")
    return res


def contacts_public(c, res_motion=None) -> dict:
    res = _contacts(c)
    out = {"fold_end_contact_by_part": {
        **contacts_summary(res), "pin": f"Ø{res['pin_diameter_mm']:g} sleeve, in-plane float {round(res['fit']['tongue_in_plane_float_mm'] * res['float_fraction'], 3)} mm",
        "sampling": f"each of the played stage's poses on the same short joint: the whole outer body from {res['start_deg']:g} deg in {res['step_deg']:g} deg steps "
                    f"to its first blocked angle (overlap above {res['overlap_threshold_mm3']:g} mm³ or unresolved), that step halved {res['halvings']} times; "
                    "at the first blocked angle the stop's pad and the rest of the outer body on their own (the pad: what the bite leaves standing); "
                    f"the rest again {', '.join(f'{m:g}' for m in res['margins_deg'])} deg past it and at {', '.join(f'{a:g}' for a in res['at_deg'])} deg "
                    "where those lie past it",
        "reading": "'pad': the first contact of that pose is the folded stop's pad on the inner blade (its facet), the designed stop; 'rest': any other "
                   "contact of the outer body. The played stage's contact names (``clevis_motion.classify``) are read from where the overlap's centre "
                   "lies; they do not know the pad, which sits by the wall radius outside the slot's layer, and name it 'outer blade's shoulder on a "
                   "cheek rim' or 'tongue face on a cheek or the pocket roof'",
        "places": "owner-private record (contacts_full.json)"}}
    if res_motion and res_motion.get("played", {}).get("accounts"):
        out["fold_end_contact_by_part"]["played_classes_read_by_part"] = on_the_pad(res, res_motion["played"])
    sw = c["priv"] / "sweep_full.json"
    if sw.is_file() and json.loads(sw.read_text(encoding="utf-8"))["joint_sha256"] == res["joint_sha256"]:
        r = json.loads(sw.read_text(encoding="utf-8"))
        out["binding_poses_fine_sweep"] = {
            "poses": sweep_summary(r),
            "sampling": f"the poses the played stage classed binding, and the nominal pose, from {r['sweep_deg'][0]:g} to {r['sweep_deg'][1]:g} deg in "
                        f"{r['sweep_deg'][2]:g} deg steps: the pad and the rest of the outer body each against the inner body",
            "on_the_facet": "the pad's overlap, its edges sampled, lies inside the facet's span along its plane and not beyond the plane (inside "
                            "the inner body, under the facet): the plane and span are clevis' own stop line, checked on its facet solid"}
    return out


PAD_CONTACT = "folded stop: the pad"


def relabel(out: dict, c) -> dict:
    """The played lists' contact names where the decomposition shows the state's overlap is the pad's alone (the rest of the outer body
    clear at that pose and angle) and that pose's first contact is the pad on its facet: named the folded stop; the location rule's
    name is kept beside it."""
    if "played" not in out:
        return out
    res = _contacts(c)
    rest, facet = {}, {p["pose"]: (p.get("pad_at") or {}).get("on_the_facet") is True and p.get("first") == "pad" for p in res["poses"].values()}
    for p in res["poses"].values():
        if p.get("first_blocked_deg") is not None and p.get("rest_mm3") is not None:
            rest[(p["pose"], alt.cd.rounded(p["first_blocked_deg"], 3))] = p["rest_mm3"]
        for a, v, _ in p.get("rest_past", []):
            rest[(p["pose"], alt.cd.rounded(a, 3))] = v
    n = 0
    for key in ("reduced_float", "binding", "nominal_fold_end"):
        for e in out["played"].get(key, []):
            v = rest.get((e["pose"], e["fold_deg"]))
            if e["fold_deg"] < START_DEG:
                continue
            if v is not None and v <= res["overlap_threshold_mm3"] and facet.get(e["pose"]):
                e.update(contact=PAD_CONTACT, location_rule_contact=e["contact"], reading="the designed folded stop", location_rule_reading=e.get("reading"))
                n += 1
            else:
                e["contact_by_part"] = ("not decomposed" if v is None else "the rest of the outer body overlaps too" if v > res["overlap_threshold_mm3"]
                                        else "the pose's first contact is not the pad on its facet")
    out["played"]["contacts_renamed_to_the_folded_stop"] = {
        "states": n, "how": "a listed state at or past the start of the contact run whose pose, at that angle, leaves the rest of the outer body (all "
                            "of it but the pad) clear, in a pose whose first contact is the pad on its facet: its overlap is the pad's on the inner "
                            "body. The facet is checked at each pose's first contact (and at every angle of the fine sweep's poses), not at every "
                            "later listed angle. 'location_rule_contact' and 'location_rule_reading' keep the names clevis_motion.classify gave from "
                            "where the overlap's centre lies. The classes (binding, sliding, nominal fold end) are the played stage's own: here they "
                            "say whether the pose stays on the stop without its in-plane float"}
    return out


def solids(key, workers):
    """``r13.solids`` (full blades, private STEP, mass, loads, the nominal fold, the reach) with the stack as installed; the
    placement record then names the knuckle face each end of the stack lies on."""
    import design
    design.clevis_kit = INSTALLED
    r13.solids([key], workers)
    path = PRIVATE / key / "alternative_full.json"
    res = json.loads(path.read_text(encoding="utf-8"))
    st, T = res["placement"]["stack_along_n_mm"], res["placement"]["knuckle_thickness_mm"]
    st.update(head_side_knuckle_face=0.5 * T, nut_side_knuckle_face=-0.5 * T, installed=STACK_NOTE)
    path.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")


# --------------------------------------------------------------------------------------------------- commands
def main(argv):
    ref.HERE, ref.PRIVATE, ref.PLAYED_HOOK = HERE, PRIVATE, jc.dense_angles
    workers = int(next((argv[i + 1] for i, a in enumerate(argv) if a == "--workers"), 3))
    if argv[0] == "contacts":
        return contacts(argv[1], workers)
    if argv[0] == "sweep":
        return sweep(argv[1], workers)
    if argv[0] == "played":
        return r13.played(argv[1:])
    if argv[0] == "solids":
        return solids(argv[1], workers)
    if argv[0] == "tool":
        import importlib
        return importlib.import_module(argv[1]).main(*argv[2:])
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
