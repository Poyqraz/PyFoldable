"""Operator package and trial record of the clevis/tongue short test joint (``clevis.specimen``).

A hand-assembled, hand-loaded specimen with a temporary printed pin. Its observations are **clevis-kit
observations**: they belong to this kit's identity, they are never applied to a design, and they are not evidence
for a metal pin, for a full blade or for any operating speed. Physical qualification: false.
"""
from __future__ import annotations

import hashlib
import re
import json
import math
import zipfile
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from . import cad, clevis, fit, printed_pin as pp
from .design import PrototypeDesign, to_json

SCHEMA_V1 = "pyfoldable.prototype.clevis_trial/1"    # the CT1 kit (archived): one free-text pin for every load test
SCHEMA = "pyfoldable.prototype.clevis_trial/2"       # each load trial names its own pin
EVIDENCE = "clevis_kit_observation"
PIN_DIAMETERS_MM = (3.7, 3.8, 3.9)                    # the CT1 kit's printed pins (Ø4 joint)


def printed_pins(spec: clevis.ClevisSpec) -> tuple:
    """Printed pin diameters of a joint: 0.3, 0.2 and 0.1 mm under the metal pin (0, 1, 2 notches on the head rim).
    For a Ø4 joint these are the 3.70 / 3.80 / 3.90 mm of the F1S and CT1 kits."""
    return tuple(round(spec.pin_diameter_mm - x, 2) for x in (0.3, 0.2, 0.1))


def pin_hardware(spec: clevis.ClevisSpec) -> pp.PinSpec:
    """Head, groove and clip of the printed pin. Up to Ø4 it is the F1S pin; a Ø5 pin gets a head, a groove root and
    a clip one millimetre larger, so the groove is no deeper than on the Ø4 pin."""
    if spec.pin_diameter_mm <= 4.0 + 1e-9:
        return pp.SPEC
    grow = spec.pin_diameter_mm - 4.0
    return replace(pp.SPEC, head_diameter_mm=pp.SPEC.head_diameter_mm + grow, groove_root_mm=pp.SPEC.groove_root_mm + grow,
                   clip_seat_mm=pp.SPEC.clip_seat_mm + grow, clip_mouth_mm=pp.SPEC.clip_mouth_mm + grow,
                   clip_lead_mm=pp.SPEC.clip_lead_mm + grow)
# Provisional metal pivots for a pin hole of 8.2 mm: named sizes to design the seats and the model around. Nothing is
# purchased or measured. Where a standard is named the note says what was checked (2026-12-04, supplier sheets) and what was not.
PIVOT_HARDWARE = {
    # a sleeve through the knuckle, clamped between two washers by a screw and a nut: the washers are the pin's head and
    # retainer, the sleeve's length sets the axial play, and no clip or groove is involved
    "S5": {"name": "S5", "kind": "sleeve, screw, two washers, nut", "status": "provisional sizes: nothing purchased or measured",
           "sleeve": {"outer_diameter_mm": 8.0, "bore_mm": 5.1, "length_over_knuckle_mm": {"nominal": 0.15, "largest": 0.35}, "material": "steel",
                      "note": "cut to the measured knuckle thickness plus the play; a shim washer on a 6 mm spacer does the same"},
           "washer": {"outer_diameter_mm": 12.0, "bore_mm": 5.3, "thickness_mm": 1.0,
                      "note": "bore 5.3, outside 12, thickness 1: not the ISO 7089 M5 washer (that one is 10 mm and would seat on a 0.9 mm ring). No standard and no source was confirmed for this size: whether it can be bought is open, and the 10 mm washer is the fallback"},
           "screw": {"thread": "M5", "head_diameter_mm": 9.5, "head_height_mm": 2.75, "note": "button head, ISO 7380-1 (head 9.5 x 2.75 as supplier sheets give it; the standard's own table was not read)"},
           "nut": {"thread": "M5", "across_flats_mm": 8.0, "height_mm": 2.7, "note": "thin nut (ISO 4035, sizes from memory of the standard: not checked) with thread lock, or a prevailing-torque nut (taller)"},
           "retention": "the washers are clamped on the sleeve's ends by the screw: no clip, no groove; what is left open is that the nut stays tight"},
    # S5 resolved into parts whose sizes were read on standard tables and catalogue sheets on 2026-12-05 (the same stack and the same
    # solids as S5; nothing purchased or measured). The sleeve's catalogue bore is wider than S5's, so the screw centres the
    # washers less well: the seat ring is 14 mm (radius 7.0) for this pivot, and ``pivot_float`` gives the offsets it has to cover.
    "S5C": {"name": "S5C", "kind": "sleeve, screw, two washers, nut", "status": "catalogue sizes read on sources; nothing purchased or measured",
            "seat_radius_mm": 7.0,
            "sleeve": {"outer_diameter_mm": 8.0, "bore_mm": 5.6, "length_over_knuckle_mm": {"nominal": 0.15, "largest": 0.35}, "material": "steel, zinc plated",
                       "catalogue_lengths_mm": [5.5, 6.0, 7.0], "shim": "DIN 988 5 x 10 rings (0.1 to 0.5 mm) between a sleeve end and its washer lengthen the stack in steps",
                       "source": "https://artcomponents.com/media/static/pdf/Metall-Distanzhuelsen(DH10-13).pdf (spacer sleeves TL 30 R for M5: 5.6 x 8.0, lengths in "
                                 "0.1 mm steps on request; length and outside diameter to ISO 2768-m)",
                       "note": "the sleeve is the pin; its length is chosen to the measured knuckle thickness plus the play, with shim rings if needed"},
            "washer": {"outer_diameter_mm": 12.0, "bore_mm": 5.3, "bore_max_mm": 5.48, "thickness_mm": 1.0,
                       "source": "https://fixation.emile-maurin.fr/custom/docs/modele/70501_f1/rondelle-plate-moyenne-m-nfe-25513-acier-100hv-zn-pdf-57-ko-70501-lmod1.pdf "
                                 "(NF E 25-513 medium series M, M5: 5.3 x 12 x 1.0, steel 100 HV zinc plated; the sheet gives no tolerances)",
                       "note": "the bore's upper limit is the ISO 7089 M5 washer's (5.48), taken as a bound: this sheet prints none"},
            "screw": {"thread": "M5", "pitch_mm": 0.8, "head_diameter_mm": 9.5, "head_diameter_min_mm": 9.14, "head_height_mm": 2.75, "socket_mm": 3.0,
                      "major_diameter_mm": {"nominal": 5.0, "min": 4.826}, "lengths_mm": [12, 14, 16],
                      "source": "https://cdn.standards.iteh.ai/samples/78699/a175805085534f98983d6c8aa583a5b0/ISO-7380-1-2022.pdf (ISO 7380-1:2022, Table 1: head 9.50/9.14, "
                                "height 2.75/2.50, socket 3; fully threaded at these lengths)",
                      "note": "the thread's smallest major diameter (6g, 4.826) is from memory of ISO 965, not read on a source"},
            "nut": {"thread": "M5", "across_flats_mm": 8.0, "height_mm": 2.7, "height_min_mm": 2.45,
                    "source": "https://www.fasten.it/norms/norm/din_en_iso_4035 (ISO 4035 thin nut M5: across flats 8/7.78, height 2.7/2.45)",
                    "note": "with thread lock; a prevailing-torque nut (ISO 10511, height 5.0) needs a 14 mm screw"},
            "retention": "the washers are clamped on the sleeve's ends by the screw (metal on metal: head, washer, sleeve, washer, nut); the printed faces are not "
                         "clamped while the sleeve is longer than the knuckle; what is left open is that the nut stays tight"},
    # the same seats with a turned pin: lower on the blade, but its retaining ring and groove are a separate connection
    "H12": {"name": "H12", "kind": "headed pin with a retaining ring in a groove", "status": "provisional sizes: nothing purchased or measured",
            "pin": {"diameter_mm": 8.0, "head_diameter_mm": 12.0, "head_height_mm": 1.6, "material": "steel", "note": "a turned part: no standard pin has this head"},
            "ring": {"outer_diameter_mm": 12.0, "thickness_mm": 0.7, "groove_diameter_mm": 6.0, "note": "retaining washer for shafts in a 6 mm groove (DIN 6799 size 6: groove width 0.74 as a supplier lists it; outside diameter and thickness not confirmed)"},
            "retention": "the ring's seat in its groove and its opening are a connection of their own: not modelled, not assessed"},
    # a proposal of the joint revision study of 2026-12-09 (not an issued pivot): the sleeve as a threaded spacer of the same outside
    # diameter, a washer on each end held by its own short low-head screw. The printed bores and seats are S5C's; no nut. Sizes read
    # on the sources named (2026-12-09); nothing purchased or measured
    "T4C": {"name": "T4C", "kind": "threaded spacer, two screws, two washers", "status": "catalogue sizes read on sources; nothing purchased or measured; a study proposal",
            "seat_radius_mm": 7.0,
            "sleeve": {"outer_diameter_mm": 8.0, "bore_mm": 4.0, "thread": "M4", "length_mm": 6.0, "length_over_knuckle_mm": {"nominal": 0.15, "largest": 0.35}, "material": "steel",
                       "shim": "DIN 988 4 x 8 rings (0.1 to 0.5 mm) between a spacer end and its washer bring a 6.0 mm spacer to the knuckle plus the play",
                       "source": "https://www.mwcomponents.com/shop/m1103-4007-s (RAF M1103-4007-S: round, outside 8 mm, M4 through thread, length 6 mm, steel; "
                                 "the length tolerance was not read)",
                       "note": "the spacer is the pin, and shorter than the knuckle with its play: the shims are part of the stack, not an option. bore_mm is the "
                               "thread's nominal diameter: ``pivot_float`` reads it as a bore, so its screw-in-sleeve play and its sleeve_end fields describe a "
                               "thread, where a screw centres on the flanks (a bound, not a fit)"},
            "washer": {"outer_diameter_mm": 12.0, "bore_mm": 4.3, "thickness_mm": 1.0,
                       "source": "https://www.schrauben-lexikon.de/norm/ISO_7093.asp (ISO 7093 M4: 4.3 x 12 x 1, nominal sizes only)"},
            "screw": {"thread": "M4", "head_diameter_mm": 8.0, "head_height_mm": 0.9, "length_mm": 4.0, "drive": "cross recess No. 2",
                      "major_diameter_mm": {"nominal": 4.0, "min": 3.838},
                      "source": "https://www.nbk1560.com/en/products/specialscrew/nedzicom/spacesaving/SEC-TBZ/ (NBK SEC-TBZ M4: head 8 x 0.9, lengths from 4 mm; the "
                                "columns were read on the product table and the maker's comparison article, the dimension drawing was not opened)",
                      "note": "one from each face: 3.0 mm in the thread, less the shims on the shimmed side (2.75 to 2.55 mm, 0.64 to 0.75 d), so the two ends stay "
                              "0.25 to 0.45 mm apart in a 6 mm spacer; the thread's smallest major diameter (6g, 3.838) is from memory of ISO 965, not read on a source"},
            "retention": "each washer is clamped on its end of the spacer by its own screw (metal on metal); the printed faces are not clamped while spacer and shims "
                         "are longer than the knuckle; what is left open is that two short threads of about 0.7 d each stay tight (thread lock), and their strength",
            "interface": "two washers, each clamped on its end of the threaded spacer by its own screw: one body with the pin in the model, as the clamped stack is; "
                         "the solid pin stands for the spacer (bending stiffness about 94 % of it at the thread's nominal diameter; the screws are ignored)"},
    # the pivot of the 13-inch (330.2 mm) full-rotor derivative (``full_rotor_13in_20261209``, 2026-12-09): S5C's stack at M3 for a pin hole of
    # 4.7 mm, with the ultra-low head on the suction side. One stack for CAD, bill of materials and clearance; nothing purchased or measured.
    # pivot_solids draws the head at -w (the pressure side of that blade); the stack is installed turned over (head at +w), as S95R's is:
    # ``pivot_solids(..., turned_over=True)`` draws it so
    # seat_radius_mm: the washer's radius plus its largest float (``pivot_float``: 0.52 mm), rounded up to keep the rim 0.18 mm on the flat ring
    "S3C": {"name": "S3C", "kind": "sleeve, screw, two washers, nut", "status": "catalogue and standard-table sizes; nothing purchased or measured",
            "seat_radius_mm": 4.2,
            "sleeve": {"outer_diameter_mm": 4.5, "bore_mm": 3.2, "length_over_knuckle_mm": {"nominal": 0.15, "largest": 0.35},
                       "material": "stainless steel 303 (an 18-8 grade; not 304 / A2)", "catalogue_lengths_mm": [6.0],
                       "tolerance_mm": {"outer_diameter": 0.3, "bore": 0.13, "length": 0.3},
                       # the operator's cut: the measured knuckle + 0.15, at most + 0.30 and at most 4.80 long, so the screw's end stays
                       # flush with the thickest washers and nut and the shortest screw (``pivot_stack``); the analyses cover play to 0.35.
                       # The + 0.15 (the cheeks' play) is kept where it is already longer than 4.80: then the flush check at assembly decides
                       "cut_limit_mm": {"over_knuckle": 0.30, "sleeve_length": 4.80},
                       "source": "https://www.lyntron.com/4.5mm-stainless-steel-round-spacer-unplated/pn/SS5003-30-06.0-00 (Lyn-Tron SS5003-30-06.0-00, maker "
                                 "drawing read 2026-12-11: bore 3.2 +-0.13; outside 4.5 and length 6.0 +-0.3 from the drawing's general tolerance block; 303 "
                                 "stainless, unplated). The earlier listing (Zoro, USA Industrials) could not be read",
                       "note": "the sleeve is the pin; cut to the measured knuckle thickness plus the play. Its outside may be up to 4.8 by the general block, "
                               "against the printed 4.7 hole: measure both before assembly"},
            "washer": {"outer_diameter_mm": 7.0, "outer_diameter_min_mm": 6.64, "bore_mm": 3.2, "bore_max_mm": 3.38, "thickness_mm": 0.5,
                       "thickness_limits_mm": [0.45, 0.55], "mass_g": 0.119,
                       "source": "ISO 7089 M3 from two distributor tables read 2026-12-11 (https://www.fasteners.eu/standards/ISO/7089/, "
                                 "https://www.westfieldfasteners.co.uk/Standards/Washer-ISO7089-M.html): d1 3.20-3.38, d2 6.64-7.00, h 0.45-0.55, 0.119 g; "
                                 "the ISO table itself was not read"},
            "screw": {"thread": "M3", "pitch_mm": 0.5, "head_diameter_mm": 6.0, "head_height_mm": 1.3, "socket_mm": 1.5, "drive": "hexagon socket",
                      "length_mm": 8.0, "socket_depth_mm": 2.0, "full_thread_from_bearing_face_mm": 1.5,
                      "major_diameter_mm": {"nominal": 3.0, "min": 2.874},
                      "material": "SCM435, black oxide; strength class 10.9 (head 5.8)", "mass_g_series": [0.36, 0.69], "maker_torque_rating_nm": 0.7,
                      "source": "NBK catalogue p.590 (SSH, SSH-M3-8: M3, L 8, head 6 x 1.3, hex 1.5, socket depth t max 2, Lb max 1.5 to the first full "
                                "thread, SCM435 black oxide, masses 0.36-0.69 g over L 4-12, torque 0.7 N m) as MISUMI hosts it: "
                                "https://in.c.misumi-ec.com/book/NBK1_SEA_05/pdf/0012.pdf, read 2026-12-11 (NBK's own site was under maintenance); one source",
                      "assumed": {"length_limits_mm": "ISO 4762's for 8 mm (NBK's tolerance was not found)",
                                  "end_chamfer_mm": "a 45 deg chamfer to about the thread's minor diameter, drawn; NBK's end is undimensioned",
                                  "end_incomplete_thread_mm": "ISO 4753's bound u <= 2P, as ISO 4762 cites it (NBK's end form was not found)"},
                      "length_limits_mm": [7.71, 8.29], "end_chamfer_mm": 0.3, "end_incomplete_thread_mm": 1.0,
                      "note": "head on the suction side (installed turned over from the drawn stack, which has the head at -w); 6g major 2.874-2.980 (Ganter, "
                              "Optimas tables, read 2026-12-11). The maker's torque rating is the screw's, not a tightening instruction for this assembly"},
            "nut": {"thread": "M3", "across_flats_mm": 5.5, "across_flats_min_mm": 5.32, "height_mm": 1.8, "height_limits_mm": [1.55, 1.8],
                    "across_corners_min_mm": 6.01, "bearing_face_min_mm": 4.6, "mass_g": 0.24,
                    "source": "ISO 4035:2012 M3 (https://cdn.standards.iteh.ai/samples/61671/80e6085c74a64e5bb25f5198a1356852/ISO-4035-2012.pdf, read "
                              "2026-12-11): s 5.32-5.50, m 1.55-1.80, e min 6.01, dw min 4.60; mass 0.24 g from one distributor item",
                    "note": "on the pressure side, with medium-strength thread lock; drawn with sharp corners (6.35 across) inside the round envelope"},
            "retention": "the washers are clamped on the sleeve's ends by the screw (metal on metal: head, washer, sleeve, washer, nut); the printed faces are not "
                         "clamped while the sleeve is longer than the knuckle; what is left open is that the nut stays tight"},
}


