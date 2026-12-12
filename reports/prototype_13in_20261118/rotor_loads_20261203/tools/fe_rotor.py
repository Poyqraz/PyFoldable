"""Contact model 3 of a clevis/tongue hinge specimen: six-component loading, pin retained by contact, local refinement.

    python fe_rotor.py <geometry folder> <work folder> [list | label,label,...] [port=<n>] [nproc=4] [out=fe_rotor.json]

Windows Python with gmsh and PyMAPDL (ANSYS MAPDL). The geometry folder holds the specimen's ``*_catal_hinge.step``,
``*_dil_hinge.step``, ``fe_geometry.json`` and ``rotor_case.json`` (``load_case.py``: the candidate's external loads as
six components about the pin point, the pin hardware, the probe regions). Results go to ``fe_rotor.json`` there, one
record per run, written after every run. A failed run is recorded with its error, never with a substitute value;
running a label again replaces its record, and the replaced attempt is listed under ``superseded``.

What differs from the second model (``ct4_test_readiness_20261127/tools/fe_cases.py``, reused unchanged for the
mesher, the surface elements, the materials and the result readers):

- **Load.** The loading is a wrench ``[Fx, Fy, Fz, Mx, My, Mz]`` about the hinge origin (``pyfoldable.prototype.
  rotor_fe``). Purpose ``rotor_equivalent``: the outer blade's external centrifugal and aerodynamic loads, not a pin or
  stop reaction balanced by hand; the contacts decide how pin, faces and stop share it. Purpose ``fixture``: the one
  force a tab fixture applies (the second model's loading), kept under that name. The wrench is put on a pilot node as
  a force and an independent moment and spread by RBE3 (a force-distributing coupling that does not stiffen the body)
  over the outer end of the tongue part: the last millimetres of the blade stub and the tab, away from the knuckle.
  The applied nodal load is read back from MAPDL and checked against the intended wrench about the origin and about a
  second point **before** the solve; the reactions are checked against both **after** it.
- **Stub.** The whole outer blade's resultant is applied at that coupling and the specimen carries no body load, so
  the retained stub's own centrifugal load is neither counted twice nor left out; it is carried through the stub's
  section instead of arising along it. ``stub_check`` in the case file names the longer-stub run that tests this.
- **Pin retention.** No node of the pin is held. The pin has a head under one cheek and a retainer ring beyond the
  other, with the hardware's axial clearance, and they bear on the cheeks' seats by contact (``retain_head``,
  ``retain_clip``). ``retention="single_node"`` repeats the second model's hold for comparison. The retainer is one
  body with the pin: the clip's own seat in its groove is not modelled.
- **Pin.** Axial force, shear, bending and torque on the pin's two shear-plane sections are recovered from the contact
  forces (``rotor_fe.pin_sections``); stresses are read separately for the shank and for the head and retainer
  junctions, whose sharp corners in this model are not resolved.
- **Probes.** Fixed regions (a point and a radius in the hinge plane) get their own stress entries, element sizes and
  counts, and the nodal stresses along a fixed path, so that a mesh study compares a region and not a wandering
  maximum. ``refine`` puts a local element size on a probe without changing the contact-zone size.

Hinge frame: x chord toward the trailing edge, y span outboard, z pin axis, origin on the pin axis at the tongue
mid-plane; mm, N, MPa. Linear elastic, exploratory stiffness and allowables: a screening, not a qualification.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "ct4_test_readiness_20261127" / "tools"))
import fe_cases as fc  # noqa: E402  second model: mesher options, surface writer, materials, result readers

_spec = importlib.util.spec_from_file_location("rotor_fe", HERE.parents[3] / "pyfoldable" / "prototype" / "rotor_fe.py")
rfe = importlib.util.module_from_spec(_spec)                 # loaded by path: the solver's Python has no CAD stack
_spec.loader.exec_module(rfe)

SCRIPT_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
SOLVER = fc.SOLVER + ", MASS21 (pilot rotations)"
SECOND_POINT = rfe.SECOND_POINT          # the loads are also compared about this point, where the translation term is not zero
SLAB_MM = 12.0                           # coupling region: tongue-part nodes from this far inboard of the tab hole centre outward
COUPLING_NODES = 60                      # default number of them that carry the coupling: a constraint equation over hundreds of scattered nodes fills the factor (54 min against 9)
H_STUDY = 0.9                            # contact-zone element size of the study runs (the second model's base was 0.6: see rotor_h06).
#                                          A 0.6 mm run takes 50-100 min on the 16 GB machine these were made on; the local sizes that the
#                                          mesh studies vary are set on the probe regions and do not depend on this
BODIES = fc.BODIES


def mesh(make, h_far: float, zones):
    """fe_cases.mesh_body with the geometry made by a callback (a STEP import or the pin with its head and retainer)."""
    import gmsh
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("body")
    make(gmsh)
    gmsh.model.occ.synchronize()
    fields = []
    for kind, where, size in zones:
        f = gmsh.model.mesh.field.add("Cylinder" if kind == "cyl" else "Box")
        opts = ((("Radius", where), ("VIn", size), ("VOut", h_far), ("XAxis", 0.0), ("YAxis", 0.0), ("ZAxis", 12.0), ("XCenter", 0.0),
                 ("YCenter", 0.0), ("ZCenter", 0.0)) if kind == "cyl" else
                (("VIn", size), ("VOut", h_far), ("Thickness", 1.0)) + tuple(zip(("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax"), where)))
        for k, v in opts:
            gmsh.model.mesh.field.setNumber(f, k, v)
        fields.append(f)
    m = gmsh.model.mesh.field.add("Min")
    gmsh.model.mesh.field.setNumbers(m, "FieldsList", fields)
    gmsh.model.mesh.field.setAsBackgroundMesh(m)
    for k, v in (("Mesh.MeshSizeExtendFromBoundary", 0), ("Mesh.MeshSizeFromPoints", 0), ("Mesh.MeshSizeFromCurvature", 0),
                 ("Mesh.ElementOrder", 2), ("Mesh.SecondOrderLinear", 1), ("Mesh.Algorithm3D", 1), ("Mesh.Optimize", 1), ("Mesh.OptimizeNetgen", 1)):
        gmsh.option.setNumber(k, v)
    gmsh.model.mesh.generate(3)
    tags, coords, _ = gmsh.model.mesh.getNodes()
    etypes, _, enodes = gmsh.model.mesh.getElements(3)
    conn = np.array(enodes[list(etypes).index(11)], dtype=np.int64).reshape(-1, 10)
    gmsh.finalize()
    xyz = np.array(coords).reshape(-1, 3)
    used = np.unique(conn)
    remap, lookup = np.zeros(int(max(tags)) + 1, dtype=np.int64), np.zeros(int(max(tags)) + 1, dtype=np.int64)
    lookup[np.array(tags, dtype=np.int64)] = np.arange(len(tags))
    remap[used] = np.arange(1, len(used) + 1)
    return xyz[lookup[used]].copy(), remap[conn][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]


def pin_shape(rp: float, T: float, ret: dict | None):
    """The pin's z range and a gmsh builder: a plain cylinder, or shank + head (under the -z cheek) + retainer ring
    (beyond the +z cheek, at its axial clearance)."""
    if ret is None:
        z0, z1 = -0.5 * T - 1.0, 0.5 * T + 1.0
        return (z0, z1), lambda g: g.model.occ.addCylinder(0.0, 0.0, z0, 0.0, 0.0, z1 - z0, rp)
    hh, tc, gap, gh = ret["head"]["height_mm"], ret["clip"]["thickness_mm"], ret["axial_gap_mm"], ret["head_gap_mm"]
    z0, z1 = -0.5 * T - gh - hh, 0.5 * T + (gap - gh) + tc + ret["pin_end_mm"]

    def make(g):
        a = g.model.occ.addCylinder(0.0, 0.0, z0, 0.0, 0.0, z1 - z0, rp)
        b = g.model.occ.addCylinder(0.0, 0.0, z0, 0.0, 0.0, hh, 0.5 * ret["head"]["diameter_mm"])
        c = g.model.occ.addCylinder(0.0, 0.0, 0.5 * T + gap - gh, 0.0, 0.0, tc, 0.5 * ret["clip"]["outer_diameter_mm"])
        g.model.occ.fuse([(3, a)], [(3, b), (3, c)])
    return (z0, z1), make


def build(fe: Path, work: Path, geo: dict, rc: dict, spec: dict) -> dict:
    """Meshes, free faces, contact pairs and special nodes of one mesh level, pin and retention (after fe_cases.build)."""
    from scipy.spatial import cKDTree
    h, pin_d = spec["h"], spec["pin_d"]
    rh, T, tt = 0.5 * geo["hole_diameter_mm"], geo["thickness_mm"], geo["tongue_mm"]
    Rt, Rw, lever = geo["lap_radius_mm"], geo["wall_radius_mm"], geo["tab_lever_mm"]
    slot, rp, rgap = 0.5 * tt + geo["axial_gap_mm"], 0.5 * pin_d, geo["wall_radius_mm"] - geo["lap_radius_mm"]
    local = Path(tempfile.mkdtemp(prefix="geo_", dir=work))
    steps = {}
    for name, pat in (("clevis", "*_catal_hinge.step"), ("tongue", "*_dil_hinge.step")):
        src = next(((fe / geo["step_folder"]).resolve() if geo.get("step_folder") else fe).glob(pat))
        steps[name] = Path(shutil.copy(src, local / src.name))
    tail = fc.find_tail(steps["tongue"], geo)
    tip = tail["tip_radius_mm"] if tail else Rw
    r_joint = max(tip, Rw) + rgap + 2.0
    zones = {n: [("cyl", rh + 2.5, h), ("cyl", Rw + 3.0, 2.5 * h)] for n in ("clevis", "tongue")}
    if tail:
        lo, hi = tail["psi_lo_deg"], tail["psi_hi_deg"]
        stop_box = fc.sector_box(Rt - 2.0, tip + rgap + 1.2, lo - 4.0, hi + 4.0, -(slot + 1.0), slot + 1.0)
        zones["clevis"].append(("box", stop_box, h))
        zones["tongue"] += [("box", stop_box, h), ("box", fc.sector_box(rh + 2.5, Rt - 2.0, lo - 8.0, hi + 8.0, -0.5 * tt - 0.2, 0.5 * tt + 0.2), 1.5 * h)]
    zones["pin"] = [("cyl", 1e3, h)]
    probes = {p["name"]: p for p in rc.get("probes", [])}
    for name, size in (spec.get("refine") or {}).items():          # a local size on a probe region, in the body the probe belongs to
        p = probes[name]
        size = size * p.get("refine_scale", 1.0)                   # the steel side of a contact pair may be asked for a coarser share
        if p.get("refine_shape") == "cyl":                         # a ring about the pin axis (a hole and its seats), over the body's whole height
            zones[p["body"]].append(("cyl", p["radius_mm"], size))
            continue
        r = p.get("refine_half_mm", p["radius_mm"] + 1.0)
        z0, z1 = p.get("z_mm") or (-0.5 * T - 0.5, 0.5 * T + 0.5)        # a probe may be limited along the pin axis (one cheek, not both)
        zones[p["body"]].append(("box", (p["at_mm"][0] - r, p["at_mm"][0] + r, p["at_mm"][1] - r, p["at_mm"][1] + r, z0, z1), size))
    bodies = {n: mesh(lambda g, s=steps[n]: g.model.occ.importShapes(str(s)), fc.H_FAR, zones[n]) for n in ("clevis", "tongue")}
    ret = rc["retention"] if spec["retention"] == "head_and_clip" else None
    if ret is not None:
        # The pin's axial play is shared: a third of it under the head, the rest under the retainer. A head that starts exactly on its
        # seat is a contact closed at zero force, which opens and closes from one iteration to the next while the pin takes up its play.
        ret = {**ret, "axial_gap_mm": spec.get("clip_gap_mm", ret["axial_gap_mm"])}
        ret["head_gap_mm"] = ret["axial_gap_mm"] / 3.0
    (z0, z1), make = pin_shape(rp, T, ret)
    bodies["pin"] = mesh(make, fc.H_FAR, zones["pin"])
    faces = {n: fc.exterior_faces(*bodies[n]) for n in BODIES}

    def on_cyl(n, R):
        pts, fn = bodies[n][0], faces[n]["nodes"]
        return (np.abs(np.hypot(pts[:, 0], pts[:, 1])[fn[:, :3] - 1] - R) < 0.02).all(axis=1)

    hole = {n: on_cyl(n, rh) for n in ("clevis", "tongue")}
    lateral = on_cyl("pin", rp) & (np.abs(faces["pin"]["nrm"][:, 2]) < 0.5)
    for n, mask, R in (("clevis", hole["clevis"], rh), ("tongue", hole["tongue"], rh), ("pin", lateral, rp)):
        mid = np.unique(faces[n]["nodes"][mask][:, 3:]) - 1                 # mid-side nodes onto the true cylinder
        bodies[n][0][mid, :2] *= (R / np.hypot(bodies[n][0][mid, 0], bodies[n][0][mid, 1]))[:, None]
    k9 = 1 if rh - rp < 1e-9 else 0
    zc = faces["clevis"]["cen"][:, 2]
    pairs = [{"name": "pin_tongue", "cbody": "tongue", "cfaces": np.flatnonzero(hole["tongue"]), "k9": k9},
             {"name": "pin_cheek_pos", "cbody": "clevis", "cfaces": np.flatnonzero(hole["clevis"] & (zc > 0)), "k9": k9},
             {"name": "pin_cheek_neg", "cbody": "clevis", "cfaces": np.flatnonzero(hole["clevis"] & (zc < 0)), "k9": k9}]
    for p in pairs:
        p.update(tbody="pin", tfaces=np.flatnonzero(lateral))
    ft, fcl, fp = faces["tongue"], faces["clevis"], faces["pin"]
    it = np.flatnonzero(~hole["tongue"] & (np.hypot(ft["cen"][:, 0], ft["cen"][:, 1]) < r_joint))
    ic = np.flatnonzero(~hole["clevis"] & (np.hypot(fcl["cen"][:, 0], fcl["cen"][:, 1]) < r_joint + 2.0))
    reach = 0.6 + 2.0 * h
    near = cKDTree(ft["cen"][it]).sparse_distance_matrix(cKDTree(fcl["cen"][ic]), reach, output_type="ndarray")
    i, j = it[near["i"]], ic[near["j"]]
    sep = fcl["cen"][j] - ft["cen"][i]
    ok = ((np.einsum("ij,ij->i", ft["nrm"][i], fcl["nrm"][j]) < -0.5) & (np.einsum("ij,ij->i", sep, ft["nrm"][i]) > -0.1)
          & (np.einsum("ij,ij->i", sep, fcl["nrm"][j]) < 0.1))
    i, j = i[ok], j[ok]
    nz, yy, rr = ft["nrm"][i, 2], ft["cen"][i, 1], np.hypot(ft["cen"][i, 0], ft["cen"][i, 1])
    group = np.where(nz > 0.7, 0, np.where(nz < -0.7, 1, np.where((yy < 0) & (rr > Rt - 1.0), 2, 3)))
    for g, name in enumerate(("face_pos", "face_neg", "stop", "edge")):
        if (group == g).any():
            pairs.append({"name": name, "cbody": "tongue", "cfaces": np.unique(i[group == g]), "tbody": "clevis", "tfaces": np.unique(j[group == g]), "k9": 0})
    seats = {}
    if ret is not None:
        # the head's upper face on the seat of the -z cheek; the retainer's lower face over the seat of the +z cheek
        rcen = np.hypot(fcl["cen"][:, 0], fcl["cen"][:, 1])
        pr = np.hypot(fp["cen"][:, 0], fp["cen"][:, 1])
        for name, zp, zs, sgn, rad in (("retain_head", -0.5 * T - ret["head_gap_mm"], -0.5 * T, 1.0, 0.5 * ret["head"]["diameter_mm"]),
                                       ("retain_clip", 0.5 * T + ret["axial_gap_mm"] - ret["head_gap_mm"], 0.5 * T, -1.0,
                                        0.5 * ret["clip"]["outer_diameter_mm"])):
            cf = np.flatnonzero((sgn * fp["nrm"][:, 2] > 0.7) & (np.abs(fp["cen"][:, 2] - zp) < 0.05) & (pr > rp))
            tf = np.flatnonzero((-sgn * fcl["nrm"][:, 2] > 0.7) & (np.abs(fcl["cen"][:, 2] - zs) < 0.05) & (rcen < rad + 2.0))
            under = rcen[tf] < rad
            seats[name] = {"pin_faces": int(len(cf)), "seat_faces": int(len(tf)), "pin_face_area_mm2": float(fp["area"][cf].sum()),
                           "seat_area_within_reach_mm2": float(fcl["area"][tf].sum()), "seat_area_under_element_mm2": float(fcl["area"][tf][under].sum()),
                           "seat_z_mm": zs, "pin_face_z_mm": zp, "element_radius_mm": rad,
                           "what": "pin_face_area: the element's own annular face (nominal bearing area, as meshed). seat_area_under_element: flat cheek "
                                   "faces on the seat plane whose centre lies under the element (the CAD-supported overlap, as meshed). "
                                   "seat_area_within_reach: every flat cheek face selected as a possible target (2 mm beyond the element). None of "
                                   "these is a contact area under load: see contacts.<pair>"}
            if not len(cf) or not len(tf):
                raise RuntimeError(f"{name}: no facing surfaces found (pin faces {len(cf)}, seat faces {len(tf)}): the cheek has no flat seat there")
            pairs.append({"name": name, "cbody": "pin", "cfaces": cf, "tbody": "clevis", "tfaces": tf, "k9": 0})
    pairs = [p for p in pairs if len(p["cfaces"]) and len(p["tfaces"])]
    for p in pairs:                             # the target face under each tongue contact face centre, for the kinematic gap check
        if p["tbody"] != "clevis" or p["cbody"] != "tongue":
            continue
        tf, q = p["tfaces"], ft["cen"][p["cfaces"]]
        nb = cKDTree(fcl["cen"][tf]).query(q, k=min(6, len(tf)))[1].reshape(len(q), -1)
        tri, under = bodies["clevis"][0][fcl["nodes"][tf][:, :3] - 1], np.full(len(q), -1)
        for col in nb.T:
            a, n = tri[col, 0], fcl["nrm"][tf][col]
            v0, v1 = tri[col, 1] - a, tri[col, 2] - a
            v2 = q - a - np.einsum("ij,ij->i", q - a, n)[:, None] * n
            d00, d01, d11 = (np.einsum("ij,ij->i", x, y) for x, y in ((v0, v0), (v0, v1), (v1, v1)))
            d20, d21, den = np.einsum("ij,ij->i", v2, v0), np.einsum("ij,ij->i", v2, v1), d00 * d11 - d01 * d01
            v, w = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
            inside = (v >= -0.02) & (w >= -0.02) & (v + w <= 1.02) & (under < 0)
            under[inside] = tf[col[inside]]
        p["near_t"] = under
    offset, n0 = {}, 0
    for n in BODIES:
        offset[n] = n0
        n0 += len(bodies[n][0])
    xyz = np.concatenate([bodies[n][0] for n in BODIES])

    def nearest(n, point):
        return int(offset[n] + 1 + np.argmin(np.linalg.norm(bodies[n][0] - np.array(point), axis=1)))

    pt = bodies["tongue"][0]
    tab = offset["tongue"] + 1 + np.flatnonzero(np.hypot(pt[:, 0], pt[:, 1] - lever) < 0.5 * geo["tab_hole_mm"] + 0.03)
    slab = offset["tongue"] + 1 + np.flatnonzero(pt[:, 1] >= lever - SLAB_MM)
    ncoup = spec.get("coupling_nodes", COUPLING_NODES)
    if len(slab) > ncoup:                        # MAPDL stops on a constraint equation with thousands of terms: an even sample of the region
        slab = slab[np.linspace(0, len(slab) - 1, ncoup).astype(int)]
    load_nodes = tab if spec["coupling"] == "tab_hole" else slab
    centre = xyz[load_nodes - 1].mean(axis=0)
    pilot_at = np.array([0.0, lever, 0.5 * (xyz[tab - 1, 2].min() + xyz[tab - 1, 2].max())]) if spec["coupling"] == "tab_hole" else centre
    return {"h": h, "pin_d": pin_d, "bodies": bodies, "faces": faces, "pairs": pairs, "offset": offset, "xyz": xyz, "tail": tail, "r_joint": r_joint,
            "reach": reach, "tab_nodes": tab, "load_nodes": load_nodes, "pilot_at": pilot_at, "pin_z": (z0, z1), "retention": ret, "seats": seats,
            "pin_nodes": [nearest("pin", (0, 0, z0)), nearest("pin", (0, 0, z1)), nearest("pin", (rp, 0, 0))],
            "tongue_spring_nodes": [nearest("tongue", (0.5 * Rt * math.cos(a), 0.5 * Rt * math.sin(a), 0.0)) for a in np.radians((90.0, 210.0, 330.0))]}


def probe_stats(p: dict, pts, conn, S_in, S_across, S1, tau):
    """A fixed region of one body: element sizes and counts there, the peaks, and the nodal stresses along a fixed path."""
    c = np.array(p["at_mm"][:2])
    d = np.hypot(pts[:, 0] - c[0], pts[:, 1] - c[1])
    inside = d <= p["radius_mm"]
    if p.get("z_mm"):
        inside &= (pts[:, 2] >= p["z_mm"][0]) & (pts[:, 2] <= p["z_mm"][1])
    if not inside.any():
        return {"nodes": 0}
    corner = conn[:, :4] - 1
    el = inside[corner].any(axis=1)
    v = pts[corner[el]]
    edges = np.linalg.norm(np.concatenate([v[:, a] - v[:, b] for a, b in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))]), axis=1)
    vol = np.abs(np.einsum("ij,ij->i", np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), v[:, 3] - v[:, 0])) / 6.0
    rms = np.sqrt((np.linalg.norm(np.stack([v[:, a] - v[:, b] for a, b in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))]), axis=2) ** 2).mean(axis=0))
    quality = vol / (rms ** 3 / (6.0 * math.sqrt(2.0)))               # 1 for a regular tetrahedron
    idx = np.flatnonzero(inside)

    def top(field):
        k = idx[np.argmax(field[idx])]
        return [float(field[k])] + [round(float(x), 3) for x in pts[k]]
    out = {"nodes": int(inside.sum()), "elements": int(el.sum()), "edge_mm": {"mean": float(edges.mean()), "min": float(edges.min()), "max": float(edges.max())},
           "elements_across_thickness": float(p.get("thickness_mm", 0.0) / edges.mean()) if p.get("thickness_mm") else None,
           "elements_per_radius": float(p["fillet_radius_mm"] / edges.mean()) if p.get("fillet_radius_mm") else None,
           "elements_around_hole": float(2.0 * math.pi * p["hole_radius_mm"] / edges.mean()) if p.get("hole_radius_mm") else None,
           "quality_min": float(quality.min()), "quality_mean": float(quality.mean()),
           "s_in_plane_max": top(S_in), "s_across_layers_max": top(S_across), "s1_max": top(S1), "tau_interlayer_max": top(tau),
           # averaged nodal stresses exist at corner nodes only (mid-side nodes read zero): statistics over the corner nodes
           "s_in_plane_p95": float(np.percentile(S_in[np.intersect1d(idx, np.unique(corner))], 95)),
           "s_in_plane_mean": float(S_in[np.intersect1d(idx, np.unique(corner))].mean()), "statistics_over": "corner nodes"}
    if p.get("path_dir"):                       # nodes within a thin band of the ray from the probe point: distance and stress
        u = np.array(p["path_dir"][:2], dtype=float)
        u /= np.linalg.norm(u)
        rel = pts[:, :2] - c
        s, off = rel @ u, np.abs(rel[:, 0] * u[1] - rel[:, 1] * u[0])
        band = np.flatnonzero((s >= -0.02) & (s <= p.get("path_mm", 4.0)) & (off <= p.get("path_band_mm", 0.15)))
        band = band[np.argsort(s[band])]
        if len(band) > 160:
            band = band[np.linspace(0, len(band) - 1, 160).astype(int)]
        out["path"] = {"direction": u.tolist(), "band_mm": p.get("path_band_mm", 0.15),
                       "s_mm": [round(float(x), 3) for x in s[band]], "z_mm": [round(float(x), 2) for x in pts[band, 2]],
                       "s_in_plane_mpa": [round(float(x), 3) for x in S_in[band]], "s1_mpa": [round(float(x), 3) for x in S1[band]]}
    return out


def run_case(fe: Path, work: Path, geo: dict, rc: dict, spec: dict, case: dict, cache: dict, nproc: int = 4, switches: str = "-smp",
             port: int | None = None) -> dict:
    from ansys.mapdl.core import launch_mapdl
    t0 = time.time()
    rh, T, tt = 0.5 * geo["hole_diameter_mm"], geo["thickness_mm"], geo["tongue_mm"]
    Rt, Rw, lever = geo["lap_radius_mm"], geo["wall_radius_mm"], geo["tab_lever_mm"]
    slot, rp, h, mu = 0.5 * tt + geo["axial_gap_mm"], 0.5 * spec["pin_d"], spec["h"], spec["mu"]
    W = np.array(case["wrench"], dtype=float)                 # intended, about the hinge origin
    origin = np.array(case["origin_mm"], dtype=float)
    key = (h, spec["pin_d"], spec["retention"], spec.get("clip_gap_mm"), spec["coupling"], spec.get("coupling_nodes"), spec.get("load_at"), json.dumps(spec.get("refine"), sort_keys=True))
    if key not in cache:
        cache[key] = build(fe, work, geo, rc, spec)
    m = cache[key]
    xyz, off, tail, ret = m["xyz"], m["offset"], m["tail"], m["retention"]
    X = np.array(m["pilot_at"], dtype=float)                  # the coupling's pilot: centroid of the coupled nodes (or the tab hole centre)
    lever_arm = spec["coupling"] != "tab_hole" and spec.get("load_at", "cg") == "cg"
    XL = np.array(rc["load_application"]["at_mm"], dtype=float) if lever_arm else X       # where the load acts
    F, M = rfe.pilot_load(W, origin, XL)
    fmag = float(np.linalg.norm(F))
    mscale = max(float(np.linalg.norm(W[3:])), 1.0)          # the moment about the origin itself: a lever-arm scale would hide a missing couple
    local = Path(tempfile.mkdtemp(prefix=f"fe_{spec['label']}_", dir=work))
    ranges = fc.write_mesh(local / "mesh.inp", [(n, k + 1, *m["bodies"][n]) for k, n in enumerate(BODIES)])
    ns, ne = len(xyz), ranges["pin"]["elems"][1]
    fc.write_contact(local / "contact.inp", m, ne)
    k_w, k1, k_h = max(2e-4 * fmag, 1e-4), fmag / 2.0, fmag / 20.0      # N/mm: weak; hold at the pilot; hold at 3 + 3 nodes
    kn = min(max(fc.KN_PER_N * fmag, fc.KN_RANGE[0]), fc.KN_RANGE[1])
    extra, added, eid, nid, grounds, holds = [], [], m["last_element"], ns, {"tongue": [], "pin": [], "pilot": []}, []

    def node(at):
        nonlocal nid
        nid += 1
        extra.append(f"N,{nid},{at[0]:.9g},{at[1]:.9g},{at[2]:.9g}")
        added.append(at)
        return nid

    def spring(a, b, real):
        nonlocal eid
        for d in (1, 2, 3):
            eid += 1
            extra.extend([f"TYPE,9{d}", f"REAL,{real}", f"EN,{eid},{a},{b}"])

    def chain(body_node, at, real, name):
        hold, ground = node(at), node(at)
        spring(body_node, hold, real)
        spring(hold, ground, 91)
        holds.append(hold)
        grounds[name].append(ground)

    spider = spec.get("link") == "spider"
    if spider:
        # No constraint equation: the load node is tied to every coupled node by a beam. A linear coupling (RBE3) keeps the lever arms
        # of the undeformed model, and with the tongue tilted by about 2 degrees it transmitted the couple about the span axis 5 to
        # 12 N.mm off. Beams follow the rotation. They make the coupled stub-end nodes move together (a stiff patch away from the joint).
        NP = NL = node(XL)
        for b_ in m["load_nodes"]:
            eid += 1
            extra.extend(["TYPE,96", "MAT,8", "SECNUM,2", f"EN,{eid},{NL},{int(b_)}"])
        if spec.get("hold_at_patch"):
            # Path control only (the hold is released in load step 3 and carries nothing at the end). Held at the load node, about half
            # way along the stub, the stub end swings about it in load step 2 until the tongue's face touches a cheek at one point,
            # which opens and closes from one iteration to the next (B3, 2026-12-08). Held at the coupled patch's centroid, on a stiff
            # arm of the spider, as the linear coupling's pilot was, the face stays open until the release.
            NH = node(X)
            eid += 1
            extra.extend(["TYPE,96", "MAT,8", "SECNUM,1", f"EN,{eid},{NL},{NH}"])
            chain(NH, X, 92, "pilot")
        else:
            chain(NL, XL, 92, "pilot")
    else:
        NP = node(X)
        eid += 1
        extra.extend(["TYPE,95", "REAL,95", f"EN,{eid},{NP}"])             # gives the pilot its rotations (no inertia load in a static run)
        chain(NP, X, 92, "pilot")
        NL = NP
        if lever_arm:
            # A linear coupling moves a dead load with the coupled nodes. The outer blade's load acts at its centre of mass, so the load
            # node sits there on a stiff arm from the pilot: under large displacement it then travels as a rigid outer blade would.
            NL = node(XL)
            eid += 1
            extra.extend(["TYPE,96", "MAT,8", "SECNUM,1", f"EN,{eid},{NP},{NL}"])
    for body, nodes in (("tongue", m["tongue_spring_nodes"]), ("pin", m["pin_nodes"])):
        for b in nodes:
            chain(b, xyz[b - 1], 94, body)
    extra += [f"D,{g},ALL,0" for gs in grounds.values() for g in gs]
    (local / "extras.inp").write_text("\n".join(extra) + "\n", encoding="ascii")
    ntot = nid
    ortho = spec["material"] == "orthotropic"
    pin_base = fc.PLA if spec["pin_mat"] == "pla" else fc.STEEL
    ax = fc.layer_axes(geo)
    mats = [fc.material(1, fc.PLA, ax["clevis"] if ortho else None), fc.material(2, fc.PLA, ax["tongue"] if ortho else None),
            fc.material(3, pin_base, ax["pin"] if ortho and spec["pin_mat"] == "pla" else None)]
    cdef = "\n".join(f"ET,{10 + 2 * k},170 $ ET,{11 + 2 * k},174 $ KEYOPT,{11 + 2 * k},2,0 $ KEYOPT,{11 + 2 * k},5,0 $ "
                     f"KEYOPT,{11 + 2 * k},9,{p['k9']} $ KEYOPT,{11 + 2 * k},10,{spec.get('contact_update', 0)} $ KEYOPT,{11 + 2 * k},12,0 $ KEYOPT,{11 + 2 * k},15,1 $ "
                     f"R,{11 + 2 * k},,,{-kn:.6g},{-fc.FTOLN_MM},,{-fc.PINB_MM}   ! {p['name']}" for k, p in enumerate(m["pairs"]))
    c0, c1 = ranges["clevis"]["nodes"]
    (local / "coupling.inp").write_text("NSEL,NONE\n" + "\n".join(f"NSEL,A,NODE,,{n}" for n in m["load_nodes"]) + "\n", encoding="ascii")
    sel = "/NOPR\n/INPUT,coupling,inp\n/GOPR"
    hold_pin = f"D,{m['pin_nodes'][0]},UZ,0" if ret is None else "! the pin is retained by contact only"
    prep = f"""/PREP7
