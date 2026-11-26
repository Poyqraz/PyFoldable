"""Analytical checks of the single-lug-per-segment joint (one pin, two stacked lugs: single shear, eccentric path).

Not the clevis–tang (double-shear) formulas of ``dynamics/pin_lug.py``. Load path: the distal lug (mid-plane z_d)
hands the in-plane pin force P to the proximal lug (mid-plane z_p) across one shear plane; the lines of action are
a = (t_p + t_d)/2 + g apart, and the joint also carries the in-plane couple M from the equilibrium (offset
centrifugal force, stop force, thrust). Assumptions (stated; simple hand formulas, no stress field):

- pin single shear: P / (π d²/4);
- pin bending: each lug clamps the pin over its thickness, inflection at the gap: M_pin = P a / 2, σ = 32 M_pin/(π d³);
- lug edge bearing (each lug passes P plus half the joint couple into the pin across its thickness, as the
  existing tang check): P/(d t) + 6 (M/2)/(d t²);
- lug net section across the hole (w = 2 R_b): P/((w − d_h) t) + 6 (M/2)/((w − d_h) t²); no stress concentration
  (see ``lug_fea`` for the in-plane peak);
- lug shear-out toward the free edge: P / (2 (R_b − d_h/2) t);
- stop seat pressure: F_stop / (nose width × lug-band height);
- stop roots (nose on the distal, pad on the proximal): a **screening estimate** on the patch through which each stop
  block is fused to its body, measured on the solid (``cad.build``: ``stop_root``). Free body: the block. Its loads
  are the stop force at the seat centroid and the block's own centrifugal load. They are taken to the patch
  centroid as a resultant force R and moment M. Each moment component is spread linearly over the patch,
  6|M_i|/(A·e_i) with e_i the patch's larger extent across axis i (the bending formula of a rectangle, used for the
  torsion component too), and compared with the tensile value; the mean traction |R|/A is compared with the shear
  value; the row reports the mode with the higher utilisation. The nose also keeps the column formula (a cantilever
  from the distal underside to the seat centroid), which is what a fully fused nose reduces to.
  The patch is not a plane section: its area sums faces of different orientation and is an upper bound on the
  weakest section, and no stress concentration, torsion warping or layer anisotropy is included. The estimate is
  therefore **not a bound** in either direction. The only bound is ``stop_root_mean_traction`` (equilibrium only).

Printed allowables are exploratory (``design.MATERIALS``); margins use the safety factor and in-plane (XY) values
because the parts print with the rotor plane on the bed. Every centrifugal stress scales with Ω², so each check
also reports the speed at which it reaches allowable/SF. Preliminary estimates for comparing candidates; they do not
qualify a part.
"""
from __future__ import annotations

import math

import numpy as np

from functools import lru_cache

from .design import MATERIALS, MATERIAL_SOURCE, STEEL, STEEL_SOURCE


@lru_cache(maxsize=64)
def _fe_peak_per_newton(boss_radius, hole_radius, thickness, modulus, poisson):
    """In-plane peak principal stress per newton of pin load (plane-stress Q9 FE, ``lug_fea``; linear in the load)."""
    from .lug_fea import lug_stress
    return lug_stress(boss_radius, hole_radius, thickness, 2.0 * boss_radius, 1.0, E=modulus, nu=poisson,
                      level=2)["peak_max_principal_mpa"]


def _over(load, section):
    """load / section; a loaded block with no fused section has no strength."""
    return load / section if section > 0 else (math.inf if load > 0 else 0.0)


def _block_cf(load, d, root):
    """Centrifugal load of a stop block (a solid box) [N] and its centre [mm], in the blade frame of ``loads``."""
    x0, x1, y0, y1, z0, z1 = root["box_mm"]
    centre = np.array([0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)])
    kg = MATERIALS[d.print_model.material]["density_g_cm3"] * 1e-6 * (x1 - x0) * (y1 - y0) * (z1 - z0)
    om2 = (load["rpm"] * 2.0 * math.pi / 60.0) ** 2
    return om2 * kg * np.array([centre[0], centre[1], 0.0]) / 1000.0, centre


