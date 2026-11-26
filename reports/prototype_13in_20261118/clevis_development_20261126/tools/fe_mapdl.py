"""Contact finite-element model of the clevis/tongue specimen under the span-wise pull (test 3a).

ANSYS MAPDL through PyMAPDL, mesh by gmsh (10-node tetrahedra). Run with the Windows Python that has both:

    python fe_mapdl.py <fe folder with the hinge-frame STEP files and fe_geometry.json> [work folder]

Model (hinge frame: x chord toward the trailing edge, y span outboard, z pin axis; mm, N, MPa):

- bodies: clevis part, tongue part (printed PLA, isotropic screening values) and a steel pin;
- the pin is modelled at the hole diameter (zero clearance) and has frictional standard contact with all three
  holes, so load enters only where a hole presses on it. (Bonding the pin to the cheeks was tried first and gave a
  spurious 179 MPa at the bond edge.) One pin end is held along the axis; friction holds its spin;
- the clamp block is fixed over its length (vise), and the pull is applied at the load-tab hole along +y; the tab
  hole is held in x and z, as a hook on a line of pull would hold it;
- the 0.25 mm gaps between the tongue and the cheeks stay open in this load case, so those faces carry nothing.

What it is: a linear-elastic contact solution for one load path, with a mesh-sensitivity check. What it is not:
no layer anisotropy, no clearance fit, no plasticity, no validated material data. Peak values at sharp re-entrant
corners are mesh dependent and are reported as such.
"""
from __future__ import annotations

import json
import math
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

PLA = (3000.0, 0.35)                 # E [MPa], nu: design.MATERIALS exploratory values
STEEL = (200000.0, 0.30)


def mesh_body(step: Path | None, h_in: float, h_out: float, zone: dict, pin: tuple | None = None):
    """Second-order tetrahedra of one body, with straight edges (curved ones came out inverted in the thin trailing
    edge). Fine size inside a cylinder about the pin axis and in the given boxes."""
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
    f = gmsh.model.mesh.field.add("Cylinder")
    for k, v in (("Radius", zone["hole_zone_radius"]), ("VIn", h_in), ("VOut", h_out), ("XAxis", 0.0), ("YAxis", 0.0),
                 ("ZAxis", 12.0), ("XCenter", 0.0), ("YCenter", 0.0), ("ZCenter", 0.0)):
        gmsh.model.mesh.field.setNumber(f, k, v)
    fields.append(f)
    for (x0, x1, y0, y1, z0, z1) in zone.get("boxes", []):
        b = gmsh.model.mesh.field.add("Box")
        for k, v in (("VIn", 1.6 * h_in), ("VOut", h_out), ("XMin", x0), ("XMax", x1), ("YMin", y0), ("YMax", y1),
                     ("ZMin", z0), ("ZMax", z1), ("Thickness", 2.0)):
            gmsh.model.mesh.field.setNumber(b, k, v)
        fields.append(b)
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
    k = list(etypes).index(11)                                   # 10-node tetrahedron
    conn = np.array(enodes[k], dtype=np.int64).reshape(-1, 10)
    gmsh.finalize()
    xyz = np.array(coords).reshape(-1, 3)
    used = np.unique(conn)
    remap = np.zeros(int(max(tags)) + 1, dtype=np.int64)
    lookup = {int(t): i for i, t in enumerate(tags)}
    remap[used] = np.arange(1, len(used) + 1)
    pts = np.array([xyz[lookup[int(t)]] for t in used])
    # gmsh edge order (01, 12, 20, 30, 23, 13) -> SOLID187 (IJ, JK, KI, IL, JL, KL)
    return pts, remap[conn][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]


def write_mesh(path: Path, bodies):
    """APDL node and element commands; body k gets material k's MAT number and element numbers in one block."""
    lines, n0, e0, ranges = [], 0, 0, {}
    for name, mat, pts, conn in bodies:
        lines.append(f"TYPE,1\nMAT,{mat}")
        lines += [f"N,{n0 + i + 1},{p[0]:.9g},{p[1]:.9g},{p[2]:.9g}" for i, p in enumerate(pts)]
        for j, c in enumerate(conn + n0):
            lines.append("EN,%d,%d,%d,%d,%d,%d,%d,%d,%d" % (e0 + j + 1, *c[:8]))
            lines.append("EMORE,%d,%d" % (c[8], c[9]))
        ranges[name] = {"nodes": (n0 + 1, n0 + len(pts)), "elems": (e0 + 1, e0 + len(conn))}
        n0, e0 = n0 + len(pts), e0 + len(conn)
    path.write_text("\n".join(lines) + "\n", encoding="ascii")
    return ranges


