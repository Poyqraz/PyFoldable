"""Evaluate the clevis/tongue joint of an Autodesk Fusion archive (FoldableTest.f3d) without Fusion.

The archive is a zip (Zstandard entries) of ASM binary B-rep blobs. This script reads the blobs' analytic faces and
Fusion's own fitted blade-skin surfaces, rebuilds the inner blade, the outer blade and the hub as OCC solids, checks
the rebuild against the file's own B-rep vertices and against the vertices of Fusion's own display mesh, and
then measures the joint: fold sweep in both directions,
open-stop face, sections, mass and the centrifugal load at the project's reference speed and material assumptions.

    python -I evaluate_f3d.py <FoldableTest.f3d> <output folder> [extracted folder]

Untrusted input: the archive is only parsed as bytes (run with -I). Reading the .f3d directly needs ``zstandard``;
without it, extract the archive first and pass that folder as the third argument (the .f3d is then only hashed).
Needs the project's [cad] extra. The archive is third-party work
and is not part of the repository; the output records its SHA-256.

Frame: the file's (rotor axis z, blade along -x, mm). The leading edge is at -y, so the rotor turns
counter-clockwise seen from +z. Fold angle about the pin: + = forward (tip toward the leading edge), - = backward.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

MM = 10.0                                    # the blobs are in centimetres
RHO_G_MM3 = 1.24e-3                          # PLA, design.MATERIALS
RPM = 6000.0                                 # study.SIZING_RPM
ALLOW = {"bearing_mpa": 40.0, "tensile_xy_mpa": 40.0, "shear_mpa": 20.0}    # design.MATERIALS["PLA"]
STEEL_SHEAR_MPA = 120.0                      # design.STEEL
SF = 2.0

# The joint's analytic faces, as read from the file (asserted against it in ``self_check``).
PIN = (-66.0, 2.559)                         # pin axis (parallel to the rotor axis)
SPLIT_DEG = 4.0                              # the split plane contains the pin axis, turned 4 deg from the chord plane
R_TONGUE, R_WALL = 16.0, 16.3                # tongue end / cheek rims, and slot back wall / outer shoulders
TONGUE_Z, SLOT_Z = (-0.494, 2.506), (-0.794, 2.806)
R_TONGUE_HOLE, R_CHEEK_HOLE = 2.5, 1.5
HUB_R, HUB_Z, BORE_R = 20.0, (-15.0, 8.0), 2.5
INNER_BLOB, OUTER_BLOB = "BREP.f07537b1", "BREP.80f39bfa"      # hub + inner blades; outer blade (along -x)
BIG = 400.0


# --- ASM binary reader ------------------------------------------------------------------------------------------
def tokens(b, i, ref8):
    n = len(b)
    while i < n:
        t = b[i]
        i += 1
        if t == 0x02:
            v, i = b[i], i + 1
        elif t == 0x03:
            v, i = struct.unpack_from("<h", b, i)[0], i + 2
        elif t in (0x04, 0x15):
            v, i = struct.unpack_from("<i", b, i)[0], i + 4
        elif t == 0x05:
            v, i = struct.unpack_from("<f", b, i)[0], i + 4
        elif t == 0x06:
            v, i = struct.unpack_from("<d", b, i)[0], i + 8
        elif t in (0x07, 0x0D, 0x0E):
            ln = b[i]
            v, i = b[i + 1:i + 1 + ln].decode("latin-1"), i + 1 + ln
        elif t == 0x08:
            ln = struct.unpack_from("<H", b, i)[0]
            v, i = b[i + 2:i + 2 + ln].decode("latin-1"), i + 2 + ln
        elif t in (0x09, 0x12):
            ln = struct.unpack_from("<I", b, i)[0]
            v, i = b[i + 4:i + 4 + ln].decode("latin-1"), i + 4 + ln
        elif t in (0x0A, 0x0B):
            v = t == 0x0A
        elif t == 0x0C:
            v, i = (struct.unpack_from("<q", b, i)[0], i + 8) if ref8 else (struct.unpack_from("<i", b, i)[0], i + 4)
        elif t in (0x0F, 0x10, 0x11):
            v = None
        elif t in (0x13, 0x14):
            v, i = struct.unpack_from("<3d", b, i), i + 24
        elif t == 0x16:
            v, i = struct.unpack_from("<2d", b, i), i + 16
        elif t == 0x17:
            v, i = struct.unpack_from("<q", b, i)[0], i + 8
        else:
            raise ValueError(f"unknown tag {t:#x} at {i - 1}")
        yield t, v


def read_blob(data: bytes):
    """Entities of one blob: [{'type', 'chunks': [(tag, value)]}]."""
    if not data.startswith(b"ASM BinaryFile"):
        raise ValueError("not an ASM binary blob")
    ents, cur, name, started = [], None, [], False
    for t, v in tokens(data, 15 + 16, data[14:15] == b"8"):
        if not started:
            if t not in (0x0D, 0x0E):
                continue                                  # header values
            started = True
        if cur is None:
            name.append(v)
            if t == 0x0D:
                cur, name = {"type": "-".join(name), "chunks": []}, []
            elif t != 0x0E:
                raise ValueError(f"expected an entity name, got tag {t:#x}")
        elif t == 0x11:
            ents.append(cur)
            cur = None
        else:
            cur["chunks"].append((t, v))
    return ents


def faces(ents):
    """Faces with their surface (plane/cylinder parameters in mm) and the vertices on their loops."""
    T = [e["type"] for e in ents]

    def refs(k, kind):
        out = []
        for t, v in ents[k]["chunks"]:
            if t == 0x0C and 0 <= v < len(ents) and (T[v] == kind or (kind == "surface" and T[v].endswith("-surface"))):
                out.append(v)
        return out

    def first(k, tag, n=0):
        return [v for t, v in ents[k]["chunks"] if t == tag][n]

    loop_face = {k: refs(k, "face")[0] for k, t in enumerate(T) if t == "loop"}
    pts = {}
    for k, t in enumerate(T):
        if t == "coedge" and refs(k, "loop") and refs(k, "edge"):
            for v in refs(refs(k, "edge")[0], "vertex"):
                pts.setdefault(loop_face[refs(k, "loop")[0]], []).append(first(refs(v, "point")[0], 0x13))
    out = []
    for k, t in enumerate(T):
        if t != "face":
            continue
        s = refs(k, "surface")[0]
        d = {"surface": T[s], "pts": np.array(pts.get(k, [[np.nan] * 3])) * MM}
        if T[s] in ("plane-surface", "cone-surface"):
            d["p"], d["n"] = np.array(first(s, 0x13)) * MM, np.array(first(s, 0x14))
        if T[s] == "cone-surface":
            d["radius"] = float(np.linalg.norm(first(s, 0x14, 1))) * MM
        out.append(d)
    return out


def _nurbs_curves(chunks, start):
    """Section curves of a loft record: skip them and return the index after the last one."""
    k, n, found = start, len(chunks), 0
    count = chunks[start + 2][1]
    while k < n and found < count:
        t, v = chunks[k]
        if t == 0x0D and v in ("nurbs", "nubs") and chunks[k + 1][0] == 0x04 and chunks[k + 2][0] == 0x15:
            deg, nk = chunks[k + 1][1], chunks[k + 3][1]
            mults = [chunks[k + 4 + 2 * i + 1][1] for i in range(nk)]
            k += 4 + 2 * nk + (sum(mults) - deg + 1) * (4 if v == "nurbs" else 3)
            found += 1
        else:
            k += 1
    if found != count:
        raise ValueError("loft sections not found")
    return k


def skins(ents):
    """Fusion's fitted bicubic skin surfaces (fit tolerance 0.007 mm), one per distinct loft."""
    out, seen = [], set()
    for e in ents:
        ch = e["chunks"]
        for s in [i for i, c in enumerate(ch) if c == (0x0D, "loft_spl_sur")]:
            end = _nurbs_curves(ch, s)
            j = next(i for i in range(end, len(ch)) if ch[i] == (0x0D, "nubs") and ch[i + 1][0] == ch[i + 2][0] == 0x04)
            du, dv, nku, nkv = ch[j + 1][1], ch[j + 2][1], ch[j + 7][1], ch[j + 8][1]
            q = j + 9
            ku, mu = [ch[q + 2 * i][1] for i in range(nku)], [ch[q + 2 * i + 1][1] for i in range(nku)]
            q += 2 * nku
            kv, mv = [ch[q + 2 * i][1] for i in range(nkv)], [ch[q + 2 * i + 1][1] for i in range(nkv)]
            q += 2 * nkv
            nu, nv = sum(mu) - du + 1, sum(mv) - dv + 1
            net = np.array([ch[q + i][1] for i in range(nu * nv * 3)]).reshape(nv, nu, 3) * MM   # u runs fastest
            key = tuple(np.round(net[0, :2].ravel(), 4))
            if key not in seen:
                seen.add(key)
                out.append({"du": du, "dv": dv, "ku": ku, "mu": mu, "kv": kv, "mv": mv, "net": net})
    return out