def pivot_solids(joint: dict, name: str, play_mm: float | None = None, shift_mm: float = 0.0, turned_over: bool = False) -> dict:
    """The metal pivot ``PIVOT_HARDWARE[name]`` on a joint in the open pose, as plain round solids in the blade frame:
    {part: solid}. The stack is drawn with the axial play ``play_mm`` (default: the nominal one) and moved ``shift_mm``
    along w from the position where its head (the element under the -w cheek) lies on its seat. The admissible range
    is ``-play_mm <= shift_mm <= 0``: at ``-play_mm`` the other element lies on its seat, and a positive shift would
    push the head into the cheek. ``turned_over``: the stack as installed turned over (head at +w, nut at -w), the drawn
    stack mirrored about the knuckle's mid-plane, so the same (play, shift) name the same physical state (shift 0: the
    head's washer on its seat, now the +w one)."""
    b3d = cad._b3d()
    hw, s = PIVOT_HARDWARE[name], joint["spec"]
    T, loc = s.thickness_mm, joint["meta"]["location"]

    def cyl(r, w0, w1, r_in=0.0):
        body = b3d.Solid.make_cylinder(r, w1 - w0)
        if r_in:
            body = body - b3d.Solid.make_cylinder(r_in, w1 - w0)
        return loc * (b3d.Pos(0.0, 0.0, -(w1 + shift_mm) if turned_over else w0 + shift_mm) * body)
    if "sleeve" in hw:
        play = hw["sleeve"]["length_over_knuckle_mm"]["nominal"] if play_mm is None else play_mm
        tw, rw = hw["washer"]["thickness_mm"], 0.5 * hw["washer"]["outer_diameter_mm"]
        z0, z1 = -0.5 * T, 0.5 * T + play                            # the sleeve's two ends: the washers lie on them
        return {"sleeve": cyl(0.5 * hw["sleeve"]["outer_diameter_mm"], z0, z1), "washer_head": cyl(rw, z0 - tw, z0), "washer_nut": cyl(rw, z1, z1 + tw),
                "screw_head": cyl(0.5 * hw["screw"]["head_diameter_mm"], z0 - tw - hw["screw"]["head_height_mm"], z0 - tw),
                # across corners; a stack without a nut carries a second screw head there
                **({"nut": cyl(hw["nut"]["across_flats_mm"] / math.sqrt(3.0), z1 + tw, z1 + tw + hw["nut"]["height_mm"])} if "nut" in hw else
                   {"screw_head_far": cyl(0.5 * hw["screw"]["head_diameter_mm"], z1 + tw, z1 + tw + hw["screw"]["head_height_mm"])})}
    play = 0.15 if play_mm is None else play_mm
    hh, tr = hw["pin"]["head_height_mm"], hw["ring"]["thickness_mm"]
    return {"pin": cyl(0.5 * hw["pin"]["diameter_mm"], -0.5 * T, 0.5 * T + play + tr + 1.0), "head": cyl(0.5 * hw["pin"]["head_diameter_mm"], -0.5 * T - hh, -0.5 * T),
            # drawn from the pin's surface outward: the part of the ring inside its groove would overlap the plain pin drawn here
            "ring": cyl(0.5 * hw["ring"]["outer_diameter_mm"], 0.5 * T + play, 0.5 * T + play + tr, 0.5 * hw["pin"]["diameter_mm"])}


def _hex_prism(b3d, across_flats_mm: float, z0: float, z1: float):
    """Hexagonal prism on the z axis between z0 and z1, two flats normal to x (``across_flats_mm`` apart along x)."""
    r = across_flats_mm / math.sqrt(3.0)
    pts = [b3d.Vector(r * math.cos(math.radians(30.0 + 60.0 * k)), r * math.sin(math.radians(30.0 + 60.0 * k)), z0) for k in range(6)]
    return b3d.Solid.extrude(b3d.Face(b3d.Wire.make_polygon(pts, close=True)), b3d.Vector(0.0, 0.0, z1 - z0))


def pivot_parts(joint: dict, name: str, play_mm: float | None = None, shift_mm: float = 0.0, turned_over: bool = False) -> dict:
    """The sleeve pivot ``PIVOT_HARDWARE[name]`` as its real parts, in the frame and stack of ``pivot_solids`` (the same play,
    shift and turn): the bored sleeve, two bored washers, the screw (head with its hexagon socket; the shank to the full
    under-head length, its thread drawn as the nominal major-diameter cylinder without a helix, the end chamfered at 45 deg)
    and the hexagon nut (flats normal to x before ``loc``; its bore drawn at the same nominal diameter, so screw and nut touch
    along the engaged length: the thread's engagement is ``pivot_stack``'s, not drawn). ``pivot_solids`` stays the envelope
    the earlier records used; each part here lies inside its envelope part, but the screw's end beyond the nut."""
    b3d = cad._b3d()
    hw, s = PIVOT_HARDWARE[name], joint["spec"]
    if "sleeve" not in hw or "nut" not in hw or "length_mm" not in hw["screw"]:
        raise ValueError(f"{name}: real parts need a sleeve, a nut and the screw's under-head length")
    T, loc = s.thickness_mm, joint["meta"]["location"]
    sl, w, sc, nu = hw["sleeve"], hw["washer"], hw["screw"], hw["nut"]
    play = sl["length_over_knuckle_mm"]["nominal"] if play_mm is None else play_mm
    tw, d = w["thickness_mm"], sc["major_diameter_mm"]["nominal"]
    z0, z1 = -0.5 * T, 0.5 * T + play                                    # the sleeve's two ends: the washers lie on them

    def ring(r_out, r_in, za, zb):
        return b3d.Pos(0.0, 0.0, za) * (b3d.Solid.make_cylinder(r_out, zb - za) - b3d.Solid.make_cylinder(r_in, zb - za))

    def place(body):                                                     # the drawn stack (head at -w), shifted, mirrored when turned over
        body = b3d.Pos(0.0, 0.0, shift_mm) * body
        return loc * (body.mirror(b3d.Plane.XY) if turned_over else body)
    za = z0 - tw - sc["head_height_mm"]                                  # the head's outer face; its under-head face is za + head height
    zu, L, c = z0 - tw, sc["length_mm"], sc["end_chamfer_mm"]
    head = b3d.Pos(0.0, 0.0, za) * b3d.Solid.make_cylinder(0.5 * sc["head_diameter_mm"], sc["head_height_mm"])
    shank = b3d.Pos(0.0, 0.0, zu) * b3d.Solid.make_cylinder(0.5 * d, L - c)
    end = b3d.Pos(0.0, 0.0, zu + L - c) * b3d.Solid.make_cone(0.5 * d, 0.5 * d - c, c)
    screw = (head + shank + end) - _hex_prism(b3d, sc["socket_mm"], za, za + sc["socket_depth_mm"])
    zn = z1 + tw
    nut = _hex_prism(b3d, nu["across_flats_mm"], zn, zn + nu["height_mm"]) - (b3d.Pos(0.0, 0.0, zn) * b3d.Solid.make_cylinder(0.5 * d, nu["height_mm"]))
    rw, rb = 0.5 * w["outer_diameter_mm"], 0.5 * w["bore_mm"]
    parts = {"sleeve": ring(0.5 * sl["outer_diameter_mm"], 0.5 * sl["bore_mm"], z0, z1), "washer_head": ring(rw, rb, z0 - tw, z0),
             "washer_nut": ring(rw, rb, z1, z1 + tw), "screw": screw, "nut": nut}
    return {k: place(clevis._solid(v, f"{name} {k}")) for k, v in parts.items()}


def pivot_stack(name: str, knuckle_mm: float) -> dict:
    """The axial stack of the sleeve pivot ``PIVOT_HARDWARE[name]`` on a knuckle of ``knuckle_mm`` (measured or nominal: the
    sleeve is cut to it plus the play): what the screw clamps (head, washer, sleeve, washer, nut: the printed cheeks only see the
    play), the screw's end beyond the nut face (negative: inside it), and the full-form thread in the nut (the nut's height less
    the end's incomplete thread where it lies inside the nut). Three rows: nominal sizes; the least protrusion (thickest
    washers and nut, the play at its largest, the shortest screw); the most (the opposite). Limits are the entry's."""
    hw = PIVOT_HARDWARE[name]
    sl, w, sc, nu = hw["sleeve"], hw["washer"], hw["screw"], hw["nut"]
    play, u, pitch = sl["length_over_knuckle_mm"], sc["end_incomplete_thread_mm"], sc["pitch_mm"]

    def row(t_w, p, m, L):
        stack = 2.0 * t_w + knuckle_mm + p + m
        protrusion = L - stack
        full = max(0.0, min(m, m + protrusion - u))
        return {"washer_mm": t_w, "sleeve_mm": knuckle_mm + p, "nut_mm": m, "screw_length_mm": L, "clamped_stack_mm": stack,
                "protrusion_mm": protrusion, "full_thread_in_nut_mm": full, "full_turns_in_nut": full / pitch, "cheek_axial_play_mm": p}
    (w_lo, w_hi), (m_lo, m_hi), (L_lo, L_hi) = w["thickness_limits_mm"], nu["height_limits_mm"], sc["length_limits_mm"]
    return {"knuckle_mm": knuckle_mm, "nominal": row(w["thickness_mm"], play["nominal"], nu["height_mm"], sc["length_mm"]),
            "least_protrusion": row(w_hi, play["largest"], m_hi, L_lo), "most_protrusion": row(w_lo, play["nominal"], m_lo, L_hi),
            # the longest sleeve, and its cut over this knuckle, that keep the screw's end flush with the nut when washers and nut
            # are thickest and the screw shortest (an assembly limit: it may lie below the analysed largest play)
            "longest_sleeve_with_the_end_flush_mm": L_lo - 2.0 * w_hi - m_hi,
            "longest_play_with_the_end_flush_mm": L_lo - 2.0 * w_hi - m_hi - knuckle_mm,
            "cheek_axial_play_mm": {"least": play["nominal"], "most": play["largest"]},
            "clamp_path": ["screw head", "washer", "sleeve", "washer", "nut"],
            "end_incomplete_thread_mm": u, "pitch_mm": pitch,
            "note": "the sleeve is longer than the knuckle by the play, so tightening clamps metal on metal (head, washer, sleeve, washer, nut) "
                    "and the printed cheeks are not loaded; the knuckle's own tolerance enters through the measured length the sleeve is cut to"}


def pivot_retention(name: str) -> dict:
    """What the contact model needs of a metal pivot: the two bearing elements as a head and a ring on the pin, the
    nominal and largest axial play, and what the model's ring stands for."""
    hw = PIVOT_HARDWARE[name]
    if "sleeve" in hw:
        w, play = hw["washer"], hw["sleeve"]["length_over_knuckle_mm"]
        return {"hardware": name, "head": {"diameter_mm": w["outer_diameter_mm"], "height_mm": w["thickness_mm"]},
                "clip": {"outer_diameter_mm": w["outer_diameter_mm"], "thickness_mm": w["thickness_mm"]}, "axial_gap_mm": play["nominal"],
                "axial_gap_max_mm": play["largest"], "pin_end_mm": 1.2,
                "interface": hw.get("interface", "two washers clamped on the sleeve's ends by the screw: one body with the pin in the model, as the clamped stack is; "
                                                 "the solid pin stands for sleeve and screw (bending stiffness of the sleeve alone: about 84 % of it; the screw is ignored)")}
    return {"hardware": name, "head": {"diameter_mm": hw["pin"]["head_diameter_mm"], "height_mm": hw["pin"]["head_height_mm"]},
            "clip": {"outer_diameter_mm": hw["ring"]["outer_diameter_mm"], "thickness_mm": hw["ring"]["thickness_mm"]}, "axial_gap_mm": 0.15,
            "axial_gap_max_mm": 0.35, "pin_end_mm": 1.0,
            "interface": "a retaining ring in a groove, drawn as one body with the pin: the ring's seat in its groove is not modelled"}


