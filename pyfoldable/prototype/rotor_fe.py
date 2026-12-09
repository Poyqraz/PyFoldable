"""Load transfer, case identity and summary rules of the rotor-equivalent contact model of a clevis joint.

Pure numpy, no CAD and no solver: the contact tools (``reports/.../rotor_loads_20261203/tools``) and the tests use it.

A loading is a *wrench*: six signed components ``[Fx, Fy, Fz, Mx, My, Mz]`` (N, N·mm) **about a stated point** in a
stated frame. The hinge frame is x = u (chord, toward the trailing edge), y = v (span, outboard), z = w (pin axis),
origin at the pin point P. Two purposes are kept apart and never relabelled:

- ``rotor_equivalent``: the external centrifugal and aerodynamic loads of the outer blade (``external_wrench``), not a
  pin or stop reaction that was already balanced by hand. Contact decides how pin and stop share it;
- ``fixture``: what a real fixture applies at its attachment point. The earlier single-tab force is one
  (``single_tab_wrench``); it cannot carry a general six-component resultant.

Nothing here is a strength bound or a permitted speed. Allowables are whatever the caller declares.
"""
from __future__ import annotations

import hashlib
import json
import math
import re

import numpy as np

COMPONENTS = ("Fx", "Fy", "Fz", "Mx", "My", "Mz")
UNITS = ["N", "N", "N", "N.mm", "N.mm", "N.mm"]
HINGE_FRAME = "hinge frame: x = u (chord, toward the trailing edge), y = v (span, outboard), z = w (pin axis)"
MODEL_KIND = "pyfoldable.prototype.contact_model/3"
CASE_KIND = "pyfoldable.prototype.contact_load_case/1"
PURPOSES = ("rotor_equivalent", "fixture")
# declared before any run is read: a load component agrees within 1 % of the load's scale, or within the absolute
# value when the scale is small (a near-zero component has no meaningful ratio to itself)
TOLERANCE = {"relative": 0.01, "abs_force_n": 0.02, "abs_moment_nmm": 0.5}
# equilibrium of a solved run (applied against reacted): the solver stops at a residual of 0.5 % of the force, which at the
# specimen's lever arms is about 1.5 % of the applied moment, so this check cannot be tighter than the solve
EQUILIBRIUM_TOLERANCE = {"relative": 0.02, "abs_force_n": 0.05, "abs_moment_nmm": 1.0}
SUPPORT_SHARE = 0.02          # weak springs and released hold nodes may carry at most this share of the load, summed node by node
FREE_BODY_LIMIT = 0.02        # the tongue and the pin, each under its contact sums, may be this share of the load out of balance
# the evidence contract of a model-3 run: these checks, each about two points, each with at most its declared tolerance
REQUIRED_CHECKS = ("intended_vs_applied", "applied_vs_reacted")
REQUIRED_TOLERANCE = {"intended_vs_applied": TOLERANCE, "applied_vs_reacted": EQUILIBRIUM_TOLERANCE}
PHYSICAL_KIND = "pyfoldable.prototype.contact_physical_case/1"
MESH_KIND = "pyfoldable.prototype.contact_mesh/1"
MODEL_REVISION = "contact_model/3 r2"      # r2 (2026-12-04): head and retainer sizes and seats from the case file, runs carry their physical case
LEVEL_RATIO = 0.9             # a mesh level counts as a refinement when its region size is at most this share of the level before
SECOND_POINT = (10.0, -20.0, 5.0)   # the loads are also compared about this point of the hinge frame, where the translation term is not zero
# declared before the mesh studies are read
MESH_CRITERION = {"levels": 3, "last_step_percent": 5.0, "noise_percent": 1.0,
                  "rule": "at least three solved levels of one fixed-region quantity; the last step is at most 5 % and not larger than the "
                          "step before it (unless both are within 1 %). A value below an allowable is not convergence."}


def wrench(force, moment=(0.0, 0.0, 0.0), at=(0.0, 0.0, 0.0), about=(0.0, 0.0, 0.0)) -> np.ndarray:
    """Six components about ``about`` of a force acting at ``at`` together with a free moment."""
    f = np.asarray(force, dtype=float)
    return np.concatenate([f, np.asarray(moment, dtype=float) + np.cross(np.asarray(at, dtype=float) - np.asarray(about, dtype=float), f)])


def about(w, origin, to) -> np.ndarray:
    """The same loading, given about ``origin``, taken about ``to``: the moment gains (origin − to) × F."""
    w = np.asarray(w, dtype=float)
    return np.concatenate([w[:3], w[3:] + np.cross(np.asarray(origin, dtype=float) - np.asarray(to, dtype=float), w[:3])])


