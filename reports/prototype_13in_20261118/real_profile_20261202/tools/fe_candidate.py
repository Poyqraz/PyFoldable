"""Contact finite-element cases of a **candidate's own** specimen: its geometry, its loads, a named pin in every case.

Run with the Windows Python that has gmsh and PyMAPDL (as ``ct4_test_readiness_20261127/tools/fe_cases.py``, whose
model, mesher, contact definition, supports, load application and convergence rule are used unchanged):

    python fe_candidate.py <fe folder> <work folder> [all | label,label,... | list] [port=<n>] [nproc=4] [h=0.6,0.42,0.35]

The fe folder holds ``*_catal_hinge.step``, ``*_dil_hinge.step`` and ``fe_geometry.json`` written by ``specimen.py``:
the reference resultants in it are this candidate's at its own speed. Nothing of another specimen is read: no CT4
load step, allowable force or result enters here. Results go to ``fe_cases.json`` in the fe folder, one record per
run, failed runs included.

What the load tab can and cannot apply: a force vector at the tab hole on the span line. The pull is the pin force;
the seating moment is a tab force along the chord, toward the trailing edge for a joint that folds forward and toward
the leading edge for one that folds backward (``fold`` in ``fe_geometry.json``: the moment must press the tail on its
stop, not lift it off); the couple about the chord axis (flap) is a tab force along the
pin. One tab force has three components for five resultants: **the candidate's own force along the pin is not applied
separately** (added at the tab it would act with the tab's lever and multiply the couple; runs made before
2026-12-03 12:30 did that, and ``fe_summary.py`` reports the couple each run really applied). **A couple about the
span axis (torsion of the blade in its joint) cannot be applied by this tab and is not in these cases**; it is
recorded in ``fe_geometry.json`` and stays unresolved here.

Cases (the label says the load; the note and the record say the pin):
- ``pull`` / ``stop`` / ``combined``: the reference pin force, seating moment, and all applicable resultants together,
  with the metal pin at its nominal diameter;
- ``_fine`` / ``_finer``: the same on two finer contact-zone meshes (mesh study);
- ``_mu005`` / ``_mu04``: friction 0.05 and 0.4 against 0.2;
- ``_substeps3``: three times the load substeps; ``_ortho``: across-layer stiffness x 0.7 (exploratory);
- ``pla<d>_combined``: each printed pin of the set at its own diameter, PLA.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ct4_test_readiness_20261127" / "tools"))
import fe_cases as fc  # noqa: E402


def cases(geo: dict, levels=(fc.H_COARSE, fc.H_FINE, fc.H_FINER)) -> list:
    ref, L, dp = geo["reference_case"], geo["tab_lever_mm"], geo["pin_diameter_mm"]
    P, Ms, Mc, A = ref["pin_force_n"], ref["seating_moment_nmm"], ref["pin_couple_nmm"], ref["pin_axial_force_n"]
    if geo.get("fold") not in (1, -1):
        raise SystemExit("fe_geometry.json does not say which way the joint folds: the seating moment's direction is unknown")
    seat = geo["fold"] * Ms / L                      # a +u tab force seats a forward-folding joint and unseats a backward-folding one
    loads = {"pull": ((0.0, P, 0.0), f"pin force {P:.1f} N along the span"),
             "stop": ((seat, 0.0, 0.0), f"seating moment {Ms:.1f} N.mm about the pin, as a tab force along the chord"),
             # the force along the pin is NOT added at the tab: there it acts with the tab's lever and multiplies the couple
             "combined": ((seat, P, Mc / L), f"{P:.1f} N, {Ms:.1f} N.mm seating, {Mc:.1f} N.mm about the chord axis as a tab force of {Mc / L:.2f} N "
                          f"along the pin (the candidate's own force along the pin, {A:.2f} N, is not applied separately; moments by tab "
                          f"forces: {100.0 * Ms / L / P:.1f} % of the pull is added as shear at the pin)")}
    out = []

    def add(label, key, pin_note, **kw):
        force, note = loads[key]
        out.append({"label": label, "force": [float(v) for v in force], "note": f"{note}; {pin_note}",
                    **{"pin_d": dp, "pin_mat": "steel", "mu": fc.MU, "h": levels[0], "bc": "pilot", "material": "isotropic", "substeps": 1,
                       "nlgeom": True, **kw}})
    metal = f"metal pin Ø{dp:g} (nominal fit in Ø{geo['hole_diameter_mm']:g})"
    for key in ("pull", "stop", "combined"):
        add(key, key, metal)
        add(f"{key}_fine", key, metal + ", mesh check", h=levels[1])
    add("combined_finer", "combined", metal + ", mesh check, third level", h=levels[2])
    add("pull_finer", "pull", metal + ", mesh check, third level", h=levels[2])
    for key in ("pull", "combined"):
        add(f"{key}_mu005", key, metal + ", friction 0.05", mu=0.05)
        add(f"{key}_mu04", key, metal + ", friction 0.4", mu=0.4)
    add("combined_substeps3", "combined", metal + ", three times the load substeps", substeps=3)
    add("combined_ortho", "combined", metal + f", across-layer E and G x {fc.ORTHO_RATIO} (exploratory)", material="orthotropic")
    for dq in sorted(geo["printed_pin_diameters_mm"]):
        add(f"pla{round(100 * dq):d}_combined", "combined", f"printed PLA pin Ø{dq:g}", pin_d=dq, pin_mat="pla")
    return out


def main(fe, work=None, only="all", *opts):
    fe, work = Path(fe), Path(work or tempfile.gettempdir())
    work.mkdir(parents=True, exist_ok=True)
    opt = dict(o.split("=", 1) for o in opts)
    geo = json.loads((fe / "fe_geometry.json").read_text(encoding="utf-8"))
    levels = tuple(float(x) for x in opt["h"].split(",")) if "h" in opt else (fc.H_COARSE, fc.H_FINE, fc.H_FINER)
    todo = cases(geo, levels)
    if only == "list":
        print("\n".join(f"{c['label']:22s} F = {[round(v, 3) for v in c['force']]}  h {c['h']}  {c['note']}" for c in todo))
        return
    if only != "all":
        todo = [c for c in todo if c["label"] in only.split(",")]
    out, cache = fe / "fe_cases.json", {}
    for spec in todo:
        try:
            r = fc.run_case(fe, work, geo, spec, cache, int(opt.get("nproc", 4)), opt.get("switches", "-smp"), int(opt["port"]) if "port" in opt else None)
            e = r["equilibrium"]
            print(f"{spec['label']} | converged {r['converged']} | nodes {sum(r['mesh']['nodes'].values())} | residual F {e['residual_force_ratio']:.2e} "
                  f"M {e['residual_moment_ratio']:.2e} | tab u {r['tab']['along_load_mm']:.4f} mm | {r['seconds']} s", flush=True)
        except Exception as exc:                               # a failed solve is recorded, never replaced by a guess
            import re                                          # the solver's message without the machine's paths
            text = re.sub(r"[A-Za-z]:[\\/][^\s'\"]+", "<path>", f"{type(exc).__name__}: {exc}")
            r = {"label": spec["label"], "note": spec["note"], "converged": False, "spec": spec, "error": text[:1500]}
            print(spec["label"], "FAILED", r["error"][:400], flush=True)
        r["case_set"] = "candidate's own loads (fe_candidate.py); no load or result of another specimen"
        fc.store(out, geo, spec["label"], r)


if __name__ == "__main__":
    main(*sys.argv[1:])