def load_blobs(src: Path) -> dict:
    """{blob name prefix: bytes} from a .f3d (needs zstandard) or an extracted folder."""
    out = {}
    if src.is_dir():
        for f in src.rglob("BREP.*.smb"):
            out[f.name[:13]] = f.read_bytes()
        for f in src.rglob("stream_mesh_000"):               # Fusion's own display mesh
            out["display_mesh"] = f.read_bytes()
        return out
    import zipfile
    try:
        import zstandard
    except ImportError as exc:
        raise SystemExit("Reading a .f3d needs the 'zstandard' package; or extract it and pass the folder.") from exc
    z, raw = zipfile.ZipFile(src), open(src, "rb")
    for i in z.infolist():
        name = Path(i.filename).name
        mesh = name == "stream_mesh_000"
        if not (mesh or (name.startswith("BREP.") and name.endswith(".smb"))):
            continue
        raw.seek(i.header_offset)
        h = raw.read(30)
        nlen, xlen = struct.unpack("<HH", h[26:30])
        raw.seek(i.header_offset + 30 + nlen + xlen)
        data = raw.read(i.compress_size)
        if i.compress_type == 93:
            data = zstandard.ZstdDecompressor().decompress(data, max_output_size=max(i.file_size, 1))
        elif i.compress_type != 0:
            raise ValueError(f"unsupported compression {i.compress_type}")
        out["display_mesh" if mesh else name[:13]] = data
    return out