def resultant(points, forces, about=(0.0, 0.0, 0.0)) -> np.ndarray:           # noqa: A002  (the point the moment is taken about)
    """Force and moment sum of nodal forces at their points."""
    p, f = np.asarray(points, dtype=float), np.asarray(forces, dtype=float)
    return np.concatenate([f.sum(axis=0), np.cross(p - np.asarray(about, dtype=float), f).sum(axis=0)])


def pilot_load(w, origin, pilot):
    """Force and moment to put on a pilot point so that the loading about ``origin`` is ``w``."""
    moved = about(w, origin, pilot)
    return moved[:3], moved[3:]


def coupling_forces(arms, force, moment) -> np.ndarray:
    """Nodal forces of a force-distributing coupling with equal weights: their sum is ``force`` and their moment about
    the pilot, taken with ``arms`` (node minus pilot, the pilot at the nodes' centroid), is ``moment``.

    Which arms are used is the point. A linear constraint (RBE3) keeps the arms of the undeformed model; once the
    coupled patch has rotated by theta the forces then carry sum (u_i - mean u) x f_i more than the load has, about
    J (theta x omega) with J = sum r r^T and omega the solution below. The contact runs of 2026-12-05 failed their balance
    by exactly that (8 to 10 N.mm about the span axis at a 4 degree rotation). The arms of the displaced patch close it."""
    r, f, m = np.asarray(arms, dtype=float), np.asarray(force, dtype=float), np.asarray(moment, dtype=float)
    if np.abs(r.mean(axis=0)).max() > 1e-6 * max(float(np.abs(r).max()), 1.0):
        raise ValueError("The arms are taken from the pilot at the centroid of the coupled nodes.")
    inertia = np.einsum("ij,ij->", r, r) * np.eye(3) - r.T @ r
    omega = np.linalg.lstsq(inertia, m, rcond=1e-9)[0]
    out = f / len(r) + np.cross(omega, r)
    if not np.allclose(np.cross(r, out).sum(axis=0), m, rtol=1e-6, atol=1e-9 * max(float(np.abs(m).max()), 1.0)):
        raise ValueError("The coupled nodes cannot carry this moment (all on one line about which it turns).")
    return out


def failure_class(error: str, log: str) -> str:
    """Why a run ended, from the exception text and the solver's own log. The solver exits when a load step does not
    converge, which reaches the caller as a lost connection, and every log mentions memory: so its own convergence
    message is looked for before anything is called a process or resource failure."""
    low = log.lower()
    if "assembled load" in error:
        return "load check before the solve"
    if re.search(r"not converge|did not converge|unconverged|minimum time step|time step size .* below|highly distorted|excessive distortion", low):
        return "nonlinear convergence (the solver log reports it)"
    if re.search(r"not enough memory|insufficient memory|memory allocation|out of memory|licens|disk (is )?full|i/o error|cannot open", low):
        return "process or resource (memory, licence or file error in the solver log)"
    return "unclassified: the solver ended without a convergence, memory or licence message in its log"


def external_wrench(load: dict, frame: dict) -> dict:
    """The outer blade's external loads about the pin point, in the hinge frame, from ``clevis.loads`` called with the
    complete aerodynamic resultant (zeros for a centrifugal-only case): centrifugal field plus aerodynamic force and
    moment. The stop and pin reactions of that record are not used."""
    keys = ("cf_force_vector_n", "cf_moment_about_pin_nmm", "aero_force_n", "aero_moment_about_pin_nmm")
    if any(k not in load for k in keys):
        raise ValueError("The external resultant needs the complete load record (clevis.loads with aero_force_n and aero_moment_nmm); "
                         "a pin or stop reaction is not an external load.")
    axes = np.array([frame["e1"], frame["e2"], frame["n"]], dtype=float)
    if not np.allclose(axes @ axes.T, np.eye(3), atol=1e-9) or np.linalg.det(axes) < 0:
        raise ValueError("The hinge axes are not a right-handed orthonormal frame.")
    parts = {name: np.concatenate([axes @ np.asarray(load[f], dtype=float), axes @ np.asarray(load[m], dtype=float)])
             for name, f, m in (("centrifugal", keys[0], keys[1]), ("aerodynamic", keys[2], keys[3]))}
    return {"components": (parts["centrifugal"] + parts["aerodynamic"]).tolist(), "names": list(COMPONENTS), "units": list(UNITS),
            "frame": HINGE_FRAME, "about": "pin point P", "pin_point_blade_frame_mm": [float(v) for v in frame["P"]], "rpm": load.get("rpm"),
            "parts": {k: v.tolist() for k, v in parts.items()},
            "source": "external loads of the outer blade (centrifugal field of the solid's own mass, complete aerodynamic resultant); "
                      "no stop or pin reaction"}


