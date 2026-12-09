"""What the contact-model-3 runs of one specimen say: loads checked, reactions shared, pin sections, mesh studies.

    ./venv/bin/python reports/prototype_13in_20261118/rotor_loads_20261203/tools/summary.py <name> [fe folder name] [--out=<record folder>] [--strict]

Reads ``fe_rotor.json`` and ``rotor_case.json`` of the specimen (private for a source-derived blade, public for the
template control) and writes ``candidates/<name>[__<variant>]/fe_summary.json`` in this record, or under ``--out``:
rounded values, no station data. A run is counted only if ``rotor_fe.usable`` accepts it: model 3, this load case,
every load step converged, the complete set of load, support and free-body checks judged again from the stored
numbers, and the run's physical case (hardware, load point, solids, coupling) the one the current files give.
``--strict`` counts only runs that stored their physical-case identity; without it an earlier run is compared by the
fields it recorded and listed as such. Every other run stays listed with the reason. Utilisation is given for the criteria that have a declared exploratory
allowable, with and without the safety factor; nothing else is called assessed. Physical qualification is false.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
import importlib.util  # noqa: E402

from pyfoldable.prototype import clevis_kit, rotor_fe as rfe  # noqa: E402

_spec = importlib.util.spec_from_file_location("fe_rotor_tool", Path(__file__).resolve().parent / "fe_rotor.py")
fe_tool = importlib.util.module_from_spec(_spec)      # for case_of: the CURRENT load case of a run's spec (no mesher or solver is imported)
_spec.loader.exec_module(fe_tool)

SAFETY_FACTOR = 2.0
PROBE_QUANTITIES = ("s_in_plane_max", "s_across_layers_max", "s1_max", "tau_interlayer_max")     # peaks: the stored percentiles of the first runs
#                                                                                                     counted mid-side nodes, which read zero


def folder(name: str, sub: str | None) -> Path:
    for base in (REPO / "outputs/private/source/candidates", REPO / "reports/prototype_13in_20261118/real_profile_20261202/candidates"):
        fe = base / name / (sub or f"fe_{name.lower()}")
        if any(fe.glob("fe_rotor*.json")):
            return fe
    raise SystemExit(f"no fe_rotor.json for {name} {sub or ''}")


def scrub(text):
    """A solver message without the machine's paths (they name a local user)."""
    import re
    return re.sub(r"(?<![A-Za-z])[A-Za-z]:[\\/][^\s'\"]+", "<path>", text or "")


def clean(x):
    return scrub(x) if isinstance(x, str) else [clean(v) for v in x] if isinstance(x, list) else {k: clean(v) for k, v in x.items()} if isinstance(x, dict) else x


def first(v):
    return None if v is None else v[0]