def pivot_float(name: str, hole_diameter_mm: float, seat_radius_mm: float | None = None) -> dict:
    """How far a washer of a sleeve pivot can sit from the pin hole's centre, and what is left of the flat seat ring beyond its rim.

    Three clearances add up: the sleeve in the printed hole, the screw in the sleeve's bore, the washer on the screw. "nominal":
    all three at their nominal sizes; "largest": the screw at its smallest major diameter and the washer's bore at its upper limit
    where the entry names them. The printed hole and the sleeve (outside and bore) are taken at nominal: the hole is not
    measured, and a sleeve's general tolerance (S3C: outside 4.5 +-0.3, bore +-0.13 by its drawing) is not applied here; the
    operator measures both and stops when the sleeve is looser in the hole than the joint was analysed for.
    A negative margin means the rim can leave the flat ring and ride onto the cove."""
    hw = PIVOT_HARDWARE[name]
    sl, w, sc = hw["sleeve"], hw["washer"], hw["screw"]
    major = sc.get("major_diameter_mm") or {"nominal": 5.0, "min": 5.0}
    in_hole = 0.5 * (hole_diameter_mm - sl["outer_diameter_mm"])
    steps = {"nominal": (in_hole, 0.5 * (sl["bore_mm"] - major["nominal"]), 0.5 * (w["bore_mm"] - major["nominal"])),
             "largest": (in_hole, 0.5 * (sl["bore_mm"] - major["min"]), 0.5 * (w.get("bore_max_mm", w["bore_mm"]) - major["min"]))}
    seat = hw.get("seat_radius_mm") if seat_radius_mm is None else seat_radius_mm
    rim = 0.5 * w["outer_diameter_mm"]
    ring = 0.5 * (sl["outer_diameter_mm"] - sl["bore_mm"])
    past = {"nominal": max(0.0, 0.5 * w["bore_mm"] + sum(steps["nominal"][1:]) - 0.5 * sl["bore_mm"]),
            "largest": max(0.0, 0.5 * w.get("bore_max_mm", w["bore_mm"]) + sum(steps["largest"][1:]) - 0.5 * sl["bore_mm"])}
    return {"hardware": name, "sleeve_in_hole_mm": in_hole, "screw_in_sleeve_mm": {k: v[1] for k, v in steps.items()},
            "washer_on_screw_mm": {k: v[2] for k, v in steps.items()},
            "washer_offset_from_hole_centre_mm": {k: sum(v) for k, v in steps.items()}, "seat_radius_mm": seat,
            "rim_margin_in_seat_ring_mm": None if seat is None else {"nominal": seat - rim - sum(steps["nominal"]), "least": seat - rim - sum(steps["largest"])},
            # the washer sits off the sleeve's axis by the last two clearances: on that side its hole reaches past the sleeve's bore
            # and that much of the sleeve's end ring is under the hole, not under steel
            "sleeve_end": {"ring_width_mm": ring,
                           "washer_hole_past_the_sleeve_bore_mm": past,
                           "bearing_width_at_the_worst_point_mm": {"nominal": ring - past["nominal"], "least": ring - past["largest"]}},
            "not_included": "the printed hole's and the sleeve bore's own tolerances; the sleeve's outer diameter and length tolerance (ISO 2768-m "
                            "by its source); out-of-roundness of a horizontally printed hole"}


REFERENCE_RPM = 6000.0                                # reference case for the predictions, not a permitted speed
TENSION_STEPS_N = (20.0, 40.0)                        # with a printed pin (upright PLA: the pin is the weak part)
TENSION_STEPS_METAL_PIN_N = (60.0, 80.0)              # only with a metal Ø4 pin
STOP_STEPS_N = (1.0, 2.0, 4.0, 6.0)                   # at the load tab, toward the stop
FLAP_STEPS_N = (0.5, 1.0, 2.0)                        # at the load tab, along the pin axis (plates: the CT1 kit as issued)
# a blended cheek is a thinner skin: CT4's contact solution gives 11 MPa at a sharp edge at 1 N and has no converged
# solution at 2 N, so the largest step is 1 N; 0.25 N is added below the contact onset so that the knee is bracketed
FLAP_STEPS_BLENDED_N = (0.25, 0.5, 1.0)
# Protocol revision 2 of a blended kit: the same parts, with steps below the first ones of revision 1 so that free
# play and elastic compliance can be told apart, and the largest steps unchanged. Revision 1 is the kit as first issued
# and stays the default of every function here: a later protocol is named by its caller, so code written for the
# issued kit keeps producing the issued kit. The identity of a revision covers its steps and its number: a change of
# the protocol's text that should separate records needs a new number.
PROTOCOL = 2
STOP_STEPS_P2_N = (0.25, 0.5, 1.0, 2.0, 4.0, 6.0)
FLAP_STEPS_P2_N = (0.1, 0.25, 0.5, 0.75, 1.0)
GRAVITY = 9.81
# chosen, not measured: one reading of the tab against a reference block with a caliper's depth rod on a compliant
# plastic part. The operator's own scatter over the repeats replaces it once there is one.
READING_UNCERTAINTY_MM = 0.05


def protocol_of(spec: clevis.ClevisSpec, protocol: int | None = None) -> int:
    """Protocol revision of a kit: 1, as first issued, unless a later one is named. A plates kit (CT1) was only
    issued at 1."""
    if spec.skin == "plates":
        return 1
    rev = 1 if protocol is None else protocol
    if rev not in (1, 2):
        raise ValueError(f"protokol sürümü tanınmıyor: {rev!r}")
    return rev


def stop_steps(spec: clevis.ClevisSpec, protocol: int | None = None) -> tuple:
    return STOP_STEPS_P2_N if protocol_of(spec, protocol) >= 2 else STOP_STEPS_N


def flap_steps(spec: clevis.ClevisSpec, protocol: int | None = None) -> tuple:
    if spec.skin != "blended":
        return FLAP_STEPS_N
    return FLAP_STEPS_P2_N if protocol_of(spec, protocol) >= 2 else FLAP_STEPS_BLENDED_N
# chosen values, not model results: margins and thresholds of the acceptance table
JUDGEMENT = {"fold_margin_deg": 5.0, "end_play_margin_mm": 0.4, "play_growth_max_mm": 0.2, "tension_residual_max_mm": 0.1}

_P = fit.FIELDS
FIELDS_V1 = {
    "schema": ("text", None, True, "kayıt şeması"),
    "kit_design_sha256": ("text", None, True, "çatal–dil numune paketinin kimliği (predictions.json)"),
    **{k: _P[k] for k in ("print_printer", "print_material_family", "print_filament_product",
                          "print_filament_manufacturer", "print_filament_lot", "print_plate", "print_slicer",
                          "print_project_sha256", "print_nozzle_mm", "print_layer_mm", "print_walls",
                          "print_infill_fraction", "print_changes")},
    "clevis_print_orientation": ("text", None, True, "çatal parçasının gerçek baskı yönü (önerilen: hücum kenarı "
                                                     "yüzü tablada, yuva dikey)"),
    "pin_variant_mm": ("pin", None, True, "mafsalda kullanılan pimin CAD çapı [mm] (kafadaki çentik: 0 = 3,70; "
                                          "1 = 3,80; 2 = 3,90)"),
    "pin_diameter_a_mm": ("num", (1.0, 10.0), True, "kullanılan pimin taşıma bölgesinde ölçülen çapı [mm]"),
    "pin_diameter_b_mm": ("num", (1.0, 10.0), False, "aynı kesitte ilk ölçüme dik çap [mm] (ovallik)"),
    "other_pins_note": ("text", None, False, "diğer pim çeşitlerinin ölçülen çapı ve deliklere girip girmediği"),
    "knuckle_thickness_mm": ("num", (1.0, 30.0), False, "çatalın iki yanak dış yüzü arası ölçülen kalınlık [mm]"),
    "slot_width_mm": ("num", (0.5, 20.0), False, "yanaklar arası yuva genişliği [mm] (sentil veya kumpas iç çene)"),
    "tongue_thickness_mm": ("num", (0.5, 20.0), False, "dilin ölçülen kalınlığı [mm]"),
    "insertion_fit": ("fit", None, True, "pimin üç deliğe elle takılması: " + " / ".join(fit.FITS)),
    "clip_installs": ("bool", None, True, "klips kanala elle takıldı mı"),
    "clip_retains": ("bool", None, True, "deneme boyunca klips yerinde kaldı mı"),
    "rotation_free": ("bool", None, True, "dil tüm hareket boyunca elle takılmadan dönüyor mu"),
    "open_stop_seats": ("bool", None, True, "açık konumda stop kuyruğu duvarına oturuyor mu (geri yönde dönmüyor)"),
    "fold_reached_deg": ("num", (0.0, 180.0), True, "zorlamadan ulaşılan ileri katlanma açısı [°] (açıölçer)"),
    "fold_limit_contact": ("text", None, False, "katlanmayı sınırlayan temasın yeri"),
    "end_play_total_mm": ("num", (0.0, 3.0), False, "dilin yanaklar arasındaki toplam eksenel boşluğu [mm] (sentil)"),
    "rocking_at_tab_mm": ("num", (0.0, 10.0), False, "yük tırnağı deliğinde, pim eksenine paralel toplam serbest "
                                                     "oynama [mm] (yük yokken, iki yöne)"),
    "interference_observed": ("text", None, False, "hareket sırasında görülen temas/sürtünme yeri ve açısı"),
    "cycle_count": ("int", (0, 100000), True, "beyan edilen elle açma–katlama çevrimi sayısı"),
    "end_play_after_mm": ("num", (0.0, 3.0), False, "çevrimlerden sonra toplam eksenel boşluk [mm]"),
    "rocking_after_mm": ("num", (0.0, 10.0), False, "çevrimlerden sonra tırnak deliğindeki serbest oynama [mm]"),
    "load_test_pin": ("text", None, False, "yük denemesinde kullanılan pim: basılı (çapı) veya metal (türü ve çapı)"),
    "tension_max_n": ("num", (0.0, 500.0), False, "açıklık boyunca uygulanan en büyük çekme kuvveti [N]"),
    "tension_residual_mm": ("num", (0.0, 5.0), False, "yük kaldırıldıktan sonra iki delik arası kalıcı uzama [mm]"),
    "stop_max_n": ("num", (0.0, 100.0), False, "stopa doğru, tırnak deliğinden uygulanan en büyük kuvvet [N]"),
    "flap_deflection_note": ("text", None, False, "pim eksenine paralel yükte adım adım tırnak sehimi [N → mm]"),
    "load_test_note": ("text", None, False, "yük denemelerinde görülenler: ses, beyazlama, çatlak, kalıcı şekil"),
    "wear_observed": ("text", None, False, "çevrimlerden sonra aşınma, beyazlama, toz"),
    "damage_observed": ("text", None, False, "kırık, çatlak, katman ayrılması, eğilmiş pim"),
    "photos": ("text", None, False, "fotoğraf dosya adları"),
    "measurement_resolution_mm": ("num", (0.001, 0.5), False, "kullanılan ölçü aletinin çözünürlüğü [mm]"),
    "force_instrument": ("text", None, False, "kuvvet ölçeri ve çözünürlüğü (ör. el kantarı 0,01 kg)"),
    "notes": ("text", None, False, "serbest not"),
}


# /2: the load tests are a list of trials, each with the pin it was run with. The four summary fields of /1 (one
# free-text pin, one largest pull, one largest stop force, one flap note) could not say which pin carried which load.
TESTS = ("çekme", "stop", "pim ekseni")              # span-wise pull, toward the stop, along the pin axis (at the tab)
PIN_TYPES = ("basılı", "metal")
PARTS = ("pim", "dil", "çatal", "klips")
MAX_TRIALS = 40
PIN_MEASURED_TOL_MM = 0.15                           # a measured pin this far from its nominal diameter is another pin
MAX_READINGS = 60                                     # loading and unloading points of one trial
OFF_AXIS_TOL_DEG = 10.0                               # a stop or pin-axis load further off its protocol direction is not validated
TRIAL_FIELDS = {                                      # key -> (kind, range, required)
    "test": ("test", None, True), "pin_type": ("pin_type", None, False),
    "pin_nominal_mm": ("num", (1.0, 10.0), False), "pin_measured_mm": ("num", (1.0, 10.0), False),
    "force_n": ("num", (0.0, 500.0), True), "lever_mm": ("num", (1.0, 500.0), False), "repeats": ("int", (1, 1000), False),
    "residual_mm": ("num", (0.0, 5.0), False), "deflection_mm": ("num", (0.0, 50.0), False),
    "stop_held": ("bool", None, False), "damaged_part": ("part", None, False), "damage": ("text", None, False),
    "note": ("text", None, False),
    # added to /2 (optional, so earlier records stay valid): the direction of the load against the protocol's, how the
    # specimen was held, and every loading and unloading point as [force N, reading mm]
    "off_axis_deg": ("num", (0.0, 90.0), False), "fixture": ("text", None, False), "readings": ("readings", None, False)}
FIELDS = {**{k: v for k, v in FIELDS_V1.items() if k not in ("load_test_pin", "tension_max_n", "tension_residual_mm",
                                                           "stop_max_n", "flap_deflection_note")},
          "load_trials": ("trials", None, False, "yük denemeleri: her biri {test: " + " / ".join(TESTS) + ", pin_type: "
                          + " / ".join(PIN_TYPES) + ", pin_nominal_mm, pin_measured_mm, force_n, lever_mm (pim eksenine dik kol), "
                          "off_axis_deg (yükün protokol yönünden sapması), fixture (bağlama ve yerçekimi yönü), repeats, "
                          "readings ([[kuvvet N, okuma mm], …]: yükleme ve boşaltma noktaları), residual_mm (çekme), "
                          "deflection_mm (pim ekseni), stop_held (stop), damaged_part: " + " / ".join(PARTS) + ", damage, note}")}


def _schema(pred: dict) -> str:
    """The record schema of a kit: the one its package declares; the archived CT1 kit predates the declaration."""
    schema = pred.get("record_schema", SCHEMA_V1)
    if schema not in (SCHEMA_V1, SCHEMA):
        raise ValueError(f"paketin kayıt şeması tanınmıyor: {schema!r}")
    return schema


def template(pred: dict, prefill: dict | None = None) -> str:
    fields = FIELDS_V1 if _schema(pred) == SCHEMA_V1 else FIELDS
    rec = {k: None for k in fields}
    rec.update(schema=_schema(pred), kit_design_sha256=pred["kit_design_sha256"], notes="")
    if "load_trials" in fields:
        rec["load_trials"] = []
    rec.update({k: v for k, v in (prefill or {}).items() if k in fields and v is not None})
    return json.dumps(rec, indent=1, ensure_ascii=False)