def seating_moment(w, fold: int) -> float:
    """Moment that presses the blade on its stop (> 0: seated), as ``clevis.loads`` defines it: −fold × Mz."""
    return float(-fold * np.asarray(w, dtype=float)[5])


def single_tab_wrench(pin_force_n: float, seating_moment_nmm: float, chord_couple_nmm: float, lever_mm: float, fold: int) -> np.ndarray:
    """What the earlier fixture loading puts on the joint: one force on the span line at the tab lever."""
    force = [fold * seating_moment_nmm / lever_mm, pin_force_n, chord_couple_nmm / lever_mm]
    return wrench(force, at=[0.0, lever_mm, 0.0])


def compare(intended, actual, force_scale_n: float, moment_scale_nmm: float, tolerance: dict | None = None) -> dict:
    """Component by component: actual − intended against max(absolute tolerance, relative tolerance × scale)."""
    tol = tolerance or TOLERANCE
    a, b = np.asarray(intended, dtype=float), np.asarray(actual, dtype=float)
    if a.shape != (6,) or b.shape != (6,):
        raise ValueError("A loading has six components.")
    limit = np.array([max(tol["abs_force_n"], tol["relative"] * force_scale_n)] * 3 + [max(tol["abs_moment_nmm"], tol["relative"] * moment_scale_nmm)] * 3)
    err = b - a
    failed = [n for n, e, lim in zip(COMPONENTS, err, limit) if not abs(e) <= lim]       # a NaN fails
    return {"ok": not failed, "failed": failed, "intended": a.tolist(), "actual": b.tolist(), "error": err.tolist(), "limit": limit.tolist(),
            "tolerance": dict(tol), "force_scale_n": force_scale_n, "moment_scale_nmm": moment_scale_nmm}


def load_case(*, candidate: str, joint_sha256: str, specimen_sha256: str, purpose: str, wrench, origin_mm, retention: str, pin: dict,   # noqa: A002
              source: str, **more) -> dict:
    """One load case with its identity: the candidate and specimen, the purpose, the six components and their origin,
    the pin and how it is retained. A run is tied to the case by this hash."""
    w = [float(v) for v in wrench]
    if len(w) != 6 or not all(math.isfinite(v) for v in w):
        raise ValueError("A load case needs six finite components [Fx, Fy, Fz, Mx, My, Mz].")
    if purpose not in PURPOSES:
        raise ValueError(f"purpose is one of {PURPOSES}")
    key = {"kind": CASE_KIND, "candidate": candidate, "joint_sha256": joint_sha256, "specimen_sha256": specimen_sha256, "purpose": purpose,
           "wrench": [round(v, 9) for v in w], "origin_mm": [round(float(v), 9) for v in origin_mm], "retention": retention,
           "pin": {"material": pin["material"], "diameter_mm": round(float(pin["diameter_mm"]), 6)}}
    return {**key, "wrench": w, "names": list(COMPONENTS), "units": list(UNITS), "frame": HINGE_FRAME, "source": source, **more,
            "sha256": hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()}


def physical_case(*, case_sha256: str, specimen_sha256: str, geometry: dict, pin: dict, retention: dict | None, friction: float, material: dict,
                  load_application: dict, boundary: dict, implementation: str = MODEL_REVISION) -> dict:
    """Identity of the physical model a run solves: the load case and everything else that changes the answer without
    changing the six components: the solids actually read, the pin and its hole, the head and the retainer with their
    axial travel (``None``: the pin is held at a node), friction, stiffness model and print axes, where the load acts
    and how it follows the blade, the coupling, the clamp. A mesh is not part of it (``mesh_identity``)."""
    key = {"kind": PHYSICAL_KIND, "implementation": implementation, "case_sha256": case_sha256, "specimen_sha256": specimen_sha256, "geometry": geometry,
           "pin": pin, "retention": retention, "friction": friction, "material": material, "load_application": load_application, "boundary": boundary}
    key = json.loads(json.dumps(key, sort_keys=True, default=float))                 # tuples and numpy numbers as plain JSON values
    return {**key, "sha256": hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()}


def mesh_identity(physical_sha256: str, **mesh) -> dict:
    """Identity of one run of a physical case: the case and the mesh sizes asked for. Levels of a mesh study share the
    physical case and differ here."""
    key = json.loads(json.dumps({"kind": MESH_KIND, "physical_sha256": physical_sha256, "mesh": mesh}, sort_keys=True, default=float))
    return {**key, "sha256": hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()}