ET,1,187
{mats[0]}
{mats[1]}
{mats[2]}
MP,MU,9,{mu}
/NOPR
/INPUT,mesh,inp
/GOPR
{cdef}
/NOPR
/INPUT,contact,inp
/GOPR
ET,91,14 $ KEYOPT,91,2,1 $ ET,92,14 $ KEYOPT,92,2,2 $ ET,93,14 $ KEYOPT,93,2,3
ET,95,21 $ KEYOPT,95,3,0
ET,96,188 $ KEYOPT,96,3,2
MP,EX,8,2E5 $ MP,PRXY,8,0.3
SECTYPE,1,BEAM,CSOLID $ SECDATA,5.0
SECTYPE,2,BEAM,CSOLID $ SECDATA,2.0
R,91,{k_w:.6g}
R,92,{k1:.6g}
R,94,{k_h:.6g}
R,95,1E-12,1E-12,1E-12,1E-12,1E-12,1E-12
/INPUT,extras,inp
NSEL,S,NODE,,{c0},{c1} $ NSEL,R,LOC,Y,-1000,{geo['clamp_from_v_mm'] - 2.0} $ CM,N_CLAMP,NODE $ D,ALL,ALL,0
ALLSEL
{hold_pin}
{sel}
CM,N_LOAD,NODE
*GET,NLOAD,NODE,,COUNT
{"! beam spider: no constraint equation" if spider else f"RBE3,{NP},ALL,ALL"}
ALLSEL
F,{NL},FX,{F[0]:.12g} $ F,{NL},FY,{F[1]:.12g} $ F,{NL},FZ,{F[2]:.12g}
F,{NL},MX,{M[0]:.12g} $ F,{NL},MY,{M[1]:.12g} $ F,{NL},MZ,{M[2]:.12g}
SAVE
FINISH
"""
    n1, n2 = 20 * spec["substeps"], 2 * spec["substeps"]
    ftol = max(0.005, 0.01 / fmag)               # residual norm <= 0.5 % of the load (0.1 % did not converge while the clearances close)
    # Four load steps. 4 repeats the final load with a residual tolerance of 0.1 %: once the contacts have settled that converges in a
    # few iterations, where it would not while the clearances close. 1: the in-plane part of the wrench (Fx, Fy, Mz) with the hold nodes fixed, so the pin clearance closes under the
    # dominant pull alone. 2: the rest (Fz, Mx, My) is added, the joint already seated on its pin. 3: the hold nodes' reactions are
    # ramped to zero. All six components together made the first closure a rocking contact that the solver could not follow on every mesh.
    FA, MA = rfe.pilot_load(W * np.array([1.0, 1.0, 0.0, 0.0, 0.0, 1.0]), origin, XL)

    def put(f, mm):
        return f"""F,{NL},FX,{f[0]:.12g} $ F,{NL},FY,{f[1]:.12g} $ F,{NL},FZ,{f[2]:.12g}