def _trials(raw) -> list:
    """Validated load trials (a pasted list is a trust boundary: every key, type and range is checked)."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MAX_TRIALS:
        raise fit.RecordError(f"load_trials: en çok {MAX_TRIALS} denemeli bir liste olmalı")
    errs, out = [], []
    for k, tr in enumerate(raw, start=1):
        if not isinstance(tr, dict):
            errs.append(f"load_trials[{k}]: nesne olmalı")
            continue
        errs += [f"load_trials[{k}]: bilinmeyen alan {key}" for key in tr if key not in TRIAL_FIELDS]
        for key, (kind, rng, required) in TRIAL_FIELDS.items():
            v = tr.get(key)
            if v is None:
                if required:
                    errs.append(f"load_trials[{k}].{key}: zorunlu")
                continue
            ok = {"test": v in TESTS, "pin_type": v in PIN_TYPES, "part": v in PARTS, "bool": isinstance(v, bool),
                  "readings": isinstance(v, list) and len(v) <= MAX_READINGS and all(
                      isinstance(q, list) and len(q) == 2 and fit._number(q[0]) and fit._number(q[1])
                      and 0.0 <= q[0] <= TRIAL_FIELDS["force_n"][1][1] and -50.0 <= q[1] <= 50.0 for q in v),
                  "text": isinstance(v, str) and len(v) <= 500,
                  "num": fit._number(v) and rng is not None and rng[0] <= v <= rng[1],
                  "int": isinstance(v, int) and not isinstance(v, bool) and rng is not None and rng[0] <= v <= rng[1]}[kind]
            if not ok:
                errs.append(f"load_trials[{k}].{key}: geçersiz değer")
        out.append({key: tr.get(key) for key in TRIAL_FIELDS})
    if errs:
        raise fit.RecordError("; ".join(errs))
    return out


def parse(text: str, pred: dict) -> dict:
    """Validated record for this kit, in the schema its package declares. A record of another kit or of the other
    schema is refused."""
    if _schema(pred) == SCHEMA_V1:
        return fit.parse(text, pred, fields=FIELDS_V1, schema=SCHEMA_V1)
    rec = fit.parse(text, pred, fields=FIELDS, schema=SCHEMA)
    rec["load_trials"] = _trials(rec.get("load_trials"))
    return rec


def _load_flags_v1(rec: dict, tp: dict, acc: dict) -> tuple[list, list]:
    """Warnings for the summary load fields of schema /1. Its pin is free text, so above the printed-pin step the
    hardware cannot be confirmed: such a record is flagged whatever the text says, and kept."""
    num = lambda k: rec.get(k) if isinstance(rec.get(k), (int, float)) else None      # noqa: E731
    warnings, printed, top = [], max(tp["tension_steps_n"]), max(tp["tension_steps_n"] + tp["tension_steps_metal_pin_n"])
    pull = num("tension_max_n")
    if num("tension_residual_mm") is not None and num("tension_residual_mm") > acc["tension_residual_max_mm"]:
        warnings.append(f"Çekmede kalıcı uzama {pp._tr(acc['tension_residual_max_mm'])} mm eşiğinin üstünde.")
    if pull is not None and num("tension_residual_mm") is None:
        warnings.append("Çekme kuvveti bildirildi, kalıcı uzama bildirilmedi.")
    if pull is not None and pull > top:
        warnings.append(f"Çekme kuvveti protokolün en büyük adımının ({top:g} N) üstünde.")
    elif pull is not None and pull > printed:
        said = (rec.get("load_test_pin") or "").strip() or "bildirilmedi"
        warnings.append(f"Çekme {pull:g} N, basılı pim sınırının ({printed:g} N) üstünde ve bu kayıt şemasında pim türü "
                        f"doğrulanamıyor (yazılan: {said}). Basılı pimle yapıldıysa protokol aşılmıştır; metal pimle "
                        "yapıldıysa bu kayıt bunu kanıtlamaz.")
    if num("stop_max_n") is not None and num("stop_max_n") > max(tp["stop_steps_n"]):
        warnings.append(f"Stop kuvveti protokolün en büyük adımının ({max(tp['stop_steps_n']):g} N) üstünde.")
    return warnings, []


def _load_flags(rec: dict, pred: dict) -> tuple[list, list]:
    """Per-trial judgement of schema /2: each trial against the protocol step of its own pin. An over-limit or
    unknown-hardware trial stays in the table with its flag; nothing is dropped or relabelled."""
    tp, acc = pred["test_plan"], pred["acceptance"]
    limits = {"çekme": {"basılı": max(tp["tension_steps_n"]), "metal": max(tp["tension_steps_metal_pin_n"])},
              "stop": {k: max(tp["stop_steps_n"]) for k in PIN_TYPES}, "pim ekseni": {k: max(tp["flap_steps_n"]) for k in PIN_TYPES}}
    metal_mm = pred["spec"]["pin_diameter_mm"]
    # a stop or pin-axis load acts on the joint as a moment about the pin: the budget is the protocol's largest
    # force at the protocol's own arm (the load tab). A span-wise pull is collinear with the pin and has no such arm.
    tab = pred["geometry"]["tab_lever_mm"]
    budget = {"stop": max(tp["stop_steps_n"]) * tab, "pim ekseni": max(tp["flap_steps_n"]) * tab}
    warnings, rows = [], []
    for k, tr in enumerate(rec.get("load_trials") or [], start=1):
        pin, test, force, state = tr["pin_type"], tr["test"], tr["force_n"], []
        limit = limits[test][pin or "basılı"]                 # unknown hardware is held to the printed-pin step
        what = f"Deneme {k} ({test}, {pin or 'pim türü bilinmiyor'}"
        what += "" if tr["pin_nominal_mm"] is None else f" Ø{pp._tr(tr['pin_nominal_mm'])}"
        what += ")"
        if pin is None:
            state.append("pim türü bilinmiyor")
            warnings.append(f"{what}: pim türü bildirilmedi; bilinmeyen donanım basılı pim sınırıyla değerlendirildi.")
        peak = max([q[0] for q in tr.get("readings") or []], default=0.0)
        if peak > force + 1e-9:                               # the stated largest force must cover its own readings
            state.append("okumalarda daha büyük kuvvet")
            warnings.append(f"{what}: okumalarda {peak:g} N var, bildirilen en büyük kuvvet {force:g} N. Değerlendirme "
                            "okumalardaki en büyük kuvvete göre yapıldı; kaydı düzeltin.")
            force = peak                                      # judged on the largest force the trial reports anywhere
        if force > limit + 1e-9:
            state.append(f"sınır {limit:g} N aşıldı")
            warnings.append(f"{what}: {force:g} N, bu pim için protokol sınırının ({limit:g} N) üstünde. Gözlem kayıtta "
                            + ("çekme denemesi olarak " if test == "çekme" else "") + "kalır; onay değildir.")
        off, moment = tr.get("off_axis_deg"), "—"
        if test in budget:
            arm = tr["lever_mm"]
            m = force * (tab if arm is None else arm)
            moment = pp._tr(m, 1) + (" (kol varsayıldı)" if arm is None else "")
            if arm is None:
                state.append("kol yazılmadı")
                warnings.append(f"{what}: kuvvetin pim eksenine dik kolu yazılmadı; moment doğrulanamadı (tırnak deliği, "
                                f"{pp._tr(tab, 1)} mm, varsayılırsa {pp._tr(m, 1)} N·mm).")
            elif m > budget[test] * (1.0 + 1e-9):
                state.append("moment sınırı aşıldı")
                warnings.append(f"{what}: {force:g} N × {pp._tr(arm, 1)} mm = {pp._tr(m, 1)} N·mm, bu deneme için protokol "
                                f"momentinin ({pp._tr(budget[test], 1)} N·mm) üstünde. Gözlem kayıtta kalır; onay değildir.")
            if off is not None and off > OFF_AXIS_TOL_DEG:
                state.append("yük yönü protokolden sapmış")
                warnings.append(f"{what}: yük yönü protokol yönünden {off:g}° sapmış; bu yükleme doğrulanmış bir yük durumu değildir.")
        elif off:                                             # a pull off its line loads the joint sideways as well
            side = force * math.sin(math.radians(off))
            state.append("çekme hattı sapmış")
            warnings.append(f"{what}: çekme hattı {off:g}° sapmış: yaklaşık {pp._tr(side, 1)} N yanal bileşen, tırnakta pim "
                            f"çevresinde {pp._tr(side * tab, 0)} N·mm kadar moment (yönü bildirilmedi). Bu bileşen doğrulanmış "
                            "bir yük durumu değildir.")
        if pin == "basılı" and tr["pin_nominal_mm"] is not None and not any(abs(tr["pin_nominal_mm"] - c) < 1e-9 for c in pred["pin_diameters_mm"]):
            state.append("pim çapı paketten değil")
            warnings.append(f"{what}: basılı pim çapı paketteki pimlerden biri değil.")
        if pin == "metal" and tr["pin_nominal_mm"] is not None and abs(tr["pin_nominal_mm"] - metal_mm) > 0.05:
            state.append("pim çapı modelden farklı")
            warnings.append(f"{what}: metal pim çapı modelin Ø{pp._tr(metal_mm)} piminden farklı.")
        if tr["pin_nominal_mm"] is not None and tr["pin_measured_mm"] is not None and abs(tr["pin_measured_mm"] - tr["pin_nominal_mm"]) > PIN_MEASURED_TOL_MM:
            state.append("ölçülen pim çapı nominalden farklı")
            warnings.append(f"{what}: ölçülen pim çapı ({pp._tr(tr['pin_measured_mm'])} mm) nominalden {pp._tr(PIN_MEASURED_TOL_MM)} mm'den fazla farklı.")
        if test == "çekme" and tr["residual_mm"] is None:
            state.append("kalıcı uzama bildirilmedi")
            warnings.append(f"{what}: çekme kuvveti bildirildi, kalıcı uzama bildirilmedi.")
        if tr["residual_mm"] is not None and tr["residual_mm"] > acc["tension_residual_max_mm"]:
            state.append("kalıcı uzama eşiği aşıldı")
            warnings.append(f"{what}: kalıcı uzama {pp._tr(acc['tension_residual_max_mm'])} mm eşiğinin üstünde.")
        if test == "stop" and tr["stop_held"] is None:
            state.append("stop sonucu bildirilmedi")
            warnings.append(f"{what}: stopun yük altında tutup tutmadığı bildirilmedi.")
        if tr["stop_held"] is False:
            state.append("stop tutmadı")
            warnings.append(f"{what}: stop yük altında tutmadı.")
        if tr["damaged_part"] or (tr["damage"] or "").strip():
            part = tr["damaged_part"] or "parça bildirilmedi"
            state.append(f"hasar ({part})")
            warnings.append(f"{what}: hasar ({part}): {(tr['damage'] or '').strip() or 'açıklama yok'}."
                            + (" Bu, mafsal gövdesinin değil pimin sonucudur." if tr["damaged_part"] == "pim" else ""))
        rows.append({"Deneme": k, "Tür": test, "Pim": pin or "bilinmiyor",
                     "Pim Ø (nominal / ölçülen) [mm]": " / ".join("—" if v is None else pp._tr(v) for v in
                                                                 (tr["pin_nominal_mm"], tr["pin_measured_mm"])),
                     "Kuvvet [N]": f"{tr['force_n']:g}" + (f" (okumalarda {peak:g})" if peak > tr["force_n"] + 1e-9 else ""), "Kol [mm]": pp._tr(tr["lever_mm"], 1) if tr["lever_mm"] is not None else
                     pp._tr(pred["geometry"]["tab_lever_mm"], 1) + " (yazılmadı: tırnak)",
                     "Moment [N·mm]": moment, "Okuma sayısı": len(tr.get("readings") or []),
                     "Tekrar": tr["repeats"] if tr["repeats"] is not None else "yazılmadı",
                     "Durum": "; ".join(state) or "uyarı yok"})
    return warnings, rows


def classify(rec: dict, pred: dict) -> dict:
    """What a record of this kit is: an observation of the hand-loaded specimen, shown beside the model's numbers.
    It is never applied to a design and never direct evidence for a metal pin or an operating speed."""
    f, g = pred["fold"], pred["geometry"]
    rows = [{"Büyüklük": "Kullanılan pim (CAD)", "Gözlem": f"Ø{pp._tr(rec['pin_variant_mm'])} mm",
             "Model": "Ø" + " / ".join(pp._tr(p) for p in pred["pin_diameters_mm"])},
            {"Büyüklük": "Ölçülen pim çapı", "Gözlem": f"{pp._tr(rec['pin_diameter_a_mm'])} mm", "Model": "—"},
            {"Büyüklük": "İleri katlanma", "Gözlem": f"{pp._tr(rec['fold_reached_deg'], 0)}°",
             "Model": f"{pp._tr(f['clear_to_deg'], 1)}° (katı model), {pp._tr(f['law_travel_deg'], 0)}° (yasa)"},
            {"Büyüklük": "Açık stop oturuyor", "Gözlem": "evet" if rec["open_stop_seats"] else "hayır", "Model": "evet"},
            {"Büyüklük": "Toplam eksenel boşluk", "Gözlem": "—" if rec.get("end_play_total_mm") is None else
             f"{pp._tr(rec['end_play_total_mm'])} mm", "Model": f"{pp._tr(g['end_play_total_mm'])} mm"},
            {"Büyüklük": "Tırnakta serbest oynama", "Gözlem": "—" if rec.get("rocking_at_tab_mm") is None else
             f"{pp._tr(rec['rocking_at_tab_mm'])} mm", "Model": f"{pp._tr(g['rocking_at_tab_total_mm'])} mm"}]
    acc, tp, warnings = pred["acceptance"], pred["test_plan"], []
    if rec["fold_reached_deg"] < acc["fold_min_deg"]:
        warnings.append(f"Katlanma {acc['fold_min_deg']:.0f}° eşiğinin altında.")
    if not rec["open_stop_seats"]:
        warnings.append("Açık stop oturmuyor.")
    if not rec["rotation_free"]:
        warnings.append("Dil elle serbest dönmüyor.")
    if not (rec["clip_installs"] and rec["clip_retains"]):
        warnings.append("Klips takılmadı veya yerinde kalmadı.")
    if rec["insertion_fit"] in fit.FITS[:2]:                 # no entry, or only with force
        warnings.append(f"Pim geçmesi: {rec['insertion_fit']}.")
    num = lambda k: rec.get(k) if isinstance(rec.get(k), (int, float)) else None      # noqa: E731
    if num("end_play_total_mm") is not None and num("end_play_total_mm") > acc["end_play_max_mm"]:
        warnings.append(f"Eksenel boşluk {pp._tr(acc['end_play_max_mm'])} mm eşiğinin üstünde.")
    for before, after, what in (("end_play_total_mm", "end_play_after_mm", "eksenel boşluk"),
                                ("rocking_at_tab_mm", "rocking_after_mm", "tırnaktaki oynama")):
        if num(before) is not None and num(after) is not None and num(after) - num(before) > acc["play_growth_max_mm"]:
            warnings.append(f"Çevrimlerden sonra {what} {pp._tr(acc['play_growth_max_mm'])} mm'den fazla arttı.")
    load_warnings, trials = _load_flags_v1(rec, tp, acc) if _schema(pred) == SCHEMA_V1 else _load_flags(rec, pred)
    warnings += load_warnings
    declared = pred.get("declared_process") or {}
    for k in ("print_material_family", "print_nozzle_mm", "print_layer_mm", "print_walls", "print_infill_fraction"):
        if declared.get(k) is not None and rec.get(k) is not None and rec[k] != declared[k]:
            warnings.append(f"Baskı süreci beyan edilenden farklı: {k} = {rec[k]} (beyan: {declared[k]}).")
    if (rec.get("damage_observed") or "").strip():
        warnings.append("Hasar bildirildi: " + rec["damage_observed"].strip())
    return {"label": "çatal–dil numune gözlemi (tasarıma uygulanmaz)", "evidence": EVIDENCE, "direct_for_metal": False,
            "applied": False, "record_sha256": hashlib.sha256(json.dumps(rec, sort_keys=True).encode()).hexdigest(),
            "rows": rows, "trials": trials, "warnings": warnings}


def build(d: PrototypeDesign, spec: clevis.ClevisSpec) -> dict:
    """The specimen, the printed pins and the clip, with the open assembly posed."""
    b3d = cad._b3d()
    sp = clevis.specimen(d, spec)
    T = spec.thickness_mm
    hw = pin_hardware(spec)
    pins = {dia: pp.pin_solid(dia, T, k, hw) for k, dia in enumerate(printed_pins(spec))}
    clip = pp.clip_solid(hw)
    g0, g1, top = pp._groove_z(T, hw)
    loc = sp["meta"]["location"]
    z_head = -0.5 * T - hw.head_height_mm
    place = lambda shape, w: loc * (b3d.Pos(0.0, 0.0, w) * shape)        # noqa: E731
    posed = {"pin": place(pins[printed_pins(spec)[1]], z_head), "clip": place(clip, z_head + g0)}
    return {"specimen": sp, "pins": pins, "clip": clip, "posed": posed, "pin_length_mm": top,
            "groove_mm": (g0, g1), "z_head_mm": z_head}


def hardware_posed(joint: dict) -> dict:
    """The middle printed pin and the clip in place on a joint in the open pose (specimen or full blade): the head
    under one cheek, the clip in its groove beyond the other."""
    b3d = cad._b3d()
    spec = joint["spec"]
    hw, T, loc = pin_hardware(spec), spec.thickness_mm, joint["meta"]["location"]
    z_head = -0.5 * T - hw.head_height_mm
    place = lambda shape, w: loc * (b3d.Pos(0.0, 0.0, w) * shape)        # noqa: E731
    return {"pin": place(pp.pin_solid(printed_pins(spec)[1], T, 1, hw), z_head),
            "clip": place(pp.clip_solid(hw), z_head + pp._groove_z(T, hw)[0])}


def kit_identity(d: PrototypeDesign, spec: clevis.ClevisSpec, protocol: int | None = None) -> str:
    """Identity of the printed kit: the joint (``clevis.identity``) and everything else that shapes the parts and the
    protocol a record answers to: the specimen's fixtures, the pin set and clip, the load steps and the thresholds.
    A later protocol revision of the same parts is another identity: a record answers to the protocol it followed.
    Revision 1 keeps the key it was issued with."""
    key = {"kind": SCHEMA, "joint": clevis.identity(d, spec),
           "fixtures": [clevis.SPECIMEN_STUB_MM, clevis.CLAMP_MM, clevis.TAB_MM, clevis.TAB_HOLE_MM],
           "layout": "both parts on the edge flat",
           "pins": printed_pins(spec), "pin_spec": asdict(pin_hardware(spec)), "reference_rpm": REFERENCE_RPM,
           "steps": [TENSION_STEPS_N, TENSION_STEPS_METAL_PIN_N, stop_steps(spec, protocol), flap_steps(spec, protocol)],
           "judgement": JUDGEMENT}
    if protocol_of(spec, protocol) >= 2:
        key["protocol"] = protocol_of(spec, protocol)
    if spec.skin == "plates":                                # the form the CT1 kit was issued in: its hash must not change
        key["kind"] = SCHEMA_V1
        del key["layout"]
    return hashlib.sha256(json.dumps(key, sort_keys=True, default=list).encode()).hexdigest()


def step_checks(d: PrototypeDesign, spec: clevis.ClevisSpec, joint: dict, tab_lever_mm: float, protocol: int | None = None) -> list[dict]:
    """The model's own stresses at the largest step of each load test of a protocol revision, with the design's safety
    factor: a step the model cannot carry is not offered (``predictions`` refuses it). Hand rows only; they do not
    bound a real part."""
    mat, sf = clevis.MATERIALS[d.print_model.material], d.operating.safety_factor
    lever = joint["meta"]["stop_lever_mm"]
    arm = spec.cheek_mm / 2.0 + spec.axial_gap_mm + spec.tongue_mm / 4.0
    dia = min(printed_pins(spec))                           # the thinnest printed pin
    out = []

    def add(step, key, label, stress, allow):
        out.append({"step": step, "key": key, "label": label, "stress_mpa": stress, "allowable_mpa": allow,
                    "utilisation_with_safety_factor": sf * stress / allow})

    def rows(step, force=0.0, couple=0.0, stop=0.0, keys=()):
        load = {"rpm": 0.0, "aero_included": True, "pin_force_inplane_n": force, "pin_couple_nmm": couple, "stop_force_n": stop}
        for r in clevis.strength(joint, load):
            if r["key"] in keys:
                add(step, r["key"], r["label"], r["stress_mpa"], r["allowable_mpa"])
    F = TENSION_STEPS_N[-1]
    # the printed pin stands upright on the plate: its bending and its shear planes load the layer bonds
    add(f"çekme {F:g} N, basılı pim Ø{dia:g}", "printed_pin_bending", "Basılı pim eğilmesi (katmanlar arası)",
        32.0 * (F / 2.0) * arm / (math.pi * dia ** 3), mat["tensile_z_mpa"])
    add(f"çekme {F:g} N, basılı pim Ø{dia:g}", "printed_pin_shear", "Basılı pim çift kesme (katmanlar arası)",
        (F / 2.0) / (math.pi * dia * dia / 4.0), mat["tensile_z_mpa"])
    F = TENSION_STEPS_METAL_PIN_N[-1]
    rows(f"çekme {F:g} N, metal pim", force=F, keys=("bearing_tongue", "bearing_cheeks", "net_tongue", "shear_out_tongue",
                                                    "neck_tongue", "net_cheeks", "cheek_root"))
    stop = stop_steps(spec, protocol)[-1]
    Fs = stop * tab_lever_mm / lever
    rows(f"stop {stop:g} N", stop=Fs, keys=("stop_face", "stop_tail_bending", "stop_tail_root"))
    flap = flap_steps(spec, protocol)[-1]
    rows(f"pim eksenine paralel {flap:g} N", couple=flap * tab_lever_mm, keys=("cheek_root", "bearing_cheeks"))
    return out


def fixture(d: PrototypeDesign, spec: clevis.ClevisSpec, kit: dict) -> dict:
    """How the specimen is held in each load test, in the hinge frame and against gravity, and the loads that act
    before any weight is hung: the tongue part's own weight and its moment about the pin. Geometry and the declared
    density only; the hook and string are weighed by the operator."""
    b3d = cad._b3d()
    sp = kit["specimen"]
    c = sp["outer"].center()
    at = (sp["meta"]["location"].inverse() * b3d.Location((c.X, c.Y, c.Z))).position      # hinge frame
    grams = sp["outer"].volume * clevis.MATERIALS[d.print_model.material]["density_g_cm3"] * 1e-3
    weight = grams * 1e-3 * GRAVITY
    lever = sp["meta"]["tab_lever_mm"]
    return {"frame": "menteşe çerçevesi: u veter boyunca firar kenarına, v açıklık boyunca dışa, w pim ekseni (pim başından klipse)",
            "tongue_part_mass_g": grams, "tongue_part_weight_n": weight, "tongue_part_centroid_hinge_mm": [at.X, at.Y, at.Z],
            "own_weight_moment_about_pin_nmm": weight * at.Y, "own_weight_as_tab_force_n": weight * at.Y / lever,
            "basis": "dil parçasının CAD hacmi ve beyan edilen yoğunluk (dolu kesit varsayımı: gerçek parça daha hafiftir)",
            "tests": {
                "pim ekseni": {"load_hinge": [0.0, 0.0, 1.0], "gravity_hinge": [0.0, 0.0, 1.0],
                               "hold": "kıskaç bloğu mengenede; pim ekseni düşey, pim başı üstte, klips altta (montajdaki duruşun tersi); "
                                       "açıklık yatay"},
                "stop": {"load_hinge": [1.0, 0.0, 0.0], "gravity_hinge": [1.0, 0.0, 0.0],
                         "hold": "kıskaç bloğu mengenede; pim ekseni yatay, açıklık yatay; tablaya basılan düz yüz (hücum kenarı tarafı) "
                                 "yukarı bakar, firar kenarı aşağıda"},
                "çekme": {"load_hinge": [0.0, 1.0, 0.0], "gravity_hinge": [0.0, 1.0, 0.0],
                          "hold": "kıskaç bloğu mengenede; açıklık düşey, yük tırnağı aşağıda"}}}


def predictions(d: PrototypeDesign, spec: clevis.ClevisSpec, kit: dict, sweep: dict, joint: dict, contact_solution=None,
                protocol: int | None = None) -> dict:
    """``joint``: the full-blade joint (``clevis.build``). The reference case is the full outer blade's load: the
    specimen's short stub is never spun and its own mass is not the load the joint is sized for.
    ``contact_solution``: an optional FE summary of this joint ({force_n, tab_displacement_mm, source, checks,
    screening}); ``checks`` are ``fe_step_checks`` and a step they refuse is refused here."""
    sp = kit["specimen"]
    fr, pl = sp["meta"]["frame"], clevis.play(spec)
    ld = clevis.loads(joint, REFERENCE_RPM)
    lever = sp["meta"]["tab_lever_mm"]
    rows = clevis.strength(joint, ld)
    checks = step_checks(d, spec, joint, lever, protocol)
    over = [c for c in checks if not c["utilisation_with_safety_factor"] <= 1.0]
    if over:
        raise ValueError("Yük adımı modelin taşıyabildiğinin üstünde: " + "; ".join(f"{c['step']}: {c['label']}" for c in over))
    faults = contact_faults(contact_solution, clevis.identity(d, spec))
    if faults:                                               # a foreign solution, or a step the joint's own solution refuses
        raise ValueError("Temas çözümü pakete alınamadı: " + "; ".join(faults) + ".")
    if not TENSION_STEPS_METAL_PIN_N[-1] < ld["cf_force_n"]:
        raise ValueError("En büyük çekme adımı referans merkezkaç kuvvetinin altında değil.")
    acc = {"fold_min_deg": math.floor(sweep["clear_to_deg"] - JUDGEMENT["fold_margin_deg"]),
           "end_play_max_mm": pl["axial_float_mm"] + JUDGEMENT["end_play_margin_mm"],
           "play_growth_max_mm": JUDGEMENT["play_growth_max_mm"], "tension_residual_max_mm": JUDGEMENT["tension_residual_max_mm"],
           "basis": "katlanma ve eksenel boşluk eşiği modelden (katı tarama, yuva boşluğu) ve seçilmiş bir paydan; "
                    "boşluk artışı ve kalıcı uzama eşikleri seçilmiş değerlerdir (kumpas çözünürlüğünün birkaç katı)"}
    rev = protocol_of(spec, protocol)
    stops, flaps = stop_steps(spec, rev), flap_steps(spec, rev)
    return {
        **({} if rev < 2 else {
            "protocol_revision": rev, "fixture": fixture(d, spec, kit),
            "measurement": {"single_reading_uncertainty_mm": READING_UNCERTAINTY_MM,
                            "basis": "seçilmiş değer (kumpas derinlik çubuğu, esnek plastik parça); ölçülmüş değildir"},
            "pin_retention": {"groove_root_mm": pin_hardware(spec).groove_root_mm, "head_diameter_mm": pin_hardware(spec).head_diameter_mm,
                              "clip_thickness_mm": pin_hardware(spec).clip_thickness_mm, "clip_seat_mm": pin_hardware(spec).clip_seat_mm,
                              "allowable_across_layers_mpa": clevis.MATERIALS[d.print_model.material]["tensile_z_mpa"],
                              "model": "temas çözümünde pim bir ucundan eksen boyunca tutulur (baş ve klipsin yerine); klipsin "
                                       "kanaldan yana doğru çıkması ve başın yanağa oturması modellenmedi"}}),
        "schema": clevis.KIT_SCHEMA, "record_schema": SCHEMA, "kit_design_sha256": kit_identity(d, spec, rev),
        "joint_sha256": clevis.identity(d, spec),
        "kit_design_name": f"{d.name}-{spec.name}",
        "design_sha256": d.identity, "evidence": EVIDENCE, "physical_qualification": False, "operating_envelope": None,
        "rpm_limit": None, "pin_diameters_mm": list(printed_pins(spec)), "coupon_steps_mm": [], "spec": asdict(spec),
        "geometry": {"knuckle_thickness_mm": spec.thickness_mm, "tongue_mm": spec.tongue_mm, "cheek_mm": spec.cheek_mm,
                     "slot_width_mm": spec.tongue_mm + 2.0 * spec.axial_gap_mm, "end_play_total_mm": pl["axial_float_mm"],
                     "rocking_deg": pl["rocking_deg"], "rocking_at_tab_total_mm": 2.0 * lever * math.tan(math.radians(pl["rocking_deg"])),
                     "hole_diameter_mm": spec.hole_diameter_mm, "lap_radius_mm": spec.lap_radius_mm,
                     "wall_radius_mm": spec.wall_radius_mm, "pin_length_mm": kit["pin_length_mm"],
                     "pin_under_head_to_groove_mm": kit["groove_mm"][0] - pin_hardware(spec).head_height_mm,
                     "pin_head_diameter_mm": pin_hardware(spec).head_diameter_mm, "pin_diameter_mm": spec.pin_diameter_mm,
                     "tab_lever_mm": lever, "clamp_hole_to_pin_mm": sp["meta"]["clamp_hole_to_pin_mm"],
                     "axis_tilt_deg": fr["tilt_deg"], "pin_to_leading_edge_mm": fr["to_le_mm"],
                     "pin_to_trailing_edge_mm": fr["to_te_mm"], "blade_thickness_at_pin_mm": fr["blade_thickness_at_pin_mm"],
                     "stop_lever_mm": sp["meta"]["stop_lever_mm"], "stop_face_mm2": sp["meta"]["stop_face_mm2"],
                     "tab_radius_mm": spec.tab_radius_mm, "tongue_neck_mm2": joint["meta"]["tongue_neck_mm2"]},
        "fold": {"direction": "ileri (uç hücum kenarına doğru)" if spec.fold > 0 else "geri (uç firar kenarına doğru)",
                 "law_travel_deg": sweep["law_travel_deg"], "clear_to_deg": sweep["clear_to_deg"],
                 "first_contact_deg": sweep["first_contact_deg"], "step_deg": sweep["step_deg"],
                 "open_overlap_mm3": sweep["open_overlap_mm3"], "stop_engages": sweep["stop_engages"],
                 "failed_poses_deg": sweep["failed_poses_deg"],
                 "method": "katı modelde örtüşme hacmi ve yüzey mesafesi; çözülemeyen poz temas sayılır; ilk temas 0,25°'ye inceltildi"},
        "reference_case": {"rpm": REFERENCE_RPM, "note": "referans durum; izin verilen devir değildir",
                           "outer_blade_mass_g": ld["outer_mass_g"], "cf_force_n": ld["cf_force_n"],
                           "seating_moment_nmm": ld["seating_moment_nmm"], "seated": ld["seated"],
                           "stop_force_n": ld["stop_force_n"], "pin_force_n": ld["pin_force_inplane_n"],
                           "screening": {r["key"]: {"stress_mpa": r["stress_mpa"], "allowable_mpa": r["allowable_mpa"]} for r in rows}},
        "test_plan": {"tension_steps_n": list(TENSION_STEPS_N), "tension_steps_metal_pin_n": list(TENSION_STEPS_METAL_PIN_N),
                      "stop_steps_n": list(stops), "flap_steps_n": list(flaps),
                      "stop_moment_at_max_nmm": stops[-1] * lever, "flap_moment_at_max_nmm": flaps[-1] * lever,
                      "largest_tension_over_reference": TENSION_STEPS_METAL_PIN_N[-1] / ld["cf_force_n"],
                      "safety_factor": d.operating.safety_factor, "checks": checks,
                      "basis": "adımlar seçilmiş sabit değerlerdir; model her adımın en büyüğünü emniyet katsayısıyla denetler"},
        "contact_solution": contact_solution,
        "surface": {k: v for k, v in clevis.surface_report(d, spec).items() if k != "sections"},
        "acceptance": acc, "declared_process": fit.declared_prefill(d),
    }


COLORS = {"catal": "#4c78a8", "dil": "#e45756", "pim": "#3a3a3a", "klips": "#54a24b"}


def _color(name):
    return next((c for k, c in COLORS.items() if k in name), "#888888")


def _figures(d, spec, kit, sweep, folder: Path) -> list:
    """Assembly views of the specimen (CAD previews, not slicer previews)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    b3d = cad._b3d()
    sp = kit["specimen"]
    fr = sp["meta"]["frame"]
    back = sp["meta"]["location"].inverse()                      # blade frame → hinge frame
    loc_parts = {"catal": back * sp["inner"], "dil": back * sp["outer"], "pim": back * kit["posed"]["pin"],
                 "klips": back * kit["posed"]["clip"]}
    files = []

    def mesh(shape):
        v, f = cad.tessellate(shape, 0.05, 0.3)
        return v, f

    # 1) assembled, open: from above and from below (hinge frame)
    fig = plt.figure(figsize=(15, 7.2))
    meshes = [(*mesh(s), _color(k)) for k, s in loc_parts.items()]
    for k, (elev, azim, sub) in enumerate(((28, -60, "üstten: klips ve pim ucu"), (-28, -60, "alttan: pim kafası"))):
        ax = fig.add_subplot(1, 2, k + 1, projection="3d")
        lo, hi = pp._scene(ax, meshes)
        ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
        ax.set_box_aspect(hi - lo)
        ax.view_init(elev=elev, azim=azim)
        ax.set_xlabel("u, veter [mm]"); ax.set_ylabel("v, açıklık [mm]"); ax.set_zlabel("w, pim ekseni [mm]")
        ax.set_title(sub, fontsize=10)
    fig.suptitle(f"{d.name}-{spec.name} çatal–dil numunesi — montajlı, açık konum (θ = 0°), "
                 f"pim Ø{pp._tr(printed_pins(spec)[1])} (gösterilen: ortadaki basılı pim)\n"
                 "CAD önizleme (montaj katıları) — dilimleyici önizlemesi değil", fontsize=11)
    fig.tight_layout()
    p = folder / "gorseller" / "montaj_acik.png"
    fig.savefig(p, dpi=110); plt.close(fig); files.append(p)

    # 2) exploded along the pin axis
    fig = plt.figure(figsize=(9, 8))
    ax = fig.add_subplot(1, 1, 1, projection="3d")
    off = {"catal": 0.0, "dil": 14.0, "pim": -16.0, "klips": 26.0}
    meshes = []
    for k, s in loc_parts.items():
        v, f = mesh(s)
        meshes.append((v + np.array([0.0, 28.0 if k == "dil" else 0.0, off[k] if k != "dil" else 0.0]), f, _color(k)))
    lo, hi = pp._scene(ax, meshes)
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(hi - lo)
    ax.view_init(elev=24, azim=-58)
    ax.set_xlabel("u [mm]"); ax.set_ylabel("v [mm]"); ax.set_zlabel("w [mm]")
    ax.set_title("Patlatılmış montaj: çatal (mavi), dil (kırmızı, açıklık boyunca çekilmiş),\npim alttan (koyu), klips üstten (yeşil)",
                 fontsize=10)
    fig.tight_layout()
    p = folder / "gorseller" / "patlatilmis_montaj.png"
    fig.savefig(p, dpi=110); plt.close(fig); files.append(p)

    # 3) section through the pin axis along the span, and plan views at three fold angles
    fig, axes = plt.subplots(1, 4, figsize=(19, 5.2), gridspec_kw={"width_ratios": [1.5, 1, 1, 1]})
    slab = cad._box(b3d, -0.1, 0.1, -clevis.BIG, clevis.BIG, -clevis.BIG, clevis.BIG)
    ax = axes[0]
    for k in ("catal", "dil", "pim", "klips"):
        cut = clevis._bool("&", loc_parts[k], slab)
        polys = []
        for s in b3d.Compound(cut).solids():
            v, f = mesh(s)
            polys += [v[list(t)][:, [1, 2]] for t in f]
        ax.add_collection(PolyCollection(polys, facecolors=_color(k), edgecolors="none"))
    T, tt = spec.thickness_mm, spec.tongue_mm
    ax.set_xlim(-(spec.wall_radius_mm + spec.root_length_mm + 6), spec.wall_radius_mm + 8)
    ax.set_ylim(-0.5 * T - 4.0, 0.5 * T + 6.5)
    ax.set_aspect("equal")
    ax.axvline(0.0, color="k", ls="-.", lw=0.7)
    ax.set_xlabel("v, pim ekseninden açıklık boyunca [mm] (+ dışa)"); ax.set_ylabel("w, pim ekseni [mm]")
    ax.set_title(f"Pim ekseninden kesit: dil {pp._tr(tt, 1)} mm, yuva {pp._tr(tt + 2 * spec.axial_gap_mm)} mm,\n"
                 f"yanaklar 2 × {pp._tr(spec.cheek_mm, 1)} mm, toplam {pp._tr(T, 1)} mm; delik Ø{pp._tr(spec.hole_diameter_mm)}", fontsize=9)
    ax.grid(alpha=0.3)
    limit = sweep["clear_to_deg"]
    inner_v, inner_f = mesh(loc_parts["catal"])
    for ax, ang in zip(axes[1:], (0.0, 0.5 * limit, limit)):
        o = loc_parts["dil"].rotate(b3d.Axis.Z, spec.fold * ang)
        v, f = mesh(o)
        ax.add_collection(PolyCollection([inner_v[list(t)][:, :2] for t in inner_f], facecolors=_color("catal"), edgecolors="none", alpha=0.9))
        ax.add_collection(PolyCollection([v[list(t)][:, :2] for t in f], facecolors=_color("dil"), edgecolors="none", alpha=0.6))
        ax.plot(0, 0, "k+", ms=8)
        ax.set_xlim(-62, 34); ax.set_ylim(-66, 60)
        ax.set_aspect("equal")
        ax.set_xlabel("u, veter [mm] (hücum kenarı −u)"); ax.set_ylabel("v, açıklık [mm]")
        ax.set_title(f"θ = {spec.fold * ang:+.0f}°" + (" (açık, stop)" if ang == 0 else " (serbest sınır)" if ang == limit else ""), fontsize=9)
        ax.grid(alpha=0.3)
    fig.suptitle("Kesit ve katlanma konumları (menteşe düzleminde üstten) — CAD önizleme", fontsize=11)
    fig.tight_layout()
    p = folder / "gorseller" / "kesit_ve_katlanma.png"
    fig.savefig(p, dpi=110); plt.close(fig); files.append(p)
    return files