def _six(x):
    """Six finite numbers, or None."""
    try:
        v = [float(t) for t in x]
    except (TypeError, ValueError):
        return None
    return v if len(v) == 6 and all(math.isfinite(t) for t in v) else None


def _ratio(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) else None


def _load_check(name: str, c, declared: dict, scales: tuple) -> list[str]:
    """One stored load check judged again from its own numbers, about both points. The stored values are rounded to five
    figures, so a component may exceed its limit by that rounding and no more. ``scales``: the case's own force and
    moment scale; a check judged against a larger one is refused, and so is one whose second-point load is not its
    first-point load taken about the model's second point."""
    label = name.replace("_", " ")
    if not isinstance(c, dict):
        return [f"{label}: malformed (not a record)"]
    out = []
    first, second = _six(c.get("intended")), _six((c.get("second_point") or {}).get("intended")) if isinstance(c.get("second_point"), dict) else None
    if first is not None and second is not None:
        want = about(first, (0.0, 0.0, 0.0), SECOND_POINT)
        if np.any(np.abs(np.asarray(second) - want) > 1e-3 * np.maximum(np.abs(want), 1.0)):
            out.append(f"{label}: its second point is not the model's, or its load there is not the load checked about the origin")
    for where, part in (("origin", c), ("second point", c.get("second_point"))):
        if not isinstance(part, dict):
            out.append(f"{label}: missing about the {where}")
            continue
        a, b = _six(part.get("intended")), _six(part.get("actual"))
        tol, fs, ms = part.get("tolerance"), _ratio(part.get("force_scale_n")), _ratio(part.get("moment_scale_nmm"))
        if a is None or b is None:
            out.append(f"{label}: no six finite components about the {where}")
            continue
        if not isinstance(tol, dict) or any(_ratio(tol.get(k)) is None for k in declared) or fs is None or ms is None or fs <= 0 or ms <= 0:
            out.append(f"{label}: tolerance or load scale missing about the {where}")
            continue
        if any(tol[k] > declared[k] * (1.0 + 1e-9) for k in declared):
            out.append(f"{label}: judged with a looser tolerance than the declared one about the {where}")
            continue
        if fs > scales[0] * (1.0 + 1e-3) or ms > scales[1] * (1.0 + 1e-3):
            out.append(f"{label}: judged against a larger load scale than the case's own about the {where}")
            continue
        limit = [max(declared["abs_force_n"], declared["relative"] * fs)] * 3 + [max(declared["abs_moment_nmm"], declared["relative"] * ms)] * 3
        failed = [n for n, x, y, lim in zip(COMPONENTS, a, b, limit) if abs(y - x) > lim + 1e-4 * max(abs(x), abs(y), 1.0)]
        if failed and part.get("ok"):
            out.append(f"{label}: the stored flag contradicts the stored numbers about the {where} ({', '.join(failed)})")
        elif failed or not part.get("ok"):
            out.append(f"{label}: {', '.join(failed or part.get('failed') or ['flagged as failed'])} about the {where}")
    if not out and not c.get("ok"):
        out.append(f"{label}: {', '.join(c.get('failed') or ['flagged as failed'])}")
    return out


def _recorded_against(run: dict, physical: dict) -> list[str]:
    """A run without a stored physical-case identity, compared with the case by the fields it recorded itself."""
    out = []

    def differ(what, got, want, tol=1e-6):
        try:
            same = got is not None and want is not None and all(abs(float(g) - float(w)) <= tol for g, w in zip(np.ravel(got), np.ravel(want), strict=True))
        except (TypeError, ValueError):
            same = got == want and got is not None
        if not same:
            out.append(f"{what}: the run recorded {got!r}, the case has {want!r}")

    pin, ret, load = run.get("pin") or {}, run.get("retention") or {}, run.get("load") or {}
    differ("pin diameter", pin.get("diameter_mm"), physical["pin"]["diameter_mm"])
    differ("pin material", pin.get("material"), physical["pin"]["material"])
    differ("friction", run.get("friction"), physical["friction"])
    differ("material model", run.get("material_model"), physical["material"]["model"])
    want, hw = physical["retention"], ret.get("hardware")
    if (want is None) != (hw is None):
        out.append("retention: the run and the case hold the pin differently")
    elif want is not None:
        for part, field in (("head", "diameter_mm"), ("head", "height_mm"), ("clip", "outer_diameter_mm"), ("clip", "thickness_mm")):
            differ(f"{part} {field.replace('_mm', '').replace('_', ' ')}", (hw.get(part) or {}).get(field), want[part][field])
        for field in ("axial_gap_mm", "head_gap_mm", "pin_end_mm"):
            differ(field.replace("_mm", "").replace("_", " "), hw.get(field), want[field])
    app = physical["load_application"]
    differ("load point", load.get("load_at_mm"), app.get("at_mm") if app.get("load_at") == "cg" else load.get("pilot_at_mm"), tol=2e-3)
    differ("coupling region", load.get("coupling"), app["coupling"])
    if app["coupling_nodes"] is not None:                # a tab-hole coupling takes the hole's own nodes: their number follows the mesh
        got = load.get("coupling_nodes")                 # the tool couples the number asked for, or every node of a region that has fewer
        if not (isinstance(got, int) and 0 < got <= app["coupling_nodes"]):
            differ("coupling nodes", got, app["coupling_nodes"])
    # the first runs had one coupling and did not name it: their own input text carries the RBE3 command
    link, deck = str(load.get("link") or ""), str((run.get("apdl") or {}).get("prep") or "")
    differ("coupling link", "spider" if link.startswith("beam spider") else "rbe3" if link.startswith("RBE3") or "\nRBE3," in deck else None, app["link"])
    return out


