"""Contact finite-element load cases of a clevis/tongue hinge specimen: pin fit, face and stop contacts, load vectors.

Second version (2026-11-27, ``ct4_test_readiness_20261127``). The first version
(``clevis_surface_strength_20261127/tools/fe_cases.py``, kept as it ran) held the print-layer axes as a constant written
for CT1 (clevis on its edge, tongue flat). CT4's tongue prints on its edge too, so its orthotropic sensitivity and its
"across the layers" stresses were taken about the wrong axis. Here the layer axis of each body is read from
``fe_geometry.json`` (``print``, written from ``clevis.print_layer_axes``: the print transform itself), stored with
every run, and the stresses are also reported in the material axes: tension and compression across the layers, the
shear on the layer plane, and the principal stresses within the layer plane. Printed-pin cases for the stop and the
pin-axis loads are added, for each printed pin diameter of the kit. ``step_folder`` in the geometry file may point to
the folder that holds the STEP files, so that they are not copied.

Extends ``clevis_development_20261126/tools/fe_mapdl.py`` (same mesher, same node/element writer). ANSYS MAPDL through
PyMAPDL, mesh by gmsh (10-node tetrahedra). Run with the Windows Python that has both:

    python fe_cases.py <geometry folder> <work folder> [all | label,label,... | list | derive]
                       [h=<mm>] [out=<file>] [nproc=4] [port=<n>] [switches=-smp]

The geometry folder holds ``*_catal_hinge.step`` (clevis part), ``*_dil_hinge.step`` (tongue part) and
``fe_geometry.json``; results go to ``fe_cases.json`` in it (one record per run, written after every run; ``derive``
only recomputes the comparison block). Several processes may write the same file (give each its own ``port``).
``h=`` overrides the contact-zone element size of every selected run (smoke tests). Hinge frame: x chord toward the
trailing edge, y span outboard, z pin axis, origin on the pin axis at the tongue mid-plane; mm, N, MPa.

Model
- bodies: clevis part, tongue part (PLA) and a pin (steel or PLA) at its real diameter, centred in the holes;
- contact (CONTA174/TARGE170, augmented Lagrange, frictional, standard: separation and sliding allowed, geometric
  gaps kept, no adjust-to-touch, no stabilisation damping): pin/tongue hole, pin/each cheek hole, and every pair of
  tongue-part and clevis-part faces in the joint zone that face each other within reach (found by proximity, not by
  feature names): tongue faces/cheek inner faces (two pairs, by side), stop tail/pocket, other edges;
- supports: clamp block fixed; one pin end node held along the axis (stands for a retaining clip). The tongue and
  the pin start out of contact, so three tongue nodes, three pin nodes and the load point each hang on a chain
  "hold spring - hold node - weak spring - ground";
- load: a force vector on a pilot node at the centre of the load-tab hole, spread over the hole nodes by RBE3 (no
  displacement constraint at the tab). Load step 1 applies it with the hold nodes fixed (so the clearances close
  under control); load step 2 releases them, so only the weak springs remain and the whole force goes through the
  joint. Their reactions are reported against the load;
- linear elastic; large-displacement statics (NLGEOM,ON) so that the dead load moves with the tab hole, as a hook on
  a long line does: a pull then resists the tab swinging sideways (two runs repeat a case with NLGEOM,OFF, where it
  does not). Screening values only: nothing here is a measured material property.

A run is ``converged`` only if the solver converged and the reactions over all constrained nodes balance the applied
force and its moment about the origin within 1 %. A failed run is recorded with its error, never replaced.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "clevis_development_20261126" / "tools"))
from fe_mapdl import write_mesh  # noqa: E402  node/element writer of the first model, reused unchanged

PLA = (3000.0, 0.35)                 # E [MPa], nu: exploratory screening values
STEEL = (200000.0, 0.30)
ORTHO_RATIO = 0.7                    # exploratory: E and G across the printed layers = 0.7 x in-plane (not measured)
ALLOW = {"in_plane_mpa": 40.0, "interlayer_mpa": 20.0}       # exploratory allowables quoted next to the peaks
PRINTED_PIN_CLEARANCE_MM = 0.4       # printed pin: hole diameter - 0.4 (3.8 in 4.2)
H_COARSE, H_FINE, H_FINER, H_FAR = 0.6, 0.42, 0.35, 2.0     # element size at the holes and the stop; far field
MU = 0.2
KN_PER_N, KN_RANGE = 250.0, (200.0, 2.0e4)   # normal contact stiffness [MPa/mm] = 250 x |F| within this range (see run_case)
FTOLN_MM, PINB_MM = 0.005, 1.0               # penetration tolerance of the augmented Lagrange update; pinball radius
BODIES = ("clevis", "tongue", "pin")


def layer_axes(geo: dict) -> dict:
    """Hinge-frame axis (0 x, 1 y, 2 z) along which each body's printed layers stack, from the geometry file. There is
    no default: a geometry file without its print frames is not solved."""
    frames = geo.get("print")
    if not isinstance(frames, dict) or any(n not in frames or frames[n].get("axis") not in (0, 1, 2) for n in BODIES):
        raise SystemExit("fe_geometry.json has no print frames (key 'print' from clevis.print_layer_axes): not solved")
    return {n: int(frames[n]["axis"]) for n in BODIES}


SOLVER = "ANSYS MAPDL 25.1 (PyMAPDL 0.69), SOLID187, CONTA174/TARGE170, COMBIN14, RBE3; mesh: gmsh 4.13 tet10"
SCRIPT_SHA256 = __import__("hashlib").sha256(Path(__file__).read_bytes()).hexdigest()   # stored with every run: which script made it


# ---------------------------------------------------------------------------------------------- mesh and surfaces
def mesh_body(step, h_far: float, zones, pin: tuple | None = None):
    """Second-order tetrahedra with straight edges (as fe_mapdl.mesh_body, with a list of size zones:
    ("cyl", radius about the pin axis, size) or ("box", (x0, x1, y0, y1, z0, z1), size))."""
    import gmsh
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("body")
    if pin is None:
        gmsh.model.occ.importShapes(str(step))
    else:
        r, z0, length = pin
        gmsh.model.occ.addCylinder(0.0, 0.0, z0, 0.0, 0.0, length, r)
    gmsh.model.occ.synchronize()
    fields = []
    for kind, where, size in zones:
        if kind == "cyl":
            f = gmsh.model.mesh.field.add("Cylinder")
            opts = (("Radius", where), ("VIn", size), ("VOut", h_far), ("XAxis", 0.0), ("YAxis", 0.0), ("ZAxis", 12.0),
                    ("XCenter", 0.0), ("YCenter", 0.0), ("ZCenter", 0.0))
        else:
            f = gmsh.model.mesh.field.add("Box")
            opts = (("VIn", size), ("VOut", h_far), ("Thickness", 1.0)) + tuple(zip(("XMin", "XMax", "YMin", "YMax", "ZMin", "ZMax"), where))
        for k, v in opts:
            gmsh.model.mesh.field.setNumber(f, k, v)
        fields.append(f)
    m = gmsh.model.mesh.field.add("Min")
    gmsh.model.mesh.field.setNumbers(m, "FieldsList", fields)
    gmsh.model.mesh.field.setAsBackgroundMesh(m)
    for k, v in (("Mesh.MeshSizeExtendFromBoundary", 0), ("Mesh.MeshSizeFromPoints", 0), ("Mesh.MeshSizeFromCurvature", 0),
                 ("Mesh.ElementOrder", 2), ("Mesh.SecondOrderLinear", 1), ("Mesh.Algorithm3D", 1), ("Mesh.Optimize", 1),
                 ("Mesh.OptimizeNetgen", 1)):
        gmsh.option.setNumber(k, v)
    gmsh.model.mesh.generate(3)
    tags, coords, _ = gmsh.model.mesh.getNodes()
    etypes, _, enodes = gmsh.model.mesh.getElements(3)
    conn = np.array(enodes[list(etypes).index(11)], dtype=np.int64).reshape(-1, 10)
    gmsh.finalize()
    xyz = np.array(coords).reshape(-1, 3)
    used = np.unique(conn)
    remap = np.zeros(int(max(tags)) + 1, dtype=np.int64)
    lookup = np.zeros(int(max(tags)) + 1, dtype=np.int64)
    lookup[np.array(tags, dtype=np.int64)] = np.arange(len(tags))
    remap[used] = np.arange(1, len(used) + 1)
    # gmsh edge order (01, 12, 20, 30, 23, 13) -> SOLID187 (IJ, JK, KI, IL, JL, KL)
    return xyz[lookup[used]].copy(), remap[conn][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]


def find_tail(step, geo: dict):
    """The stop tail of the tongue part, read from its CAD faces: faces that lie wholly inboard of the pin (y < 0)
    and beyond the lap radius. Returns its polar range and tip radius, or None when the part has no such feature."""
    import gmsh
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.occ.importShapes(str(step))
    gmsh.model.occ.synchronize()
    pts = []
    for dim, tag in gmsh.model.getEntities(2):
        x0, y0, _, x1, y1, _ = gmsh.model.getBoundingBox(dim, tag)
        if y1 < -1e-3 and math.hypot(0.5 * (x0 + x1), 0.5 * (y0 + y1)) > geo["lap_radius_mm"]:
            pts += [gmsh.model.getValue(0, p, []) for _, p in gmsh.model.getBoundary([(dim, tag)], False, False, True)]
    gmsh.finalize()
    if not pts:
        return None
    p = np.array(pts)
    ang = np.degrees(np.arctan2(p[:, 1], p[:, 0])) % 360.0
    return {"psi_lo_deg": float(ang.min()), "psi_hi_deg": float(ang.max()), "tip_radius_mm": float(np.hypot(p[:, 0], p[:, 1]).max())}


def sector_box(r0, r1, a0, a1, z0, z1):
    a = np.radians(np.linspace(a0, a1, 25))
    x, y = np.concatenate([r0 * np.cos(a), r1 * np.cos(a)]), np.concatenate([r0 * np.sin(a), r1 * np.sin(a)])
    return (float(x.min()), float(x.max()), float(y.min()), float(y.max()), z0, z1)


def exterior_faces(pts, conn):
    """Free faces of a tet10 mesh: node ids (a, b, c, ab, bc, ca; outward normal by the right-hand rule), centroid,
    unit normal, area."""
    c = conn - 1
    faces = np.concatenate([c[:, f] for f in ((0, 1, 2, 4, 5, 6, 3), (0, 1, 3, 4, 8, 7, 2), (1, 2, 3, 5, 9, 8, 0), (2, 0, 3, 6, 7, 9, 1))])
    _, idx, cnt = np.unique(np.sort(faces[:, :3], axis=1), axis=0, return_index=True, return_counts=True)
    ext = faces[idx[cnt == 1]]
    a, b, cc, d = (pts[ext[:, k]] for k in (0, 1, 2, 6))
    n = np.cross(b - a, cc - a)
    flip = np.einsum("ij,ij->i", n, d - a) > 0
    ext[flip] = ext[flip][:, [0, 2, 1, 5, 4, 3, 6]]
    n[flip] *= -1.0
    ln = np.linalg.norm(n, axis=1)
    return {"nodes": ext[:, :6] + 1, "cen": (a + b + cc) / 3.0, "nrm": n / ln[:, None], "area": 0.5 * ln}


def build(fe: Path, work: Path, geo: dict, h: float, pin_d: float) -> dict:
    """Meshes, free faces, contact pairs (by location) and the special nodes of one mesh level and pin diameter."""
    from scipy.spatial import cKDTree
    rh, T, tt = 0.5 * geo["hole_diameter_mm"], geo["thickness_mm"], geo["tongue_mm"]
    Rt, Rw, lever = geo["lap_radius_mm"], geo["wall_radius_mm"], geo["tab_lever_mm"]
    slot, rp, rgap = 0.5 * tt + geo["axial_gap_mm"], 0.5 * pin_d, geo["wall_radius_mm"] - geo["lap_radius_mm"]
    local = Path(tempfile.mkdtemp(prefix="geo_", dir=work))            # gmsh/OCC reads the STEP files from a local copy
    steps = {}
    for name, pat in (("clevis", "*_catal_hinge.step"), ("tongue", "*_dil_hinge.step")):
        src = next(((fe / geo["step_folder"]).resolve() if geo.get("step_folder") else fe).glob(pat))
        steps[name] = Path(shutil.copy(src, local / src.name))
    tail = find_tail(steps["tongue"], geo)
    tip = tail["tip_radius_mm"] if tail else Rw
    r_joint = max(tip, Rw) + rgap + 2.0
    zones = {n: [("cyl", rh + 2.5, h), ("cyl", Rw + 3.0, 2.5 * h)] for n in ("clevis", "tongue")}
    if tail:
        lo, hi = tail["psi_lo_deg"], tail["psi_hi_deg"]
        stop_box = sector_box(Rt - 2.0, tip + rgap + 1.2, lo - 4.0, hi + 4.0, -(slot + 1.0), slot + 1.0)
        zones["clevis"].append(("box", stop_box, h))
        zones["tongue"] += [("box", stop_box, h), ("box", sector_box(rh + 2.5, Rt - 2.0, lo - 8.0, hi + 8.0, -0.5 * tt - 0.2, 0.5 * tt + 0.2), 1.5 * h)]
    bodies = {n: mesh_body(steps[n], H_FAR, zones[n]) for n in ("clevis", "tongue")}
    z0, z1 = -0.5 * T - 1.0, 0.5 * T + 1.0
    bodies["pin"] = mesh_body(None, H_FAR, [("cyl", 1e3, h)], pin=(rp, z0, z1 - z0))
    faces = {n: exterior_faces(*bodies[n]) for n in BODIES}

    def on_cyl(n, R):
        pts, fn = bodies[n][0], faces[n]["nodes"]
        return (np.abs(np.hypot(pts[:, 0], pts[:, 1])[fn[:, :3] - 1] - R) < 0.02).all(axis=1)

    def snap(n, mask, R):                       # mid-side nodes of the hole and pin surfaces onto the true cylinder
        pts, mid = bodies[n][0], np.unique(faces[n]["nodes"][mask][:, 3:]) - 1
        pts[mid, :2] *= (R / np.hypot(pts[mid, 0], pts[mid, 1]))[:, None]

    hole = {n: on_cyl(n, rh) for n in ("clevis", "tongue")}
    lateral = on_cyl("pin", rp) & (np.abs(faces["pin"]["nrm"][:, 2]) < 0.5)
    for n, mask, R in (("clevis", hole["clevis"], rh), ("tongue", hole["tongue"], rh), ("pin", lateral, rp)):
        snap(n, mask, R)
    k9 = 1 if rh - rp < 1e-9 else 0             # zero-clearance pin: ignore the mesh mismatch of coincident cylinders
    zc = faces["clevis"]["cen"][:, 2]
    pairs = [{"name": "pin_tongue", "cbody": "tongue", "cfaces": np.flatnonzero(hole["tongue"]), "k9": k9},
             {"name": "pin_cheek_pos", "cbody": "clevis", "cfaces": np.flatnonzero(hole["clevis"] & (zc > 0)), "k9": k9},
             {"name": "pin_cheek_neg", "cbody": "clevis", "cfaces": np.flatnonzero(hole["clevis"] & (zc < 0)), "k9": k9}]
    for p in pairs:
        p.update(tbody="pin", tfaces=np.flatnonzero(lateral))
    # tongue-part faces and clevis-part faces that face each other within reach, anywhere in the joint zone
    ft, fc = faces["tongue"], faces["clevis"]
    it = np.flatnonzero(~hole["tongue"] & (np.hypot(ft["cen"][:, 0], ft["cen"][:, 1]) < r_joint))
    ic = np.flatnonzero(~hole["clevis"] & (np.hypot(fc["cen"][:, 0], fc["cen"][:, 1]) < r_joint + 2.0))
    reach = 0.6 + 2.0 * h
    near = cKDTree(ft["cen"][it]).sparse_distance_matrix(cKDTree(fc["cen"][ic]), reach, output_type="ndarray")
    i, j = it[near["i"]], ic[near["j"]]
    sep = fc["cen"][j] - ft["cen"][i]
    ok = ((np.einsum("ij,ij->i", ft["nrm"][i], fc["nrm"][j]) < -0.5) & (np.einsum("ij,ij->i", sep, ft["nrm"][i]) > -0.1)
          & (np.einsum("ij,ij->i", sep, fc["nrm"][j]) < 0.1))
    i, j = i[ok], j[ok]
    nz, yy, rr = ft["nrm"][i, 2], ft["cen"][i, 1], np.hypot(ft["cen"][i, 0], ft["cen"][i, 1])
    group = np.where(nz > 0.7, 0, np.where(nz < -0.7, 1, np.where((yy < 0) & (rr > Rt - 1.0), 2, 3)))
    for g, name in enumerate(("face_pos", "face_neg", "stop", "edge")):
        if (group == g).any():
            pairs.append({"name": name, "cbody": "tongue", "cfaces": np.unique(i[group == g]), "tbody": "clevis",
                          "tfaces": np.unique(j[group == g]), "k9": 0})
    pairs = [p for p in pairs if len(p["cfaces"]) and len(p["tfaces"])]
    for p in pairs:                             # the target face under each contact face centre, for the kinematic gap check
        if p["tbody"] != "clevis":
            continue
        tf, q = p["tfaces"], ft["cen"][p["cfaces"]]
        nb = cKDTree(fc["cen"][tf]).query(q, k=min(6, len(tf)))[1].reshape(len(q), -1)
        tri, under = bodies["clevis"][0][fc["nodes"][tf][:, :3] - 1], np.full(len(q), -1)
        for col in nb.T:                        # nearest first: keep the first triangle that contains the projected centre
            a, n = tri[col, 0], fc["nrm"][tf][col]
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
    return {"h": h, "pin_d": pin_d, "bodies": bodies, "faces": faces, "pairs": pairs, "offset": offset, "xyz": xyz, "tail": tail,
            "r_joint": r_joint, "reach": reach, "tab_nodes": tab, "tab_centroid": xyz[tab - 1].mean(axis=0),
            "pilot_at": np.array([0.0, lever, 0.5 * (xyz[tab - 1, 2].min() + xyz[tab - 1, 2].max())]),   # centre of the tab hole
            "pin_nodes": [nearest("pin", (0, 0, z0)), nearest("pin", (0, 0, z1)), nearest("pin", (rp, 0, 0))],
            "tongue_spring_nodes": [nearest("tongue", (0.5 * Rt * math.cos(a), 0.5 * Rt * math.sin(a), 0.0))
                                    for a in np.radians((90.0, 210.0, 330.0))]}


def write_contact(path: Path, m: dict, e0: int) -> None:
    """Surface elements on the chosen faces: all contact elements first (one contiguous block), then the targets."""
    lines, eid = [], e0
    for k, p in enumerate(m["pairs"]):
        fn = m["faces"][p["cbody"]]["nodes"][p["cfaces"]] + m["offset"][p["cbody"]]
        lines += [f"TYPE,{11 + 2 * k}", f"REAL,{11 + 2 * k}", "MAT,9"]
        p["e0"] = eid + 1
        for a, b, c, ab, bc, ca in fn:
            eid += 1
            lines.append(f"EN,{eid},{a},{b},{c},{c},{ab},{bc},{c},{ca}")
    m["contact_range"] = (e0 + 1, eid)
    for k, p in enumerate(m["pairs"]):
        fn = m["faces"][p["tbody"]]["nodes"][p["tfaces"]] + m["offset"][p["tbody"]]
        lines += [f"TYPE,{10 + 2 * k}", f"REAL,{11 + 2 * k}", "TSHAP,TRI6"]
        for a, b, c, ab, bc, ca in fn:
            eid += 1
            lines.append(f"EN,{eid},{a},{b},{c},{ab},{bc},{ca}")
    m["last_element"] = eid
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def material(mid: int, base: tuple, weak_axis: int | None) -> str:
    """Isotropic, or transversely isotropic with the stiffness across the layers (weak axis) reduced."""
    e, nu = base
    if weak_axis is None:
        return f"MP,EX,{mid},{e} $ MP,PRXY,{mid},{nu}"
    q, g, ax = ORTHO_RATIO, e / (2.0 * (1.0 + nu)), "XYZ"
    w = ax[weak_axis]
    out = [f"MP,E{a},{mid},{e * (q if a == w else 1.0):.6g}" for a in ax]
    for a, b in ("XY", "YZ", "XZ"):
        out.append(f"MP,G{a}{b},{mid},{g * (q if w in (a, b) else 1.0):.6g}")
        # PRab = strain along b per strain along a; in-plane pull contracts the layer stack by nu, so loading the
        # weak axis itself gives nu x q (symmetry of the compliance)
        out.append(f"MP,PR{a}{b},{mid},{nu * (q if a == w else 1.0):.6g}")
    return " $ ".join(out)


# ---------------------------------------------------------------------------------------------------------- solve
def varr(mapdl, n: int, what: str):
    mapdl.run("*DEL,VTMP,,NOPR")
    mapdl.run(f"*DIM,VTMP,ARRAY,{n}")
    mapdl.run(f"*VGET,VTMP(1),{what}")
    return np.asarray(mapdl.parameters["VTMP"], dtype=float).reshape(-1)[:n]


def peak(mask, field, xyz, low=False):
    if not mask.any():
        return None
    idx = np.flatnonzero(mask)
    i = idx[np.argmin(field[idx]) if low else np.argmax(field[idx])]
    return [float(field[i])] + [round(float(v), 2) for v in xyz[i]]


def run_case(fe: Path, work: Path, geo: dict, spec: dict, cache: dict, nproc: int = 4, switches: str = "-smp", port: int | None = None) -> dict:
    from ansys.mapdl.core import launch_mapdl
    t0 = time.time()
    rh, T, tt = 0.5 * geo["hole_diameter_mm"], geo["thickness_mm"], geo["tongue_mm"]
    Rt, Rw, lever = geo["lap_radius_mm"], geo["wall_radius_mm"], geo["tab_lever_mm"]
    slot, rp, h, mu = 0.5 * tt + geo["axial_gap_mm"], 0.5 * spec["pin_d"], spec["h"], spec["mu"]
    F = np.array(spec["force"], dtype=float)
    fmag, pilot = float(np.linalg.norm(F)), spec["bc"] == "pilot"
    key = (h, spec["pin_d"])
    if key not in cache:
        cache[key] = build(fe, work, geo, h, spec["pin_d"])
    m = cache[key]
    xyz, off, tail = m["xyz"], m["offset"], m["tail"]
    local = Path(tempfile.mkdtemp(prefix=f"fe_{spec['label']}_", dir=work))
    ranges = write_mesh(local / "mesh.inp", [(n, k + 1, *m["bodies"][n]) for k, n in enumerate(BODIES)])
    ns, ne = len(xyz), ranges["pin"]["elems"][1]
    write_contact(local / "contact.inp", m, ne)
    # Supports of the parts that start out of contact. Each is a chain: body node - hold spring - hold node - weak
    # spring - ground. In load step 1 the hold nodes are fixed, so the hold springs carry the parts while the
    # clearances close; in load step 2 the hold nodes are released and only the weak springs remain.
    k_w, k1, k_h = max(2e-4 * fmag, 1e-4), fmag / 2.0, fmag / 20.0      # N/mm: weak; hold at the load point; hold at 3 + 3 nodes
    # Penalty stiffness of the contacts, scaled with the load like the hold springs: a newton-level load on a stiff
    # penalty chatters (contact points flip in and out). The augmented Lagrange update still bounds the penetration.
    kn = min(max(KN_PER_N * fmag, KN_RANGE[0]), KN_RANGE[1])
    nl = spec["nlgeom"]
    X = m["pilot_at"] if pilot else m["tab_centroid"]    # legacy: equal nodal forces act at the node centroid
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

    NP = 0
    if pilot:
        NP = node(X)
        chain(NP, X, 92, "pilot")
    for body, nodes in (("tongue", m["tongue_spring_nodes"]), ("pin", m["pin_nodes"])):
        for b in nodes:
            chain(b, xyz[b - 1], 94, body)
    extra += [f"D,{g},ALL,0" for gs in grounds.values() for g in gs]
    (local / "extras.inp").write_text("\n".join(extra) + "\n", encoding="ascii")
    ntot = nid
    ortho = spec["material"] == "orthotropic"
    pin_base = PLA if spec["pin_mat"] == "pla" else STEEL
    ax = layer_axes(geo)
    mats = [material(1, PLA, ax["clevis"] if ortho else None), material(2, PLA, ax["tongue"] if ortho else None),
            material(3, pin_base, ax["pin"] if ortho and spec["pin_mat"] == "pla" else None)]
    cdef = "\n".join(f"ET,{10 + 2 * k},170 $ ET,{11 + 2 * k},174 $ KEYOPT,{11 + 2 * k},2,0 $ KEYOPT,{11 + 2 * k},5,0 $ "
                     f"KEYOPT,{11 + 2 * k},9,{p['k9']} $ KEYOPT,{11 + 2 * k},10,0 $ KEYOPT,{11 + 2 * k},12,0 $ KEYOPT,{11 + 2 * k},15,1 $ "
                     f"R,{11 + 2 * k},,,{-kn:.6g},{-FTOLN_MM},,{-PINB_MM}   ! {p['name']}" for k, p in enumerate(m["pairs"]))
    c0, c1 = ranges["clevis"]["nodes"]
    q0, q1 = ranges["tongue"]["nodes"]
    load = (f"RBE3,{NP},UXYZ,ALL" if pilot else f"D,N_TAB,UX,0 $ D,N_TAB,UZ,0\nF,N_TAB,FY,{F[1]}/NTAB")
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
R,91,{k_w:.6g}
R,92,{k1:.6g}
R,94,{k_h:.6g}
/INPUT,extras,inp
NSEL,S,NODE,,{c0},{c1} $ NSEL,R,LOC,Y,-1000,{geo['clamp_from_v_mm'] - 2.0} $ CM,N_CLAMP,NODE $ D,ALL,ALL,0
ALLSEL
D,{m['pin_nodes'][0]},UZ,0
LOCAL,11,1,0,{lever},0
NSEL,S,NODE,,{q0},{q1} $ NSEL,R,LOC,X,0,{0.5 * geo['tab_hole_mm'] + 0.03} $ CM,N_TAB,NODE
*GET,NTAB,NODE,,COUNT
CSYS,0
{load}
ALLSEL
SAVE
FINISH
"""
    n1, n2 = 20 * spec["substeps"], 2 * spec["substeps"]
    ftol = max(0.005, 0.01 / fmag)               # residual norm <= 0.5 % of the full load, but not below 0.01 N
    head = (f"/SOLU\nANTYPE,0 $ NLGEOM,{'ON' if nl else 'OFF'} $ OUTRES,ALL,LAST $ AUTOTS,ON $ KBC,0 $ PRED,OFF\n"
            + ("NROPT,UNSYM\n" if mu > 0.2 else ""))
    if pilot:
        solve = head + f"CNVTOL,F,{fmag:.9g},{ftol:.6g},2\n" + "\n".join(f"D,{n},ALL,0" for n in holds) + f"""
F,{NP},FX,{F[0]:.9g} $ F,{NP},FY,{F[1]:.9g} $ F,{NP},FZ,{F[2]:.9g}
NSUBST,{n1},{20 * n1},{n1 // 5}
SOLVE
*GET,CNV1,ACTIVE,0,SOLU,CNVG
*GET,NIT1,ACTIVE,0,SOLU,NCMIT
""" + "\n".join(f"DDELE,{n},ALL" for n in holds) + f"""
NSUBST,{n2},{20 * n2},{max(n2 // 2, 1)}
SOLVE
*GET,CNV2,ACTIVE,0,SOLU,CNVG
*GET,NIT2,ACTIVE,0,SOLU,NCMIT
FINISH
"""
    else:
        solve = head + f"""NSUBST,{4 * spec['substeps']},{40 * spec['substeps']},{2 * spec['substeps']}
SOLVE
*GET,CNV1,ACTIVE,0,SOLU,CNVG
*GET,NIT1,ACTIVE,0,SOLU,NCMIT
CNV2=CNV1
NIT2=NIT1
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
        for attempt in range(4):                         # several processes may start at once: move to another port
            try:
                return launch_mapdl(run_location=str(local), nproc=nproc, override=True, start_timeout=240, additional_switches=switches,
                                    port=None if port is None else port + attempt)
            except Exception as exc:
                if attempt == 3 or "port" not in f"{type(exc).__name__} {exc}".lower():
                    raise
                time.sleep(10)

    def read_results(mapdl):
        mapdl.run("/POST1")
        hold = np.zeros(3)
        if pilot:                                        # what the hold springs carried at the end of load step 1
            mapdl.run("SET,1,LAST")
            R1 = np.column_stack([varr(mapdl, ntot, f"NODE,1,RF,F{c}") for c in "XYZ"])
            hold = np.abs(R1[np.array(holds) - 1]).sum(axis=0)
        mapdl.input_strings(post)
        U = np.column_stack([varr(mapdl, ntot, f"NODE,1,U,{c}") for c in "XYZ"])
        R = np.column_stack([varr(mapdl, ntot, f"NODE,1,RF,F{c}") for c in "XYZ"])
        cont = {k: varr(mapdl, nc, f"ELEM,{e_c0},ETAB,{k}") for k in ("CPRES", "CSTAT", "CPENE", "CSFR")}
        fs = {}
        for k, p in enumerate(m["pairs"]):               # element nodal forces of each contact pair, on its contact side
            mapdl.run(f"ESEL,S,TYPE,,{11 + 2 * k}")
            mapdl.run("NSLE,S")
            mapdl.run("FSUM,,CONT")
            fs[p["name"]] = np.array([mapdl.get_value("FSUM", 0, "ITEM", c) for c in ("FX", "FY", "FZ", "MX", "MY", "MZ")])
        mapdl.run("ALLSEL")
        mapdl.run("ESEL,S,TYPE,,1")
        mapdl.run("NSLE,S")
        S = {k: varr(mapdl, ns, f"NODE,1,S,{k}") for k in ("X", "Y", "Z", "XY", "YZ", "XZ", "1", "3", "EQV")}
        return hold, U, R, cont, fs, S

    mapdl, reads = launch(), 1
    try:
        mapdl.input_strings(prep)
        ntab = int(mapdl.parameters["NTAB"])
        if ntab != len(m["tab_nodes"]):
            raise RuntimeError(f"load-tab hole nodes: MAPDL selects {ntab}, mesh has {len(m['tab_nodes'])}")
        out = str(mapdl.input_strings(solve))
        notes = sorted({" ".join(s.split()) for s in re.findall(r"(?:Min|Max)\.\s+[Ii]nitial\s+(?:gap|penetration)[^\n]*", out)})[:16]
        cnv = [bool(round(float(mapdl.parameters[k]))) for k in ("CNV1", "CNV2")]
        nit = [int(mapdl.parameters[k]) for k in ("NIT1", "NIT2")]
        try:
            hold, U, R, cont, fs, S = read_results(mapdl)
        except Exception:                                # MAPDL died once while reading results on a memory-starved machine:
            try:                                         # reopen the saved model and the results file instead of losing the solve
                mapdl.exit()
            except Exception:
                pass
            mapdl, reads = launch(), 2
            mapdl.run("RESUME,file,db")
            hold, U, R, cont, fs, S = read_results(mapdl)
    except Exception as exc:                             # MAPDL stops on a solver error: keep what it said and how far it got
        def text(pattern):
            files = sorted(local.glob(pattern), key=lambda f: f.stat().st_mtime)
            return files[-1].read_text(errors="ignore") if files else ""
        errs = [" ".join(e.split()) for e in re.findall(r"\*\*\* ERROR \*\*\*[^\n]*\n((?:.*\S.*\n){1,5})", text("file.err"))]
        done = re.findall(r"LOAD STEP\s+\d+\s+SUBSTEP\s+\d+\s+COMPLETED\.\s+CUM ITER =\s+\d+", text("_input_tmp_*.out"))
        raise RuntimeError(f"{type(exc).__name__}: {' '.join(str(exc).split())[:300]} | MAPDL errors: {' / '.join(errs[-3:]) or 'none logged'} | "
                           f"last completed: {' '.join(done[-1].split()) if done else 'no substep'}") from exc
    finally:
        try:
            mapdl.exit()
        except Exception:                                # already gone after a solver error
            pass

    # ---- equilibrium over every constrained node set, forces and moments about the origin
    pos = np.vstack([xyz, np.array(added)])
    if nl:                                       # large-displacement run: equilibrium holds in the displaced positions
        pos = pos + U
        X = X + U[NP - 1]

    def rsum(nodes):
        i = np.asarray(nodes, dtype=int) - 1
        return R[i].sum(axis=0), np.cross(pos[i], R[i]).sum(axis=0)

    b0 = {n: (ranges[n]["nodes"][0], ranges[n]["nodes"][1]) for n in BODIES}
    sets = {"clamp": np.arange(b0["clevis"][0], b0["clevis"][1] + 1), "pin_axial_restraint": np.arange(b0["pin"][0], b0["pin"][1] + 1),
            "springs_tongue": grounds["tongue"], "springs_pin": grounds["pin"]}
    if pilot:
        sets["spring_load_point"] = grounds["pilot"]
        sets["hold_nodes_after_release"] = holds
    else:
        sets["tab_constraint_ux_uz"] = np.arange(b0["tongue"][0], b0["tongue"][1] + 1)
    reac = {k: rsum(v) for k, v in sets.items()}
    Mapp = np.cross(X, F)
    resF = F + sum(v[0] for v in reac.values())
    resM = Mapp + sum(v[1] for v in reac.values())
    mscale = max(float(np.linalg.norm(Mapp)), fmag * lever)
    spr = [k for k in reac if k.startswith("spring")]
    sprF, sprM = sum(np.abs(reac[k][0]) for k in spr), sum(np.abs(reac[k][1]) for k in spr)
    eq = {"applied_force_n": F.tolist(), "applied_at_mm": X.tolist(), "applied_moment_about_origin_nmm": Mapp.tolist(),
          "reactions": {k: {"force_n": v[0].tolist(), "moment_about_origin_nmm": v[1].tolist()} for k, v in reac.items()},
          "residual_force_n": resF.tolist(), "residual_moment_nmm": resM.tolist(), "force_scale_n": fmag, "moment_scale_nmm": mscale,
          "residual_force_ratio": float(np.linalg.norm(resF) / fmag), "residual_moment_ratio": float(np.linalg.norm(resM) / mscale),
          "spring_force_ratio": float(np.linalg.norm(sprF) / fmag), "spring_moment_ratio": float(np.linalg.norm(sprM) / mscale)}
    converged = bool(all(cnv) and eq["residual_force_ratio"] <= 0.01 and eq["residual_moment_ratio"] <= 0.01)

    # ---- contact pairs
    contacts, e_first = {}, e_c0
    for p in m["pairs"]:
        f = m["faces"][p["cbody"]]
        idx = p["cfaces"]
        sl = slice(p["e0"] - e_first, p["e0"] - e_first + len(idx))
        pr, st, pe, sf = (cont[k][sl] for k in ("CPRES", "CSTAT", "CPENE", "CSFR"))
        cen, nrm, area = f["cen"][idx], f["nrm"][idx], f["area"][idx]
        w = pr * area
        closed = pr > 0.02 * max(float(pr.max()), 1e-12)
        fn = -(w[:, None] * nrm).sum(axis=0)
        gap = None
        if "near_t" in p:                        # gap from the displaced mesh itself: contact face centre to the displaced target face
            ft, over = m["faces"][p["tbody"]], np.flatnonzero(p["near_t"] >= 0)
            if len(over):
                cn = ft["nodes"][p["near_t"][over]][:, :3] + off[p["tbody"]] - 1
                tri = xyz[cn] + U[cn]
                nd = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                uc = U[f["nodes"][idx[over]][:, :3] + off[p["cbody"]] - 1].mean(axis=1)
                dist = np.einsum("ij,ij->i", cen[over] + uc - tri[:, 0], nd / np.linalg.norm(nd, axis=1)[:, None])
                i0 = int(np.argmin(dist))
                gap = {"mm": float(dist[i0]), "at_mm": [round(float(v), 2) for v in cen[over][i0]]}
        c = {"contact_side": p["cbody"], "target_side": p["tbody"], "contact_elements": int(len(idx)), "target_elements": int(len(p["tfaces"])),
             "status_elements": {"sticking": int((st >= 2.5).sum()), "sliding": int(((st >= 1.5) & (st < 2.5)).sum()),
                                 "open_near": int(((st >= 0.5) & (st < 1.5)).sum()), "open_far": int((st < 0.5).sum())},
             "pressure_max_mpa": float(pr.max()), "friction_stress_max_mpa": float(sf.max()), "penetration_max_mm": float(pe.max()),
             "closest_approach": gap,
             "closed_area_mm2": float(area[closed].sum()) if pr.max() > 0 else 0.0,
             "force_on_contact_side_n": fs[p["name"]][:3].tolist(), "moment_about_origin_nmm": fs[p["name"]][3:].tolist(),
             "normal_force_from_pressure_n": fn.tolist(),
             "pressure_centroid_mm": ((w[:, None] * cen).sum(axis=0) / w.sum()).tolist() if w.sum() > 0 else None}
        if p["name"].startswith("pin_") and np.linalg.norm(fn) > 1e-3 * fmag:
            ang = np.degrees(np.arctan2(cen[:, 1], cen[:, 0]))
            mid = math.degrees(math.atan2((w * np.sin(np.radians(ang))).sum(), (w * np.cos(np.radians(ang))).sum()))
            rel = (ang[closed] - mid + 180.0) % 360.0 - 180.0
            c.update(contact_arc_deg=float(rel.max() - rel.min()), contact_arc_centre_deg=mid % 360.0)
        if p["name"].startswith("face_") and w.sum() > 0:    # where on the face: outboard (y > 0) and inboard patches
            for side, msk in (("outboard", cen[:, 1] > 0), ("inboard", cen[:, 1] <= 0)):
                if w[msk].sum() > 0:
                    c[f"patch_{side}"] = {"normal_force_z_n": float(-(w[msk] * nrm[msk, 2]).sum()),
                                          "centroid_mm": ((w[msk][:, None] * cen[msk]).sum(axis=0) / w[msk].sum()).tolist()}
        contacts[p["name"]] = c

    def tot(names, k=slice(0, 3)):
        return sum((fs[n][k] for n in names if n in fs), np.zeros(3))

    on_tongue = [p["name"] for p in m["pairs"] if p["cbody"] == "tongue"]
    cheeks = [n for n in fs if n.startswith("pin_cheek")]
    tongue_res = F + tot(on_tongue) + reac["springs_tongue"][0] + (reac["spring_load_point"][0] if pilot else reac["tab_constraint_ux_uz"][0])
    pin_res = -fs["pin_tongue"][:3] - tot(cheeks) + reac["springs_pin"][0] + reac["pin_axial_restraint"][0]
    eq["tongue_free_body_residual_n"] = tongue_res.tolist()
    eq["pin_free_body_residual_n"] = pin_res.tolist()
    faces_z = float(tot([n for n in fs if n.startswith("face_")])[2])
    axial = {"applied_fz_n": float(F[2]), "on_tongue_from_cheek_faces_z_n": faces_z, "on_tongue_from_pin_friction_z_n": float(fs["pin_tongue"][2]),
             "on_tongue_from_stop_and_edges_z_n": float(tot([n for n in fs if n in ("stop", "edge")])[2]),
             "on_pin_from_axial_restraint_z_n": float(reac["pin_axial_restraint"][0][2]),
             "on_pin_from_cheek_holes_friction_z_n": float(-tot(cheeks)[2]), "clamp_reaction_z_n": float(reac["clamp"][0][2]),
             "note": "the three forces on the tongue balance the applied Fz; the pin takes the opposite of its friction on the tongue and passes "
                     "it to the axial restraint (ground, standing for a retaining clip) or to the cheek holes by friction"}

    # ---- displacements
    tabn = m["tab_nodes"] - 1
    utab = U[tabn].mean(axis=0)
    along = float(utab @ F / fmag)
    tn = np.arange(b0["tongue"][0] - 1, b0["tongue"][1])
    tn = tn[np.hypot(xyz[tn, 0], xyz[tn, 1]) < Rt]
    A = np.zeros((3 * len(tn), 6))
    x, y, z = xyz[tn].T
    A[0::3, 0] = A[1::3, 1] = A[2::3, 2] = 1.0
    A[0::3, 4], A[0::3, 5] = z, -y                           # u = t + theta x X
    A[1::3, 5], A[1::3, 3] = x, -z
    A[2::3, 3], A[2::3, 4] = y, -x
    fit = np.linalg.lstsq(A, U[tn].reshape(-1), rcond=None)[0]

    # ---- stresses by zone (solid nodes only)
    sx = xyz[:ns]
    rr, ang = np.hypot(sx[:, 0], sx[:, 1]), np.degrees(np.arctan2(sx[:, 1], sx[:, 0])) % 360.0
    nnum = np.arange(1, ns + 1)
    body = {n: (nnum >= b0[n][0]) & (nnum <= b0[n][1]) for n in BODIES}
    t, c, pz, pn = body["tongue"], body["clevis"], sx[:, 2] > 0, sx[:, 2] < 0
    layer = {n: S["XYZ"[ax[n]]] for n in BODIES}
    # material axes of each body: a = across the layers; b, c = within the layer plane
    tau_of = {frozenset("XY"): S["XY"], frozenset("YZ"): S["YZ"], frozenset("XZ"): S["XZ"]}
    mat = {}
    for name in BODIES:                                      # names apart from the masks t and c above
        ka = "XYZ"[ax[name]]
        kb, kc = [k for k in "XYZ" if k != ka]
        mean, rad = 0.5 * (S[kb] + S[kc]), np.hypot(0.5 * (S[kb] - S[kc]), tau_of[frozenset(kb + kc)])
        mat[name] = {"tau": np.hypot(tau_of[frozenset(ka + kb)], tau_of[frozenset(ka + kc)]), "in_max": mean + rad, "in_min": mean - rad}

    def zone(mask, n):
        if not mask.any():
            return None
        return {"seqv": peak(mask, S["EQV"], sx), "s1": peak(mask, S["1"], sx), "s3": peak(mask, S["3"], sx, low=True),
                "s_across_layers_max": peak(mask, layer[n], sx), "s_across_layers_min": peak(mask, layer[n], sx, low=True),
                "tau_interlayer_max": peak(mask, mat[n]["tau"], sx),
                "s_in_plane_max": peak(mask, mat[n]["in_max"], sx), "s_in_plane_min": peak(mask, mat[n]["in_min"], sx, low=True)}

    in_tail = (ang > tail["psi_lo_deg"] - 10.0) & (ang < tail["psi_hi_deg"] + 10.0) if tail else np.zeros(ns, bool)
    tip = tail["tip_radius_mm"] if tail else Rw
    wall = c & in_tail & (rr > Rt - 1.0) & (rr < tip + (Rw - Rt) + 1.5) & (np.abs(sx[:, 2]) < slot + 1.5)
    root = c & (rr >= Rw - 2.0) & (rr < Rw + 3.0) & (sx[:, 1] < 0) & ~wall
    outer = np.abs(sx[:, 2]) >= slot + 0.7 * geo["cheek_mm"]
    near_hole = rr < rh + 1.9
    fp = fs["pin_tongue"][:2]
    side = near_hole & (np.abs(np.cos(np.radians(ang) - math.atan2(fp[1], fp[0]))) < 0.5) if np.linalg.norm(fp) > 0.02 * fmag else np.zeros(ns, bool)
    zones = {"tongue_hole": zone(t & near_hole, "tongue"),
             "tongue_hole_side": zone(t & side, "tongue"),
             "tongue_net_hole_to_shoulder": zone(t & ~near_hole & (rr < Rw - 2.0) & (sx[:, 1] > 0), "tongue"),
             "tongue_shoulder": zone(t & (rr >= Rw - 2.0) & (rr < Rw + 3.0) & (sx[:, 1] > 0), "tongue"),
             "tail_root": zone(t & in_tail & ~near_hole & (rr < Rt - 1.0) & (sx[:, 1] < 0), "tongue"),
             "tail_at_wall": zone(t & (rr >= Rt - 1.0) & (sx[:, 1] < 0), "tongue"),
             "tongue_part": zone(t & (np.hypot(sx[:, 0], sx[:, 1] - lever) > 1.25 * geo["tab_hole_mm"]), "tongue"),
             "stop_wall": zone(wall, "clevis"),
             "clevis_part": zone(c & (sx[:, 1] > geo["clamp_from_v_mm"] + 3.0), "clevis"),
             "pin": zone(body["pin"], "pin")}
    for sgn, msk in (("pos", pz), ("neg", pn)):
        zones[f"cheek_hole_{sgn}"] = zone(c & near_hole & msk, "clevis")
        zones[f"cheek_{sgn}"] = zone(c & ~near_hole & (rr < Rt - 2.0) & msk, "clevis")
        zones[f"cheek_root_{sgn}"] = zone(root & msk, "clevis")
        zones[f"cheek_root_outer_fibre_{sgn}"] = zone(root & outer & msk, "clevis")
    area_pin = math.pi * rp * rp
    shear = [float(np.linalg.norm(fs[n][:2])) for n in cheeks]
    pin = {"material": spec["pin_mat"], "diameter_mm": spec["pin_d"], "radial_clearance_mm": rh - rp,
           "bending_stress_szz_max_mpa": peak(body["pin"], S["Z"], sx), "bending_stress_szz_min_mpa": peak(body["pin"], S["Z"], sx, low=True),
           "von_mises_max_mpa": peak(body["pin"], S["EQV"], sx), "shear_force_per_plane_n": shear,
           "mean_shear_stress_mpa": [v / area_pin for v in shear], "peak_shear_stress_4_3_mpa": [4.0 / 3.0 * v / area_pin for v in shear]}
    counts = {n: int(len(m["bodies"][n][0])) for n in BODIES}
    return {"label": spec["label"], "note": spec["note"], "converged": converged, "solver_converged": cnv, "equilibrium_iterations": nit,
            "script_sha256": SCRIPT_SHA256, "layer_axis": ax, "print_frames": geo["print"],
            "geometry_detected": {"stop_tail": tail, "joint_zone_radius_mm": m["r_joint"], "facing_pair_reach_mm": m["reach"]},
            "mesh": {"h_contact_mm": h, "h_knuckle_mm": 2.5 * h, "h_tail_arm_mm": 1.5 * h, "h_far_mm": H_FAR, "nodes": counts,
                     "elements": {n: int(len(m["bodies"][n][1])) for n in BODIES}, "contact_elements": int(nc),
                     "target_elements": int(m["last_element"] - e_c1), "midside_nodes_of_holes_and_pin_on_true_cylinder": True},
            "pin": pin, "friction": mu, "material_model": spec["material"],
            "materials_apdl": mats, "load": {"force_n": F.tolist(), "at_mm": (m["pilot_at"] if pilot else m["tab_centroid"]).tolist(), "bc": spec["bc"],
                                             "tab_hole_nodes": ntab},
            "springs": {"weak_n_per_mm": k_w, "hold_step1_load_point_n_per_mm": k1 if pilot else None,
                        "hold_step1_tongue_and_pin_nodes_n_per_mm": k_h if pilot else None,
                        "tongue_nodes_at_mm": [xyz[b - 1].tolist() for b in m["tongue_spring_nodes"]],
                        "pin_nodes_at_mm": [xyz[b - 1].tolist() for b in m["pin_nodes"]],
                        "step1_hold_reactions_abs_sum_n": hold.tolist(), "step1_hold_share_of_load": float(np.linalg.norm(hold) / fmag)},
            "solver_settings": {"analysis": "static, large displacement (NLGEOM,ON): the dead load moves with the tab hole" if nl
                                else "static, small displacement (NLGEOM,OFF)", "predictor": "off", "newton": "UNSYM" if mu > 0.2 else "program default",
                                "substeps_initial_max_min": [[n1, 20 * n1, n1 // 5], [n2, 20 * n2, max(n2 // 2, 1)]] if pilot
                                else [[4 * spec["substeps"], 40 * spec["substeps"], 2 * spec["substeps"]]],
                                "convergence_tolerances": f"CNVTOL,F: L2 norm of the residual <= {ftol:.4g} x |F| (0.5 % of the full load, floor 0.01 N)"
                                if pilot else "program defaults", "contact": {"formulation": "augmented Lagrange (KEYOPT(2)=0)",
                                "normal_stiffness_mpa_per_mm": kn, "FTOLN_mm": FTOLN_MM, "pinball_mm": PINB_MM, "KEYOPT(5)": 0, "KEYOPT(10)": 0, "KEYOPT(12)": 0, "KEYOPT(15)": 1},
                                "cores": nproc, "switches": switches, "result_read_attempts": reads},
            "apdl": {"prep": prep, "extras_inp": "\n".join(extra), "solve": solve, "post": post,
                     "files_not_stored": "mesh.inp (N/EN/EMORE of the solids), contact.inp (EN of the surface elements, 6-node triangles)"},
            "contact_definitions": [{"name": p["name"], "contact_type_real": 11 + 2 * k, "target_type": 10 + 2 * k, "contact_side": p["cbody"],
                                     "target_side": p["tbody"], "KEYOPT(9)": p["k9"], "friction": mu} for k, p in enumerate(m["pairs"])],
            "initial_contact_notes": notes, "equilibrium": eq,
            "tab": {"displacement_mm": utab.tolist(), "along_load_mm": along, "secant_stiffness_n_per_mm": fmag / along if along > 0 else None,
                    "pilot_displacement_mm": U[NP - 1].tolist() if pilot else None},
            "tongue_rigid_fit": {"translation_at_origin_mm": fit[:3].tolist(), "rotation_deg": np.degrees(fit[3:]).tolist()},
            "contacts": contacts, "axial_path": axial, "stress": zones, "seconds": round(time.time() - t0, 1)}


# ---------------------------------------------------------------------------------------------- cases and output
def reference(geo: dict) -> dict:
    """Reference resultants of the outer blade and the labels built from them. They come from ``reference_case`` in
    fe_geometry.json; a geometry file without it (the first specimen, CT1) gets the values that specimen was given."""
    ref = geo.get("reference_case") or {"pin_force_n": 188.0, "seating_moment_nmm": 94.0, "pin_couple_nmm": 23.0, "pin_axial_force_n": 1.9}
    P, Ms, Mc, A = ref["pin_force_n"], ref["seating_moment_nmm"], ref["pin_couple_nmm"], abs(ref["pin_axial_force_n"])
    Mp = float(round(6.0 * geo["tab_lever_mm"]))            # protocol stop load: 6 N at the tab, as a whole number of N.mm
    return {"pin_force_n": P, "seating_moment_nmm": Ms, "pin_couple_nmm": Mc, "pin_axial_force_n": A, "protocol_stop_moment_nmm": Mp,
            "from": "fe_geometry.json reference_case" if geo.get("reference_case") else "script defaults of the first specimen (CT1)",
            "pull_ref": f"pull{P:.0f}", "stop_ref": f"stop{Ms:.0f}", "stop_protocol": f"stop{Mp:.0f}"}


def cases(geo: dict) -> list[dict]:
    L, dh, dp, ref = geo["tab_lever_mm"], geo["hole_diameter_mm"], geo["pin_diameter_mm"], reference(geo)
    P, Ms, Mc, A, Mp = (ref[k] for k in ("pin_force_n", "seating_moment_nmm", "pin_couple_nmm", "pin_axial_force_n", "protocol_stop_moment_nmm"))
    pr, sr, sp = ref["pull_ref"], ref["stop_ref"], ref["stop_protocol"]
    printed = sorted(geo.get("printed_pin_diameters_mm") or [dh - PRINTED_PIN_CLEARANCE_MM])
    dpla = printed[len(printed) // 2]                      # the middle one of the printed pin diameters on offer
    combined = (Ms / L, P, Mc / L + A)
    out = []

    def add(label, force, note, **kw):
        out.append({"label": label, "force": [float(v) for v in force], "note": note,
                    **{"pin_d": dp, "pin_mat": "steel", "mu": MU, "h": H_COARSE, "bc": "pilot", "material": "isotropic", "substeps": 1,
                       "nlgeom": True, **kw}})

    add("pull80_zero_legacybc", (0, 80, 0), "old model: pin at the hole diameter, tab hole held in x and z, FY on its nodes, small displacement",
        pin_d=dh, bc="legacy", nlgeom=False)
    add("pull80_zero", (0, 80, 0), "pin at the hole diameter, force on the pilot (no tab constraint)", pin_d=dh)
    add("pull80", (0, 80, 0), "nominal metal fit")
    add(pr, (0, P, 0), "nominal metal fit, full outer-blade centrifugal force of the reference case")
    add(sr, (Ms / L, 0, 0), f"reference seating moment {Ms:.0f} N.mm about the pin, as a tab force along +x")
    add(sp, (Mp / L, 0, 0), f"protocol stop load: {Mp:.0f} N.mm (6 N at the tab lever)")
    add("flap0p5", (0, 0, 0.5), "flap 0.5 N at the tab")
    add("flap1", (0, 0, 1.0), "flap 1 N at the tab")
    add("flap2", (0, 0, 2.0), "flap 2 N at the tab")
    add("combined_ref", combined, f"reference resultants of the outer blade: {P:.0f} N, {Ms:.0f} N.mm seating, {Mc:.0f} N.mm about x, "
        f"{A:.1f} N along the pin; the moments are realised by tab forces, which adds M/lever of shear at the pin "
        f"({100.0 * Ms / L / P:.1f} % of the pull)")
    add("pull80_smalldisp", (0, 80, 0), "nominal metal fit, small displacement: the load line does not follow the tab", nlgeom=False)
    add("combined_ref_smalldisp", combined, "as combined_ref, small displacement: the pull gives no restoring "
        "moment when the tab moves, so the joint carries the tab-force moments in full", nlgeom=False)
    add("pla_pull40", (0, 40, 0), f"printed pin fit (PLA pin {dpla:g} mm), protocol maximum pull", pin_d=dpla, pin_mat="pla")
    add(f"pla_pull40_{sp}", (Mp / L, 40, 0), f"printed pin fit: 40 N pull together with the {Mp:.0f} N.mm stop load (this reading of "
        "'the combined stop case' is the script's)", pin_d=dpla, pin_mat="pla")
    add("pull80_mu005", (0, 80, 0), "friction 0.05", mu=0.05)
    add("pull80_mu04", (0, 80, 0), "friction 0.4", mu=0.4)
    add(f"{sp}_mu005", (Mp / L, 0, 0), "friction 0.05", mu=0.05)
    add(f"{sp}_mu04", (Mp / L, 0, 0), "friction 0.4", mu=0.4)
    add(f"{sp}_substeps3", (Mp / L, 0, 0), "three times the load substeps", substeps=3)
    add("pull80_ortho", (0, 80, 0), f"across-layer E and G x {ORTHO_RATIO} (exploratory)", material="orthotropic")
    add("flap2_ortho", (0, 0, 2.0), f"across-layer E and G x {ORTHO_RATIO} (exploratory)", material="orthotropic")
    add("pla_pull40_ortho", (0, 40, 0), f"printed pin fit, across-layer E and G x {ORTHO_RATIO} in all three parts (exploratory)",
        pin_d=dpla, pin_mat="pla", material="orthotropic")
    add("pull80_fine", (0, 80, 0), "mesh check", h=H_FINE)
    add(f"{sp}_fine", (Mp / L, 0, 0), "mesh check", h=H_FINE)
    add("flap2_fine", (0, 0, 2.0), "mesh check", h=H_FINE)
    add("pull80_finer", (0, 80, 0), "mesh check, third level", h=H_FINER)
    # ---- second version: what the printed-pin experiment actually loads, for every printed pin of the kit
    add(f"{pr}_ortho", (0, P, 0), f"reference pull, across-layer E and G x {ORTHO_RATIO} (exploratory)", material="orthotropic")
    add("pull60", (0, 60, 0), "metal pin, first of the two metal-pin pull steps")
    add("flap0p25", (0, 0, 0.25), "flap 0.25 N at the tab, metal pin")
    for dq in printed:
        tag = f"pla{round(100 * dq):d}"
        kw = dict(pin_d=dq, pin_mat="pla")
        add(f"{tag}_pull20", (0, 20, 0), f"printed pin {dq:g} mm, first printed-pin pull step", **kw)
        add(f"{tag}_pull40", (0, 40, 0), f"printed pin {dq:g} mm, largest printed-pin pull step", **kw)
        add(f"{tag}_{sp}", (Mp / L, 0, 0), f"printed pin {dq:g} mm, protocol stop load {Mp:.0f} N.mm", **kw)
        for fz, nm in ((0.25, "0p25"), (0.5, "0p5"), (1.0, "1")):
            add(f"{tag}_flap{nm}", (0, 0, fz), f"printed pin {dq:g} mm, {fz:g} N along the pin at the tab", **kw)
        if dq == dpla:
            for lab, force in ((f"{tag}_pull40", (0, 40, 0)), (f"{tag}_{sp}", (Mp / L, 0, 0)), (f"{tag}_flap1", (0, 0, 1.0))):
                add(lab + "_ortho", force, f"printed pin {dq:g} mm, across-layer E and G x {ORTHO_RATIO} in all three parts (exploratory)",
                    material="orthotropic", **kw)
            # the steps below the largest one, with the middle pin only: the load-displacement curve of each test
            for n in (0.25, 0.5, 1.0, 2.0, 4.0):
                M = n * L
                add(f"{tag}_stop{M:.0f}", (n, 0, 0), f"printed pin {dq:g} mm, stop load {n:g} N at the tab ({M:.1f} N.mm)", **kw)
            for fz, nm in ((0.1, "0p1"), (0.75, "0p75")):
                add(f"{tag}_flap{nm}", (0, 0, fz), f"printed pin {dq:g} mm, {fz:g} N along the pin at the tab", **kw)
            # not a hardware configuration: a steel pin at the printed pin's diameter separates the pin's own flexibility from its fit
            for lab, force in (("pull40", (0, 40, 0)), (sp, (Mp / L, 0, 0)), ("flap1", (0, 0, 1.0))):
                add(f"steel{round(100 * dq):d}_{lab}", force, f"steel pin at the printed pin's diameter {dq:g} mm (comparison only: the "
                    "pin's material at the same fit)", pin_d=dq)
    return out


def ranking(r: dict) -> dict:
    """The quantities that will rank design candidates, from one run record."""
    s, c = r["stress"], r["contacts"]

    def v(zone, key="s1"):
        return s[zone][key][0] if s.get(zone) else None

    def both(zone, key="s1"):
        vals = [v(f"{zone}_{sg}", key) for sg in ("pos", "neg")]
        return max(x for x in vals if x is not None) if any(x is not None for x in vals) else None

    def pmax(*names):
        vals = [c[n]["pressure_max_mpa"] for n in names if n in c]
        return max(vals) if vals else None

    return {"tab_along_load_mm": r["tab"]["along_load_mm"], "secant_stiffness_n_per_mm": r["tab"]["secant_stiffness_n_per_mm"],
            "tongue_hole_side_s1_mpa": v("tongue_hole_side"), "tongue_hole_s1_mpa": v("tongue_hole"), "tongue_hole_seqv_mpa": v("tongue_hole", "seqv"),
            "cheek_hole_seqv_mpa": both("cheek_hole", "seqv"), "cheek_hole_s1_mpa": both("cheek_hole"),
            "cheek_root_s1_mpa": both("cheek_root"), "cheek_root_outer_fibre_s1_mpa": both("cheek_root_outer_fibre"),
            "tail_root_s1_mpa": v("tail_root"), "tail_at_wall_seqv_mpa": v("tail_at_wall", "seqv"), "stop_wall_seqv_mpa": v("stop_wall", "seqv"),
            "pin_tongue_pressure_max_mpa": pmax("pin_tongue"), "pin_cheek_pressure_max_mpa": pmax("pin_cheek_pos", "pin_cheek_neg"),
            "stop_pressure_max_mpa": pmax("stop"), "face_pressure_max_mpa": pmax("face_pos", "face_neg"),
            "pin_bending_szz_max_mpa": r["pin"]["bending_stress_szz_max_mpa"][0], "pin_tongue_contact_arc_deg": c["pin_tongue"].get("contact_arc_deg"),
            "tilt_about_x_deg": r["tongue_rigid_fit"]["rotation_deg"][0], "rotation_about_z_deg": r["tongue_rigid_fit"]["rotation_deg"][2],
            "stop_force_n": math.hypot(*c["stop"]["force_on_contact_side_n"][:2]) if "stop" in c else None,
            "stop_pressure_centroid_radius_mm": math.hypot(*c["stop"]["pressure_centroid_mm"][:2]) if c.get("stop", {}).get("pressure_centroid_mm") else None,
            "face_force_z_n": max((abs(c[n]["force_on_contact_side_n"][2]) for n in ("face_pos", "face_neg") if n in c), default=None),
            "cheek_s1_mpa": both("cheek")}


def derive(runs: dict, geo: dict) -> dict:
    """Comparisons between finished runs (only from runs that exist and are converged; nothing is filled in)."""
    good = {k: ranking(r) for k, r in runs.items() if r.get("converged")}
    ref, L = reference(geo), geo["tab_lever_mm"]
    pr, sp = ref["pull_ref"], ref["stop_protocol"]

    def compare(a, b):
        if a not in good or b not in good:
            return None
        return {k: {a: good[a][k], b: good[b][k], "change_percent": 100.0 * (good[b][k] - good[a][k]) / abs(good[a][k]) if good[a][k] else None}
                for k in good[a] if good[a][k] is not None and good[b][k] is not None}

    d = {"reference": ref, "not_converged_or_failed": sorted(k for k, r in runs.items() if not r.get("converged")),
         "ranking_quantities": good,
         "boundary_condition_old_to_new": compare("pull80_zero_legacybc", "pull80_zero"),
         "fit_zero_to_nominal_clearance": compare("pull80_zero", "pull80"),
         "mesh_coarse_to_fine": {k: compare(k, k + "_fine") for k in ("pull80", sp, "flap2")},
         "mesh_fine_to_finer": {"pull80": compare("pull80_fine", "pull80_finer")},
         "friction_0p2_to": {k: compare(b, k) for b, k in (("pull80", "pull80_mu005"), ("pull80", "pull80_mu04"), (sp, sp + "_mu005"), (sp, sp + "_mu04"))},
         "load_stepping_x3": compare(sp, sp + "_substeps3"),
         "large_to_small_displacement": {k: compare(k, k + "_smalldisp") for k in ("pull80", "combined_ref")},
         "orthotropic_from_isotropic": {k: compare(k, k + "_ortho") for k in ("pull80", "flap2", "pla_pull40")}}
    flaps = [k for k in ("flap0p5", "flap1", "flap2") if k in good]
    if len(flaps) >= 2:                                    # free play: straight line through the two smallest loads, back to zero load
        fz = [runs[k]["load"]["force_n"][2] for k in flaps]
        th = [runs[k]["tongue_rigid_fit"]["rotation_deg"][0] for k in flaps]
        uz = [runs[k]["tab"]["displacement_mm"][2] for k in flaps]
        back = fz[0] / (fz[1] - fz[0])
        d["flap"] = {"runs": flaps, "tab_force_n": fz, "tilt_about_x_deg": th, "tab_uz_mm": uz,
                     "tilt_at_touch_deg_extrapolated_to_zero_load": th[0] - back * (th[1] - th[0]),
                     "tab_uz_at_touch_mm_extrapolated": uz[0] - back * (uz[1] - uz[0]),
                     "stiffness_before_touch_nmm_per_deg": 0.0,
                     "stiffness_after_touch_nmm_per_deg": {f"{fz[i]:g}_to_{fz[i + 1]:g}_n": (fz[i + 1] - fz[i]) * L / (th[i + 1] - th[i])
                                                           for i in range(len(flaps) - 1)},
                     "note": "before the faces touch only the weak springs resist (free rocking); moment = Fz x tab lever"}
    if "pull80" in good and pr in good:
        d["pull_tangent_stiffness_80_to_ref_n_per_mm"] = (ref["pin_force_n"] - 80.0) / (good[pr]["tab_along_load_mm"] - good["pull80"]["tab_along_load_mm"])
    return d


def sig(v, n=5):
    if isinstance(v, float):
        return float(f"{v:.{n}g}") if math.isfinite(v) else None
    if isinstance(v, dict):
        return {k: sig(x, n) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [sig(x, n) for x in v]
    return v


def store(path: Path, geo: dict, label: str | None, record: dict | None) -> None:
    """Read-merge-write under a lock file, so several processes can add their runs to the same file."""
    lock, t0 = path.with_suffix(".lock"), time.time()
    while True:
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            if time.time() - t0 > 120:
                break
            time.sleep(0.5)
    try:
        doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        runs = doc.get("runs", {})
        if label:
            runs[label] = sig(record)
        try:
            derived = sig(derive(runs, geo))
        except Exception as exc:                 # a comparison must never cost a finished run
            derived = {"error": f"{type(exc).__name__}: {exc}"}
        doc = {"solver": SOLVER, "script": {"file": Path(__file__).name, "sha256_at_last_write": SCRIPT_SHA256,
                                            "note": "each run carries the sha256 of the script that made it"},
               "geometry": geo, "frame": geo.get("frame"), "units": "mm, N, MPa",
               "materials": {"PLA": PLA, "steel": STEEL, "orthotropic_ratio_across_layers": ORTHO_RATIO, "layer_axis": "per run (`layer_axis`), from fe_geometry.json `print`",
                             "exploratory_allowables": ALLOW, "note": "exploratory screening values; nothing is measured"},
               "convergence_rule": "solver converged in every load step and reaction force and moment (about the origin) residuals <= 1 % of the "
                                   "applied force and of max(|r x F|, |F| x tab lever)",
               "stress_entries": "[value MPa, x, y, z mm] at the node of the peak; nodal averages per body. Material axes of a body: "
                                 "s_across_layers_* normal stress along its layer axis, tau_interlayer_max resultant shear on the layer "
                                 "plane, s_in_plane_* principal stresses within the layer plane",
               "derived": derived}
        # one line per top-level entry and per run: valid JSON, a third of the size of an indented dump
        text = ("{\n" + ",\n".join(f" {json.dumps(k)}: {json.dumps(v)}" for k, v in doc.items()) + ',\n "runs": {\n'
                + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in runs.items()) + "\n }\n}\n")
        path.write_text(text, encoding="utf-8")
    finally:
        if lock.exists():
            os.remove(lock)


def main(fe, work=None, only="all", *opts):
    fe, work = Path(fe), Path(work or tempfile.gettempdir())
    opt = dict(o.split("=", 1) for o in opts)
    geo = json.loads((fe / "fe_geometry.json").read_text(encoding="utf-8"))
    out = fe / opt.get("out", "fe_cases.json")
    todo = cases(geo)
    if only == "list":
        print("\n".join(f"{c['label']:24s} F = {c['force']}  {c['note']}" for c in todo))
        return
    if only == "derive":
        store(out, geo, None, None)
        return
    if only != "all":
        todo = [c for c in todo if c["label"] in only.split(",")]
    cache = {}
    for spec in todo:
        if "h" in opt:
            spec["h"] = float(opt["h"])
        try:
            r = run_case(fe, work, geo, spec, cache, int(opt.get("nproc", 4)), opt.get("switches", "-smp"),
                         int(opt["port"]) if "port" in opt else None)
            e = r["equilibrium"]
            print(f"{spec['label']} | converged {r['converged']} | nodes {sum(r['mesh']['nodes'].values())} | residual F {e['residual_force_ratio']:.2e} "
                  f"M {e['residual_moment_ratio']:.2e} | springs F {e['spring_force_ratio']:.2e} | tab u {r['tab']['along_load_mm']:.4f} mm | "
                  f"{r['seconds']} s", flush=True)
        except Exception as exc:                               # a failed solve is recorded, never replaced by a guess
            r = {"label": spec["label"], "note": spec["note"], "converged": False, "spec": spec, "error": f"{type(exc).__name__}: {exc}"[:1500]}
            print(spec["label"], "FAILED", r["error"][:400], flush=True)
        store(out, geo, spec["label"], r)


if __name__ == "__main__":
    main(*sys.argv[1:])