def _plate_preview(folder: Path, stem: str, title: str) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    objs = pp.read_3mf(folder / "3mf" / f"{stem}.3mf")
    fig = plt.figure(figsize=(15, 6.5))
    ax = fig.add_subplot(1, 2, 1)
    zmax = 0.0
    for name, V, F in objs:
        ax.add_collection(PolyCollection([V[list(t)][:, :2] for t in F], facecolors=_color(name), edgecolors="none", alpha=0.9))
        ax.text(V[:, 0].min(), V[:, 1].max() + 1.0, name, fontsize=7)
        zmax = max(zmax, float(V[:, 2].max()))
    allv = np.vstack([V for _, V, _ in objs])
    ax.set_xlim(allv[:, 0].min() - 5, allv[:, 0].max() + 5); ax.set_ylim(allv[:, 1].min() - 5, allv[:, 1].max() + 8)
    ax.set_aspect("equal"); ax.grid(alpha=0.3)
    ax.set_xlabel("tabla X [mm]"); ax.set_ylabel("tabla Y [mm]")
    ax.set_title(f"Üstten (z = 0 tabla düzlemi); en yüksek nesne {zmax:.1f} mm", fontsize=10)
    ax3 = fig.add_subplot(1, 2, 2, projection="3d")
    lo, hi = pp._scene(ax3, [(V, F, _color(name)) for name, V, F in objs])
    ax3.set_xlim(lo[0], hi[0]); ax3.set_ylim(lo[1], hi[1]); ax3.set_zlim(0, hi[2])
    ax3.set_box_aspect(hi - np.array([lo[0], lo[1], 0.0]))
    ax3.view_init(elev=28, azim=-60)
    ax3.set_xlabel("X"); ax3.set_ylabel("Y")
    fig.suptitle(f"{title}\nCAD önizleme: `3mf/{stem}.3mf` dosyasından okundu — dilimleyici önizlemesi DEĞİL "
                 "(destek, brim ve takım yolları gösterilmez)", fontsize=11)
    fig.tight_layout()
    p = folder / "gorseller" / f"onizleme_{stem}.png"
    fig.savefig(p, dpi=110); plt.close(fig)
    return p