def solve(fe: Path, work: Path, h_in: float, h_out: float, force_n: float, mu: float, geo: dict) -> dict:
    from ansys.mapdl.core import launch_mapdl
    t0 = time.time()
    rh, T, tt = 0.5 * geo["hole_diameter_mm"], geo["thickness_mm"], geo["tongue_mm"]
    Rw, lever = geo["wall_radius_mm"], geo["tab_lever_mm"]
    local = Path(tempfile.mkdtemp(prefix="ct_fe_", dir=work))
    for f in fe.glob("*_hinge.step"):
        shutil.copy(f, local / f.name)
    zone_c = {"hole_zone_radius": 7.0, "boxes": [(-14.0, 20.0, -(Rw + 4.0), -(Rw - 3.0), -4.0, 4.0)]}
    zone_t = {"hole_zone_radius": 7.0, "boxes": [(-14.0, 20.0, Rw - 3.0, Rw + 4.0, -4.0, 4.0)]}
    clevis = mesh_body(next(local.glob("*_catal_hinge.step")), h_in, h_out, zone_c)
    tongue = mesh_body(next(local.glob("*_dil_hinge.step")), h_in, h_out, zone_t)
    pin = mesh_body(None, h_in, h_out, {"hole_zone_radius": 7.0}, pin=(rh, -0.5 * T - 1.0, T + 2.0))
    ranges = write_mesh(local / "mesh.inp", [("clevis", 1, *clevis), ("tongue", 1, *tongue), ("pin", 2, *pin)])
    mapdl = launch_mapdl(run_location=str(local), nproc=4, override=True, start_timeout=180, additional_switches="-smp")
    try:
        r = ranges
        mapdl.input_strings(f"""
/PREP7
ET,1,187
MP,EX,1,{PLA[0]} $ MP,PRXY,1,{PLA[1]}
MP,EX,2,{STEEL[0]} $ MP,PRXY,2,{STEEL[1]}
MP,MU,3,{mu}
/INPUT,mesh,inp
ESEL,S,ELEM,,{r['clevis']['elems'][0]},{r['clevis']['elems'][1]} $ CM,E_CLEVIS,ELEM $ NSLE,S $ CM,N_CLEVIS,NODE
ESEL,S,ELEM,,{r['tongue']['elems'][0]},{r['tongue']['elems'][1]} $ CM,E_TONGUE,ELEM $ NSLE,S $ CM,N_TONGUE,NODE
ESEL,S,ELEM,,{r['pin']['elems'][0]},{r['pin']['elems'][1]} $ CM,E_PIN,ELEM $ NSLE,S $ CM,N_PIN,NODE
CSYS,1
CMSEL,S,N_TONGUE $ NSEL,R,LOC,X,0,{rh + 0.03} $ CM,N_TH,NODE
CMSEL,S,N_CLEVIS $ NSEL,R,LOC,X,0,{rh + 0.03} $ CM,N_CH,NODE
CMSEL,S,N_PIN $ NSEL,R,LOC,X,{rh - 0.03},{rh + 0.03} $ CM,N_PS,NODE
! pair 3: pin (target) - tongue hole (contact), frictional, standard
ET,2,170 $ ET,3,174 $ KEYOPT,3,10,2 $ KEYOPT,3,9,1 $ R,3
ALLSEL $ CMSEL,S,E_PIN $ CMSEL,S,N_PS $ NSEL,R,LOC,Z,{-0.5 * tt - 0.3},{0.5 * tt + 0.3}
TYPE,2 $ REAL,3 $ MAT,3 $ ESURF
ALLSEL $ CMSEL,S,E_TONGUE $ CMSEL,S,N_TH
TYPE,3 $ REAL,3 $ MAT,3 $ ESURF
! pair 5: pin (target) - cheek holes (contact), frictional, standard
ET,4,170 $ ET,5,174 $ KEYOPT,5,10,2 $ KEYOPT,5,9,1 $ R,5
ALLSEL $ CMSEL,S,E_PIN $ CMSEL,S,N_PS $ NSEL,U,LOC,Z,{-0.5 * tt - 0.1},{0.5 * tt + 0.1}
TYPE,4 $ REAL,5 $ MAT,3 $ ESURF
ALLSEL $ CMSEL,S,E_CLEVIS $ CMSEL,S,N_CH
TYPE,5 $ REAL,5 $ MAT,3 $ ESURF
CMSEL,S,N_PIN $ NSEL,R,LOC,X,0,0.8 $ NSEL,R,LOC,Z,{-0.5 * T - 1.1},{-0.5 * T - 0.9} $ D,ALL,UZ,0
CSYS,0
ALLSEL
CMSEL,S,N_CLEVIS $ NSEL,R,LOC,Y,-1000,{geo['clamp_from_v_mm'] - 2.0} $ CM,N_CLAMP,NODE $ D,ALL,ALL,0
LOCAL,11,1,0,{lever},0
CMSEL,S,N_TONGUE $ NSEL,R,LOC,X,0,{0.5 * geo['tab_hole_mm'] + 0.03} $ CM,N_TAB,NODE
*GET,NTAB,NODE,,COUNT
CSYS,0
D,N_TAB,UX,0 $ D,N_TAB,UZ,0
F,N_TAB,FY,{force_n}/NTAB
ALLSEL
FINISH
/SOLU
ANTYPE,0 $ NLGEOM,OFF $ NSUBST,4,40,2 $ AUTOTS,ON $ OUTRES,ALL,LAST
SOLVE
*GET,CONVERGED,ACTIVE,0,SOLU,CNVG
FINISH
/POST1
SET,LAST
CMSEL,S,N_CLAMP $ FSUM
*GET,RFX,FSUM,0,ITEM,FX $ *GET,RFY,FSUM,0,ITEM,FY $ *GET,RFZ,FSUM,0,ITEM,FZ
ALLSEL
ESEL,S,TYPE,,3 $ ETABLE,CP,CONT,PRES $ ESORT,ETAB,CP $ *GET,CPMAX,SORT,,MAX
ESEL,S,TYPE,,5 $ ETABLE,CQ,CONT,PRES $ ESORT,ETAB,CQ $ *GET,CQMAX,SORT,,MAX
ALLSEL
""")
        ntab = int(mapdl.parameters["NTAB"])
        fsum = [float(mapdl.parameters[k]) for k in ("RFX", "RFY", "RFZ")]
        # the constraint reactions themselves (PRRSOL), independent of FSUM's sign convention
        mapdl.cmsel("S", "N_CLAMP")
        txt = mapdl.prrsol("FY")
        tot = [ln for ln in str(txt).splitlines() if "VALUE" in ln.upper() and "TOTAL" in ln.upper() or ln.strip().upper().startswith("VALUE")]
        react = [fsum[0], float(tot[-1].split()[-1]) if tot else float("nan"), fsum[2]]
        mapdl.allsel()
        cpmax, cqmax = float(mapdl.parameters["CPMAX"]), float(mapdl.parameters["CQMAX"])
        mapdl.allsel()
        mapdl.esel("S", "TYPE", "", 1)
        mapdl.nsle("S")
        nn = np.array(mapdl.mesh.nnum)
        xyz = np.array(mapdl.mesh.nodes)
        seqv = np.array(mapdl.post_processing.nodal_eqv_stress())
        s1 = np.array(mapdl.post_processing.nodal_principal_stress("1"))
        uy = np.array(mapdl.post_processing.nodal_displacement("Y"))
        converged = bool(round(float(mapdl.parameters["CONVERGED"])))
    finally:
        mapdl.exit()
    rr = np.hypot(xyz[:, 0], xyz[:, 1])

    def body(name):
        a, b = ranges[name]["nodes"]
        return (nn >= a) & (nn <= b)

    def peak(mask, field):
        if not mask.any():
            return None
        i = np.flatnonzero(mask)[np.argmax(field[mask])]
        return {"value_mpa": float(field[i]), "at_mm": [round(float(v), 3) for v in xyz[i]]}

    t, c = body("tongue"), body("clevis")
    tab = t & (np.hypot(xyz[:, 0], xyz[:, 1] - lever) < 0.5 * geo["tab_hole_mm"] + 0.05)
    zones = {
        "tongue hole (r < 4 mm)": peak(t & (rr < 4.0), seqv),
        "tongue hole, max principal": peak(t & (rr < 4.0), s1),
        "tongue between hole and shoulder (4 < r < Rw - 2)": peak(t & (rr > 4.0) & (rr < Rw - 2.0) & (xyz[:, 1] > 0), seqv),
        "tongue shoulder (Rw - 2 < r < Rw + 3)": peak(t & (rr > Rw - 2.0) & (rr < Rw + 3.0) & (xyz[:, 1] > 0), seqv),
        "cheek holes (r < 4 mm)": peak(c & (rr < 4.0), seqv),
        "cheeks (4 < r < Rw - 2)": peak(c & (rr > 4.0) & (rr < Rw - 2.0), seqv),
        "cheek root at the root block (Rw - 2 < r < Rw + 3, inboard)": peak(c & (rr > Rw - 2.0) & (rr < Rw + 3.0) & (xyz[:, 1] < 0), seqv),
        "clevis blade stub (inboard of the root block)": peak(c & (xyz[:, 1] < -(Rw + geo["root_length_mm"] + 1.0))
                                                              & (xyz[:, 1] > geo["clamp_from_v_mm"] + 1.0), seqv),
    }
    balance = float(react[1] + force_n)                    # support reaction against the applied force
    converged = bool(converged and np.isfinite(balance) and abs(balance) <= 0.01 * force_n)
    return {"h_hole_mm": h_in, "h_far_mm": h_out, "force_n": force_n, "friction": mu, "converged": converged,
            "nodes": {k: int(v["nodes"][1] - v["nodes"][0] + 1) for k, v in ranges.items()},
            "elements": {k: int(v["elems"][1] - v["elems"][0] + 1) for k, v in ranges.items()},
            "reaction_y_n": react[1], "element_force_sum_on_clamp_n": fsum,
            "force_balance_error_n": balance,
            "tab_hole_nodes": ntab, "tab_displacement_y_mm": float(uy[tab].mean()),
            "stiffness_n_per_mm": float(force_n / uy[tab].mean()),
            "contact_pressure_max_mpa": cpmax, "mean_bearing_mpa": force_n / (2.0 * rh * tt),
            "cheek_contact_pressure_max_mpa": cqmax, "cheek_mean_bearing_mpa": force_n / (2.0 * rh * 2.0 * geo["cheek_mm"]),
            "peaks_von_mises": zones, "seconds": round(time.time() - t0, 1)}