def row(r: dict, case: dict | None, allow: dict, physical: dict | None = None, mesh: dict | None = None, strict: bool = False) -> dict:
    """``case``, ``physical``: the load case and the physical case the run's spec means NOW (from the current case file and
    solids); a run made for another one is not counted."""
    out = {"label": r["label"], "note": r.get("note"), "purpose": r.get("purpose"), "case_sha256": r.get("case_sha256"),
           "wrench": (r.get("case") or {}).get("wrench"), "load_point": (r.get("case") or {}).get("load_point"),
           "converged": bool(r.get("converged")), "error": (r.get("error") or None) and scrub(r["error"])[:420]}
    use = rfe.usable(r, case, physical, strict) if case else {"usable": False, "reasons": ["the run's case cannot be rebuilt from the current case file"]}
    use["reasons"] = [scrub(x) for x in use["reasons"]]
    out.update(usable=use["usable"], reasons=use["reasons"], retention=rfe.retention_class(r), identity=use.get("identity"),
               # what a mesh study compares levels by: the stored identities, or for an earlier run the ones its spec gives now
               physical_sha256=r.get("physical_sha256") or (physical and "recorded-fields:" + physical["sha256"]),
               mesh_sha256=r.get("mesh_sha256") or (mesh and "recorded-fields:" + mesh["sha256"]), model_revision=r.get("model_revision"),
               solver_options=json.dumps({k: (r.get("spec") or {}).get(k) for k in fe_tool.SOLVER_OPTIONS if (r.get("spec") or {}).get(k)}, sort_keys=True))
    if not r.get("stress"):
        return out
    s, e = r["spec"], r["equilibrium"]
    pair = (allow["in_plane_mpa"], allow["interlayer_mpa"])
    # Every structural zone of the printed bodies counts (rotor_fe.demands, 2026-12-05). The earlier aggregation read a fixed zone list
    # that left out the neighbourhood of the tongue's hole and the whole-body zones; its figure is kept beside the new one, as that.
    cov = rfe.demands(r)
    dem = cov.get("criteria") or {}
    if use["usable"] and not cov["assessed"]:
        use = {"usable": False, "reasons": ["tensile demand not assessed: " + cov["why"]]}
        out.update(usable=False, reasons=use["reasons"])
    util = rfe.utilisation(dem, allow, SAFETY_FACTOR) if dem else None
    old = clevis_kit.fe_demands({**r, "pin": {"material": "steel"}}, pair) or {}
    if util and old.get("governing"):
        g = old["governing"]
        util["earlier_zone_list"] = {"utilisation_with_safety_factor": SAFETY_FACTOR * g["ratio_to_allowable"], "criterion": g["criterion"], "zone": g["zone"],
                                     "mpa": g["mpa"], "note": "the figure the records up to 2026-12-04 published: it left out tongue_hole and the "
                                                              "whole-body zones. Kept for comparison; it is not the governing value"}
    if util:
        util["coverage"] = {"excluded": cov["excluded"], "empty_zones": cov["empty_zones"], "what": cov["coverage"]}
    c = r["contacts"]
    sec = r["pin"]["sections"]
    worst = max(sec["sections"], key=lambda x: x["stress_mpa"]["tension_max"])
    pin = {"material": s["pin_mat"], "diameter_mm": s["pin_d"], "sections": sec["sections"], "free_body_residual_n": sec["free_body_residual_n"],
           "regions": {k: {q: first(v.get(q)) for q in ("s_across_layers_max", "s1", "seqv", "tau_interlayer_max")} for k, v in r["pin"]["regions"].items()
                       if isinstance(v, dict)},
           "nominal_section_tension_mpa": worst["stress_mpa"]["tension_max"], "nominal_section_shear_mpa": max(x["stress_mpa"]["shear_max"] for x in sec["sections"])}
    if s["pin_mat"] == "pla":
        # an upright printed pin: tension along its axis pulls across its layers. Section values only; junction peaks stay unresolved
        pin["printed_pin_section"] = {"across_layer_tension_mpa": worst["stress_mpa"]["tension_max"], "allowable_mpa": allow["interlayer_mpa"],
                                      "ratio_to_allowable": worst["stress_mpa"]["tension_max"] / allow["interlayer_mpa"],
                                      "utilisation_with_safety_factor": SAFETY_FACTOR * worst["stress_mpa"]["tension_max"] / allow["interlayer_mpa"],
                                      "status": "nominal section value from the contact forces; the head and retainer junctions and the contact edges are "
                                                "not resolved, and shear on the layers has no declared allowable: not a verdict on the pin"}
    out.update(
        mesh={"h_contact_mm": r["mesh"]["h_contact_mm"], "refine": r["mesh"]["refine"], "nodes": sum(r["mesh"]["nodes"].values())},
        pin=pin, friction=r["friction"], material_model=r["material_model"],
        checks={k: {"ok": v["ok"], "failed": v["failed"], "error": v["error"], "limit": v["limit"], "when": v["when"],
                    "second_point_error": v["second_point"]["error"]} for k, v in r["checks"].items()},
        load_travel=r.get("load_travel"),
        supports={"spring_force_ratio": e["spring_force_ratio"], "spring_moment_ratio": e["spring_moment_ratio"],
                  "step1_hold_share_of_load": r["springs"]["step1_hold_share_of_load"]},
        sharing={k: {"force_n": v["force_on_contact_side_n"], "pressure_max_mpa": v["pressure_max_mpa"], "closed_area_mm2": v["closed_area_mm2"],
                     "penetration_max_mm": v["penetration_max_mm"], "closed_elements": v["status_elements"]["sticking"] + v["status_elements"]["sliding"],
                     "contact_elements": v["contact_elements"], "status_elements": v["status_elements"], "elements_with_pressure": v.get("elements_with_pressure"),
                     "area_any_pressure_mm2": v.get("area_any_pressure_mm2"), "contact_edge_mean_mm": v.get("contact_edge_mean_mm"),
                     "by_node": v.get("by_node"), "pressure_centroid_mm": v.get("pressure_centroid_mm")}
                 for k, v in c.items()},
        seats=(r.get("retention") or {}).get("seats"), hardware=(r.get("retention") or {}).get("hardware"),
        zones={k: {"in_plane_mpa": first(v.get("s_in_plane_max")), "across_layers_mpa": first(v.get("s_across_layers_max")),
                   "at_in_plane_mm": (v.get("s_in_plane_max") or [None])[1:], "at_across_mm": (v.get("s_across_layers_max") or [None])[1:]}
               for k, v in r["stress"].items() if v},
        mesh_counts={"nodes": r["mesh"]["nodes"], "elements": r["mesh"]["elements"], "contact_elements": r["mesh"].get("contact_elements")},
        solver={"converged_by_load_step": r.get("solver_converged"), "equilibrium_iterations": r.get("equilibrium_iterations"), "seconds": r.get("seconds")},
        axial_path=r["axial_path"], strain_energy_nmm=r.get("strain_energy_nmm"),
        tongue_rotation_deg=r["tongue_rigid_fit"]["rotation_deg"], load_region_displacement_mm=r["load_region"]["mean_displacement_mm"],
        demand={k: {"mpa": v["mpa"], "zone": v["zone"], "at_mm": v["at_mm"], "contact_zone": v.get("contact_zone")} for k, v in dem.items()},
        utilisation=util,
        coupling_region_peak_in_plane_mpa=first((r["stress"].get("tongue_coupling_region") or {}).get("s_in_plane_max")),
        probes={k: {q: (first(v[q]) if isinstance(v.get(q), list) else v.get(q)) for q in PROBE_QUANTITIES + ("nodes", "elements", "elements_across_thickness",
                                                                                                            "elements_per_radius", "elements_around_hole",
                                                                                                            "quality_min", "quality_mean")}
                | {"edge_mean_mm": (v.get("edge_mm") or {}).get("mean"), "at_of_in_plane_max_mm": (v.get("s_in_plane_max") or [None])[1:],
                   "path": v.get("path")} for k, v in (r.get("probes") or {}).items() if v.get("nodes")})
    return out


