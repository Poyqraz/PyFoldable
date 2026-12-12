"""Parse Bambu Studio G-code into extruding segments.

segments(path) -> dict of numpy arrays (x0, y0, x1, y1, z, e, width, feat, obj, layer) plus
`features` (index -> name) and `header` (dict of the header comment lines).
Assumes relative extrusion (M83), which Bambu machine start G-code sets; asserted below.
"""
import math
import re

import numpy as np

_NUM = re.compile(r"([XYZEIJF])(-?\d*\.?\d+)")


def segments(path):
    feats, rows, header = [], [], {}
    x = y = 0.0
    z = 0.0
    feat = obj = -1
    layer = -1
    width = 0.0
    relative_e = False
    in_header = False
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line[0] == ";":
                s = line[2:].strip()
                if s.startswith("FEATURE: "):
                    name = s[9:]
                    if name not in feats:
                        feats.append(name)
                    feat = feats.index(name)
                elif s.startswith("Z_HEIGHT: "):
                    z = float(s[10:])
                elif s == "CHANGE_LAYER":
                    layer += 1
                elif s.startswith("LINE_WIDTH: "):
                    width = float(s[12:])
                elif s.startswith("start printing object, unique label id: "):
                    obj = int(s.rsplit(" ", 1)[1])
                elif s.startswith("stop printing object"):
                    obj = -1
                elif s == "HEADER_BLOCK_START":
                    in_header = True
                elif s == "HEADER_BLOCK_END":
                    in_header = False
                elif in_header and ":" in s:
                    k, v = s.split(":", 1)
                    header[k.strip()] = v.strip()
                continue
            code = line.split(";", 1)[0].strip()
            if not code:
                continue
            word = code.split(None, 1)[0]
            if word == "M83":
                relative_e = True
            elif word == "M82":
                relative_e = False
            if word not in ("G0", "G1", "G2", "G3"):
                continue
            p = {k: float(v) for k, v in _NUM.findall(code[len(word):])}
            nx, ny = p.get("X", x), p.get("Y", y)
            e = p.get("E", 0.0)
            if e > 0 and layer >= 0 and (nx != x or ny != y):
                assert relative_e, "absolute extrusion not supported"
                if word in ("G2", "G3"):
                    cx, cy = x + p.get("I", 0.0), y + p.get("J", 0.0)
                    a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                    if word == "G2" and a1 >= a0:
                        a1 -= 2 * math.pi
                    if word == "G3" and a1 <= a0:
                        a1 += 2 * math.pi
                    r = math.hypot(x - cx, y - cy)
                    n = max(2, int(abs(a1 - a0) * r / 0.2) + 1)
                    px, py = x, y
                    for i in range(1, n + 1):
                        a = a0 + (a1 - a0) * i / n
                        qx, qy = (nx, ny) if i == n else (cx + r * math.cos(a), cy + r * math.sin(a))
                        rows.append((px, py, qx, qy, z, e / n, width, feat, obj, layer))
                        px, py = qx, qy
                else:
                    rows.append((x, y, nx, ny, z, e, width, feat, obj, layer))
            x, y = nx, ny
    a = np.array(rows, dtype=float)
    keys = ("x0", "y0", "x1", "y1", "z", "e", "width", "feat", "obj", "layer")
    out = {k: a[:, i] for i, k in enumerate(keys)}
    for k in ("feat", "obj", "layer"):
        out[k] = out[k].astype(int)
    out["features"] = feats
    out["header"] = header
    return out


if __name__ == "__main__":  # self-check: one straight move and one quarter arc of radius 10
    import os
    import tempfile

    g = "M83\n; CHANGE_LAYER\n; Z_HEIGHT: 0.2\n; FEATURE: Outer wall\nG1 X0 Y0\nG1 X10 Y0 E1\nG3 X0 Y10 I-10 J0 E2\n"
    with tempfile.NamedTemporaryFile("w", suffix=".gcode", delete=False) as t:
        t.write(g)
    s = segments(t.name)
    os.unlink(t.name)
    length = np.hypot(s["x1"] - s["x0"], s["y1"] - s["y0"]).sum()
    assert abs(length - (10 + 5 * math.pi)) < 0.01, length
    assert abs(s["e"].sum() - 3) < 1e-9
    print("gcode_parse self-check ok")
