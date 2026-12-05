"""Rotate a binary STL about the Y axis (span), seat it on z = 0 and put its bbox corner at (tx, ty).
Usage: make_stl.py <in.stl> <out.stl> <rot_y_deg> <tx> <ty>
Prints {"R": 3x3, "t": 3} with p_out = R @ p_in + t. The input mesh is not modified.
"""
import json
import sys

import numpy as np

src, dst, deg, tx, ty = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
raw = open(src, "rb").read()
n = int(np.frombuffer(raw[80:84], "<u4")[0])
assert len(raw) == 84 + 50 * n, "not a binary STL"
dt = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
rec = np.frombuffer(raw[84:], dtype=dt).copy()
c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])  # R_y: (x, y, z) -> (x c + z s, y, -x s + z c)
v = rec["v"].astype(float) @ R.T
t = np.array([tx, ty, 0.0]) - v.reshape(-1, 3).min(0)
rec["v"] = (v + t).astype("<f4")
rec["n"] = (rec["n"].astype(float) @ R.T).astype("<f4")
open(dst, "wb").write(raw[:84] + rec.tobytes())
print(json.dumps({"R": R.round(9).tolist(), "t": t.round(6).tolist()}))