def usable(run: dict, case: dict, physical: dict | None = None, strict: bool = False) -> dict:
    """Whether a stored run may be read as a solution of this case. An earlier model's run, a run of another case, a
    failed run and a run whose evidence is missing, malformed or contradictory are kept in the record and never counted.

    The evidence of a model-3 run is a fixed contract, not whatever the record happens to hold: every load step
    converged; intended against applied and applied against reacted, six components about the origin and about a second
    point, judged again here from the stored numbers with the declared tolerances; the share the weak supports carry;
    the tongue and the pin as free bodies. ``physical`` (``physical_case``) also ties the run to its hardware, load
    point and solids: by its stored identity, or for a run that predates stored identities by the fields it recorded
    (``strict`` refuses those)."""
    if run.get("model") != MODEL_KIND:
        return {"usable": False, "reasons": ["not a run of contact model 3 (an earlier, single-tab model)"]}
    reasons = []
    if run.get("case_sha256") != case["sha256"]:
        reasons.append(f"another load case ({str(run.get('case_sha256'))[:12]}, wanted {case['sha256'][:12]})")
    if run.get("error"):
        return {"usable": False, "reasons": reasons + ["did not converge: " + str(run["error"])[:160]]}
    steps = run.get("solver_converged")
    if not isinstance(steps, list) or len(steps) < 3 or not all(isinstance(s, bool) for s in steps):
        reasons.append("no solver convergence per load step in the record")
    else:
        reasons += [f"the solver did not converge in load step {k + 1}" for k, s in enumerate(steps) if not s]
    checks = run.get("checks")
    if not isinstance(checks, dict):
        checks = {}
    w = np.asarray(case["wrench"], dtype=float)
    own = (max(float(np.linalg.norm(w[:3])), 1e-9), max(float(np.linalg.norm(w[3:])), 1.0))       # the scales the tool judges against
    for name in REQUIRED_CHECKS:
        if name not in checks:
            reasons.append(f"{name.replace('_', ' ')}: missing from the record")
        else:
            reasons += _load_check(name, checks[name], REQUIRED_TOLERANCE[name], own)
    scale = np.array([max(own[0], 1.0)] * 3 + [own[1]] * 3)
    # intended against applied checks the case's whole load; applied against reacted carries its force (the moment about the fixed
    # origin differs by the load point's travel in a large-displacement run, which is why that check compares displaced positions)
    for name, upto in (("intended_vs_applied", 6), ("applied_vs_reacted", 3)):
        first = checks.get(name)
        if isinstance(first, dict) and _six(first.get("intended")) is not None:
            if np.any(np.abs(np.asarray(first["intended"], dtype=float) - w)[:upto] > 1e-3 * scale[:upto]):
                reasons.append(f"{name.replace('_', ' ')}: the load it checked is not this case's")
    eq, body = run.get("equilibrium"), run.get("free_body")
    for record, keys, limit, what in ((eq, ("spring_force_ratio", "spring_moment_ratio"), SUPPORT_SHARE, "weak supports"),
                                      (body, ("tongue_residual_ratio", "pin_residual_ratio"), FREE_BODY_LIMIT, "free body")):
        for k in keys:
            v = _ratio(record.get(k)) if isinstance(record, dict) else None
            if v is None:
                reasons.append(f"{what}: {k} missing from the record")
            elif v > limit:
                reasons.append(f"{what}: {k} is {v:.3g}, above {limit:g}")
    sign = checks.get("contact_force_sign")
    if not isinstance(sign, dict) or "ok" not in sign:
        reasons.append("contact force sign: missing from the record")
    elif not sign["ok"]:
        reasons.append(f"contact force sign: {', '.join(sign.get('failed') or ['flagged as failed'])}")
    for name, c in checks.items():                    # a check this contract does not name still counts when it fails
        if name not in REQUIRED_CHECKS + ("contact_force_sign",) and not (isinstance(c, dict) and c.get("ok")):
            reasons.append(f"{name.replace('_', ' ')}: failed")
    if not reasons and not run.get("converged"):
        reasons.append("the record says the run did not converge, although every stored check passes")
    identity = None
    if physical is not None:
        if run.get("physical_sha256"):
            identity = "stored physical-case identity"
            if run["physical_sha256"] != physical["sha256"]:
                reasons.append(f"another physical case ({run['physical_sha256'][:12]}, wanted {physical['sha256'][:12]}): hardware, load point, "
                               "solids or coupling differ although the load components may match")
        else:
            identity = "recorded fields only: the run predates stored physical-case identities; the solids it read and its clamp are not in it"
            reasons += _recorded_against(run, physical)
            if strict:
                reasons.append("no stored physical-case identity (a run made before they were stored)")
    return {"usable": not reasons, "reasons": reasons, **({} if identity is None else {"identity": identity})}


