"""What the folded-position stop leaves of the load path: sections of the outer blade through the bite, against B3's.

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/sections.py F90 F95 F100

The short joint of B3 and of each stop variant is built (stubs of 30 and 40 mm) and the outer blade is cut by planes normal
to its span line, 0.5 mm apart, from inside the knuckle to the stub's end. Of every cut: area, and the section moduli for
bending in the rotor plane (lag: the bite takes the fibre furthest to the fold side) and out of it (flap). Reported:

- for cuts that pass outside the knuckle's cylinder (sections of a blade): how many the bite changes, and the smallest
  ratio variant / B3 at the same cut;
- for cuts through the knuckle only the ratio to B3 (a plane there cuts tongue and shoulder corner apart: no beam section);
- the load path into the knuckle: both blades' sections on a cylindrical shell just outside the wall radius, and what the
  bite and the facet remove.

Sections are geometry: no stress, no notch factor, no strength statement. Public ``sections.json`` holds ratios; where
along the span each minimum lies (millimetres from the pin) and how many cuts change (with the spacing: lengths of the
source-derived joint) are in the private record.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
from pyfoldable.prototype import cad, clevis  # noqa: E402

STUBS = (30.0, 40.0)
STEP = 0.5
RING = (0.2, 0.6)


def cuts(b3d, joint):
    """(v, area, lag modulus, flap modulus) of the outer blade's sections normal to the span line, in the hinge frame."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    local = joint["meta"]["location"].inverse() * b3d.Compound(clevis._w(joint["outer"]))
    Rw = joint["spec"].wall_radius_mm
    rows = []
    for v in np.arange(0.5 * Rw, STUBS[1] - 1.0, STEP):
        sec = local.intersect(b3d.Plane(origin=(0, float(v), 0), z_dir=(0, 1, 0)))
        faces = [] if sec is None else sec.faces()
        if not faces:
            continue
        p = GProp_GProps()
        BRepGProp.SurfaceProperties_s(b3d.Compound(faces).wrapped, p)
        M, c = p.MatrixOfInertia(), p.CentreOfMass()
        pts = np.array([[q.X, q.Z] for f in faces for e in f.edges() for q in (e.position_at(t) for t in np.linspace(0.0, 1.0, 30))])
        lag, flap = M.Value(3, 3), M.Value(1, 1)                 # second moments about the section's own centre: of u, of w
        rows.append((float(v), p.Mass(), lag / np.abs(pts[:, 0] - c.X()).max(), flap / np.abs(pts[:, 1] - c.Z()).max()))
    return np.array(rows)


def main(keys, base="B3"):
    b3d = cad._b3d()
    _, _, sector = clevis._local(b3d)
    built = {}
    for k in [base, *keys]:
        c = ref.context(k)
        built[k] = clevis.build(c["d"], c["spec"], stub_mm=STUBS)
    j0 = built[base]
    Rw, loc = j0["spec"].wall_radius_mm, j0["meta"]["location"]
    ring = clevis._w(sector(Rw + RING[0], Rw + RING[1], 0.0, 360.0, -60.0, 60.0)).Moved(loc.wrapped)
    shell = lambda body: clevis.volume(clevis._bool("&", body, ring)) / (RING[1] - RING[0])      # noqa: E731
    b = cuts(b3d, j0)
    public, private = {}, {"wall_radius_mm": Rw, base: {"cuts": b.tolist()}}
    for k in keys:
        j = built[k]
        a = cuts(b3d, j)
        n = min(len(a), len(b))
        if not np.allclose(a[:n, 0], b[:n, 0]):
            raise SystemExit(f"{k}: the cuts do not line up with {base}'s")
        ratio = a[:n, 1:] / b[:n, 1:]
        changed = np.abs(ratio - 1.0).max(axis=1) > 1e-4
        blade = a[:n, 0] >= Rw + STEP                              # cuts that pass outside the knuckle's cylinder: sections of a blade
        stop = j["meta"]["fold_stop"]
        names = ("area", "lag_modulus", "flap_modulus")
        hit = changed & blade
        least = lambda rows, sel: {nm: float(rows[sel][:, i].min()) if sel.any() else None for i, nm in enumerate(names)}      # noqa: E731
        public[k] = {"design": j["spec"].name, "stop_deg": j["spec"].fold_stop_deg,
                     "blade_cuts_outside_the_knuckle": {
                         "what": "plane cuts that lie wholly outside the knuckle's wall circle (from half a millimetre beyond the wall radius along the span)",
                         "any_changed": bool(hit.any()), "smallest_ratio_to_B3_at_the_same_cut": least(ratio, hit)},
                     "cuts_through_the_knuckle": {"any_changed": bool((changed & ~blade).any()), "smallest_ratio_to_B3_at_the_same_cut": least(ratio, changed & ~blade),
                                                  "note": "a plane through the knuckle cuts tongue and shoulder corner apart: not a beam's section; the "
                                                          "load path there is the shell section below"},
                     "removed_outer_mm3": stop["removed_outer_mm3"], "removed_inner_mm3": stop["removed_inner_mm3"],
                     "outer_shell_section_left": shell(j["outer"]) / shell(j0["outer"]), "inner_shell_section_left": shell(j["inner"]) / shell(j0["inner"]),
                     "bite_arc_deg": stop["bite_arc_deg"]}
        private[k] = {"removed_share_of_the_outer_blade_stub": stop["removed_outer_mm3"] / clevis.volume(j0["outer"]), "cuts": a.tolist(), "cut_spacing_mm": STEP, "cuts_changed": {"blade": int(hit.sum()), "knuckle": int((changed & ~blade).sum())},
                      "changed_from_mm_to_mm_from_pin": [float(a[:n, 0][changed].min()), float(a[:n, 0][changed].max())] if changed.any() else None,
                      "smallest_ratio_at_mm_from_pin": {nm: float(a[:n, 0][int(np.argmin(ratio[:, i]))]) for i, nm in enumerate(names)}, "fold_stop": stop}
        print(k, json.dumps({kk: vv for kk, vv in public[k].items() if kk != "design"}, default=float), flush=True)
    doc = {"schema": "pyfoldable.prototype.stop_sections/1", "physical_qualification": False, "base": j0["spec"].name, "bodies": f"short joint, stubs of {STUBS[0]:g} and {STUBS[1]:g} mm",
           "what": "plane cuts of the outer blade normal to its span line; lag: bending in the rotor plane, flap: out of it; moduli about each section's own centre",
           "shell_section": "on a cylindrical shell 0.2 to 0.6 mm outside the wall radius",
           "variants": public,
           "limits": ["geometry of nominal solids: no stress, no notch factor, no strength statement", "the couple across the pin and the contact pressures are not in a section",
                      "beam ratios are given for cuts outside the knuckle's cylinder only"]}
    (ref.HERE / "sections.json").write_text(json.dumps(doc, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")
    ref.PRIVATE.mkdir(parents=True, exist_ok=True)
    (ref.PRIVATE / "sections_private.json").write_text(json.dumps(private, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:] or ["F90", "F95", "F100"])