# structural zones of a contact solution (``fe_cases.json``) and their names for the operator. Left out on purpose:
# the contact patches (compressive, mesh-bound), the pin, and the whole-part zones that hold the clamp and the load tab
FE_ZONES = {"tongue_hole_side": "dil deliği yanı", "tongue_net_hole_to_shoulder": "dil, delik ile omuz arası", "tongue_shoulder": "dil omzu",
            "tail_root": "stop kuyruğu kökü", "cheek_hole": "yanak deliği kenarı", "cheek": "yanak (delik dışı)", "cheek_root": "yanak kökü",
            "stop_wall": "çatal kökünde yuva ve stop cebi kenarı (kuyruğun girdiği cebin üstündeki ince kabuk)"}


def fe_run_ok(r) -> bool:
    """A contact solution counts only when it converged and its reactions balance the load (force and moment) within 1 %."""
    eq = r.get("equilibrium") if isinstance(r, dict) else None
    return bool(isinstance(eq, dict) and r.get("converged") is True and "error" not in r
                and all(_finite(eq.get(k)) and abs(eq[k]) <= 0.01 for k in ("residual_force_ratio", "residual_moment_ratio")))


def fe_failure(r) -> tuple[str, str]:
    """Why a run has no solution, as far as its record says: ("solver", the message MAPDL logged) when it logged an
    error (for example a load step that did not converge), ("interrupted", "") when the process ended with no error
    logged (the record cannot say why: stopped from outside, out of memory, or a command it refused), ("other", text)
    for anything else. None of them is a result."""
    text = str((r or {}).get("error") or "") if isinstance(r, dict) else ""
    i = text.find("MAPDL errors:")
    if i < 0:
        return "other", text[:120]
    logged = text[i + len("MAPDL errors:"):].split("|")[0].strip()
    return ("interrupted", "") if logged in ("", "none logged") else ("solver", logged[:160])


