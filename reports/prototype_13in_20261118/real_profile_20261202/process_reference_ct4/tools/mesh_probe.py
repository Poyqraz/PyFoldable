"""Mesh facts for the CT4 STLs in print orientation (X = pin axis w, Y = span v, Z = chord u).
Usage: mesh_probe.py <stl> ...   -> JSON on stdout
"""
import json
import sys

import numpy as np


def read_stl(path):
    raw = open(path, "rb").read()
    n = int(np.frombuffer(raw[80:84], "<u4")[0])
    assert len(raw) == 84 + 50 * n, "not a binary STL"
    rec = np.frombuffer(raw[84:], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return rec["v"].astype(float)


def facts(path):
    tri = read_stl(path)
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(cross, axis=1) / 2
    keep = area > 1e-9
    tri, cross, area = tri[keep], cross[keep], area[keep]
    nrm = cross / (2 * area[:, None])
    cen = tri.mean(axis=1)
    out = {"bbox_min": tri.reshape(-1, 3).min(0).round(3).tolist(), "bbox_max": tri.reshape(-1, 3).max(0).round(3).tolist(),
           "triangles": int(len(tri)), "area_mm2": round(float(area.sum()), 1)}
    # holes with axis X: wall normals have nx ~ 0 and point at the axis; vote for centre = p + r*n
    wall = np.abs(nrm[:, 0]) < 0.02
    holes = []
    for radius in (2.6,):
        c = cen[wall] + radius * nrm[wall]
        key = np.round(c[:, 1:] / 0.1).astype(int)
        uniq, counts = np.unique(key, axis=0, return_counts=True)
        for k in np.argsort(counts)[::-1][:1]:
            sel = np.all(key == uniq[k], axis=1)
            yz = c[sel][:, 1:].mean(0)
            near = wall & (np.abs(np.hypot(cen[:, 1] - yz[0], cen[:, 2] - yz[1]) - radius) < 0.08)
            xs = tri[near][:, :, 0]
            holes.append({"radius": radius, "centre_y": round(float(yz[0]), 3), "centre_z": round(float(yz[1]), 3),
                          "votes": int(counts[k]), "x_min": round(float(xs.min()), 3), "x_max": round(float(xs.max()), 3),
                          "wall_area_mm2": round(float(area[near].sum()), 1)})
    out["hole_axis_x"] = holes
    # planar faces normal to X (cheek faces, slot walls, tongue faces)
    planes = []
    flat = np.abs(nrm[:, 0]) > 0.999
    xs = np.round(cen[flat, 0], 2)
    for x in np.unique(xs):
        sel = flat & (np.abs(cen[:, 0] - x) < 0.006)
        a = float(area[sel].sum())
        if a > 20:
            v = tri[sel].reshape(-1, 3)
            planes.append({"x": float(x), "normal_x": int(np.sign(nrm[sel][:, 0].mean())), "area_mm2": round(a, 1),
                           "y": [round(float(v[:, 1].min()), 2), round(float(v[:, 1].max()), 2)],
                           "z": [round(float(v[:, 2].min()), 2), round(float(v[:, 2].max()), 2)]})
    out["planes_normal_to_x"] = planes
    out["bed_contact_area_mm2"] = round(float(area[(nrm[:, 2] < -0.999) & (cen[:, 2] < 0.01)].sum()), 1)
    return out


if __name__ == "__main__":
    print(json.dumps({p.split("/")[-1]: facts(p) for p in sys.argv[1:]}, indent=1))