# Regions of a model-3 run that are not structure of the joint, with the reason. Everything else in a run's stress record is
# assessed: a zone is never left out because nobody listed it.
ARTIFICIAL_ZONES = {"tongue_coupling_region": "the blade stub's end where the load is coupled in (point loads on sixty nodes): a load "
                                               "introduction, not a joint stress",
                    "pin": "a steel pin: judged by its section resultants, not by the printed bodies' allowables. A printed pin is NOT left out: "
                           "its across-layer tension is a criterion of its own"}
DEMAND_KEYS = {"in_plane_tension": "s_in_plane_max", "across_layer_tension": "s_across_layers_max"}
# A record counts as complete only with these zones: the tongue's hole wall, both whole-body zones and at least one cheek-hole
# zone. A record that lacks one (an older or truncated run, a renamed zone) is not read as "nothing there".
CORE_ZONES = ("tongue_hole", "tongue_part", "clevis_part")
CORE_PREFIXES = ("cheek_hole",)


def demands(run: dict, artificial: dict | None = None) -> dict:
    """The tensile demands of the printed bodies over EVERY structural zone of a run's stress record.

    The earlier aggregation (``clevis_kit.fe_demands``) read a fixed list of zones, which left out the whole
    neighbourhood of the tongue's hole and the two whole-body zones: a positive tension there never reached the
    governing figure. Here a zone counts unless it is named in ``ARTIFICIAL_ZONES``; those are returned with their
    peaks and the reason. A zone at a pin hole is marked ``contact_zone``: its peak sits where the pin bears on a
    hole's rim and has not converged with the mesh in any series so far, so a ratio from it is neither a failure
    prediction nor a margin. Missing, malformed or non-finite data make the run *not assessed*; they never pass."""
    artificial = ARTIFICIAL_ZONES if artificial is None else artificial
    stress = run.get("stress") if isinstance(run, dict) else None
    if not isinstance(stress, dict) or not stress:
        return {"assessed": False, "why": "the run has no stress record"}
    pin = run.get("pin") if isinstance(run.get("pin"), dict) else {}
    printed_pin = pin.get("material") == "pla"                    # an upright printed pin: bending pulls across its layers
    by_zone, excluded, empty, pin_row = {}, {}, [], None
    for name, z in stress.items():
        if z is None:                                        # a zone with no nodes in this geometry
            empty.append(name)
            continue
        vals = {}
        for crit, key in DEMAND_KEYS.items():
            v = z.get(key) if isinstance(z, dict) else None
            if not (isinstance(v, (list, tuple)) and v and _ratio(v[0]) is not None):
                return {"assessed": False, "why": f"zone {name}: {key} is missing or not a finite number"}
            if not all(_ratio(x) is not None or x == 0 for x in v[1:4]):
                return {"assessed": False, "why": f"zone {name}: the place of {key} is not three finite numbers"}
            vals[crit] = {"mpa": float(v[0]), "at_mm": [float(x) for x in v[1:4]]}
        if name == "pin" and printed_pin:
            pin_row = {**vals["across_layer_tension"], "zone": "pin", "contact_zone": False}
        elif name in artificial:
            excluded[name] = {"why": artificial[name], "in_plane_mpa": vals["in_plane_tension"]["mpa"], "across_layers_mpa": vals["across_layer_tension"]["mpa"]}
        else:
            by_zone[name] = vals
    if not by_zone:
        return {"assessed": False, "why": "no structural zone with stresses in the record"}
    absent = [z for z in CORE_ZONES if z not in by_zone] + [p + "_*" for p in CORE_PREFIXES if not any(z.startswith(p) for z in by_zone)]
    if absent:
        return {"assessed": False, "why": f"the stress record has no values for {', '.join(absent)}: a record without them is incomplete, not clean"}
    if printed_pin and pin_row is None:
        return {"assessed": False, "why": "a printed pin without its own stress zone"}
    criteria = {}
    for crit in DEMAND_KEYS:
        top = max(by_zone, key=lambda n: by_zone[n][crit]["mpa"])
        # the same peak is usually also the whole-body zone's: name the most local zone that holds it
        same = [n for n in by_zone if by_zone[n][crit]["mpa"] == by_zone[top][crit]["mpa"]]
        zone = min(same, key=lambda n: (n.endswith("_part"), "hole" not in n, len(n)))
        criteria[crit] = {**by_zone[zone][crit], "zone": zone, "contact_zone": "hole" in zone}
    if pin_row is not None:
        criteria["pin_across_layer_tension"] = pin_row
    return {"assessed": True, "criteria": criteria, "by_zone": {n: {c: v["mpa"] for c, v in z.items()} for n, z in by_zone.items()},
            "excluded": excluded, "empty_zones": sorted(empty),
            "coverage": "every zone of the run's stress record except the excluded ones; whole-body zones (tongue_part, clevis_part) included; "
                        "the clevis within 3 mm of its clamp is outside every zone (a fixed support)"}