def display_points(data: bytes):
    """Vertex positions [mm] of Fusion's display mesh: records of six float32 (position in cm, unit normal).
    Only runs of at least 200 consecutive records with a unit normal are taken, so other data in the blob is not
    mistaken for geometry. Returns one array per mesh."""
    a = np.frombuffer(data[:len(data) // 4 * 4], dtype="<f4").astype(float)
    fin = np.isfinite(a) & (np.abs(a) < 30.0)
    meshes = []
    for phase in range(6):
        m = (len(a) - phase) // 6
        v = a[phase:phase + 6 * m].reshape(m, 6)
        ok = fin[phase:phase + 6 * m].reshape(m, 6).all(axis=1)
        nrm = np.linalg.norm(np.where(ok[:, None], v[:, 3:], 0.0), axis=1)
        good = ok & (np.abs(nrm - 1.0) < 2e-3)
        idx = np.flatnonzero(np.diff(np.concatenate([[0], good.view(np.int8), [0]])))
        meshes += [(phase + 6 * s, v[s:e, :3] * MM) for s, e in zip(idx[::2], idx[1::2]) if e - s >= 200]
    return [pts for _, pts in sorted(meshes, key=lambda x: x[0])]


def display_mesh_check(m, data: bytes) -> dict:
    """Every display-mesh vertex of the two blade bodies along -x against the rebuilt surfaces. These points come
    from Fusion's own tessellation and cover the faces, the blade skin included; the B-rep vertex check covers only
    the corners. The hub is rebuilt as a plain bored cylinder (it only enters the hub-overlap angle), so its mesh
    vertices are reported and not gated."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.gp import gp_Pnt

    def dist(points, solids):
        shells = [s.shells()[0].wrapped for s in solids]
        return np.array([min(BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*map(float, q))).Vertex(), sh).Value()
                             for sh in shells) for q in points])
    out, worst, count = {}, 0.0, 0
    for pts in display_points(data):
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        if lo[0] < -160.0 and hi[0] < 0.0:                   # the outer blade along -x
            d = dist(pts, [m["outer"]])
            out["outer"] = {"points": len(pts), "max_distance_mm": float(d.max()), "p95_mm": float(np.percentile(d, 95))}
        elif lo[0] < -80.0 and hi[0] > 80.0:                 # hub with both inner blades
            h = pts[np.hypot(pts[:, 0], pts[:, 1]) < 20.5]
            out["hub_simplified_not_gated"] = {"points": len(h), "max_distance_mm": float(dist(h, [m["hub"]]).max())}
            q = pts[pts[:, 0] < -21.0]                       # this blade, outside the hub (as in the vertex check)
            d = dist(q, [m["inner"]])
            out["inner"] = {"points": len(q), "max_distance_mm": float(d.max()), "p95_mm": float(np.percentile(d, 95))}
        else:
            continue
        worst, count = max(worst, float(d.max())), count + len(d)
    if count == 0:
        raise RuntimeError("no display-mesh vertices found for the bodies along -x")
    if worst > 0.05:
        raise RuntimeError(f"rebuilt surface is {worst:.3f} mm from a display-mesh vertex")
    return {**out, "points": count, "max_distance_mm": worst}


# --- rebuild ----------------------------------------------------------------------------------------------------
def _occ():
    import build123d as b3d
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    return b3d, BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse


def _w(s):
    return s.wrapped if hasattr(s, "wrapped") else s


def union(a, *more):
    F = _occ()[3]
    for b in more:
        a = F(_w(a), _w(b)).Shape()
    return a


def cut(a, *more):
    C = _occ()[2]
    for b in more:
        a = C(_w(a), _w(b)).Shape()
    return a


def common(a, b):
    return _occ()[1](_w(a), _w(b)).Shape()


def volume(s):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(_w(s), p, 1e-6)
    c = p.CentreOfMass()
    return p.Mass(), np.array([c.X(), c.Y(), c.Z()])


def one(shape, what):
    b3d = _occ()[0]
    from OCP.ShapeFix import ShapeFix_Shape
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    def solids(sh):
        e, out = TopExp_Explorer(_w(sh), TopAbs_SOLID), []
        while e.More():
            out.append(b3d.Solid(TopoDS.Solid_s(e.Current())))
            e.Next()
        return out
    s = solids(shape)
    if len(s) != 1:
        raise RuntimeError(f"{what}: expected one solid, got {len(s)}")
    if not s[0].is_valid():                                  # heal tolerance defects left by the boolean
        fx = ShapeFix_Shape(s[0].wrapped)
        fx.Perform()
        s = solids(fx.Shape())
    if len(s) != 1 or not s[0].is_valid():
        raise RuntimeError(f"{what}: invalid solid")
    return s[0]


def _surface(s):
    from OCP.Geom import Geom_BSplineSurface
    from OCP.TColgp import TColgp_Array2OfPnt
    from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal
    from OCP.gp import gp_Pnt
    nv, nu, _ = s["net"].shape
    poles = TColgp_Array2OfPnt(1, nu, 1, nv)
    for i in range(nu):
        for j in range(nv):
            poles.SetValue(i + 1, j + 1, gp_Pnt(*map(float, s["net"][j, i])))

    def arr(k, m):
        m = list(m)
        m[0] += 1                                            # ASM stores end multiplicity = degree; OCC: degree + 1
        m[-1] += 1
        kk, mm = TColStd_Array1OfReal(1, len(k)), TColStd_Array1OfInteger(1, len(k))
        for i, (x, y) in enumerate(zip(k, m)):
            kk.SetValue(i + 1, float(x))
            mm.SetValue(i + 1, int(y))
        return kk, mm
    ku, mu = arr(s["ku"], s["mu"])
    kv, mv = arr(s["kv"], s["mv"])
    return Geom_BSplineSurface(poles, ku, kv, mu, mv, s["du"], s["dv"])


def loft(ents, per_interval=12):
    """The full blade along -x: lofted through dense span-wise iso-curves of the fitted upper and lower skins."""
    b3d = _occ()[0]
    from OCP.BRep import BRep_Builder
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeVertex, BRepBuilderAPI_MakeWire
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    sk = [s for s in skins(ents) if s["net"][:, :, 0].mean() < 0]
    if len(sk) != 2 or not np.allclose(sk[0]["kv"], sk[1]["kv"]):
        raise RuntimeError("expected one upper and one lower skin with the same span parameters")
    upper, lower = sorted(sk, key=lambda s: -s["net"][:, :, 2].max())
    su, sl = _surface(upper), _surface(lower)
    kv = upper["kv"]
    vs = np.unique(np.concatenate([np.linspace(a, b, per_interval, endpoint=False) for a, b in zip(kv[:-1], kv[1:])] + [[1.0]]))
    ts, bb, gap = BRepOffsetAPI_ThruSections(True, False, 1e-6), BRep_Builder(), 0.0
    for v in vs:
        cu, cl = su.VIso(float(v)), sl.VIso(float(v))        # the upper runs TE -> LE, the lower LE -> TE
        a0, a1 = cu.Value(cu.FirstParameter()), cu.Value(cu.LastParameter())
        b0, b1 = cl.Value(cl.FirstParameter()), cl.Value(cl.LastParameter())
        gap = max(gap, a1.Distance(b0), b1.Distance(a0))
        vle, vte = BRepBuilderAPI_MakeVertex(a1).Vertex(), BRepBuilderAPI_MakeVertex(a0).Vertex()
        bb.UpdateVertex(vle, max(1e-7, 2 * a1.Distance(b0)))
        bb.UpdateVertex(vte, max(1e-7, 2 * b1.Distance(a0)))
        w = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(cu, vte, vle).Edge(), BRepBuilderAPI_MakeEdge(cl, vle, vte).Edge())
        ts.AddWire(w.Wire())
    ts.CheckCompatibility(False)
    ts.Build()
    s = b3d.Solid(ts.Shape())
    if gap > 1e-3 or not s.is_valid():
        raise RuntimeError(f"loft failed (skin edge mismatch {gap:.4f} mm)")
    return s


def zcyl(r, z0=-BIG, z1=BIG, at=PIN):
    b3d = _occ()[0]
    return b3d.Pos(at[0], at[1], z0) * b3d.Solid.make_cylinder(r, z1 - z0)


def halfspace(inboard):
    b3d = _occ()[0]
    box = b3d.Pos(0.0 if inboard else -BIG, -BIG, -BIG) * b3d.Solid.make_box(BIG, 2 * BIG, 2 * BIG)
    return b3d.Pos(PIN[0], PIN[1], 0.0) * b3d.Rot(0, 0, SPLIT_DEG) * box


def slab(z):
    b3d = _occ()[0]
    return b3d.Pos(-BIG, -BIG, z[0]) * b3d.Solid.make_box(2 * BIG, 2 * BIG, z[1] - z[0])


def rebuild(blobs):
    ei, eo = read_blob(blobs[INNER_BLOB]), read_blob(blobs[OUTER_BLOB])
    li, lo = loft(ei), loft(eo)
    inner = common(li, union(halfspace(True), zcyl(R_TONGUE)))
    inner = one(cut(inner, common(zcyl(R_WALL), slab(SLOT_Z)), zcyl(R_CHEEK_HOLE)), "inner blade")
    keep = union(cut(halfspace(False), zcyl(R_WALL)), common(zcyl(R_TONGUE), slab(TONGUE_Z)),
                 common(halfspace(False), slab(TONGUE_Z)))
    outer = one(cut(common(lo, keep), zcyl(R_TONGUE_HOLE)), "outer blade")
    hub = one(cut(zcyl(HUB_R, *HUB_Z, at=(0.0, 0.0)), zcyl(BORE_R, at=(0.0, 0.0))), "hub")
    return {"inner": inner, "outer": outer, "hub": hub, "faces_inner": faces(ei), "faces_outer": faces(eo)}


def self_check(m) -> dict:
    """The constants above against the file's faces, and the file's vertices against the rebuilt surfaces."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.gp import gp_Pnt
    out = {}
    for name, fs, radii, planes in (("outer", m["faces_outer"], (R_TONGUE_HOLE, R_TONGUE, R_WALL), TONGUE_Z),
                                    ("inner", m["faces_inner"], (R_CHEEK_HOLE, R_TONGUE, R_WALL), SLOT_Z)):
        cyl = {round(f["radius"], 3) for f in fs if f["surface"] == "cone-surface"
               and np.allclose(f["p"][:2], PIN, atol=1e-3)}
        zs = {round(float(f["p"][2]), 3) for f in fs if f["surface"] == "plane-surface" and abs(f["n"][2]) > 0.999
              and np.allclose(f["p"][:2], PIN, atol=1e-3)}
        if not (set(radii) <= cyl and set(planes) <= zs):
            raise RuntimeError(f"{name}: the file's faces do not match the constants ({cyl}, {zs})")
        pts = np.unique(np.round(np.vstack([f["pts"] for f in fs]), 4), axis=0)
        pts = pts[pts[:, 0] < -21.0]                         # this blade, outside the hub
        shell = m[name].shells()[0].wrapped
        d = [BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*map(float, p))).Vertex(), shell).Value()
             for p in pts]
        out[name] = {"file_vertices": len(pts), "max_distance_to_rebuilt_surface_mm": float(max(d))}
        if max(d) > 0.05:
            raise RuntimeError(f"{name}: rebuilt surface is {max(d):.3f} mm from a vertex of the file")
    return out


