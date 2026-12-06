"""The hub-to-inner-blade load path: a collared root shank on each inner blade, clamped in a split hub. Solids and hand checks.

    ./venv/bin/python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/hub.py B3

Until now the hub was a placeholder cylinder that each blade root ran 1.5 mm into. Here each inner blade gets a round
root shank along the span with a collar at its inboard end; the hub is two halves split on the plane through the two
shank axes, with sockets for shank and collar, clamped by through bolts. The collar's shoulder carries the blade's
centrifugal force into the hub; the shank carries bending and, by a flat on the collar against a flat in the socket,
the pitching moment. The shank runs on outboard as a tapered spar through the thin root of the blade.

Why modular and not one piece: hub and two inner blades in one print would be 462 mm long; the declared bed is 256 mm.

The motor side is a set of PARAMETERS (shaft bore, bolt circle, bolt size), not a design: no shaft fit and no motor
installation is qualified here. Nothing is a strength bound. Reads the revision's private inner blade
(``outputs/private/fold_dynamics_20261205/<KEY>/step/ic_kanat.step``), writes ``ic_kanat_kok.step``, ``gobek_alt.step``,
``gobek_ust.step`` beside it and the public ``hub_<KEY>.json`` (sizes chosen here, masses, hand checks; the root's place on
the source-derived blade stays private).
"""
import hashlib
import json
import math
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent))
import rev  # noqa: E402
from rev import alt  # noqa: E402
from pyfoldable.prototype import cad, clevis, mass  # noqa: E402
from pyfoldable.prototype.design import MATERIALS  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
SHANK_D, COLLAR_D, COLLAR_L = 16.0, 22.0, 5.0                 # root shank, its collar, the collar's length along the span
R_IN, R_SOCKET, R_SPAR = 8.0, 28.0, 50.0                      # shank from here; hub socket to here; tapered spar ends here (radii from the rotor axis)
SPAR_TIP_D = 6.0
FLAT = 1.5                                                    # depth of the flat on the collar (sets the pitch, carries the pitching moment)
FIT = 0.15                                                    # socket clearance on radius: a sliding fit to be confirmed on a print
HUB_D, HUB_H = 66.0, 24.0
# The shank axes are not on a diameter (each lies at mid chord of its blade root, to one side of the rotor axis), so the hole patterns are
# turned to where a screw passes clear of both roots (hole_clash; scanned in 10 degree steps with half a millimetre of wall).
CLAMP = {"bolt": "M4", "count": 4, "circle_mm": 54.0, "hole_mm": 4.3, "angle_deg": 60.0}
MOTOR = {"shaft_bore_mm": 8.0, "bolt_circle_mm": 25.0, "bolts": "4 x M3", "bolt_hole_mm": 3.2, "angle_deg": 70.0,
         "status": "PARAMETERS, not a design: the motor's shaft and bolt pattern are not known; no shaft fit is qualified"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hole_clash(b3d, root, zc: float) -> dict:
    """What a screw through each hub hole would cut out of the two blade roots [mm3]: the holes are voids in the hub, so the
    hub-against-root overlap cannot see a screw that has to pass through a shank or a collar."""
    turn = lambda s: s.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
    out = {}
    for name, circle, hole, angles in (("motor", MOTOR["bolt_circle_mm"], MOTOR["bolt_hole_mm"], [MOTOR["angle_deg"] + 90.0 * k for k in range(4)]),
                                       ("clamp", CLAMP["circle_mm"], CLAMP["hole_mm"], [CLAMP["angle_deg"] + 360.0 * k / CLAMP["count"] for k in range(CLAMP["count"])])):
        rows = {}
        for a in angles:
            cyl = b3d.Pos(0.5 * circle * math.cos(math.radians(a)), 0.5 * circle * math.sin(math.radians(a)), zc - HUB_H) * b3d.Solid.make_cylinder(0.5 * hole, 2.0 * HUB_H)
            rows[f"{a:g} deg"] = clevis.volume(clevis._bool("&", cyl, root)) + clevis.volume(clevis._bool("&", cyl, turn(root)))
        out[name] = rows
    return out


def check(key: str):
    """The hole check alone on the stored root: the STEP files are not written again."""
    b3d = cad._b3d()
    out = rev.context(key)["out"]
    root = b3d.import_step(str(out / "step" / "ic_kanat_kok.step")).solids()[0]
    zc = json.loads((out / "hub_private.json").read_text(encoding="utf-8"))["shank_axis_z_mm"]
    doc = json.loads((HERE / f"hub_{key}.json").read_text(encoding="utf-8"))
    doc["holes_against_the_roots_mm3"] = clash_record(hole_clash(b3d, root, zc))
    (HERE / f"hub_{key}.json").write_text(json.dumps(doc, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    print(key, doc["holes_against_the_roots_mm3"])


def clash_record(clash: dict) -> dict:
    hit = sorted(a for a, v in clash["motor"].items() if v > 1e-6)
    return {"what": "a cylinder of each hole's diameter through the hub's height against both blade roots (0: a screw passes clear of them)",
            **clash,
            "verdict": ("the clamp holes pass clear of the roots" if not any(v > 1e-6 for v in clash["clamp"].values()) else "CLAMP HOLES CUT A ROOT") + "; " +
                       ("the motor holes pass clear of the roots" if not hit else
                        f"motor holes at {', '.join(hit)} pass through a root shank or collar: the motor parameters are not buildable as drawn; the real "
                        "motor pattern decides between another turn of the pattern, shanks that start further out and a separate adapter plate")}


def main(key: str):
    b3d = cad._b3d()
    c = rev.context(key)
    d, out = c["d"], c["out"]
    rec = json.loads((out / "alternative_full.json").read_text(encoding="utf-8"))
    inner = b3d.import_step(str(out / "step" / "ic_kanat.step")).solids()[0]
    turn = lambda s: s.rotate(b3d.Axis.Z, 180.0)                 # noqa: E731
    # the shank's axis: along the span through the middle of the blade's root section at the socket's outboard end
    r0 = R_SOCKET + 2.0
    rc = clevis._root_chord(d)
    sec = cad.section_points(d, r0, chord_mm=rc(r0))
    xc, zc = float(0.5 * (sec[:, 0].min() + sec[:, 0].max())), float(0.5 * (sec[:, 2].min() + sec[:, 2].max()))
    along_y = lambda body, y0: b3d.Pos(xc, y0, zc) * (b3d.Rot(-90.0, 0.0, 0.0) * body)       # noqa: E731  a z-axis primitive laid along +y from y0
    shank = along_y(b3d.Solid.make_cylinder(0.5 * SHANK_D, R_SOCKET - R_IN), R_IN)
    spar = along_y(b3d.Solid.make_cone(0.5 * SHANK_D, 0.5 * SPAR_TIP_D, R_SPAR - R_SOCKET), R_SOCKET)
    collar = along_y(b3d.Solid.make_cylinder(0.5 * COLLAR_D, COLLAR_L), R_IN)
    flat_cut = b3d.Pos(xc, R_IN + 0.5 * COLLAR_L, zc + 0.5 * COLLAR_D - 0.5 * FLAT) * b3d.Box(COLLAR_D + 2.0, COLLAR_L + 0.02, FLAT)
    collar = clevis._bool("-", collar, flat_cut)
    root = clevis._solid(clevis._bool("+", inner, shank, spar, collar), "inner blade with its root shank")
    # the hub: a disc centred on the rotor axis at the shanks' height, split on the plane through both shank axes
    disc = b3d.Pos(0.0, 0.0, zc - 0.5 * HUB_H) * b3d.Solid.make_cylinder(0.5 * HUB_D, HUB_H)
    grow = lambda r: r + FIT                                      # noqa: E731
    socket1 = clevis._bool("+", along_y(b3d.Solid.make_cylinder(grow(0.5 * SHANK_D), 0.5 * HUB_D), R_IN - FIT),
                           along_y(b3d.Solid.make_cylinder(grow(0.5 * COLLAR_D), COLLAR_L + 2.0 * FIT), R_IN - FIT))
    flat_fill = b3d.Pos(xc, R_IN + 0.5 * COLLAR_L, zc + 0.5 * COLLAR_D - 0.5 * FLAT + FIT) * b3d.Box(COLLAR_D + 2.0, COLLAR_L + 2.0 * FIT, FLAT)
    socket1 = clevis._bool("-", socket1, flat_fill)              # the socket keeps a flat that meets the collar's
    hub = clevis._bool("-", disc, socket1, turn(b3d.Compound(socket1)))
    # the blade's own skin where it would enter the hub: cut away with the same fit (the blade root passes through the hub's wall)
    hub = clevis._bool("-", hub, inner, turn(inner))
    holes = []
    for k in range(CLAMP["count"]):
        a = math.radians(CLAMP["angle_deg"] + 360.0 * k / CLAMP["count"])
        holes.append(b3d.Pos(0.5 * CLAMP["circle_mm"] * math.cos(a), 0.5 * CLAMP["circle_mm"] * math.sin(a), zc - HUB_H) * b3d.Solid.make_cylinder(0.5 * CLAMP["hole_mm"], 2.0 * HUB_H))
    for k in range(4):
        a = math.radians(MOTOR["angle_deg"] + 90.0 * k)
        holes.append(b3d.Pos(0.5 * MOTOR["bolt_circle_mm"] * math.cos(a), 0.5 * MOTOR["bolt_circle_mm"] * math.sin(a), zc - HUB_H) * b3d.Solid.make_cylinder(0.5 * MOTOR["bolt_hole_mm"], 2.0 * HUB_H))
    holes.append(b3d.Pos(0.0, 0.0, zc - HUB_H) * b3d.Solid.make_cylinder(0.5 * MOTOR["shaft_bore_mm"], 2.0 * HUB_H))
    hub = clevis._bool("-", hub, *holes)
    low = clevis._bool("&", hub, b3d.Pos(0.0, 0.0, zc - 0.5 * HUB_H) * b3d.Box(2 * HUB_D, 2 * HUB_D, HUB_H))
    upp = clevis._bool("&", hub, b3d.Pos(0.0, 0.0, zc + 0.5 * HUB_H) * b3d.Box(2 * HUB_D, 2 * HUB_D, HUB_H))
    parts = {"ic_kanat_kok": root, "gobek_alt": b3d.Compound(low), "gobek_ust": b3d.Compound(upp)}
    files = {}
    for name, shape in parts.items():
        path = out / "step" / f"{name}.step"
        b3d.export_step(shape, str(path))
        files[path.name] = {"sha256": sha(path), "bytes": path.stat().st_size, "volume_mm3": clevis.volume(shape), "solids": len(shape.solids())}
    # ---- what the two blades and the hub do to each other, on the solids
    overlap = {"root shank and blade 1 against the hub": clevis.volume(clevis._bool("&", hub, root)),
               "blade 2 against the hub": clevis.volume(clevis._bool("&", hub, turn(root))),
               "the two root shanks against each other": clevis.volume(clevis._bool("&", root, turn(root)))}
    # ---- hand checks at the stored load points: the whole blade's centrifugal force on the collar, bending in the shank
    mat, sf = MATERIALS[d.print_model.material], d.operating.safety_factor
    m_root = mass.printed(root, d)
    blade_g = m_root.mass_g + rec["mass"]["outer_g"] + rec["mass"]["pivot_total_g"]
    cg_r = (m_root.mass_g * math.hypot(m_root.cg_mm[0], m_root.cg_mm[1]) + (rec["mass"]["outer_g"] + rec["mass"]["pivot_total_g"]) * rec["placement"]["pin_point_P"][1]) / blade_g
    base = alt.base_record(c)
    shoulder = math.pi / 4.0 * (COLLAR_D ** 2 - SHANK_D ** 2) - FLAT * COLLAR_D * 0.6        # the flat takes a segment off the shoulder (bounded generously)
    a_shank, z_shank = math.pi / 4.0 * SHANK_D ** 2, math.pi * SHANK_D ** 3 / 32.0
    checks = {}
    for name, entry in base["loads"].items():
        om = entry["rpm"] * 2.0 * math.pi / 60.0
        cf = blade_g / 1000.0 * om * om * cg_r / 1000.0
        stored = (base.get("root") or {}).get(name, {}).get("stations") or [{}]
        flap, lag = stored[0].get("flap_moment_nmm"), stored[0].get("lag_moment_nmm")
        arm = d.planform.stations[0][0] - R_SOCKET                 # the stored moments are at the first blade station; the shank sees them further in
        thrust = (entry.get("aero_resultant") or {}).get("thrust_n")
        bend = None if flap is None else math.hypot(flap + (thrust or 0.0) * arm, lag or 0.0)   # the outer blade's thrust is a lower bound of the shear: said below
        sig = cf / a_shank + (0.0 if bend is None else bend / z_shank)
        checks[name] = {"rpm": entry["rpm"], "blade_mass_g": blade_g, "blade_cg_radius_mm": cg_r, "centrifugal_force_n": cf,
                        "collar_shoulder_bearing_mpa": cf / shoulder, "shank_tension_mpa": cf / a_shank,
                        "shank_bending_moment_nmm": bend, "shank_bending_mpa": None if bend is None else bend / z_shank, "shank_combined_mpa": sig,
                        "utilisation_in_plane_with_safety_factor": sf * sig / mat["tensile_xy_mpa"],
                        "utilisation_across_layers_with_safety_factor": sf * sig / mat["tensile_z_mpa"],
                        "clamp_bolts": f"the collar's shoulder pushes the two halves apart only through the socket's cone-free cylinder: the {CLAMP['count']} x {CLAMP['bolt']} "
                                       "bolts hold the halves together and carry no centrifugal load in this layout; their preload is not assessed"}
    doc = {"schema": "pyfoldable.prototype.hub_root/1", "physical_qualification": False, "key": key, "design": rec["name"],
           "layout": "collared round root shank on each inner blade, clamped in a hub split on the plane through both shank axes",
           "why_modular": "hub and both inner blades in one piece would be 462 mm long; the declared bed is 256 mm",
           "shank": {"diameter_mm": SHANK_D, "from_radius_mm": R_IN, "socket_to_radius_mm": R_SOCKET, "spar_to_radius_mm": R_SPAR, "spar_tip_diameter_mm": SPAR_TIP_D},
           "collar": {"diameter_mm": COLLAR_D, "length_mm": COLLAR_L, "flat_depth_mm": FLAT, "shoulder_area_mm2": shoulder},
           "hub": {"diameter_mm": HUB_D, "height_mm": HUB_H, "split": "on the plane through the two shank axes", "socket_clearance_on_radius_mm": FIT, "clamp": CLAMP},
           "motor_interface": MOTOR, "files": files,
           "mass_g": {"inner_blade_with_root": m_root.mass_g, "inner_blade_before": rec["mass"]["inner_g"], "hub_lower": mass.printed(parts["gobek_alt"], d).mass_g,
                      "hub_upper": mass.printed(parts["gobek_ust"], d).mass_g, "placeholder_hub_before": rec["mass"]["hub_g"]},
           "overlap_mm3": overlap, "holes_against_the_roots_mm3": clash_record(hole_clash(b3d, root, zc)), "hand_checks": checks, "safety_factor": sf,
           "limits": ["hand values on plain sections: no stress concentration at the collar's fillet (none is modelled: the collar meets the shank at a sharp corner)",
                      "the stored aerodynamic moments are those of the reference candidate at its first blade station, moved inboard with the outer blade's thrust only",
                      "print orientation of the root decides which ratio applies: with the blade on its edge the shank's axis lies in the layer plane",
                      "the socket fit, the bolts' preload and the motor interface are not assessed; nothing is printed"]}
    (HERE / f"hub_{key}.json").write_text(json.dumps(doc, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    (out / "hub_private.json").write_text(json.dumps({"shank_axis_x_mm": xc, "shank_axis_z_mm": zc}, indent=1) + "\n", encoding="utf-8")
    worst = max(checks.values(), key=lambda v: v["shank_combined_mpa"])
    print(key, "root", round(m_root.mass_g, 2), "g | hub halves", round(doc["mass_g"]["hub_lower"], 1), round(doc["mass_g"]["hub_upper"], 1), "| overlap", {k: round(v, 3) for k, v in overlap.items()},
          "| CF", round(worst["centrifugal_force_n"], 1), "N, shoulder", round(worst["collar_shoulder_bearing_mpa"], 2), "MPa, shank", round(worst["shank_combined_mpa"], 2), "MPa")


if __name__ == "__main__":
    (check if len(sys.argv) > 2 and sys.argv[2] == "check" else main)(sys.argv[1])