def utilisation(demand: dict, allowables: dict, safety_factor: float) -> dict:
    """Ratios for the criteria that have a declared allowable, each with and without the safety factor. Compression
    across the layers and shear on the layer plane are demands only: no allowable is declared for them."""
    limit = {"in_plane_tension": allowables["in_plane_mpa"], "across_layer_tension": allowables["interlayer_mpa"],
             "pin_across_layer_tension": allowables["interlayer_mpa"]}
    if not isinstance(demand, dict) or not any(k in demand for k in limit):
        raise ValueError("not assessed: no tensile demand to judge (missing or malformed stress data is not a pass)")
    crit = {k: {**demand[k], "allowable_mpa": lim, "ratio_to_allowable": demand[k]["mpa"] / lim,
                "utilisation_with_safety_factor": safety_factor * demand[k]["mpa"] / lim} for k, lim in limit.items() if k in demand}
    top = max(crit, key=lambda k: crit[k]["ratio_to_allowable"]) if crit else None
    return {"safety_factor": safety_factor, "criteria": crit, "governing": None if top is None else {"criterion": top, **crit[top]},
            "not_assessed": {"across_layer_compression": "no declared allowable", "interlayer_shear": "no declared allowable",
                             "creep": "not modelled", "fatigue": "not modelled"}}