# --- evaluation -------------------------------------------------------------------------------------------------
def evaluate(m) -> dict:
    b3d = _occ()[0]
    inner, outer, hub = m["inner"], m["outer"], m["hub"]
    other = inner.rotate(b3d.Axis.Z, 180.0)
    axis = b3d.Axis((PIN[0], PIN[1], 0.0), (0.0, 0.0, 1.0))
    n = np.array([math.cos(math.radians(SPLIT_DEG)), math.sin(math.radians(SPLIT_DEG)), 0.0])

    def overlap(angle):
        o = outer.rotate(axis, float(angle))
        return [volume(common(o, b))[0] for b in (inner, hub, other)]

    sweep = [[a, *overlap(a)] for a in list(range(-10, 0)) + list(range(0, 181, 2))]
    # The outer blade is the inner blade's loft turned 4 deg about the pin, so near -4 to -5 deg the two skins
    # coincide and the kernel can return an empty common. A zero between two overlapping neighbours is such a
    # failure, not a clear pose: it is reported as failed (None), never as clear.
    failed = [sweep[i][0] for i in range(1, len(sweep) - 1)
              if not max(sweep[i][1:]) > 0.0 and max(sweep[i - 1][1:]) > 1e-2 and max(sweep[i + 1][1:]) > 1e-2]
    sweep = [[a] + [None] * 3 if a in failed else [a, v1, v2, v3] for a, v1, v2, v3 in sweep]
    sweep_ok = [r for r in sweep if r[1] is not None]
    hit = next(a for a, *v in sweep_ok if a > 0 and max(v) > 1e-2)
    lo, hi = hit - 2.0, float(hit)
    while hi - lo > 0.25:
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if max(overlap(mid)) > 1e-2 else (mid, hi)
    back = next((a for a, *v in reversed(sweep_ok) if a < 0 and max(v) > 1e-2), None)
    hub_hit = next((a for a, _, h, _ in sweep_ok if a > 0 and h > 1e-2), None)
    fold = {"forward_clear_to_deg": lo, "forward_first_overlap_deg": hit, "backward_first_overlap_deg": back,
            "hub_first_overlap_deg": hub_hit, "overlap_at_86_deg_mm3": overlap(86.0)[0],
            "kernel_failed_poses_deg": failed, "sweep_deg_mm3": sweep}

    stop = None
    for f in outer.faces():
        if f.geom_type == b3d.GeomType.PLANE:
            c, nn = np.array(f.center().to_tuple()), np.array(f.normal_at().to_tuple())
            if abs(abs(nn @ n) - 1.0) < 1e-4 and abs((c - np.array([*PIN, 0.0])) @ n) < 1e-3:
                bb = f.bounding_box()
                stop = {"area_mm2": f.area, "lever_mm": float(np.hypot(c[0] - PIN[0], c[1] - PIN[1])),
                        "y_mm": [bb.min.Y, bb.max.Y], "z_mm": [bb.min.Z, bb.max.Z]}
    v, cg = volume(outer)
    mass = v * RHO_G_MM3 / 1000.0
    om2 = (RPM * 2 * math.pi / 60.0) ** 2
    cf = mass * om2 * float(np.hypot(cg[0], cg[1])) / 1000.0
    mz = om2 * mass * (PIN[1] * cg[0] - PIN[0] * cg[1]) / 1000.0     # about the pin axis; + = forward, off the stop
    rel, hubdir = cg[:2] - np.array(PIN), np.array(PIN)
    eq = math.degrees(math.atan2(hubdir[1], hubdir[0]) - math.atan2(rel[1], rel[0]))

    def section(solid, off):
        """Area in a thin slab normal to the span, 'off' mm outboard of the pin axis (negative: inboard)."""
        t = 0.02
        s = b3d.Pos(PIN[0] - off * n[0], PIN[1] - off * n[1], 0.0) * b3d.Rot(0, 0, SPLIT_DEG) * (
            b3d.Pos(-t / 2, -BIG, -BIG) * b3d.Solid.make_box(t, 2 * BIG, 2 * BIG))
        return volume(common(solid, s))[0] / t

    def z_ranges(solid, dx):
        probe = b3d.Pos(PIN[0] + dx, PIN[1], -50.0) * b3d.Solid.make_cylinder(0.05, 100.0)
        return sorted([s.bounding_box().min.Z, s.bounding_box().max.Z] for s in b3d.Compound(common(solid, probe)).solids())

    cheeks = z_ranges(inner, R_CHEEK_HOLE + 0.7)
    t_cheeks = sum(b - a for a, b in cheeks)
    t_tongue = TONGUE_Z[1] - TONGUE_Z[0]
    a_tongue, a_cheeks = section(outer, 0.0), section(inner, 0.0)
    rows = {
        "tongue_bearing_on_5mm_sleeve": (cf / (2 * R_TONGUE_HOLE * t_tongue), ALLOW["bearing_mpa"]),
        "tongue_bearing_on_3mm_pin": (cf / (2 * R_CHEEK_HOLE * t_tongue), ALLOW["bearing_mpa"]),
        "cheek_bearing_3mm": (cf / (2 * R_CHEEK_HOLE * t_cheeks), ALLOW["bearing_mpa"]),
        "tongue_net_section": (cf / a_tongue, ALLOW["tensile_xy_mpa"]),
        "cheek_net_section": (cf / a_cheeks, ALLOW["tensile_xy_mpa"]),
        "tongue_shear_out": (cf / (2 * (R_TONGUE - R_TONGUE_HOLE) * t_tongue), ALLOW["shear_mpa"]),
        "pin_double_shear_3mm_steel": (cf / (2 * math.pi * R_CHEEK_HOLE ** 2), STEEL_SHEAR_MPA),
    }
    slot = SLOT_Z[1] - SLOT_Z[0]
    return {
        "fold": fold, "stop_face": stop,
        "outer": {"mass_g": mass * 1000, "cg_mm": cg.tolist(), "cf_force_n": cf, "cf_moment_about_pin_nmm": mz,
                  "seated_by_centrifugal_load": bool(mz < 0), "cf_equilibrium_fold_deg": eq,
                  "drag_force_to_seat_at_stop_lever_n": None if stop is None else max(mz, 0.0) / stop["lever_mm"]},
        "geometry": {"hinge_radius_mm": float(np.hypot(*PIN)), "tongue_thickness_mm": t_tongue, "slot_mm": slot,
                     "axial_gap_each_side_mm": (slot - t_tongue) / 2, "radial_gap_mm": R_WALL - R_TONGUE,
                     "tongue_hole_mm": 2 * R_TONGUE_HOLE, "cheek_hole_mm": 2 * R_CHEEK_HOLE,
                     "cheek_z_ranges_near_pin_mm": cheeks, "cheek_thickness_total_mm": t_cheeks,
                     "rocking_deg": math.degrees((slot - t_tongue) / (2 * R_TONGUE)),
                     "pin_or_retention_modelled": False},
        "sections_mm2": {"tongue_at_pin": a_tongue, "cheeks_at_pin": a_cheeks,
                         "outer_at_shoulder": section(outer, R_WALL), "inner_at_slot_wall": section(inner, -R_WALL)},
        "strength_at_reference": {k: {"stress_mpa": s, "allowable_mpa": a, "margin": a / (SF * s) - 1.0,
                                      "rpm_limit": RPM * math.sqrt(a / (SF * s))} for k, (s, a) in rows.items()},
        "reference": {"rpm": RPM, "density_g_cm3": RHO_G_MM3 * 1000, "safety_factor": SF, "allowables_mpa": ALLOW,
                      "steel_shear_mpa": STEEL_SHEAR_MPA, "loads": "centrifugal only, no aerodynamic force"},
    }