F,{NL},MX,{mm[0]:.12g} $ F,{NL},MY,{mm[1]:.12g} $ F,{NL},MZ,{mm[2]:.12g}
"""
    n3 = spec.get("ls2_substeps") or max(n1 // 2, 2)
    fix = "\n".join(f"D,{n},ALL,0" for n in holds)
    free = "\n".join(f"DDELE,{n},ALL,,,FORCE" for n in holds)          # the reaction is ramped to zero over the load step
    # Solver settings a run may ask for when its contacts chatter (a status that flips from one iteration to the next in a fixed cycle,
    # which no smaller load increment removes): the contact stiffness updated at every iteration (KEYOPT(10) = 2), more increments in
    # load step 2, more iterations per increment, the unsymmetric Newton matrix. None of them touches a tolerance or a check.
    unsym = "NROPT,UNSYM\n" if mu > 0.2 or spec.get("unsym") else ""
    unsym += f"NEQIT,{spec['neqit']}\n" if spec.get("neqit") else ""
    # with rotational freedoms in the model MAPDL also checks moments, against a tiny default reference: CNVTOL,M gives it the load's own
    solve = f"""/SOLU
ANTYPE,0 $ NLGEOM,ON $ OUTRES,ALL,LAST $ AUTOTS,ON $ KBC,0 $ PRED,OFF $ LNSRCH,ON
{unsym}CNVTOL,F,{fmag:.9g},{ftol:.6g},2
CNVTOL,M,{fmag * lever:.9g},{ftol:.6g},2
{fix}
{put(FA, MA)}NSUBST,{n1},{100 * n1},{n1 // 5}
SOLVE
*GET,CNV1,ACTIVE,0,SOLU,CNVG
*GET,NIT1,ACTIVE,0,SOLU,NCMIT
{put(F, M)}NSUBST,{n3},{100 * n3},{max(n3 // 5, 1)}
SOLVE
*GET,CNV2,ACTIVE,0,SOLU,CNVG
*GET,NIT2,ACTIVE,0,SOLU,NCMIT
{free}
NSUBST,{n2},{100 * n2},{max(n2 // 2, 1)}
SOLVE
*GET,CNV3,ACTIVE,0,SOLU,CNVG
*GET,NIT3,ACTIVE,0,SOLU,NCMIT
CNVTOL,F,{fmag:.9g},0.001,2
CNVTOL,M,{fmag * lever:.9g},0.001,2
NSUBST,1,8,1
SOLVE
*GET,CNV4,ACTIVE,0,SOLU,CNVG
*GET,NIT4,ACTIVE,0,SOLU,NCMIT
FINISH
"""
    e_c0, e_c1 = m["contact_range"]
    post = f"""SET,LAST
ESEL,S,ELEM,,{e_c0},{e_c1}
ETABLE,CPRES,CONT,PRES $ ETABLE,CSTAT,CONT,STAT $ ETABLE,CPENE,CONT,PENE $ ETABLE,CSFR,CONT,SFRIC
ALLSEL
"""
    nc = e_c1 - e_c0 + 1

    def launch():
        for attempt in range(4):
            try:
                return launch_mapdl(run_location=str(local), nproc=nproc, override=True, start_timeout=240, additional_switches=switches,
                                    port=None if port is None else port + attempt)
            except Exception as exc:
                if attempt == 3 or "port" not in f"{type(exc).__name__} {exc}".lower():
                    raise
                time.sleep(10)

    def read_results(mapdl):
        mapdl.run("/POST1")
        mapdl.run("SET,2,LAST")                               # the full load with the hold nodes still fixed
        R1 = np.column_stack([fc.varr(mapdl, ntot, f"NODE,1,RF,F{c}") for c in "XYZ"])
        hold = np.abs(R1[np.array(holds) - 1]).sum(axis=0)
        mapdl.input_strings(post)
        U = np.column_stack([fc.varr(mapdl, ntot, f"NODE,1,U,{c}") for c in "XYZ"])
        R = np.column_stack([fc.varr(mapdl, ntot, f"NODE,1,RF,F{c}") for c in "XYZ"])
        cont = {k: fc.varr(mapdl, nc, f"ELEM,{e_c0},ETAB,{k}") for k in ("CPRES", "CSTAT", "CPENE", "CSFR")}
        try:                                                  # the same results node by node (an element table holds one averaged value per element)
            mapdl.run(f"ESEL,S,ELEM,,{e_c0},{e_c1}")
            mapdl.run("NSLE,S")
            cont["nodal"] = {k: fc.varr(mapdl, ns, f"NODE,1,CONT,{k}") for k in ("PRES", "PENE")}
        except Exception as exc:
            cont["nodal"] = {"error": f"{type(exc).__name__}: {' '.join(str(exc).split())[:200]}"}
        mapdl.run("ALLSEL")
        fs = {}
        for k, p in enumerate(m["pairs"]):
            mapdl.run(f"ESEL,S,TYPE,,{11 + 2 * k}")
            mapdl.run("NSLE,S")
            mapdl.run("FSUM,,CONT")
            fs[p["name"]] = np.array([mapdl.get_value("FSUM", 0, "ITEM", c) for c in ("FX", "FY", "FZ", "MX", "MY", "MZ")])
        mapdl.run("ALLSEL")
        mapdl.run("ESEL,S,TYPE,,1")
        mapdl.run("ETABLE,SENE,SENE")
        mapdl.run("SSUM")
        energy = float(mapdl.get_value("SSUM", 0, "ITEM", "SENE"))
        mapdl.run("NSLE,S")
        S = {k: fc.varr(mapdl, ns, f"NODE,1,S,{k}") for k in ("X", "Y", "Z", "XY", "YZ", "XZ", "1", "3", "EQV")}
        return hold, U, R, cont, fs, S, energy

    mapdl, reads = launch(), 1
    try:
        mapdl.input_strings(prep)
        nload = int(mapdl.parameters["NLOAD"])
        if nload != len(m["load_nodes"]):
            raise RuntimeError(f"coupling nodes: MAPDL selects {nload}, mesh has {len(m['load_nodes'])}")
        # ---- the load as assembled, read back from the model before anything is solved
        at = np.array([mapdl.get_value("NODE", NL, "LOC", c) for c in "XYZ"])
        got = np.array([mapdl.get_value("NODE", NL, "F", c) for c in ("FX", "FY", "FZ", "MX", "MY", "MZ")])
        applied = rfe.wrench(got[:3], moment=got[3:], at=at, about=origin)
        pre = {"about_origin": rfe.compare(W, applied, fmag, mscale),
               "about_second_point": rfe.compare(rfe.about(W, origin, SECOND_POINT), rfe.wrench(got[:3], moment=got[3:], at=at, about=SECOND_POINT), fmag, mscale)}
        pre_ok = pre["about_origin"]["ok"] and pre["about_second_point"]["ok"]
        if not pre_ok:
            raise RuntimeError(f"the assembled load is not the intended one: {pre['about_origin']['failed']} / {pre['about_second_point']['failed']}")
        out = str(mapdl.input_strings(solve))
        notes = sorted({" ".join(s.split()) for s in re.findall(r"(?:Min|Max)\.\s+[Ii]nitial\s+(?:gap|penetration)[^\n]*", out)})[:20]
        cnv = [bool(round(float(mapdl.parameters[k]))) for k in ("CNV1", "CNV2", "CNV3", "CNV4")]
        nit = [int(mapdl.parameters[k]) for k in ("NIT1", "NIT2", "NIT3", "NIT4")]
        try:
            hold, U, R, cont, fs, S, energy = read_results(mapdl)
        except Exception:
            try:
                mapdl.exit()
            except Exception:
                pass
            mapdl, reads = launch(), 2
            mapdl.run("RESUME,file,db")
            hold, U, R, cont, fs, S, energy = read_results(mapdl)
    except Exception as exc:
        def text(pattern):
            files = sorted(local.glob(pattern), key=lambda f: f.stat().st_mtime)
            return files[-1].read_text(errors="ignore") if files else ""
        errs = [" ".join(e.split()) for e in re.findall(r"\*\*\* ERROR \*\*\*[^\n]*\n((?:.*\S.*\n){1,5})", text("file.err"))]
        done = re.findall(r"LOAD STEP\s+\d+\s+SUBSTEP\s+\d+\s+COMPLETED\.\s+CUM ITER =\s+\d+", text("_input_tmp_*.out"))
        # the solver's own convergence message first: it exits on an unconverged step (a lost connection here) and every log mentions memory
        kind = rfe.failure_class(str(exc), text("file.err") + text("_input_tmp_*.out"))
        raise RuntimeError(f"{type(exc).__name__}: {' '.join(str(exc).split())[:300]} | failure class: {kind} | MAPDL errors: {' / '.join(errs[-3:]) or 'none logged'} | "
                           f"last completed: {' '.join(done[-1].split()) if done else 'no substep'}") from exc
    finally:
        try:
            mapdl.exit()
        except Exception:
            pass

    # ---- reactions over every constrained node set, in the displaced positions (large-displacement run)
    pos = np.vstack([xyz, np.array(added)]) + U
    Xd = XL + U[NL - 1]
    b0 = {n: (ranges[n]["nodes"][0], ranges[n]["nodes"][1]) for n in BODIES}
    sets = {"clamp": np.arange(b0["clevis"][0], b0["clevis"][1] + 1), "springs_tongue": grounds["tongue"], "springs_pin": grounds["pin"],
            "spring_load_point": grounds["pilot"], "hold_nodes_after_release": holds}
    if ret is None:
        sets["pin_axial_restraint"] = np.arange(b0["pin"][0], b0["pin"][1] + 1)

    def rsum(nodes, about_pt):
        i = np.asarray(nodes, dtype=int) - 1
        return rfe.resultant(pos[i], R[i], about=about_pt)

    reacted = {pt_name: -sum(rsum(v, pt) for v in sets.values()) for pt_name, pt in (("origin", origin), ("second_point", np.array(SECOND_POINT)))}
    applied_now = {"origin": rfe.wrench(F, moment=M, at=Xd, about=origin), "second_point": rfe.wrench(F, moment=M, at=Xd, about=SECOND_POINT)}
    intended = {"origin": W, "second_point": rfe.about(W, origin, SECOND_POINT)}
    checks = {"intended_vs_applied": {**pre["about_origin"], "second_point": pre["about_second_point"], "when": "before the solve, undeformed model"},
              "applied_vs_reacted": {**rfe.compare(applied_now["origin"], reacted["origin"], fmag, mscale, rfe.EQUILIBRIUM_TOLERANCE),
                                     "second_point": rfe.compare(applied_now["second_point"], reacted["second_point"], fmag, mscale,
                                                                 rfe.EQUILIBRIUM_TOLERANCE),
                                     "when": "after the solve, displaced positions"}}
    for c in checks.values():
        c["ok"] = bool(c["ok"] and c["second_point"]["ok"])
        c["failed"] = sorted(set(c["failed"]) | set(c["second_point"]["failed"]))
    # not a gate: the dead load travels with the body while the clearances close, so the reactions about the FIXED origin differ from the
    # intended wrench by the load point's travel (in the rotor the loads travel with the blade as well)
    travel = {"load_point_travel_mm": U[NL - 1].tolist(), "reacted_about_fixed_origin": reacted["origin"].tolist(),
              "difference_from_intended": (reacted["origin"] - intended["origin"]).tolist(),
              "force_times_travel_nmm": float(fmag * np.linalg.norm(U[NL - 1]))}
    reac = {k: rsum(v, origin) for k, v in sets.items()}
    # node by node, so that spring forces which cancel within a set are still counted
    spr_nodes = np.concatenate([np.asarray(sets[k], dtype=int) for k in sets if k.startswith("spring") or k.startswith("hold")]) - 1
    spr_f = float(np.linalg.norm(R[spr_nodes], axis=1).sum())
    spr_m = float(np.linalg.norm(np.cross(pos[spr_nodes] - origin, R[spr_nodes]), axis=1).sum())
    eq = {"reactions": {k: {"force_n": v[:3].tolist(), "moment_about_origin_nmm": v[3:].tolist()} for k, v in reac.items()},
          "force_scale_n": fmag, "moment_scale_nmm": mscale,
          "residual_force_ratio": float(np.linalg.norm(applied_now["origin"][:3] - reacted["origin"][:3]) / fmag),
          "residual_moment_ratio": float(np.linalg.norm(applied_now["origin"][3:] - reacted["origin"][3:]) / mscale),
          "spring_force_ratio": spr_f / fmag, "spring_moment_ratio": spr_m / mscale,
          "springs_note": "weak springs and released hold nodes, summed node by node (no cancelling): what they carry did not go through the joint"}
    converged = bool(all(cnv) and all(c["ok"] for c in checks.values()) and eq["spring_force_ratio"] <= rfe.SUPPORT_SHARE and eq["spring_moment_ratio"] <= rfe.SUPPORT_SHARE)

    # ---- contact pairs
    contacts = {}
    for p in m["pairs"]:
        f = m["faces"][p["cbody"]]
        idx = p["cfaces"]
        sl = slice(p["e0"] - e_c0, p["e0"] - e_c0 + len(idx))
        pr, st, pe, sf = (cont[k][sl] for k in ("CPRES", "CSTAT", "CPENE", "CSFR"))
        cen, nrm, area = f["cen"][idx], f["nrm"][idx], f["area"][idx]
        w = pr * area
        closed = pr > 0.02 * max(float(pr.max()), 1e-12)
        fn = f["nodes"][idx] + off[p["cbody"]] - 1                 # the six nodes of each contact face
        nodal = cont["nodal"]
        if "error" in nodal:
            by_node = {"error": nodal["error"]}
        else:
            pn = nodal["PRES"][fn]
            on = pn > 0.02 * max(float(pn.max()), 1e-12) if pn.size else pn > 0
            by_node = {"nodes_with_pressure": int(len(np.unique(fn[on]))), "faces_with_a_loaded_node": int(on.any(axis=1).sum()),
                       "area_mm2": float((area * on.mean(axis=1)).sum()), "pressure_max_mpa": float(pn.max()) if pn.size else 0.0,
                       "penetration_max_mm": float(nodal["PENE"][fn].max()) if pn.size else 0.0}
        c = {"contact_side": p["cbody"], "target_side": p["tbody"], "contact_elements": int(len(idx)), "target_elements": int(len(p["tfaces"])),
             "status_elements": {"sticking": int((st >= 2.5).sum()), "sliding": int(((st >= 1.5) & (st < 2.5)).sum()),
                                 "open_near": int(((st >= 0.5) & (st < 1.5)).sum()), "open_far": int((st < 0.5).sum()),
                                 "between_open_and_closed": int(((st > 1.01) & (st < 1.5)).sum())},
             "elements_with_pressure": int((pr > 0).sum()), "area_any_pressure_mm2": float(area[pr > 0].sum()),
             "contact_edge_mean_mm": float(np.sqrt(4.0 * area.mean() / math.sqrt(3.0))) if len(area) else None,
             "by_node": by_node,
             "metrics": "element values are one average per contact element (ETABLE): status_elements counts elements by that averaged status "
                        "(0 far, 1 near, 2 sliding, 3 sticking), so an element with one closed corner reads between 1 and 2, is counted open and "
                        "listed again under between_open_and_closed; closed_area sums the faces whose averaged pressure exceeds 2 % of the pair's "
                        "largest. by_node reads the pressure at the six nodes of each contact face: area there is each face's area times the share "
                        "of its nodes above 2 % of the nodal maximum. All are areas of mesh faces: none is a measured footprint, and a patch of a "
                        "few faces or nodes is not a resolved pressure",
             "pressure_max_mpa": float(pr.max()), "friction_stress_max_mpa": float(sf.max()), "penetration_max_mm": float(pe.max()),
             "closed_area_mm2": float(area[closed].sum()) if pr.max() > 0 else 0.0,
             "force_on_contact_side_n": fs[p["name"]][:3].tolist(), "moment_about_origin_nmm": fs[p["name"]][3:].tolist(),
             "normal_force_from_pressure_n": (-(w[:, None] * nrm).sum(axis=0)).tolist(),
             "pressure_centroid_mm": ((w[:, None] * cen).sum(axis=0) / w.sum()).tolist() if w.sum() > 0 else None}
        if "near_t" in p:
            ftg, over = m["faces"][p["tbody"]], np.flatnonzero(p["near_t"] >= 0)
            if len(over):
                cn = ftg["nodes"][p["near_t"][over]][:, :3] + off[p["tbody"]] - 1
                tri = xyz[cn] + U[cn]
                nd = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                uc = U[f["nodes"][idx[over]][:, :3] + off[p["cbody"]] - 1].mean(axis=1)
                dist = np.einsum("ij,ij->i", cen[over] + uc - tri[:, 0], nd / np.linalg.norm(nd, axis=1)[:, None])
                i0 = int(np.argmin(dist))
                c["closest_approach"] = {"mm": float(dist[i0]), "at_mm": [round(float(v), 2) for v in cen[over][i0]]}
        contacts[p["name"]] = c

    # ---- the pin as a free body: what the other bodies put on it, and its section resultants at the two shear planes
    zmid = slot + 0.5 * geo["cheek_mm"]
    on_pin = {"pin_tongue": {"z_mm": 0.0, "wrench": (-fs["pin_tongue"]).tolist()},
              "pin_cheek_pos": {"z_mm": zmid, "wrench": (-fs["pin_cheek_pos"]).tolist()},
              "pin_cheek_neg": {"z_mm": -zmid, "wrench": (-fs["pin_cheek_neg"]).tolist()}}
    for name, z in (("retain_head", -0.5 * T), ("retain_clip", 0.5 * T)):
        if name in fs:
            on_pin[name] = {"z_mm": z, "wrench": fs[name].tolist()}
    sup = reac["springs_pin"] + (reac["pin_axial_restraint"] if ret is None else 0.0)
    on_pin["supports"] = {"z_mm": float(m["pin_z"][0]) if ret is None else 0.0, "wrench": sup.tolist(),
                          "note": "weak springs" + (" and the single-node axial hold at the pin's -z end" if ret is None else "")}
    pin_sec = rfe.pin_sections(on_pin, [0.5 * tt + 0.5 * geo["axial_gap_mm"], -(0.5 * tt + 0.5 * geo["axial_gap_mm"])], spec["pin_d"])

    def tot(names, k=slice(0, 3)):
        return sum((fs[n][k] for n in names if n in fs), np.zeros(3))
    # The contact sums are taken as the force ON the contact side's nodes. That sign is checked here on the tongue as a free body:
    # the applied force, the contact forces on the tongue and its springs must cancel (a flipped sign would leave twice the load).
    tongue_res = F + tot([p["name"] for p in m["pairs"] if p["cbody"] == "tongue"]) + reac["springs_tongue"][:3] + reac["spring_load_point"][:3]         + reac["hold_nodes_after_release"][:3]
    free_body = {"tongue_residual_n": tongue_res.tolist(), "tongue_residual_ratio": float(np.linalg.norm(tongue_res) / fmag),
                 "pin_residual_n": pin_sec["free_body_residual_n"], "pin_residual_ratio": pin_sec["free_body_residual_n"] / fmag}
    checks["contact_force_sign"] = {"ok": bool(free_body["tongue_residual_ratio"] <= 0.02 and free_body["pin_residual_ratio"] <= 0.02), "failed":
                                    [k for k in ("tongue_residual_ratio", "pin_residual_ratio") if free_body[k] > 0.02], "error": [], "limit": [0.02],
                                    "second_point": {"error": []}, "when": "after the solve: tongue and pin as free bodies under the contact sums"}
    converged = bool(converged and checks["contact_force_sign"]["ok"])
    axial = {"applied_fz_n": float(F[2]), "on_tongue_from_cheek_faces_z_n": float(tot([n for n in fs if n.startswith("face_")])[2]),
             "on_tongue_from_pin_friction_z_n": float(fs["pin_tongue"][2]),
             "on_tongue_from_stop_and_edges_z_n": float(tot([n for n in fs if n in ("stop", "edge")])[2]),
             "on_pin_from_head_z_n": float(fs["retain_head"][2]) if "retain_head" in fs else None,
             "on_pin_from_retainer_z_n": float(fs["retain_clip"][2]) if "retain_clip" in fs else None,
             "on_pin_from_single_node_hold_z_n": float(reac["pin_axial_restraint"][2]) if ret is None else None,
             "on_pin_from_cheek_holes_friction_z_n": float(-tot([n for n in fs if n.startswith("pin_cheek")])[2]),
             "clamp_reaction_z_n": float(reac["clamp"][2])}

    # ---- displacements
    ln = m["load_nodes"] - 1
    uload = U[ln].mean(axis=0)
    tn = np.arange(b0["tongue"][0] - 1, b0["tongue"][1])
    tn = tn[np.hypot(xyz[tn, 0], xyz[tn, 1]) < Rt]
    A = np.zeros((3 * len(tn), 6))
    x, y, z = xyz[tn].T
    A[0::3, 0] = A[1::3, 1] = A[2::3, 2] = 1.0
    A[0::3, 4], A[0::3, 5] = z, -y
    A[1::3, 5], A[1::3, 3] = x, -z
    A[2::3, 3], A[2::3, 4] = y, -x
    fit = np.linalg.lstsq(A, U[tn].reshape(-1), rcond=None)[0]

    # ---- stresses by zone (as the second model), by probe, and on the pin by region
    sx = xyz[:ns]
    rr, ang = np.hypot(sx[:, 0], sx[:, 1]), np.degrees(np.arctan2(sx[:, 1], sx[:, 0])) % 360.0
    nnum = np.arange(1, ns + 1)
    body = {n: (nnum >= b0[n][0]) & (nnum <= b0[n][1]) for n in BODIES}
    t, c, pz, pn = body["tongue"], body["clevis"], sx[:, 2] > 0, sx[:, 2] < 0
    layer = {n: S["XYZ"[ax[n]]] for n in BODIES}
    tau_of = {frozenset("XY"): S["XY"], frozenset("YZ"): S["YZ"], frozenset("XZ"): S["XZ"]}
    mat = {}
    for name in BODIES:
        ka = "XYZ"[ax[name]]
        kb, kc = [k for k in "XYZ" if k != ka]
        mean, rad = 0.5 * (S[kb] + S[kc]), np.hypot(0.5 * (S[kb] - S[kc]), tau_of[frozenset(kb + kc)])
        mat[name] = {"tau": np.hypot(tau_of[frozenset(ka + kb)], tau_of[frozenset(ka + kc)]), "in_max": mean + rad, "in_min": mean - rad}

    def zone(mask, n):
        if not mask.any():
            return None
        return {"seqv": fc.peak(mask, S["EQV"], sx), "s1": fc.peak(mask, S["1"], sx), "s3": fc.peak(mask, S["3"], sx, low=True),
                "s_across_layers_max": fc.peak(mask, layer[n], sx), "s_across_layers_min": fc.peak(mask, layer[n], sx, low=True),
                "tau_interlayer_max": fc.peak(mask, mat[n]["tau"], sx),
                "s_in_plane_max": fc.peak(mask, mat[n]["in_max"], sx), "s_in_plane_min": fc.peak(mask, mat[n]["in_min"], sx, low=True)}

    in_tail = (ang > tail["psi_lo_deg"] - 10.0) & (ang < tail["psi_hi_deg"] + 10.0) if tail else np.zeros(ns, bool)
    tip = tail["tip_radius_mm"] if tail else Rw
    wall = c & in_tail & (rr > Rt - 1.0) & (rr < tip + (Rw - Rt) + 1.5) & (np.abs(sx[:, 2]) < slot + 1.5)
    root = c & (rr >= Rw - 2.0) & (rr < Rw + 3.0) & (sx[:, 1] < 0) & ~wall
    outer = np.abs(sx[:, 2]) >= slot + 0.7 * geo["cheek_mm"]
    near_hole = rr < rh + 1.9
    fpin = fs["pin_tongue"][:2]
    side = near_hole & (np.abs(np.cos(np.radians(ang) - math.atan2(fpin[1], fpin[0]))) < 0.5) if np.linalg.norm(fpin) > 0.02 * fmag else np.zeros(ns, bool)
    load_region = sx[:, 1] >= lever - SLAB_MM - 3.0                      # the coupling region and 3 mm before it: not a joint result
    zones = {"tongue_hole": zone(t & near_hole, "tongue"), "tongue_hole_side": zone(t & side, "tongue"),
             "tongue_net_hole_to_shoulder": zone(t & ~near_hole & (rr < Rw - 2.0) & (sx[:, 1] > 0), "tongue"),
             "tongue_shoulder": zone(t & (rr >= Rw - 2.0) & (rr < Rw + 3.0) & (sx[:, 1] > 0), "tongue"),
             "tail_root": zone(t & in_tail & ~near_hole & (rr < Rt - 1.0) & (sx[:, 1] < 0), "tongue"),
             "tail_at_wall": zone(t & (rr >= Rt - 1.0) & (sx[:, 1] < 0), "tongue"),
             "tongue_part": zone(t & ~load_region, "tongue"), "tongue_coupling_region": zone(t & load_region, "tongue"),
             "stop_wall": zone(wall, "clevis"), "clevis_part": zone(c & (sx[:, 1] > geo["clamp_from_v_mm"] + 3.0), "clevis"),
             "pin": zone(body["pin"], "pin")}
    for sgn, msk in (("pos", pz), ("neg", pn)):
        zones[f"cheek_hole_{sgn}"] = zone(c & near_hole & msk, "clevis")
        zones[f"cheek_{sgn}"] = zone(c & ~near_hole & (rr < Rt - 2.0) & msk, "clevis")
        zones[f"cheek_root_{sgn}"] = zone(root & msk, "clevis")
        zones[f"cheek_root_outer_fibre_{sgn}"] = zone(root & outer & msk, "clevis")
    P_ = body["pin"]
    if ret is not None:                                   # the pin by region: junction corners are sharp in this model
        zj = 0.6
        head_j = P_ & (sx[:, 2] < -0.5 * T - ret["head_gap_mm"] + zj)
        clip_j = P_ & (sx[:, 2] > 0.5 * T + ret["axial_gap_mm"] - ret["head_gap_mm"] - zj)
        pin_regions = {"shank_between_seats": zone(P_ & ~head_j & ~clip_j, "pin"), "head_and_its_junction": zone(head_j, "pin"),
                       "retainer_and_its_junction": zone(clip_j, "pin"),
                       "shank_axis_core": zone(P_ & ~head_j & ~clip_j & (rr < 0.25 * rp), "pin"),
                       "note": "nodal peaks. The head and retainer meet the shank at sharp corners here: those two regions are not resolved"}
    else:
        pin_regions = {"whole_pin": zone(P_, "pin"), "note": "one end node is held along the axis: a peak near it is a point-support stress"}
    probes = {}
    for p in rc.get("probes", []):
        o, n_ = off[p["body"]], len(m["bodies"][p["body"]][0])
        slc = slice(o, o + n_)
        probes[p["name"]] = {**{k: p[k] for k in ("body", "at_mm", "radius_mm", "what") if k in p},
                             **probe_stats(p, sx[slc], m["bodies"][p["body"]][1], mat[p["body"]]["in_max"][slc], layer[p["body"]][slc], S["1"][slc],
                                           mat[p["body"]]["tau"][slc])}
    counts = {n: int(len(m["bodies"][n][0])) for n in BODIES}
    return {"model": rfe.MODEL_KIND, "label": spec["label"], "note": spec["note"], "case_sha256": case["sha256"], "purpose": case["purpose"],
            "converged": converged, "solver_converged": cnv, "equilibrium_iterations": nit, "script_sha256": SCRIPT_SHA256,
            "second_model_script_sha256": fc.SCRIPT_SHA256, "layer_axis": ax, "print_frames": geo["print"], "spec": spec,
            "geometry_detected": {"stop_tail": tail, "joint_zone_radius_mm": m["r_joint"], "facing_pair_reach_mm": m["reach"]},
            "mesh": {"h_contact_mm": h, "h_knuckle_mm": 2.5 * h, "h_tail_arm_mm": 1.5 * h, "h_far_mm": fc.H_FAR, "refine": spec.get("refine") or {},
                     "nodes": counts, "elements": {n: int(len(m["bodies"][n][1])) for n in BODIES}, "contact_elements": int(nc)},
            "pin": {"material": spec["pin_mat"], "diameter_mm": spec["pin_d"], "radial_clearance_mm": rh - rp, "sections": pin_sec,
                    "free_body": on_pin, "regions": pin_regions},
            "retention": {"class": "head_and_clip_contact" if ret is not None else "single_node_axial_hold", "hardware": ret, "seats": m["seats"],
                          "pin_z_range_mm": list(m["pin_z"])},
            "friction": mu, "material_model": spec["material"], "materials_apdl": mats,
            "load": {"intended_wrench_about_origin": W.tolist(), "pilot_at_mm": X.tolist(), "load_at_mm": XL.tolist(), "load_force_n": F.tolist(), "load_moment_nmm": M.tolist(),
                     "link": "beam spider (BEAM188, steel, 4 mm round) from the load node to every coupled node: no constraint equation" if spider
                     else "RBE3 (linear constraint equation) at the pilot" + (", stiff arm (BEAM188, steel, 10 mm round) to the load node" if lever_arm else ""),
                     "load_travels_with": "the outer blade's centre of mass (beam spider: exact under rotation)" if spider else
                     "the outer blade's centre of mass, on a stiff arm from the coupling pilot (BEAM188, steel, 10 mm round)" if lever_arm
                     else "the coupled nodes (a linear coupling: the dead load moves with their centroid)",
                     "coupling": spec["coupling"], "coupling_nodes": nload, "coupling_from_v_mm": None if spec["coupling"] == "tab_hole" else lever - SLAB_MM,
                     "kind": "RBE3 (force-distributing), master with six freedoms"},
            "checks": checks, "free_body": free_body, "load_travel": travel, "equilibrium": eq,
            "springs": {"weak_n_per_mm": k_w, "hold_load_point_n_per_mm": k1, "hold_tongue_and_pin_nodes_n_per_mm": k_h,
                        "pin_nodes_at_mm": [xyz[b - 1].tolist() for b in m["pin_nodes"]] if ret is None else None,
                        "hold_load_point_at": "coupled patch centroid (stiff arm of the spider)" if spider and spec.get("hold_at_patch") else "load node",
                        "held_reactions_abs_sum_n": hold.tolist(), "step1_hold_share_of_load": float(np.linalg.norm(hold) / fmag),
                        "note": "what the fixed hold nodes carried at the end of load step 2 (full load, before the release)"},
            "solver_settings": {"analysis": "static, large displacement (NLGEOM,ON), dead load on the pilot", "predictor": "off",
                                "newton": "UNSYM" if mu > 0.2 or spec.get("unsym") else "program default",
                                "contact_stiffness_update": "every iteration (KEYOPT(10) = 2)" if spec.get("contact_update") == 2 else "KEYOPT(10) = 0",
                                "equilibrium_iterations_per_substep": spec.get("neqit") or "program default",
                                "line_search": "on", "load_steps": "1 in-plane part (Fx, Fy, Mz) with hold nodes fixed; 2 the rest added; 3 hold reactions ramped to zero; "
                                              "4 the same load again with the residual tolerance at 0.1 % (the settled state, tightened)",
                                "substeps_initial_max_min": [[n1, 100 * n1, n1 // 5], [n3, 100 * n3, max(n3 // 5, 1)], [n2, 100 * n2, max(n2 // 2, 1)]],
                                "convergence_tolerances": f"CNVTOL,F: L2 norm of the residual <= {ftol:.4g} x |F|; CNVTOL,M: <= {ftol:.4g} x |F| x tab lever",
                                "contact": {"formulation": "augmented Lagrange (KEYOPT(2)=0)", "normal_stiffness_mpa_per_mm": kn, "FTOLN_mm": fc.FTOLN_MM,
                                            "pinball_mm": fc.PINB_MM}, "cores": nproc, "switches": switches, "result_read_attempts": reads},
            "apdl": {"prep": prep, "solve": solve, "post": post, "extras_inp": "\n".join(extra), "work_folder": local.name,
                     "files_in_work_folder": "mesh.inp, contact.inp, coupling.inp, extras.inp (read by prep), file.rst, file.db"},
            "contact_definitions": [{"name": p["name"], "contact_side": p["cbody"], "target_side": p["tbody"], "KEYOPT(9)": p["k9"], "friction": mu}
                                    for p in m["pairs"]],
            "initial_contact_notes": notes, "contacts": contacts, "axial_path": axial, "strain_energy_nmm": energy,
            "load_region": {"mean_displacement_mm": uload.tolist(), "pilot_displacement_mm": U[NP - 1].tolist()},
            "tongue_rigid_fit": {"translation_at_origin_mm": fit[:3].tolist(), "rotation_deg": np.degrees(fit[3:]).tolist()},
            "stress": zones, "probes": probes, "seconds": round(time.time() - t0, 1)}


# ---------------------------------------------------------------------------------------------- cases and output
def cases(geo: dict, rc: dict) -> list[dict]:
    """The runs of one specimen. Every run names its load point, purpose, pin, retention, mesh and coupling."""
    dp, ref = geo["pin_diameter_mm"], rc["reference_point"]
    printed = sorted(geo.get("printed_pin_diameters_mm") or [])
    out = []

    def add(label, note, point=ref, purpose="rotor_equivalent", **kw):
        s = {"label": label, "note": note, "point": point, "purpose": purpose,
             **{"pin_d": dp, "pin_mat": "steel", "mu": fc.MU, "h": H_STUDY, "material": "isotropic", "substeps": 1, "retention": "head_and_clip",
                "coupling": "stub_slab", **kw}}
        out.append(s)
    metal = f"metal pin Ø{dp:g}, head and retainer by contact"
    add("rotor", f"external resultant at {ref}; {metal}")
    add("rotor_hold_node", f"external resultant at {ref}; metal pin Ø{dp:g} held along its axis at one end node (the second model's hold)", retention="single_node")
    add("rotor_slab", f"external resultant at {ref}; {metal}; the dead load travels with the coupled stub end instead of the centre of mass, contact-zone size {fc.H_COARSE:g} mm", load_at="centroid", h=fc.H_COARSE)
    add("rotor_c400", f"external resultant at {ref}; {metal}; coupling over 400 nodes instead of {COUPLING_NODES}, load at the coupling centroid, contact-zone size {fc.H_COARSE:g} mm", coupling_nodes=400, load_at="centroid", h=fc.H_COARSE)
    add("rotor_gapmax", f"external resultant at {ref}; {metal}, retainer at its largest axial clearance", clip_gap_mm=rc["retention"]["axial_gap_max_mm"])
    add("rotor_at_coupling", f"external resultant at {ref}; {metal}; the dead load travels with the coupled stub end instead of the centre of mass", load_at="centroid")
    add("rotor_mu005", f"external resultant at {ref}; {metal}; friction 0.05", mu=0.05)
    add("rotor_mu04", f"external resultant at {ref}; {metal}; friction 0.4", mu=0.4)
    add("rotor_ortho", f"external resultant at {ref}; {metal}; across-layer stiffness x {fc.ORTHO_RATIO}", material="orthotropic")
    add("rotor_h06", f"external resultant at {ref}; {metal}; contact-zone size {fc.H_COARSE:g} mm instead of {H_STUDY:g}", h=fc.H_COARSE)
    for d in printed:
        add(f"rotor_pla{round(100 * d):d}", f"external resultant at {ref}; printed pin Ø{d:g} with its head and retainer", pin_d=d, pin_mat="pla")
    for name in rc.get("load_points", {}):
        if name != ref:
            add("rotor_" + re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:24], f"external resultant at {name}; {metal}", point=name)
    for group, names in (rc.get("refine_groups") or {}).items():       # local sizes on fixed probe regions, contact-zone size unchanged
        for size in (rc.get("refine_sizes_by_group") or {}).get(group) or rc.get("refine_sizes_mm", (0.3, 0.15, 0.075)):
            add(f"rotor_{group}_{round(1000 * size):d}", f"external resultant at {ref}; {metal}; local size {size:g} mm on {', '.join(names)}",
                refine={n: size for n in names})
    fx = rc.get("fixture")
    if fx:
        add("fixture_tab", f"fixture case: one force on the tab hole ({fx['note']}); {metal}", purpose="fixture", coupling="tab_hole")
    return out


def case_of(geo: dict, rc: dict, spec: dict) -> dict:
    if spec["purpose"] == "fixture":
        w, src = rc["fixture"]["wrench"], rc["fixture"]["note"]
    else:
        w, src = rc["load_points"][spec["point"]]["wrench"]["components"], f"{spec['point']} ({rc['load_points'][spec['point']]['rpm']:.0f} rpm)"
    retention = spec["retention"] + (f":gap{spec['clip_gap_mm']:g}" if spec.get("clip_gap_mm") is not None else "")
    return rfe.load_case(candidate=geo["candidate"], joint_sha256=geo["kit_sha256"], specimen_sha256=geo["specimen_sha256"], purpose=spec["purpose"],
                         wrench=w, origin_mm=[0.0, 0.0, 0.0], retention=retention, pin={"material": spec["pin_mat"], "diameter_mm": spec["pin_d"]},
                         source=src, load_point=spec.get("point"))


SOLVER_OPTIONS = ("contact_update", "ls2_substeps", "neqit", "unsym", "hold_at_patch")     # command-line options of the same names (integers)


def step_hashes(fe: Path, geo: dict) -> dict | None:
    """SHA-256 of the two solids a run reads (None when they are not there: a record read without its geometry)."""
    out = {}
    for name, pat in (("clevis", "*_catal_hinge.step"), ("tongue", "*_dil_hinge.step")):
        src = next(iter(sorted(((fe / geo["step_folder"]).resolve() if geo.get("step_folder") else fe).glob(pat))), None)
        if src is None:
            return None
        out[name] = hashlib.sha256(src.read_bytes()).hexdigest()
    return out


def physical_of(geo: dict, rc: dict, spec: dict, steps: dict | None) -> dict:
    """The physical case of a run (``rotor_fe.physical_case``): its load case, the solids, the pin and its hole, the head
    and the retainer with the axial travel this run uses, friction and stiffness model, where the load acts and how it is
    coupled, the clamp. The mesh is not in it."""
    ret = None
    if spec["retention"] == "head_and_clip":
        r, gap = rc["retention"], spec.get("clip_gap_mm", rc["retention"]["axial_gap_mm"])
        ret = {"head": {k: r["head"][k] for k in ("diameter_mm", "height_mm")}, "clip": {k: r["clip"][k] for k in ("outer_diameter_mm", "thickness_mm")},
               "axial_gap_mm": gap, "head_gap_mm": gap / 3.0, "pin_end_mm": r["pin_end_mm"], "hardware": r.get("hardware", "kit pin"),
               "interface": r.get("interface", "one ring with the pin; the clip's seat in its groove is not modelled"),
               "seat_radius_mm": r.get("seat_radius_mm"), "seat_land": r.get("seat_land", False)}
    slab = spec["coupling"] != "tab_hole"
    at_cg = slab and spec.get("load_at", "cg") == "cg"
    app = {"coupling": spec["coupling"], "coupling_nodes": spec.get("coupling_nodes", COUPLING_NODES) if slab else None, "slab_mm": SLAB_MM if slab else None,
           "load_at": "cg" if at_cg else "centroid", "at_mm": rc["load_application"]["at_mm"] if at_cg else None, "link": spec.get("link", "rbe3"),
           "following": "a dead load on the load node, which travels with the coupled stub end (large displacement)"}
    return rfe.physical_case(
        case_sha256=case_of(geo, rc, spec)["sha256"], specimen_sha256=geo["specimen_sha256"],
        geometry={"record_sha256": hashlib.sha256(json.dumps(geo, sort_keys=True, default=float).encode()).hexdigest(), "step_sha256": steps},
        pin={"material": spec["pin_mat"], "diameter_mm": spec["pin_d"], "hole_diameter_mm": geo["hole_diameter_mm"]}, retention=ret, friction=spec["mu"],
        material={"model": spec["material"], "print_axes": {n: geo["print"][n]["axis"] for n in BODIES}, "pla": list(fc.PLA), "steel": list(fc.STEEL),
                  "across_layer_ratio": fc.ORTHO_RATIO if spec["material"] == "orthotropic" else None},
        load_application=app, boundary={"clamp_inboard_of_v_mm": geo["clamp_from_v_mm"] - 2.0, "weak_springs": "2e-4 of the load per mm"})


REGION_KEYS = ("body", "at_mm", "radius_mm", "z_mm", "refine_half_mm", "refine_scale", "refine_shape")


def mesh_of(physical: dict, spec: dict, rc: dict) -> dict:
    """The mesh identity of a run: its sizes, the regions the local sizes are put on (from the case file's probes: the same size on
    another region is another mesh), and any solver setting it asked for."""
    solver = {k: spec[k] for k in SOLVER_OPTIONS if spec.get(k)}                # numerical settings of the run: not the physical case
    probes = {p["name"]: p for p in rc.get("probes", [])}
    regions = {n: {k: probes[n][k] for k in REGION_KEYS if k in probes[n]} for n in sorted(spec.get("refine") or {}) if n in probes}
    return rfe.mesh_identity(physical["sha256"], h_contact_mm=spec["h"], refine=spec.get("refine") or {}, h_far_mm=fc.H_FAR, substeps=spec["substeps"],
                             **({"regions": regions} if regions else {}), **({"solver": solver} if solver else {}))


def store(path: Path, geo: dict, rc: dict, label: str, record: dict) -> None:
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if doc and doc.get("kind") != "pyfoldable.prototype.contact_runs/3":
        raise SystemExit(f"{path.name} is not a contact-model-3 run file: not written")
    runs, superseded = doc.get("runs", {}), doc.get("superseded", [])
    if label in runs:                                # a rerun replaces the record; what it replaced stays listed
        old = runs[label]
        superseded.append({"label": label, "case_sha256": old.get("case_sha256"), "converged": old.get("converged"), "seconds": old.get("seconds"),
                           "script_sha256": old.get("script_sha256"), "error": (old.get("error") or "")[:200] or None,
                           "replaced_at": time.strftime("%Y-%m-%d %H:%M")})
    runs[label] = fc.sig(record)
    doc = {"kind": "pyfoldable.prototype.contact_runs/3", "model": rfe.MODEL_KIND, "solver": SOLVER,
           "script": {"file": Path(__file__).name, "sha256_at_last_write": SCRIPT_SHA256, "second_model": "fe_cases.py " + fc.SCRIPT_SHA256[:12]},
           "geometry": geo, "rotor_case": {k: v for k, v in rc.items() if k != "frame_private"}, "frame": geo.get("frame"), "units": "mm, N, MPa",
           "materials": {"PLA": fc.PLA, "steel": fc.STEEL, "orthotropic_ratio_across_layers": fc.ORTHO_RATIO, "exploratory_allowables": fc.ALLOW,
                         "note": "exploratory screening values; nothing is measured"},
           "tolerance": rfe.TOLERANCE, "equilibrium_tolerance": rfe.EQUILIBRIUM_TOLERANCE, "support_share": rfe.SUPPORT_SHARE,
           "mesh_criterion": rfe.MESH_CRITERION, "superseded": superseded,
           "convergence_rule": "solver converged in both load steps; intended, applied and reacted loads agree component by component about the "
                               "origin and a second point (intended against applied within `tolerance`, applied against reacted within "
                               "`equilibrium_tolerance`); weak springs and released hold nodes carry at most `support_share` of the load; the tongue and "
                               "the pin balance as free bodies under the contact sums"}
    text = ("{\n" + ",\n".join(f" {json.dumps(k)}: {json.dumps(v)}" for k, v in doc.items()) + ',\n "runs": {\n'
            + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in runs.items()) + "\n }\n}\n")
    path.write_text(text, encoding="utf-8")


def main(fe, work=None, only="list", *opts):
    fe, work = Path(fe), Path(work or tempfile.gettempdir())
    opt = dict(o.split("=", 1) for o in opts)
    geo = json.loads((fe / "fe_geometry.json").read_text(encoding="utf-8"))
    rc = json.loads((fe / "rotor_case.json").read_text(encoding="utf-8"))
    if rc["specimen_sha256"] != geo["specimen_sha256"]:
        raise SystemExit("rotor_case.json was written for another specimen")
    out = fe / opt.get("out", "fe_rotor.json")
    todo = cases(geo, rc)
    if only == "list":
        for s in todo:
            c = case_of(geo, rc, s)
            ph = physical_of(geo, rc, s, step_hashes(fe, geo))
            print(f"{s['label']:28s} case {c['sha256'][:10]} physical {ph['sha256'][:10]} mesh {mesh_of(ph, s, rc)['sha256'][:10]} {c['purpose']:16s} "
                  f"W = {[round(v, 3) for v in c['wrench']]}  {s['note']}")
        return
    todo = [s for s in todo if s["label"] in only.split(",")]
    if opt.get("link") == "spider":                        # the same runs with the beam-spider coupling, stored beside the others
        todo = [{**s, "link": "spider", "label": s["label"] + "_x", "note": s["note"] + "; beam-spider coupling (no constraint equation)"} for s in todo]
    if "substeps" in opt:                                # more load increments for a run that did not converge (a numerical setting: part of the mesh identity)
        todo = [{**s, "substeps": int(opt["substeps"])} for s in todo]
    todo = [{**s, **{k: int(opt[k]) for k in SOLVER_OPTIONS if k in opt}} for s in todo]
    # runs with a solver setting are stored beside the others: k (contact stiffness updated at every iteration) and u (unsymmetric
    # Newton matrix) follow the coupling's own ending: <label>_k, <label>_xu, <label>_xku
    tag = ("k" if opt.get("contact_update") == "2" else "") + ("u" if opt.get("unsym") == "1" else "") + ("p" if opt.get("hold_at_patch") == "1" else "")
    if tag:
        words = {"k": "contact stiffness updated at every iteration", "u": "unsymmetric Newton matrix",
                 "p": "hold of load steps 1 and 2 at the coupled patch's centroid instead of the load node"}
        todo = [{**s, "label": s["label"] + ("" if s.get("link") == "spider" else "_") + tag,
                 "note": s["note"] + "; " + ", ".join(words[c] for c in tag)} for s in todo]
    cache = {}
    steps = step_hashes(fe, geo)
    for spec in todo:
        case = case_of(geo, rc, spec)
        physical = physical_of(geo, rc, spec, steps)
        try:
            r = run_case(fe, work, geo, rc, spec, case, cache, int(opt.get("nproc", 4)), opt.get("switches", "-smp"), int(opt["port"]) if "port" in opt else None)
            e, ck = r["equilibrium"], r["checks"]
            print(f"{spec['label']} | converged {r['converged']} | nodes {sum(r['mesh']['nodes'].values())} | loads ok "
                  f"{[ck[k]['ok'] for k in ck]} | springs F {e['spring_force_ratio']:.2e} M {e['spring_moment_ratio']:.2e} | {r['seconds']} s", flush=True)
        except Exception as exc:
            r = {"model": rfe.MODEL_KIND, "label": spec["label"], "note": spec["note"], "case_sha256": case["sha256"], "purpose": case["purpose"],
                 "converged": False, "spec": spec, "error": f"{type(exc).__name__}: {exc}"[:1500]}
            print(spec["label"], "FAILED", r["error"][:400], flush=True)
        r["case"] = case
        r.update(physical=physical, physical_sha256=physical["sha256"], mesh_sha256=mesh_of(physical, spec, rc)["sha256"], model_revision=rfe.MODEL_REVISION)
        store(out, geo, rc, spec["label"], r)


if __name__ == "__main__":
    main(*sys.argv[1:])