def mesh_verdict(values, sizes, cases=None, meshes=None, solvers=None) -> dict:
    """``MESH_CRITERION`` applied to one fixed-region quantity over mesh levels (coarse to fine).

    The levels themselves are checked first: one size per value, each size a finite positive element size found in the
    region and at most ``LEVEL_RATIO`` times the one before it (the same mesh three times is not a study, nor is a
    coarsening or a misordered one), and, when given, one physical case over all levels (``cases``), a different
    mesh at each (``meshes``) and the same solver settings at all (``solvers``). A caller that judges stored runs
    passes all three (the summary tool does); without them only the sizes are checked. That is a rule about what
    counts as a level; the convergence criterion is unchanged."""
    vals, sizes = list(values), list(sizes)
    out = {"values": vals, "sizes_mm": sizes, "criterion": MESH_CRITERION["rule"], "last_step_percent": None, "previous_step_percent": None}

    def refuse(why):
        return {**out, "verdict": "not a refinement study", "why": why}
    if len(vals) < MESH_CRITERION["levels"] or any(v is None or not math.isfinite(v) for v in vals):
        return {**out, "verdict": "insufficient levels", "why": "fewer than three solved levels with a finite value (a failed level is not passed over)"}
    if len(sizes) != len(vals):
        return refuse(f"the number of sizes ({len(sizes)}) is not the number of values ({len(vals)})")
    if any(_ratio(s) is None or s <= 0 for s in sizes):
        return refuse("every level needs a finite positive element size found in the region")
    if any(b > LEVEL_RATIO * a for a, b in zip(sizes[:-1], sizes[1:])):
        return refuse(f"the levels are not distinct refinements: each size must be at most {LEVEL_RATIO:g} of the one before ({', '.join(f'{s:.3g}' for s in sizes)} mm)")
    if cases is not None and (len(cases) != len(vals) or any(c is None for c in cases) or len(set(cases)) != 1):
        return refuse("the levels are not runs of one physical case (hardware, load point, solids or coupling differ, or a level does not say)")
    if meshes is not None and (len(meshes) != len(vals) or any(m is None for m in meshes) or len(set(meshes)) != len(vals)):
        return refuse("the levels do not have different meshes")
    if solvers is not None and (len(solvers) != len(vals) or len(set(solvers)) != 1):
        return refuse("the levels were not solved with the same solver settings")
    # a quantity that is zero at two levels has not moved between them (a retainer that carries nothing at every level)
    steps = [0.0 if a == b else 100.0 * (b - a) / abs(a) if a else math.inf for a, b in zip(vals[:-1], vals[1:])]
    last, prev = abs(steps[-1]), abs(steps[-2])
    out.update(last_step_percent=steps[-1], previous_step_percent=steps[-2])
    if last > MESH_CRITERION["last_step_percent"]:
        return {**out, "verdict": "not converged", "why": f"the last step is {steps[-1]:+.1f} %"}
    if last > prev and last > MESH_CRITERION["noise_percent"]:
        return {**out, "verdict": "not converged", "why": f"the steps are growing ({steps[-2]:+.1f} %, then {steps[-1]:+.1f} %)"}
    return {**out, "verdict": "converged", "why": f"last step {steps[-1]:+.1f} % after {steps[-2]:+.1f} %"}


def pin_sections(on_pin: dict, planes_mm, diameter_mm: float) -> dict:
    """Internal resultants of the pin at cross-sections z = const, from the forces the other bodies put on it
    (``on_pin``: name → {"z_mm": where along the axis it acts, "wrench": six components about the origin}).

    A section's resultant is that of all loads beyond it (away from the middle), about the section's centre: axial
    force (tension positive), shear, bending and torque, and the beam stresses of a solid round section. These are
    nominal section values: they say nothing about a local peak at a contact edge or under the head."""
    area, z_mod = math.pi * diameter_mm ** 2 / 4.0, math.pi * diameter_mm ** 3 / 32.0
    total = sum((np.asarray(v["wrench"], dtype=float) for v in on_pin.values()), np.zeros(6))
    sections = []
    for z in planes_mm:
        side = 1.0 if z >= 0 else -1.0
        part = [np.asarray(v["wrench"], dtype=float) for v in on_pin.values() if side * (v["z_mm"] - z) > 0]
        w = about(sum(part, np.zeros(6)), (0.0, 0.0, 0.0), (0.0, 0.0, z))
        axial, shear, bend, torque = side * w[2], math.hypot(w[0], w[1]), math.hypot(w[3], w[4]), abs(w[5])
        sections.append({"z_mm": z, "axial_n": axial, "shear_n": shear, "bending_nmm": bend, "torque_nmm": torque,
                         "stress_mpa": {"axial": axial / area, "bending": bend / z_mod, "tension_max": axial / area + bend / z_mod,
                                        "shear_mean": shear / area, "shear_max": 4.0 * shear / (3.0 * area), "torsion": torque / (2.0 * z_mod)}})
    return {"diameter_mm": diameter_mm, "sections": sections, "free_body_residual_n": float(np.linalg.norm(total[:3])),
            "free_body_residual_nmm": float(np.linalg.norm(total[3:])),
            "note": "nominal beam values on whole sections from the contact forces; local peaks at contact edges and under the head are not in them"}


def retention_class(run: dict) -> dict:
    """How the pin is held along its axis in a run, and what that allows to be said about the pin itself."""
    if (run.get("retention") or {}).get("class") == "head_and_clip_contact":
        return {"class": "head_and_clip_contact", "pin_verdict": "by section resultants; local peaks unresolved",
                "why": "the pin bears on the cheeks' outer faces through a head and a retainer with their axial clearance; its axial, shear and "
                       "bending resultants are recovered on whole sections"}
    if (run.get("springs") or {}).get("pin_nodes_at_mm"):
        return {"class": "single_node_axial_hold", "pin_verdict": "none",
                "why": "the pin is held along its axis at one end node. A stress near that node is a point-support stress, and leaving it out "
                       "by a distance rule is not evidence that the peak is harmless or that the rest of the pin passes"}
    return {"class": "unknown", "pin_verdict": "none", "why": "the run does not say how the pin is retained"}