def study(rows: dict, labels: list, quantity) -> dict:
    """One fixed-region quantity over mesh levels (in order); a level that is not usable ends the series there."""
    vals, sizes = [], []
    for lab in labels:
        r = rows.get(lab)
        v = quantity(r) if r and r.get("usable") else None
        vals.append(None if v is None else v[0])
        sizes.append(None if v is None else v[1])
    # one physical case over all levels and a different mesh at each, or no study
    return {"levels": labels, **rfe.mesh_verdict(vals, sizes, cases=[(rows.get(lab) or {}).get("physical_sha256") for lab in labels],
                                                 meshes=[(rows.get(lab) or {}).get("mesh_sha256") for lab in labels],
                                                 solvers=[(rows.get(lab) or {}).get("solver_options") for lab in labels])}


PAIRS = ("pin_tongue", "pin_cheek_pos", "pin_cheek_neg", "retain_head", "retain_clip", "stop")
# label endings, longest first: beam-spider coupling (_x), then solver settings: contact stiffness updated at every iteration (k),
# unsymmetric Newton matrix (u). A mesh series is made of one ending only, so its levels share coupling and solver settings
_WORDS = {"x": "beam-spider coupling", "k": "contact stiffness updated every iteration", "u": "unsymmetric Newton matrix",
          "p": "hold of load steps 1 and 2 at the coupled patch"}
SERIES = ("_xkup", "_xkp", "_xup", "_xku", "_xp", "_xk", "_xu", "_ku", "_x", "_k", "_u", "")
SERIES_TEXT = {s: (" (" + ", ".join(_WORDS[c] for c in s[1:]) + ")" if s else "") for s in SERIES}