def _finite(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _fe_allowable(fe: dict):
    """The in-plane exploratory allowable a contact-solution file declares (None when it declares none)."""
    allow = (((fe or {}).get("materials") or {}).get("exploratory_allowables") or {}).get("in_plane_mpa")
    return float(allow) if _finite(allow) and allow > 0 else None


def fe_peak(r: dict) -> dict | None:
    """Largest tensile principal stress of one run over the structural zones, with its zone and place. The two cheeks
    are one zone. A nodal peak at a sharp corner is mesh-bound: this is a screening value, not a section stress."""
    best = None
    for key, z in (r.get("stress") or {}).items():
        zone = key[:-4] if key.endswith(("_pos", "_neg")) else key
        s1 = (z or {}).get("s1")
        if zone in FE_ZONES and isinstance(s1, list) and s1 and _finite(s1[0]) and (best is None or s1[0] > best["s1_mpa"]):
            best = {"zone": zone, "label": FE_ZONES[zone], "s1_mpa": float(s1[0]), "at_mm": s1[1:4]}
    return best


def fe_screening(fe: dict | None, safety_factor: float = 2.0) -> dict | None:
    """Screening estimate from the contact solutions at the joint's own reference pin force: the highest tensile peak
    of the reference pull and (when it counts) the combined reference case, in whichever zone it lies, against the
    in-plane exploratory allowable; scaled with the speed squared. None without a counted reference pull, when that
    run was not solved at the stated reference force, or when the file declares no allowable."""
    runs = (fe or {}).get("runs")
    ref = ((fe or {}).get("derived") or {}).get("reference") or {}
    allow = _fe_allowable(fe)
    if not isinstance(runs, dict) or not fe_run_ok(runs.get(ref.get("pull_ref"))) or allow is None or not _finite(ref.get("pin_force_n")):
        return None
    force = (runs[ref["pull_ref"]].get("load") or {}).get("force_n")
    if not (isinstance(force, list) and len(force) == 3 and all(_finite(x) for x in force) and force[0] == 0.0 == force[2]
            and abs(force[1] - ref["pin_force_n"]) <= 0.01 * abs(ref["pin_force_n"])):
        return None                                          # the named run is not the pull at the reference force
    used = [ref["pull_ref"]] + (["combined_ref"] if fe_run_ok(runs.get("combined_ref")) else [])
    peaks = [{**p, "run": n} for n in used for p in [fe_peak(runs[n])] if p and p["s1_mpa"] > 0]
    if not peaks:
        return None
    best = max(peaks, key=lambda p: p["s1_mpa"])
    return {**best, "runs_used": used, "reference_pin_force_n": ref["pin_force_n"], "allowable_mpa": allow, "safety_factor": safety_factor,
            "rpm_screening": REFERENCE_RPM * math.sqrt(allow / (safety_factor * best["s1_mpa"]))}


def _fe_allowables(fe: dict):
    """(in-plane, across-layer) exploratory allowables a contact-solution file declares, or None unless it declares both."""
    a = ((fe or {}).get("materials") or {}).get("exploratory_allowables") or {}
    ip, il = a.get("in_plane_mpa"), a.get("interlayer_mpa")
    return (float(ip), float(il)) if _finite(ip) and ip > 0 and _finite(il) and il > 0 else None


# material-axis demands of a printed body: the stress entry of each zone and whether the largest or the smallest counts
FE_DEMANDS = {"in_plane_tension": ("s_in_plane_max", 1.0), "across_layer_tension": ("s_across_layers_max", 1.0),
              "across_layer_compression": ("s_across_layers_min", -1.0), "interlayer_shear": ("tau_interlayer_max", 1.0)}
FE_CRITERIA = {"in_plane_tension": "katman düzleminde çekme", "across_layer_tension": "katmanlar arası çekme",
               "pin_across_layer_tension": "basılı pimde katmanlar arası çekme"}
PIN_TR = {"pla": "basılı", "steel": "metal"}


def fe_demands(r: dict, allowables: tuple) -> dict | None:
    """Material-axis demands of one run over the structural zones of the two printed bodies, and of the pin when it
    is printed: tension within the layer plane, tension and compression across the layers, shear on the layer plane.
    ``governing`` is the larger of the two ratios the declared values allow: in-plane tension against the in-plane
    allowable and across-layer tension against the across-layer one (for a printed pin, its across-layer tension
    too). Compression and shear are reported as demands only: the files declare no allowable for them, and none is
    invented here. None for a run that does not carry its layer axes and these stresses (the first contact model):
    such a run is not judged by direction."""
    if not isinstance(r, dict) or not isinstance(r.get("layer_axis"), dict):
        return None
    out = {}
    for name, (key, sign) in FE_DEMANDS.items():
        best = None
        for zk, z in (r.get("stress") or {}).items():
            zone = zk[:-4] if zk.endswith(("_pos", "_neg")) else zk
            v = (z or {}).get(key)
            if zone in FE_ZONES and isinstance(v, list) and v and _finite(v[0]) and (best is None or sign * v[0] > sign * best["mpa"]):
                best = {"mpa": float(v[0]), "zone": zone, "label": FE_ZONES[zone], "at_mm": v[1:4]}
        if best is None:
            return None
        out[name] = best
    ip, il = allowables
    ratios = {"in_plane_tension": out["in_plane_tension"]["mpa"] / ip, "across_layer_tension": out["across_layer_tension"]["mpa"] / il}
    allow = {"in_plane_tension": ip, "across_layer_tension": il, "pin_across_layer_tension": il}
    if (r.get("pin") or {}).get("material") == "pla":        # upright printed pin: bending pulls across its layers
        z = (r.get("stress") or {}).get("pin") or {}
        ten, tau = z.get("s_across_layers_max"), z.get("tau_interlayer_max")
        if not (isinstance(ten, list) and ten and _finite(ten[0]) and isinstance(tau, list) and tau and _finite(tau[0])):
            return None
        out["pin_across_layer_tension"] = {"mpa": float(ten[0]), "zone": "pin", "label": "basılı pim", "at_mm": ten[1:4]}
        out["pin_interlayer_shear"] = {"mpa": float(tau[0]), "zone": "pin", "label": "basılı pim", "at_mm": tau[1:4]}
        ratios["pin_across_layer_tension"] = out["pin_across_layer_tension"]["mpa"] / il
    crit = max(ratios, key=ratios.get)
    out["governing"] = {"criterion": crit, "ratio_to_allowable": ratios[crit], "allowable_mpa": allow[crit], **out[crit]}
    return out


def fe_run_demands(fe: dict | None, name: str) -> dict | None:
    """``fe_demands`` of one named run of a contact-solution file, with the allowables the file declares."""
    allow, r = _fe_allowables(fe), ((fe or {}).get("runs") or {}).get(name)
    return None if allow is None or not _fe_axes_ok(fe, r) else fe_demands(r, allow)


def load_plan(spec: clevis.ClevisSpec, protocol: int | None = None) -> dict:
    """The load steps of a kit at a protocol revision, as the predictions list them."""
    return {"tension_steps_n": list(TENSION_STEPS_N), "tension_steps_metal_pin_n": list(TENSION_STEPS_METAL_PIN_N),
            "stop_steps_n": list(stop_steps(spec, protocol)), "flap_steps_n": list(flap_steps(spec, protocol))}


def fe_directional_screening(fe: dict | None, safety_factor: float = 2.0) -> dict | None:
    """Screening at the joint's own reference loads by material axis: the governing ratio (``fe_demands``) of the
    reference pull and, when it counts, of the combined reference case, scaled with the speed squared. None unless
    the file is of the second contact model, declares both allowables, and its reference pull counts at the stated
    reference force. Nodal peaks with assumed properties: a screening figure, never a limit."""
    runs = (fe or {}).get("runs")
    ref = ((fe or {}).get("derived") or {}).get("reference") or {}
    allow = _fe_allowables(fe)
    if not isinstance(runs, dict) or allow is None or not fe_run_ok(runs.get(ref.get("pull_ref"))) or not _finite(ref.get("pin_force_n")):
        return None
    force = (runs[ref["pull_ref"]].get("load") or {}).get("force_n")
    if not (isinstance(force, list) and len(force) == 3 and all(_finite(x) for x in force) and force[0] == 0.0 == force[2]
            and abs(force[1] - ref["pin_force_n"]) <= 0.01 * abs(ref["pin_force_n"])):
        return None
    used = [ref["pull_ref"]] + (["combined_ref"] if fe_run_ok(runs.get("combined_ref")) else [])
    found = [(n, fe_demands(runs[n], allow)) for n in used]
    if any(d is None for _, d in found) or not all(_fe_base_run(fe, runs[n]) for n in used):
        return None
    run, dem = max(found, key=lambda x: x[1]["governing"]["ratio_to_allowable"])
    g = dem["governing"]
    if not g["ratio_to_allowable"] > 0:
        return None
    # the combined reference case is the more complete load: without it the figure is the pull's alone, and says so
    return {"run": run, "runs_used": used, "runs_missing": [] if "combined_ref" in used else ["combined_ref"],
            "reference_pin_force_n": ref["pin_force_n"], "safety_factor": safety_factor,
            "criterion": g["criterion"], "criterion_label": FE_CRITERIA[g["criterion"]], "zone": g["zone"], "label": g["label"],
            "demand_mpa": g["mpa"], "allowable_mpa": g["allowable_mpa"], "at_mm": g["at_mm"],
            "demands": {k: v for k, v in dem.items() if k != "governing"},
            "rpm_screening": REFERENCE_RPM * math.sqrt(1.0 / (safety_factor * g["ratio_to_allowable"]))}


BODIES = ("clevis", "tongue", "pin")


def _fe_axes_ok(fe: dict | None, r: dict) -> bool:
    """The run carries, for every body, the layer axis its file's geometry states (``print``, from the print
    transform). A run solved with other axes, or a file that does not state them, is not judged by direction."""
    frames, axes = ((fe or {}).get("geometry") or {}).get("print"), (r or {}).get("layer_axis")
    return (isinstance(frames, dict) and isinstance(axes, dict)
            and all(isinstance(frames.get(b), dict) and frames[b].get("axis") in (0, 1, 2) and axes.get(b) == frames[b]["axis"] for b in BODIES))


def _fe_base_run(fe: dict | None, r: dict, diameters: dict | None = None) -> bool:
    """A run of the base model: counted, isotropic, friction 0.2, pilot-node load, large displacement, its layer axes
    the file's, its material-axis stresses present. ``diameters``: {pin material: nominal diameters} the pin must be
    one of (None: any diameter)."""
    allow = _fe_allowables(fe)
    if allow is None or not fe_run_ok(r):
        return False
    load, pin = r.get("load") or {}, r.get("pin") or {}
    return (r.get("material_model") == "isotropic" and _finite(r.get("friction")) and abs(r["friction"] - 0.2) < 1e-9
            and isinstance(load.get("force_n"), list) and len(load["force_n"]) == 3 and all(_finite(x) for x in load["force_n"])
            and load.get("bc") == "pilot" and str((r.get("solver_settings") or {}).get("analysis", "")).startswith("static, large")
            and pin.get("material") in PIN_TR and _finite(pin.get("diameter_mm")) and _finite((r.get("mesh") or {}).get("h_contact_mm"))
            and (diameters is None or any(abs(pin["diameter_mm"] - d) < 1e-6 for d in diameters.get(pin["material"], [])))
            and _fe_axes_ok(fe, r) and fe_demands(r, allow) is not None)


def _same_force(a, b) -> bool:
    """Two load vectors within 1 % of the load: the 6 N stop step is solved as a whole number of N.mm (6.005 N)."""
    return math.dist(a, b) <= 0.01 * math.hypot(*b) + 1e-6


def _closed_contacts(r: dict) -> list[str]:
    """Names of the contact pairs of a run that carry load (some element sticking or sliding)."""
    return sorted(k for k, c in (r.get("contacts") or {}).items() if isinstance(c, dict)
                  and sum((c.get("status_elements") or {}).get(s, 0) for s in ("sticking", "sliding")) > 0)


def _pin_axial_n(r: dict):
    """Force along the pin that the model's axial restraint of the pin (it stands for the head and the clip) carries."""
    f = ((((r.get("equilibrium") or {}).get("reactions") or {}).get("pin_axial_restraint") or {}).get("force_n") or [None] * 3)[2]
    return abs(f) if _finite(f) else None


def fe_step_checks(fe: dict | None, tab_lever_mm: float, safety_factor: float = 2.0, *, flap_n: float,
                   wanted: list | None = None) -> list[dict]:
    """The largest step of each load test against this joint's contact solutions, **with the pin that test uses**:
    the printed-pin pull, the stop load and the load along the pin with the kit's printed pins, the metal-pin pull
    with the metal pin. A printed-pin step is solved for every printed pin diameter of the kit that the file holds;
    the diameters without a run are listed as missing and the step is then not complete.

    A run stands for a step only as the base model (isotropic, friction 0.2, pilot-node load, large displacement,
    the pin at a nominal diameter of the kit, each of these stated by the run), on the finest mesh on offer for its
    pin diameter, and only if it carries its material-axis stresses (``fe_demands``). The step's figure is the
    largest governing ratio of those runs: in-plane tension against the in-plane allowable, across-layer tension
    against the across-layer one, with the printed pin's own across-layer tension. A step without such a run has
    ``run`` None: unsolved, not passed. ``flap_n``: the kit's largest load along the pin."""
    runs = (fe or {}).get("runs")
    allow = _fe_allowables(fe)
    if not isinstance(runs, dict) or allow is None:
        return []
    geo = fe.get("geometry") or {}
    nominal = {"steel": [geo.get("pin_diameter_mm")], "pla": list(geo.get("printed_pin_diameters_mm") or [])}
    nominal = {k: sorted(float(d) for d in v if _finite(d)) for k, v in nominal.items()}

    base = {n: r for n, r in runs.items() if _fe_base_run(fe, r, nominal)}
    stop_n = STOP_STEPS_N[-1]
    wanted = wanted or [(f"çekme {TENSION_STEPS_N[-1]:g} N, basılı pim", "pla", (0.0, TENSION_STEPS_N[-1], 0.0)),
                        (f"stop {stop_n:g} N, basılı pim", "pla", (stop_n, 0.0, 0.0)),
                        (f"pim eksenine paralel {flap_n:g} N, basılı pim", "pla", (0.0, 0.0, flap_n)),
                        (f"çekme {TENSION_STEPS_METAL_PIN_N[-1]:g} N, metal pim", "steel", (0.0, TENSION_STEPS_METAL_PIN_N[-1], 0.0))]
    out = []
    for step, pin, force in wanted:
        hits = [(n, r) for n, r in base.items() if r["pin"]["material"] == pin and _same_force(r["load"]["force_n"], force)]
        head = {"step": step, "pin_type": PIN_TR[pin], "force_n": list(force)}
        if not hits:
            out.append({**head, "run": None, "utilisation_with_safety_factor": None, "pins_solved_mm": [], "pins_missing_mm": nominal[pin]})
            continue
        finest = {}                                          # per pin diameter: a finer mesh of another pin does not replace it
        for _, r in hits:
            dia = round(r["pin"]["diameter_mm"], 6)
            finest[dia] = min(finest.get(dia, math.inf), r["mesh"]["h_contact_mm"])
        used = [(n, r, fe_demands(r, allow)) for n, r in hits if r["mesh"]["h_contact_mm"] == finest[round(r["pin"]["diameter_mm"], 6)]]
        n, r, dem = max(used, key=lambda x: x[2]["governing"]["ratio_to_allowable"])
        g = dem["governing"]
        moved, closed = {}, {}
        for _, q, _ in used:                                 # tab displacement along the load, per pin (the larger of equal-mesh variants)
            u = (q.get("tab") or {}).get("along_load_mm")
            key = f"{q['pin']['diameter_mm']:g}"
            closed[key] = sorted(set(closed.get(key, [])) | set(_closed_contacts(q)))
            if _finite(u):
                moved[key] = max(moved.get(key, u), u)
        axial = [a for a in (_pin_axial_n(q) for _, q, _ in used) if a is not None]
        worst = lambda key, pick: pick(d[key]["mpa"] for _, _, d in used if key in d) if any(key in d for _, _, d in used) else None   # noqa: E731
        out.append({**head, "run": n, "pins_solved_mm": sorted(finest), "pins_missing_mm": [d for d in nominal[pin] if round(d, 6) not in finest],
                    "criterion": g["criterion"], "criterion_label": FE_CRITERIA[g["criterion"]], "zone": g["zone"], "label": g["label"],
                    "demand_mpa": g["mpa"], "at_mm": g["at_mm"], "allowable_mpa": g["allowable_mpa"],
                    "utilisation_with_safety_factor": safety_factor * g["ratio_to_allowable"],
                    "in_plane_tension_mpa": worst("in_plane_tension", max), "across_layer_tension_mpa": worst("across_layer_tension", max),
                    "across_layer_compression_mpa": worst("across_layer_compression", min), "interlayer_shear_mpa": worst("interlayer_shear", max),
                    "pin_across_layer_tension_mpa": worst("pin_across_layer_tension", max), "pin_interlayer_shear_mpa": worst("pin_interlayer_shear", max),
                    "tab_along_load_mm": moved, "displacement_range_mm": [min(moved.values()), max(moved.values())] if moved else None,
                    "closed_contacts": closed, "pin_axial_force_n": max(axial) if axial else None})
    return out


TEST_LOAD = {"çekme": (0.0, 1.0, 0.0), "stop": (1.0, 0.0, 0.0), "pim ekseni": (0.0, 0.0, 1.0)}   # unit load at the tab, hinge frame


def fe_load_steps(fe: dict | None, tab_lever_mm: float, safety_factor: float, plan: dict) -> list[dict]:
    """Every load step of a kit's plan with the pin it is run with: ``fe_step_checks`` rows with the test, the force,
    its perpendicular arm about the pin and the moment. A span-wise pull has no arm (its line passes through the
    pin). The largest stop and pin-axis steps are listed once more with the metal pin: a separate configuration,
    not a stand-in for the printed one. A step without a run of its own stays in the list as unsolved."""
    steps = ([("çekme", F, "pla") for F in plan["tension_steps_n"]] + [("çekme", F, "steel") for F in plan["tension_steps_metal_pin_n"]]
             + [("pim ekseni", F, "pla") for F in plan["flap_steps_n"]] + [("stop", F, "pla") for F in plan["stop_steps_n"]]
             + [("pim ekseni", plan["flap_steps_n"][-1], "steel"), ("stop", plan["stop_steps_n"][-1], "steel")])
    wanted = [(f"{t} {F:g} N, {PIN_TR[pin]} pim", pin, tuple(F * e for e in TEST_LOAD[t])) for t, F, pin in steps]
    rows = fe_step_checks(fe, tab_lever_mm, safety_factor, flap_n=plan["flap_steps_n"][-1], wanted=wanted)
    for row, (t, F, _) in zip(rows, steps):
        arm = None if t == "çekme" else tab_lever_mm
        row.update(test=t, load_n=F, arm_mm=arm, moment_nmm=None if arm is None else F * arm)
    return rows


def fe_pin_material_effect(fe: dict | None) -> list[dict]:
    """Runs of a steel pin at a printed pin's diameter (not a hardware configuration) beside the printed-pin run of
    the same load and mesh: what the pin's own flexibility adds to the tab displacement at the same fit."""
    runs, out = (fe or {}).get("runs"), []
    if not isinstance(runs, dict):
        return out
    printed = [float(x) for x in (fe.get("geometry") or {}).get("printed_pin_diameters_mm") or [] if _finite(x)]
    ok = {n: r for n, r in runs.items() if isinstance(r, dict) and _fe_base_run(fe, r) and _finite((r.get("tab") or {}).get("along_load_mm"))}
    for n, r in ok.items():                                  # the same base model on both sides: only the pin's material differs
        dia = r["pin"]["diameter_mm"]
        if r["pin"]["material"] != "steel" or not any(abs(dia - x) < 1e-6 for x in printed):
            continue
        twin = next(((m, q) for m, q in ok.items() if q["pin"]["material"] == "pla" and abs(q["pin"]["diameter_mm"] - dia) < 1e-6
                     and math.dist(q["load"]["force_n"], r["load"]["force_n"]) <= 1e-6 and q["mesh"]["h_contact_mm"] == r["mesh"]["h_contact_mm"]), None)
        if twin:
            out.append({"force_n": r["load"]["force_n"], "pin_mm": dia, "printed_run": twin[0], "steel_run": n,
                        "tab_printed_mm": twin[1]["tab"]["along_load_mm"], "tab_steel_mm": r["tab"]["along_load_mm"]})
    return out


def fe_refusals(contact_solution: dict | None) -> list[dict]:
    """The contact-solution step checks that exceed the allowable with the safety factor. An unsolved step (no
    figure) is not a refusal: the protocol and the page show it as unsolved, and the operator is told that the model
    says nothing about it. That is a choice: a step is refused on a result, never on the absence of one."""
    cs, out, seen = contact_solution or {}, [], set()
    for c in [*(cs.get("checks") or []), *(cs.get("steps") or [])]:      # the largest steps are in both lists: named once
        key = (c.get("pin_type"), tuple(c.get("force_n") or ()) or c.get("step"))
        if c.get("utilisation_with_safety_factor") is not None and not c["utilisation_with_safety_factor"] <= 1.0 and key not in seen:
            seen.add(key)
            out.append(c)
    return out


def contact_summary(fe: dict | None, joint_sha256: str, tab_lever_mm: float, safety_factor: float, flap_n: float, source: str,
                    plan: dict | None = None) -> dict | None:
    """What a package takes from its joint's contact solutions: the hardware-specific step checks, the screening by
    material axis and, from the very runs behind those checks, the tab displacement at the metal-pin pull and the
    range of the tab displacement over the printed pins at the largest load along the pin. None when the file is
    not this joint's."""
    if not isinstance(fe, dict) or (fe.get("geometry") or {}).get("kit_sha256") != joint_sha256:
        return None
    checks = fe_step_checks(fe, tab_lever_mm, safety_factor, flap_n=flap_n)
    out = {"source": source, "joint_sha256": joint_sha256, "checks": checks, "screening": fe_directional_screening(fe, safety_factor),
           "print_frames": (fe.get("geometry") or {}).get("print")}
    allow = _fe_allowables(fe)
    if allow is not None:
        out["allowables_mpa"] = {"in_plane": allow[0], "across_layers": allow[1]}
    if plan is not None:                                     # every step of the plan, and the pin's own flexibility at the same fit
        out.update(steps=fe_load_steps(fe, tab_lever_mm, safety_factor, plan), pin_material_effect=fe_pin_material_effect(fe))
    pull = next((c for c in checks if c["run"] and c["pin_type"] == "metal"), None)
    if pull and pull["displacement_range_mm"]:
        out.update(force_n=TENSION_STEPS_METAL_PIN_N[-1], tab_displacement_mm=pull["displacement_range_mm"][1])
    flap = next((c for c in checks if c["run"] and c["step"].startswith("pim eksenine paralel")), None)
    if flap and flap["displacement_range_mm"]:
        out["flap"] = {"force_n": flap_n, "deflection_mm": flap["displacement_range_mm"], "by_pin_mm": flap["tab_along_load_mm"],
                       "pin_type": flap["pin_type"], "pins_missing_mm": flap["pins_missing_mm"],
                       "note": "pim deliklerin ortasından, dil yuvanın ortasından başlar: toplam yer değiştirme, serbest oynama dahil"}
    return out


def contact_faults(contact_solution: dict | None, joint_sha256: str) -> list[str]:
    """Why a contact-solution summary may not go into this joint's package (empty: it may, or there is none)."""
    if contact_solution is None:
        return []
    out = [] if contact_solution.get("joint_sha256") == joint_sha256 else ["temas çözümü bu mafsalın kimliğine ait değil"]
    return out + [f"{c['step']}: {c.get('criterion_label', '')} {c.get('demand_mpa', c.get('s1_mpa', float('nan'))):.1f} MPa ({c.get('label', '')}), "
                  "temas çözümünün taşıyabildiğinin üstünde" for c in fe_refusals(contact_solution)]


def sweep_faults(sweep: dict) -> list[str]:
    """Why a specimen's fold sweep does not allow a package (empty: it does). Poses beyond the first contact cannot be
    reached, so an unresolved pose there does not count; it stays listed in the sweep."""
    out, first = [], sweep["first_contact_deg"]
    if sweep["open_overlap_mm3"] is None or sweep["open_overlap_mm3"] > clevis.OVERLAP_MM3:
        out.append(f"açık konumda örtüşme veya çözülemeyen poz ({sweep['open_overlap_mm3']})")
    if not sweep["stop_engages"]:
        out.append("stop devreye girmiyor")
    if first is None:
        out.append("katlanma aralığında ilk temas bulunamadı")
    reach = [a for a in sweep["failed_poses_deg"] if first is None or abs(a) <= first]
    if reach:
        out.append("serbest aralıkta çözülemeyen pozlar: " + ", ".join(f"{a:g}°" for a in reach))
    return out


GEOMETRY_DIRS = ("3mf", "stl", "step")


def _printable_content(path: Path):
    """What a printable file holds, apart from what an export stamps on it: an STL's bytes; for a 3MF the payload of
    every archive member with the random ``p:UUID`` values left out (the archive's timestamps are not content)."""
    if path.suffix != ".3mf":
        return path.read_bytes()
    with zipfile.ZipFile(path) as z:
        return {i.filename: re.sub(rb'p:UUID="[0-9a-fA-F-]+"', b'p:UUID=""', z.read(i.filename)) for i in z.infolist()}


def geometry_changes(folder: Path, issued: Path, names: list) -> list:
    """The geometry files of a package that the issued kit lacks, and the printable ones (3MF, STL) whose content
    differs from the issued file's: every vertex and triangle of every object, its name and its placement on the
    plate. A STEP file is not compared: its header carries the time of the export."""
    out = []
    for n in names:
        old, new = Path(issued) / n, Path(folder) / n
        try:
            same = old.is_file() and new.is_file() and (n.endswith(".step") or _printable_content(old) == _printable_content(new))
        except (OSError, zipfile.BadZipFile):
            same = False
        if not same:
            out.append(n)
    return out


def export_package(d: PrototypeDesign, spec: clevis.ClevisSpec, folder: Path, sweep: dict | None = None,
                   contact_solution: dict | None = None, protocol: int | None = None, issued: Path | None = None) -> dict:
    """Self-contained Turkish operator package of the short test joint: two plates (3MF, print orientation), STL per
    part, STEP per part (assembly frame, open), views, guides, the test protocol, the form and the record template.
    ``sweep``: the fold sweep of this specimen (computed when not given). A specimen whose model is not clean (an
    overlap or an unresolved pose when open, a stop that does not engage, an unresolved pose in the fold) is not
    packaged.

    ``issued``: the folder of the kit these parts were first issued in. The package is then a later protocol of the
    same parts: every printable file (3MF, STL) the code writes must hold what the issued one holds (STL: the same
    bytes; 3MF: the same archive members apart from the random object UUIDs), or nothing is packaged. The package
    then carries the issued geometry files themselves, byte for byte, and the predictions name the issued kit."""
    if spec.fold != 1:
        raise ValueError("Paket belgeleri ileri katlanan mafsal için yazılmıştır (fold = +1).")
    folder = Path(folder)
    if issued is not None and Path(issued).resolve() in (folder.resolve(), *folder.resolve().parents):
        raise ValueError("Yayımlanan paketin klasörüne yazılmaz: güncel paket ayrı bir klasöre yazılır.")
    b3d = cad._b3d()
    kit = build(d, spec)
    sp = kit["specimen"]
    sweep = clevis.sweep_to_contact(sp, step_deg=2.0) if sweep is None else sweep
    faults = sweep_faults(sweep)
    if faults:
        raise ValueError("Numune modeli temiz değil, paket yazılmadı: " + "; ".join(faults) + ".")
    for sub in ("3mf", "stl", "step", "gorseller"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    tag = spec.name
    inner, outer = clevis.print_oriented(sp)
    small = []
    for i, (dia, pin) in enumerate(kit["pins"].items()):
        small.append((f"{tag}_pim_D{dia:.2f}_{i}centik", pin.translate(b3d.Vector(8.0 + 14.0 * i, 8.0, 0.0))))
    for i in range(2):
        small.append((f"{tag}_klips_{i + 1}", kit["clip"].translate(b3d.Vector(10.0 + 16.0 * i, 24.0, 0.0))))
    dims_a, files = pp._write_plate(folder, "01A_kucuk_parcalar", small)
    outer = outer.translate(b3d.Vector(0.0, inner.bounding_box().size.Y + 10.0, 0.0))
    dims_b, files_b = pp._write_plate(folder, "01B_catal_ve_dil", [(f"{tag}_catal", inner), (f"{tag}_dil", outer)])
    files += files_b
    assembly = {f"{tag}_catal": sp["inner"], f"{tag}_dil": sp["outer"], f"{tag}_klips": kit["posed"]["clip"],
                f"{tag}_pim_D{printed_pins(spec)[1]:.2f}": kit["posed"]["pin"]}
    for name, shape in assembly.items():
        b3d.export_step(shape, str(folder / "step" / f"{name}.step"))
        files.append(folder / "step" / f"{name}.step")
    files += _figures(d, spec, kit, sweep, folder)
    files += [_plate_preview(folder, "01A_kucuk_parcalar", "Plaka 01A — pimler ve klipsler (destek yok, brim yok)"),
              _plate_preview(folder, "01B_catal_ve_dil", "Plaka 01B — çatal (kenarı üzerinde) ve dil ("
                             + ("kenarı üzerinde" if spec.skin == "blended" else "düz") + "); destek yok, 3 mm brim")]
    pred = pp._jsonable(predictions(d, spec, kit, sweep, clevis.build(d, spec), contact_solution, protocol))
    if issued is not None:
        issued = Path(issued)
        old = json.loads((issued / "predictions.json").read_text(encoding="utf-8"))
        if old["joint_sha256"] != pred["joint_sha256"]:
            raise ValueError("Yayımlanan paket başka bir mafsala ait.")
        geo = sorted(p for p in files if p.relative_to(folder).parts[0] in GEOMETRY_DIRS)
        was = [p.relative_to(issued).as_posix() for sub in GEOMETRY_DIRS for p in (issued / sub).glob("*") if p.is_file()]
        changed = geometry_changes(folder, issued, sorted({*was, *(p.relative_to(folder).as_posix() for p in geo)}))
        if changed:
            raise ValueError("Basılacak geometri yayımlanan paketten farklı, paket yazılmadı: " + ", ".join(changed))
        for p in geo:
            p.write_bytes((issued / p.relative_to(folder)).read_bytes())
        pred["issued_kit"] = {"kit_design_sha256": old["kit_design_sha256"], "folder": issued.name,
                              "geometry_files_identical": [p.relative_to(folder).as_posix() for p in geo]}
    from . import clevis_docs
    second = pred.get("protocol_revision", 1) >= 2
    docs = {"00_ONCE_BENI_OKU.md": clevis_docs.start(d, spec, pred), "BASKI_REHBERI.md": clevis_docs.guide(d, spec, pred, dims_a, dims_b),
            "MONTAJ.md": clevis_docs.assembly(d, spec, pred),
            "DENEME_PROTOKOLU.md": (clevis_docs.protocol2 if second else clevis_docs.protocol)(d, spec, pred),
            "BASKI_VE_DENEME_KAYDI.md": (clevis_docs.form2 if second else clevis_docs.form)(d, spec, pred),
            "deneme_kaydi.json": template(pred, fit.declared_prefill(d)),
            "predictions.json": json.dumps(pred, indent=1, ensure_ascii=False),
            "spec.json": json.dumps({"reference_design": json.loads(to_json(d)), "clevis": asdict(spec)}, indent=1,
                                    ensure_ascii=False)}
    for name, text in docs.items():
        (folder / name).write_text(text, encoding="utf-8")
        files.append(folder / name)
    sums = [(hashlib.sha256(p.read_bytes()).hexdigest(), p.relative_to(folder).as_posix()) for p in sorted(files)]
    (folder / "SHA256SUMS").write_text("".join(f"{h}  {n}\n" for h, n in sums), encoding="utf-8")
    return {"predictions": pred, "files": sums, "dims": dims_a + dims_b, "sweep": sweep}