def _stop_root(load, d, meta, key, mat):
    """(stress, allowable) of the screening estimate at one stop root: see the module docstring."""
    root = meta["stop_root"][key]
    x0, x1 = meta["stop_x_mm"]
    z0, z1 = meta["stop_z_mm"]
    seat = np.array([0.5 * (x0 + x1), d.connection.hinge_radius_mm, 0.5 * (z0 + z1)])
    # the pad pushes the nose outboard (+y); the nose pushes the pad inboard
    f_s = np.array([0.0, max(load["stop_force_n"], 0.0) * (1.0 if key == "nose" else -1.0), 0.0])
    f_cf, centre = _block_cf(load, d, root)
    c = np.array(root["centroid_mm"])
    R, M = f_s + f_cf, np.cross(seat - c, f_s) + np.cross(centre - c, f_cf)
    A, e = root["area_mm2"], root["extent_mm"]
    arms = (max(e[1], e[2]), max(e[0], e[2]), max(e[0], e[1]))
    sigma = sum(_over(6.0 * abs(float(m)), A * a) for m, a in zip(M, arms))
    tau = _over(float(np.linalg.norm(R)), A)
    return max((sigma, mat["tensile_xy_mpa"]), (tau, mat["shear_mpa"]), key=lambda x: x[0] / x[1])


def stop_root_mean_traction(load: dict, d, meta) -> dict:
    """The one bound on the stop roots, from equilibrium alone (no stress model), per block:

    - the stop force is at least M_z / (distance from the pin to the far edge of the seat): the seat lies in the
      joint plane through the pin axis, so only its y-force balances the centrifugal moment;
    - the block's own centrifugal load (outboard, +y) adds to it on the nose and opposes it on the pad, so the pad's
      net force is at least the difference, and nothing when the block's load is the larger;
    - that y-force crosses the fused patch, so the mean traction on the patch is at least R_y / A, and the peak
      traction is at least the mean.

    A is an upper bound on the weakest section, which keeps this a lower bound on the traction.
    ``rpm_where_it_reaches_shear_allowable`` is the speed above which that mean traction alone exceeds the assumed
    shear value over the safety factor: under the assumptions below the root cannot be good for more, and it says
    nothing about how much less. It is a conditional ceiling, not a measured one. It needs:

    - the rigid-body load of ``loads`` with the stop as the only thing that balances the moment (frictionless pin,
      no contact between the lug faces or across the relief gap), and the contact inside the seat;
    - the y-force crossing the patch as shear. On these parts the fused faces are the block's aft and top faces,
      parallel to the force; the outboard face is about 1 % of the F1S patch and is ignored;
    - the material table's single shear value, which is exploratory; the top face is loaded in interlayer shear,
      where a printed part is weaker than that value, not stronger.

    None for a case with aerodynamic forces (no Ω² scaling) or with no load or no fused section."""
    c = d.connection
    lever = c.pin_x_mm - meta["stop_x_mm"][0]
    if not lever > 0:
        raise ValueError("The stop seat must lie ahead of the pin.")
    f_min = max(load["deploy_moment_nmm"], 0.0) / lever
    shear, sf = MATERIALS[d.print_model.material]["shear_mpa"], d.operating.safety_factor
    out = {}
    for key in ("nose", "pad"):
        root = meta["stop_root"][key]
        cf_y = float(_block_cf(load, d, root)[0][1])
        r_y = f_min + cf_y if key == "nose" else max(f_min - cf_y, 0.0)      # the true stop force is ≥ f_min
        t = _over(r_y, root["area_mm2"])
        limit = None
        if t > 0 and math.isfinite(t) and not load["aero_included"]:
            limit = load["rpm"] * math.sqrt(shear / (sf * t))
        out[key] = {"stop_force_min_n": f_min, "mean_traction_mpa": t, "rpm_where_it_reaches_shear_allowable": limit}
    return out