def main(argv):
    opt = {a[2:].split("=", 1)[0]: (a[2:].split("=", 1) + [True])[1] for a in argv if a.startswith("--")}
    argv = [a for a in argv if not a.startswith("--")]
    name, sub = argv[0], (argv[1] if len(argv) > 1 else None)
    strict = bool(opt.get("strict"))
    fe = folder(name, sub)
    first, *others = sorted(fe.glob("fe_rotor*.json"), key=lambda f: (f.name != "fe_rotor.json", f.name))
    doc = json.loads(first.read_text(encoding="utf-8"))
    for extra in others:                                 # a second solver lane writes its own run file: one record of one specimen
        more = json.loads(extra.read_text(encoding="utf-8"))
        twice = sorted(set(more["runs"]) & set(doc["runs"]))
        if more.get("kind") != doc.get("kind") or more["geometry"] != doc["geometry"] or twice:
            raise SystemExit(f"{extra.name}: not a run file of this specimen, or it repeats labels {twice}")
        doc["runs"].update(more["runs"])
        doc["superseded"] = doc.get("superseded", []) + more.get("superseded", [])
    if REPO / "reports" in fe.parents and not others:  # the control's run file is public: solver messages lose the machine's paths (idempotent)
        doc = clean(doc)
        (fe / "fe_rotor.json").write_text(json.dumps(doc, ensure_ascii=False) + "\n", encoding="utf-8")
    rc = json.loads((fe / "rotor_case.json").read_text(encoding="utf-8"))
    allow = doc["materials"]["exploratory_allowables"]
    def current(r):
        try:
            return fe_tool.case_of(doc["geometry"], rc, r["spec"])
        except (KeyError, ValueError):
            return None
    steps = fe_tool.step_hashes(fe, doc["geometry"])

    def physical(r):
        try:
            return fe_tool.physical_of(doc["geometry"], rc, r["spec"], steps)
        except (KeyError, ValueError, TypeError):
            return None
    rows = {}
    for k, r in doc["runs"].items():
        ph = physical(r)
        rows[k] = row(r, current(r), allow, ph, ph and fe_tool.mesh_of(ph, r["spec"], rc), strict)
    studies = {}
    def series_of(k):                                    # which coupling and solver setting a label belongs to
        return next(x for x in SERIES if k.endswith(x))
    for group, names, sfx in [(g, nm, x) for g, nm in (rc.get("refine_groups") or {}).items() for x in SERIES[::-1]]:
        # the base mesh, then the local sizes on this group's probes (largest first); one series per coupling and solver setting
        def local(k, sfx=sfx):
            return int((k[:-len(sfx)] if sfx else k).rsplit("_", 1)[1])
        levels = ["rotor" + sfx] + sorted((k for k in rows if k.startswith(f"rotor_{group}_") and series_of(k) == sfx), key=lambda k: -local(k))
        group = group + SERIES_TEXT[sfx]
        # a series starts at its coarsest solved level: a base run that did not solve is left out and named, a level BETWEEN solved
        # ones is never passed over (study() ends the series there)
        dropped = []
        while levels and not (rows.get(levels[0]) or {}).get("usable"):
            dropped.append(levels.pop(0))
        if len(levels) < 2:
            continue
        if dropped:
            group = group + f" (starting at {levels[0]}: {', '.join(dropped)} not counted)"

        def size(r, names=names):               # the mean element edge found in the probe region (the local size asked for is in the label)
            return r["probes"][names[0]]["edge_mean_mm"]
        for p_ in names:
            for q in ("s_in_plane_max", "s_across_layers_max", "tau_interlayer_max"):
                studies[f"{group}: {p_}.{q}"] = study(rows, levels, lambda r, p_=p_, q=q: None if p_ not in r.get("probes", {}) or r["probes"][p_].get(q) is None
                                                      else (r["probes"][p_][q], size(r)))
        studies[f"{group}: bodies.governing_ratio"] = study(rows, levels, lambda r: None if not r.get("utilisation") else
                                                            (r["utilisation"]["governing"]["ratio_to_allowable"], size(r)))
        studies[f"{group}: stop.force_n"] = study(rows, levels, lambda r: None if "stop" not in r.get("sharing", {}) else
                                                  (sum(x * x for x in r["sharing"]["stop"]["force_n"]) ** 0.5, size(r)))
        studies[f"{group}: strain_energy_nmm"] = study(rows, levels, lambda r: None if r.get("strain_energy_nmm") is None else (r["strain_energy_nmm"], size(r)))
        if group.startswith("contact"):                  # the contacts themselves and what they load, each its own verdict
            def pair_q(pair, get, own=True):
                # A contact's pressure and area are judged against the size of its OWN contact faces: a pair whose contact side was not
                # refined is not a level, and a run that does not record that size gives no level (no other size stands in for it).
                # Its force is a resultant: like the stop force above it is judged against the size of the refined region.
                def q(r):
                    c = r.get("sharing", {}).get(pair)
                    h = None if c is None else c.get("contact_edge_mean_mm") if own else size(r)
                    return None if c is None or get(c) is None or h is None else (get(c), h)
                return q
            for pair in PAIRS:
                studies[f"{group}: {pair}.pressure_max_mpa (element average)"] = study(rows, levels, pair_q(pair, lambda s: s["pressure_max_mpa"]))
                studies[f"{group}: {pair}.pressure_max_mpa (nodal)"] = study(rows, levels, pair_q(pair, lambda s: (s.get("by_node") or {}).get("pressure_max_mpa")))
                studies[f"{group}: {pair}.area_mm2 (nodal)"] = study(rows, levels, pair_q(pair, lambda s: (s.get("by_node") or {}).get("area_mm2")))
                studies[f"{group}: {pair}.force_n"] = study(rows, levels, pair_q(pair, lambda s: sum(x * x for x in s["force_n"]) ** 0.5, own=False))
            for zone in ("cheek_hole_neg", "cheek_hole_pos", "tongue_hole"):
                for q in ("in_plane_mpa", "across_layers_mpa"):
                    studies[f"{group}: zone {zone}.{q}"] = study(rows, levels, lambda r, zone=zone, q=q: None if (r.get("zones") or {}).get(zone, {}).get(q) is None
                                                                 else (r["zones"][zone][q], size(r)))
            studies[f"{group}: tongue.tilt_about_chord_deg"] = study(rows, levels, lambda r: None if not r.get("tongue_rotation_deg") else (r["tongue_rotation_deg"][0], size(r)))
            studies[f"{group}: pin.section_tension_mpa"] = study(rows, levels, lambda r: None if not r.get("pin") else (r["pin"]["nominal_section_tension_mpa"], size(r)))
    base = rows.get("rotor")

    def versus(label):
        r = rows.get(label)
        if not (base and base.get("usable") and r and r.get("usable")):
            return None
        g0, g1 = base["utilisation"]["governing"], r["utilisation"]["governing"]
        return {"governing": [g0["utilisation_with_safety_factor"], g1["utilisation_with_safety_factor"]], "zones": [g0["zone"], g1["zone"]],
                "stop_force_n": [sum(x * x for x in t["sharing"]["stop"]["force_n"]) ** 0.5 if "stop" in t["sharing"] else 0.0 for t in (base, r)],
                "pin_axial_n": [max(abs(x["axial_n"]) for x in t["pin"]["sections"]) for t in (base, r)],
                "probe_in_plane_max_mpa": {p: [t["probes"].get(p, {}).get("s_in_plane_max") for t in (base, r)] for p in base["probes"]}}
    out = {"kind": "pyfoldable.prototype.contact_summary/3", "model": rfe.MODEL_KIND, "physical_qualification": False, "candidate": name, "variant": sub,
           "joint_sha256": doc["geometry"]["kit_sha256"], "specimen_sha256": doc["geometry"]["specimen_sha256"], "fold": rc["fold"],
           "frame": rc["frame"], "origin": rc["origin"], "safety_factor": SAFETY_FACTOR, "exploratory_allowables": allow,
           "tolerance": rfe.TOLERANCE, "mesh_criterion": rfe.MESH_CRITERION,
           "load_points": {k: {"rpm": v["rpm"], "wrench": v["wrench"]["components"], "parts": v["wrench"]["parts"], "seating_moment_nmm": v["seating_moment_nmm"],
                               "hand_free_body": v["hand_free_body"], "earlier_single_tab": {"wrench": v["earlier_single_tab"]["wrench"],
                                                                                           "fails_on": v["earlier_single_tab"]["against_external"]["failed"]}}
                           for k, v in rc["load_points"].items()},
           "reference_point": rc["reference_point"], "retention": rc["retention"], "retained_material": rc["retained_material"],
           "probes": [{k: p[k] for k in ("name", "body", "at_mm", "radius_mm", "what") if k in p} for p in rc.get("probes", [])],
           "contract": {"strict": strict, "required_checks": list(rfe.REQUIRED_CHECKS) + ["contact_force_sign"], "support_share": rfe.SUPPORT_SHARE,
                        "free_body_limit": rfe.FREE_BODY_LIMIT, "level_ratio": rfe.LEVEL_RATIO, "model_revision_now": rfe.MODEL_REVISION,
                        "solids_sha256": steps,
                        "identity": "a run is tied to its physical case (hardware, axial travel, load point and coupling, friction, stiffness model, "
                                    "solids, clamp) by a stored hash, or, for a run made before these were stored, by the fields it recorded"},
           "runs": list(rows.values()), "counted": [k for k, r in rows.items() if r["usable"]], "not_counted": {k: r["reasons"] for k, r in rows.items() if not r["usable"]},
           "identity_of_counted": {k: r["identity"] for k, r in rows.items() if r["usable"]},
           "mesh_studies": {"levels_are": "the base mesh and local sizes on the probe regions, contact-zone size unchanged", **studies},
           "against_base": {k: versus(k) for k in rows if k != "rotor" and not k.startswith("rotor_root")},
           "not_assessed": ["compression across the layers and shear on the layer plane (no declared allowable)", "creep, fatigue, temperature",
                            "measured material values", "the clip's seat in its groove", "the couple of the retained stub's own body load along the stub"]}
    target = (REPO / opt["out"] if opt.get("out") else HERE / "candidates") / (name + (f"__{sub}" if sub else ""))
    target.mkdir(parents=True, exist_ok=True)
    out = rfe_round(out)
    if REPO / "reports" not in fe.parents:               # a source-derived specimen: the full summary stays beside its private run files
        (fe / "fe_summary_full.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
        out = public(out)
    (target / "fe_summary.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float) + "\n", encoding="utf-8")
    for k, r in rows.items():
        if r["usable"]:
            g = r["utilisation"]["governing"]
            print(f"{k:28s} util(SF) {g['utilisation_with_safety_factor']:.3f} {g['criterion']} at {g['zone']} | stop "
                  f"{(sum(x * x for x in r['sharing']['stop']['force_n']) ** 0.5 if 'stop' in r['sharing'] else 0):.2f} N | pin tension "
                  f"{r['pin']['nominal_section_tension_mpa']:.2f} MPa | probes " + ", ".join(f"{p} {v['s_in_plane_max']:.1f} (edge {v['edge_mean_mm']:.2f})"
                                                                                           for p, v in r["probes"].items()))
        else:
            print(f"{k:28s} NOT COUNTED: {'; '.join(r['reasons'])[:200]}")
    for k, v in studies.items():
        if v["verdict"] != "insufficient levels":
            print("mesh", k, [None if x is None else round(x, 3) for x in v["values"]], v["verdict"], v["why"])


def public(out: dict) -> dict:
    """The committed summary of a source-derived specimen, in place: probe names, bodies, stresses and verdicts, no place in the joint.

    A tail-root probe sits on the tab circle and its path runs across the tail root; a peak at that corner, at the stop wall or a
    contact's pressure centroid lies on the tab, lap or wall circle. Those places, the radius a probe's text quotes and the path's
    length are chord-scaled joint lengths (tab radius, root width, contact radius): each gives the source blade's chord at the
    hinge back. The path is kept as a fraction of its sampled length. The template control's summary is first-party and is not
    passed through here."""
    import re

    def drop(x):
        if isinstance(x, dict):
            for k in [k for k in x if k in POSITIONS]:
                del x[k]
            for v in x.values():
                drop(v)
        elif isinstance(x, list):
            for v in x:
                drop(v)
    out["probes"] = [{"name": p["name"], "body": p.get("body"), "what": re.sub(r" \(radius [\d.]+ mm\)", "", p.get("what") or "")} for p in out["probes"]]
    drop(out)
    for r in out["runs"]:
        for p in (r.get("probes") or {}).values():
            path = p.get("path") or {}
            if path.get("s_mm"):
                length = max(path["s_mm"]) or 1.0
                path["s_over_length"] = [round(s / length, 4) + 0.0 for s in path.pop("s_mm")]
    out["withheld"] = {"keys": ["probes[].radius_mm", "the tab radius quoted in probes[].what", "runs[].probes.*.path.s_mm (kept as s_over_length)"]
                               + [f"{k} (at any depth)" for k in POSITIONS],
                       "reason": "places in the hinge frame (a probe on the tab circle, a peak at a corner or wall, a contact's pressure centroid) and the "
                                 "length of the path across the tail root are chord-scaled joint lengths: they give the source blade's chord at the hinge back",
                       "full_record": "fe_summary_full.json beside the private run files (not committed)"}
    return out


POSITIONS = ("at_mm", "at_in_plane_mm", "at_across_mm", "at_of_in_plane_max_mm", "pressure_centroid_mm")


def rfe_round(v, n=5):
    if isinstance(v, float):
        return float(f"{v:.{n}g}")
    if isinstance(v, dict):
        return {k: rfe_round(x, n) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [rfe_round(x, n) for x in v]
    return v


if __name__ == "__main__":
    main(sys.argv[1:])