# --- figures ----------------------------------------------------------------------------------------------------
def figures(m, res, folder: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    b3d = _occ()[0]
    axis = b3d.Axis((PIN[0], PIN[1], 0.0), (0.0, 0.0, 1.0))

    def tris(shape, cols=(0, 1)):
        out = []
        for s in b3d.Compound(_w(shape)).solids() if not isinstance(shape, b3d.Solid) else [shape]:
            v, t = s.tessellate(0.05, 0.3)
            p = np.array([[q.X, q.Y, q.Z] for q in v])
            out += [p[list(k)][:, list(cols)] for k in t]
        return out

    fig, axes = plt.subplots(2, 3, figsize=(15.5, 9.5))
    poses = ((0.0, "open (0°): butt faces in contact"), (-6.0, "6° backward: blocked, the stop faces overlap"),
             (res["fold"]["forward_clear_to_deg"], "forward: last clear angle"),
             (86.0, "86° forward: the file's 'FOLDED (check)' pose"), (140.0, "140° forward"))
    for ax, (ang, label) in zip(axes.ravel(), poses):
        o = m["outer"].rotate(axis, float(ang))
        ax.add_collection(PolyCollection(tris(m["inner"]), facecolors="#4c78a8", edgecolors="none", alpha=0.85))
        ax.add_collection(PolyCollection(tris(m["hub"]), facecolors="#9aa5b1", edgecolors="none", alpha=0.85))
        ax.add_collection(PolyCollection(tris(o), facecolors="#e45756", edgecolors="none", alpha=0.6))
        ov = common(o, m["inner"])
        vol_ov = volume(ov)[0]
        if vol_ov > 1e-3:
            ax.add_collection(PolyCollection(tris(ov), facecolors="black", edgecolors="none"))
        ax.plot(*PIN, "k+", ms=9)
        ax.set_xlim(-135, 5)
        ax.set_ylim(-75, 55)
        ax.set_aspect("equal")
        ax.set_title(f"{label}\nθ = {ang:+.0f}°, overlap with the inner blade {vol_ov:.0f} mm³", fontsize=10)
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("y [mm]  (leading edge at −y)")
    ax = axes.ravel()[5]
    sw = np.array([r for r in res["fold"]["sweep_deg_mm3"] if r[1] is not None], dtype=float)
    ax.semilogy(sw[:, 0], np.maximum(sw[:, 1], 1e-3), label="own inner blade")
    ax.semilogy(sw[:, 0], np.maximum(sw[:, 2], 1e-3), label="hub")
    ax.axvline(res["fold"]["forward_clear_to_deg"], color="k", ls=":", lw=1)
    ax.axvline(140.0, color="tab:red", ls="--", lw=1)
    ax.set_xlabel("fold angle θ [°]  (+ forward, − backward)")
    ax.set_ylabel("overlap volume [mm³]")
    ax.set_title("Overlap: backward is blocked at 0°, forward is clear to "
                 f"{res['fold']['forward_clear_to_deg']:.0f}° (dashed: 140°)", fontsize=10)
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    fig.suptitle("Proposed clevis/tongue joint (FoldableTest.f3d), plan view of the rebuilt solids — "
                 "blue: inner blade, grey: hub, red: outer blade, black: overlap", fontsize=11)
    fig.tight_layout()
    fig.savefig(folder / "alternative_fold.png", dpi=110)
    plt.close(fig)

    # section through the pin axis along the span
    t = 0.2
    nrm = SPLIT_DEG + 90.0
    cutter = b3d.Pos(PIN[0], PIN[1], 0.0) * b3d.Rot(0, 0, nrm) * (b3d.Pos(-t / 2, -BIG, -BIG) * b3d.Solid.make_box(t, 2 * BIG, 2 * BIG))
    e = np.array([-math.cos(math.radians(SPLIT_DEG)), -math.sin(math.radians(SPLIT_DEG))])      # outboard along the span

    def sec(shape):
        out = []
        for s in b3d.Compound(common(shape, cutter)).solids():
            v, tt = s.tessellate(0.02, 0.2)
            p = np.array([[q.X, q.Y, q.Z] for q in v])
            out += [np.column_stack([(p[list(k)][:, :2] - np.array(PIN)) @ e, p[list(k)][:, 2]]) for k in tt]
        return out

    fig, ax = plt.subplots(figsize=(12, 5.2))
    ax.add_collection(PolyCollection(sec(m["inner"]), facecolors="#4c78a8", edgecolors="none"))
    ax.add_collection(PolyCollection(sec(m["outer"]), facecolors="#e45756", edgecolors="none"))
    g = res["geometry"]
    ax.axvline(0.0, color="k", ls="-.", lw=0.8)
    ax.set_xlim(-24, 30)
    ax.set_ylim(-9, 9)
    ax.set_aspect("equal")
    ax.set_xlabel("distance from the pin axis along the span [mm]  (+ outboard)")
    ax.set_ylabel("z [mm]")
    ck = g["cheek_z_ranges_near_pin_mm"]
    ax.set_title(f"Section through the pin axis along the span — tongue {g['tongue_thickness_mm']:.1f} mm (hole Ø{g['tongue_hole_mm']:.0f}), "
                 f"slot {g['slot_mm']:.1f} mm, cheeks {ck[0][1] - ck[0][0]:.2f} + {ck[1][1] - ck[1][0]:.2f} mm "
                 f"(holes Ø{g['cheek_hole_mm']:.0f}); the file has no pin or retainer", fontsize=10)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(folder / "alternative_pin_section.png", dpi=120)
    plt.close(fig)


def main(src, out, extracted=None):
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    blobs = load_blobs(Path(extracted) if extracted else src)
    m = rebuild(blobs)
    res = {"source": {"file": src.name, "sha256": hashlib.sha256(src.read_bytes()).hexdigest() if src.is_file() else None,
                      "bytes": src.stat().st_size if src.is_file() else None},
           "rebuild_check": self_check(m),
           "display_mesh_check": display_mesh_check(m, blobs["display_mesh"]) if "display_mesh" in blobs else None,
           **evaluate(m)}
    figures(m, res, out)
    (out / "alternative_clevis.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    f = res["fold"]
    print("rebuild check", res["rebuild_check"], "| display mesh", res["display_mesh_check"])
    print(f"fold: forward clear to {f['forward_clear_to_deg']:.1f} deg, backward first overlap at "
          f"{f['backward_first_overlap_deg']} deg, hub from {f['hub_first_overlap_deg']} deg")
    print("outer", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in res["outer"].items() if k != "cg_mm"})
    return res


if __name__ == "__main__":
    main(*sys.argv[1:4])