def main(fe, work=None, only=None):
    fe = Path(fe)
    work = Path(work or tempfile.gettempdir())
    geo = json.loads((fe / "fe_geometry.json").read_text(encoding="utf-8"))
    runs = []
    for label, h_in, h_out, force, mu in (("coarse", 0.6, 2.0, 80.0, 0.2), ("fine", 0.35, 1.5, 80.0, 0.2),
                                          ("fine, friction 0.05", 0.35, 1.5, 80.0, 0.05), ("fine, friction 0.4", 0.35, 1.5, 80.0, 0.4),
                                          ("fine, reference load", 0.35, 1.5, 177.0, 0.2)):
        if only and label != only:
            continue
        try:
            r = solve(fe, work, h_in, h_out, force, mu, geo)
            r["label"] = label
            print(label, "| nodes", sum(r["nodes"].values()), "| balance error", round(r["force_balance_error_n"], 4),
                  "N | tab uy", round(r["tab_displacement_y_mm"], 4), "mm | contact p max", round(r["contact_pressure_max_mpa"], 1),
                  "MPa |", r["seconds"], "s", flush=True)
        except Exception as exc:                               # a failed solve is recorded, never replaced by a guess
            r = {"label": label, "error": f"{type(exc).__name__}: {exc}"[:400]}
            print(label, "FAILED", r["error"], flush=True)
        runs.append(r)
        (fe / "fe_results.json").write_text(json.dumps({
            "solver": "ANSYS MAPDL 25.1 (PyMAPDL 0.69), SOLID187, CONTA174/TARGE170; mesh: gmsh 4.13, 10-node tetrahedra",
            "kit_sha256": geo["kit_sha256"], "frame": geo["frame"], "materials": {"PLA": PLA, "steel pin": STEEL},
            "load_case": "span-wise pull at the load-tab hole, clamp block fixed (test 3a)",
            "assumptions": ["isotropic linear-elastic PLA with exploratory values; no layer anisotropy",
                            "pin at the hole diameter (zero clearance), frictional standard contact with all three holes",
                            "tongue-to-cheek gaps open; stop not loaded", "small displacements"],
            "runs": runs}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:4])