def checks(load: dict, d, meta) -> list[dict]:
    c, pm = d.connection, d.print_model
    mat = MATERIALS[pm.material]
    P = load["pin_force_inplane_n"]
    M = load["pin_couple_inplane_nmm"]
    dp, dh, Rb = c.pin_diameter_mm, d.hole_diameter_mm, c.boss_radius_mm
    tp, td = d.lug_thicknesses_mm
    a = d.lug_midplane_offset_mm
    x0, x1 = meta["stop_x_mm"]
    z0, z1 = meta["stop_z_mm"]
    nose_w, seat_h = x1 - x0, z1 - z0
    nose_lever = meta["nose_z_mm"][1] - 0.5 * (z0 + z1)        # seat centroid to the nose root (distal underside)
    f_stop = max(load["stop_force_n"], 0.0)
    column = (6.0 * f_stop * nose_lever / (nose_w * c.nose_depth_mm ** 2), mat["tensile_xy_mpa"])
    nose = max(column, _stop_root(load, d, meta, "nose", mat), key=lambda x: x[0] / x[1])
    pad = _stop_root(load, d, meta, "pad", mat)
    rows = [
        ("pin_shear", "Pim tek kesme", P / (math.pi * dp * dp / 4), STEEL["shear_mpa"], STEEL_SOURCE),
        ("pin_bending", "Pim eğilmesi (P·a/2)", 32 * (P * a / 2) / (math.pi * dp ** 3), STEEL["bending_mpa"], STEEL_SOURCE),
    ]
    for name, t in (("proksimal", tp), ("distal", td)):
        rows += [
            (f"bearing_{name}", f"Yatak basıncı ({name} lug)", P / (dh * t) + 6 * (M / 2) / (dh * t * t),
             mat["bearing_mpa"], MATERIAL_SOURCE),
            (f"net_{name}", f"Net kesit çekme+eğilme ({name} lug)",
             P / ((2 * Rb - dh) * t) + 6 * (M / 2) / ((2 * Rb - dh) * t * t), mat["tensile_xy_mpa"], MATERIAL_SOURCE),
            (f"shear_out_{name}", f"Kenar yırtılması ({name} lug)", P / (2 * (Rb - dh / 2) * t), mat["shear_mpa"],
             MATERIAL_SOURCE),
            (f"fe_peak_{name}", f"FE düzlem-içi tepe gerilme, delik kenarı ({name} lug; eğilme hariç)",
             P * _fe_peak_per_newton(Rb, dh / 2, t, mat["modulus_mpa"], mat["poisson"]), mat["tensile_xy_mpa"],
             MATERIAL_SOURCE),
        ]
    rows += [
        ("stop_seat", "Stop yüzeyi basıncı", f_stop / (nose_w * seat_h), mat["compressive_mpa"], MATERIAL_SOURCE),
        ("stop_nose_root", "Stop burnu kökü (tarama tahmini; katıda ölçülen kök yaması)", *nose, MATERIAL_SOURCE),
        ("stop_pad_root", "Stop pedi kökü (tarama tahmini; katıda ölçülen kök yaması)", *pad, MATERIAL_SOURCE),
    ]
    sf = d.operating.safety_factor
    out = []
    for key, label, sigma, allow, source in rows:
        limit = None
        if sigma > 0 and not load["aero_included"]:
            limit = load["rpm"] * math.sqrt(allow / (sf * sigma))
        out.append({"key": key, "label": label, "stress_mpa": sigma, "allowable_mpa": allow,
                    "margin": allow / (sf * sigma) - 1.0 if sigma > 0 else None,
                    "rpm_limit": limit, "source": source})
    return out


def governing(rows):
    lim = [r for r in rows if r["rpm_limit"] is not None]
    return min(lim, key=lambda r: r["rpm_limit"]) if lim else None


SCOPE = ("Ön analitik tahmin: tek lug/tek kesme el formülleri, keşif malzeme değerleri ve güvenlik katsayısı; "
         "gerilme yığılması (düzlem içi FE ayrı), temas, sürtünme, yorulma ve baskı anizotropisi yok. "
         "Parça niteliklendirmesi değildir.")
