"""Rigid-body helpers of the load update (no CAD dependency): a binary STL's triangles, a closed mesh's mass properties,
d'Alembert loads under a shaft angular acceleration, six signed load components."""
import struct
from pathlib import Path

import numpy as np


def read_stl(p):
    b = Path(p).read_bytes()
    n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]))
    return a["v"].astype(float)


def mesh_props(tris, mass_g):
    """Uniform-density mass properties of a closed, outward-oriented triangle mesh: volume, centre of mass, inertia tensor
    about it (g·mm² for mm and g)."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    det = np.einsum("ij,ij->i", a, np.cross(b, c))
    vol = det.sum() / 6.0
    cg = (det[:, None] * (a + b + c)).sum(0) / (24.0 * vol)
    S = sum(np.einsum("n,ni,nj->ij", det, x, x) for x in (a, b, c)) + np.einsum("n,ni,nj->ij", det, a + b + c, a + b + c)
    S = S / 120.0 * (mass_g / vol) - mass_g * np.outer(cg, cg)
    return vol, cg, np.trace(S) * np.eye(3) - S


def dalembert(m_g, cg, I, alpha, Q):
    """Inertial force [N] and its moment about Q [N·mm] of a body (g, mm, g·mm²) under a shaft angular acceleration alpha
    [rad/s²] about z: −m a of the centre of mass and −I alpha."""
    a = alpha * np.array([-cg[1], cg[0], 0.0]) * 1e-3              # tangential acceleration of the centre of mass, m/s²
    F = -m_g * 1e-3 * a
    M = np.cross(np.asarray(cg) - Q, F) - (np.asarray(I) @ np.array([0.0, 0.0, alpha])) * 1e-6   # g·mm² · rad/s² -> N·mm
    return F, M


def six(F, M):
    return {"Fx_in_plane_shear_n": F[0], "Fy_pull_out_n": F[1], "Fz_flap_shear_n": F[2], "Mx_flap_nmm": M[0], "My_torsion_nmm": M[1], "Mz_lead_lag_nmm": M[2]}
