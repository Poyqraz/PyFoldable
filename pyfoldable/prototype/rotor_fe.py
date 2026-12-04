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


def usable(run: dict, case: dict) -> dict:
    """Whether a stored run may be read as a solution of this case. An earlier model's run, a run of another case, a
    failed run and a run whose loads do not check are kept in the record and never counted."""
    if run.get("model") != MODEL_KIND:
        return {"usable": False, "reasons": ["not a run of contact model 3 (an earlier, single-tab model)"]}
    reasons = []
    if run.get("case_sha256") != case["sha256"]:
        reasons.append(f"another load case ({str(run.get('case_sha256'))[:12]}, wanted {case['sha256'][:12]})")
    if not run.get("converged"):
        reasons.append("did not converge: " + str(run.get("error") or "solver or equilibrium check")[:160])
    for name, c in (run.get("checks") or {}).items():
        if not c.get("ok"):
            reasons.append(f"{name.replace('_', ' ')}: {', '.join(c.get('failed') or ['not checked'])}")
    if not run.get("checks"):
        reasons.append("loads not checked")
    return {"usable": not reasons, "reasons": reasons}


def utilisation(demand: dict, allowables: dict, safety_factor: float) -> dict:
    """Ratios for the criteria that have a declared allowable, each with and without the safety factor. Compression
    across the layers and shear on the layer plane are demands only: no allowable is declared for them."""
    limit = {"in_plane_tension": allowables["in_plane_mpa"], "across_layer_tension": allowables["interlayer_mpa"]}
    crit = {k: {**demand[k], "allowable_mpa": lim, "ratio_to_allowable": demand[k]["mpa"] / lim,
                "utilisation_with_safety_factor": safety_factor * demand[k]["mpa"] / lim} for k, lim in limit.items() if k in demand}
    top = max(crit, key=lambda k: crit[k]["ratio_to_allowable"]) if crit else None
    return {"safety_factor": safety_factor, "criteria": crit, "governing": None if top is None else {"criterion": top, **crit[top]},
            "not_assessed": {"across_layer_compression": "no declared allowable", "interlayer_shear": "no declared allowable",
                             "creep": "not modelled", "fatigue": "not modelled"}}


def mesh_verdict(values, sizes) -> dict:
    """``MESH_CRITERION`` applied to one fixed-region quantity over mesh levels (coarse to fine)."""
    vals = list(values)
    out = {"values": vals, "sizes_mm": list(sizes), "criterion": MESH_CRITERION["rule"], "last_step_percent": None, "previous_step_percent": None}
    if len(vals) < MESH_CRITERION["levels"] or any(v is None or not math.isfinite(v) for v in vals):
        return {**out, "verdict": "insufficient levels", "why": "fewer than three solved levels with a finite value (a failed level is not passed over)"}
    steps = [100.0 * (b - a) / abs(a) if a else math.inf for a, b in zip(vals[:-1], vals[1:])]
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
