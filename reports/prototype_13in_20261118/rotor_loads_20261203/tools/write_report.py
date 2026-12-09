"""README.md and figures of this record, from ``candidates/*/fe_summary.json``, the private run files (paths only for the
stress-path figures) and the play records of ``real_profile_20261202``.

    ./venv/bin/python reports/prototype_13in_20261118/rotor_loads_20261203/tools/write_report.py [--figures]

Every number is read from a summary; the authored texts are ``INTRO.md`` and ``DECISION.md`` beside this record. A run
that is not counted is listed with its reason. Physical qualification is false.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
RP = HERE.parent / "real_profile_20261202"
ORDER = ("SB-h231-p8-t20-c18-fwd55-r73", "SB-h231-p8-t20-c18-fwd55-r73-rf2", "SB-h231-p8-t20-c18-fwd55-r73-rf4", "SB-h231-p6-t20-c18-back40-r73",
         "B-h231-interface")
ROLE = {ORDER[0]: "forward Ø8, sharp tail root (as built)", ORDER[1]: "forward Ø8, 2 mm tail-root fillet", ORDER[2]: "forward Ø8, 4 mm tail-root fillet",
        ORDER[3]: "backward Ø6 (comparator), sharp tail root", ORDER[4]: "NACA2412 template control, sharp tail root"}
out = []
w = out.append


def f(x, n=2):
    return "n/a" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:.{n}f}"


def table(head, rows):
    w("| " + " | ".join(head) + " |")
    w("|" + "---|" * len(head))
    for r in rows:
        w("| " + " | ".join(str(c) for c in r) + " |")
    w("")


def norm(v):
    return math.sqrt(sum(x * x for x in v))


S = {n: json.loads((HERE / "candidates" / n / "fe_summary.json").read_text(encoding="utf-8")) for n in ORDER if (HERE / "candidates" / n / "fe_summary.json").exists()}
runs = {n: {r["label"]: r for r in s["runs"]} for n, s in S.items()}
w((HERE / "INTRO.md").read_text(encoding="utf-8").strip() if (HERE / "INTRO.md").exists() else "# Rotor loads, pin retention, stop root and played motion")
w("")

w("## 2. Load cases: the outer blade's external loads as six components")
w("")
w("`tools/load_case.py`, `pyfoldable/prototype/rotor_fe.py` (`external_wrench`). Hinge frame: x chord toward the trailing edge, y span outboard,")
w("z pin axis; origin at the pin point on the tongue mid-plane; N and N·mm. Centrifugal field of the solid's own mass plus the complete")
w("aerodynamic resultant of the outer blade, **not** a pin or stop reaction. The hand balance (rigid, frictionless pin, stop reaction at its")
w("lever) is shown beside it for comparison only; it is not applied to any model.")
w("")
rows = []
for n, s in S.items():
    for name, p in s["load_points"].items():
        wr, tab = p["wrench"], p["earlier_single_tab"]
        rows.append([f"`{n}`" + (" **(reference)**" if name == s["reference_point"] else ""), name, f(p["rpm"], 0), ", ".join(f(x, 2) for x in wr[:3]),
                     ", ".join(f(x, 1) for x in wr[3:]), f(p["seating_moment_nmm"], 1), ", ".join(f(x, 2) for x in p["hand_free_body"]["stop_reaction_on_blade"]),
                     ", ".join(f(x, 2) for x in tab["wrench"][:3]) + " / " + ", ".join(f(x, 1) for x in tab["wrench"][3:]), ", ".join(tab["fails_on"]) or "none"])
table(["Specimen", "Load point", "rpm", "External force Fx, Fy, Fz [N]", "External moment Mx, My, Mz [N·mm]", "Seating moment [N·mm]",
       "Hand stop reaction on the blade [N]", "Earlier single-tab loading: force / moment about the origin", "Components where the single tab differs"], rows)
w("The single-tab loading of the second contact model carried the pin-reaction magnitude as a span pull and realised the seating moment and the")
w("chord couple by tab forces. It therefore put the stop's share of the load on the tab as shear (Fx), a couple-sized force where the blade's own")
w("force along the pin belongs (Fz), and no couple about the span axis (My). A reaction and an applied load are not interchangeable: the blade's")
w("external force along the pin is the opposite of the pin's reaction on it. That loading is kept under the purpose `fixture` (`fixture_tab`).")
w("")

w("## 3. Contact model 3")
w("")
w("`tools/fe_rotor.py` (docstring: full description). In short:")
w("")
w("- **Load.** The wrench acts on a load node at the outer blade's centre of mass, as a force and the remaining free couple. That node sits on a")
w("  stiff arm (BEAM188, steel, Ø10) from the pilot of a force-distributing coupling (RBE3) over 60 nodes at the outer end of the blade stub. A")
w("  linear coupling alone lets a dead load travel with the coupled nodes; on the arm it travels with the centre of mass, as a rigid outer blade's")
w("  load would. The whole outer blade's resultant is applied there and the specimen carries no body load: the stub's own centrifugal load is")
w("  neither counted twice nor left out, but it crosses the stub's section instead of arising along it.")
w("- **Three load steps.** In-plane part (Fx, Fy, Mz) with hold nodes fixed; the rest (Fz, Mx, My) added; hold reactions ramped to zero.")
w("- **Pin.** No node is held. Head under the −z cheek, retainer ring beyond the +z cheek, the kit hardware's axial play shared a third under")
w("  the head and two thirds under the retainer, contact on the cheeks' spot faces. For a metal pin this is a provisional configuration.")
t0 = next(iter(S.values()))
w(f"- **Checks, declared before the runs.** Intended against applied load, read back from the model before the solve: {t0['tolerance']['relative']:.0%} of the")
w(f"  force and of the moment about the origin per component (absolute floors {t0['tolerance']['abs_force_n']} N, {t0['tolerance']['abs_moment_nmm']} N·mm), about the origin and about a")
w("  second point. Applied against reacted after the solve: 2 % (the solver stops at a residual of 0.5 % of the force). Weak springs and")
w("  released hold nodes: at most 2 % of the load, summed node by node. Tongue and pin balance as free bodies under the contact sums (this fixes")
w("  the sign of those sums). A run that fails any of these is not counted.")
w(f"- **Mesh criterion, declared before the studies.** {t0['mesh_criterion']['rule']}")
w("- **Study mesh.** Contact-zone element size 0.9 mm (0.6 mm in the second model; 0.6 mm runs where they solved: `rotor_h06`, `rotor_h06_x`).")
w("  The mesh studies vary a local size on a fixed probe region and leave the contact-zone size alone.")
w("")

w("## 4. Runs")
w("")
for n, s in S.items():
    w(f"### `{n}`: {ROLE[n]}")
    w("")
    rows = []
    for r in s["runs"]:
        if not r["usable"] and not (r.get("utilisation") or {}).get("governing"):
            rows.append([r["label"], r.get("purpose") or "", "", "**not counted**: " + "; ".join(r["reasons"])[:150], "", "", "", "", "", ""])
            continue
        g, sh = r["utilisation"]["governing"], r["sharing"]
        if not r["usable"]:                          # solved, but a load check failed: its numbers are shown and marked, never counted
            r = {**r, "label": r["label"] + " (**not counted**: " + "; ".join(r["reasons"])[:90] + ")"}
        chk = max(max(abs(x) for x in c["error"][3:]) if c["error"] else 0.0 for c in r["checks"].values())
        rows.append([r["label"], r["purpose"], r["mesh"]["nodes"], f"{g['criterion'].replace('_', ' ')} at {g['zone'].replace('_', ' ')}",
                     f"{f(g['mpa'], 1)} / {g['allowable_mpa']:g}", f(g["ratio_to_allowable"], 2), f(g["utilisation_with_safety_factor"], 2),
                     f(norm(sh["stop"]["force_n"]), 2) if "stop" in sh else "0", f(r["tongue_rotation_deg"][0], 2),
                     f(chk, 1) + " / " + f(r["supports"]["spring_moment_ratio"] * 100, 1) + " %"])
    table(["Run", "Purpose", "Nodes", "Governing criterion of the printed bodies", "Stress / exploratory allowable [MPa]", "Ratio to allowable",
           f"Utilisation with safety factor {t0['safety_factor']:g}", "Stop force [N]", "Tongue tilt about the chord axis [°]",
           "Largest moment error of the load checks [N·mm] / moment share of the supports"], rows)
    base = next((runs[n][k] for k in ("rotor_x", "rotor_h06_x", "rotor", "rotor_h06") if k in runs[n] and runs[n][k]["usable"]), None)
    if base:
        tr, ax = base["load_travel"], base["axial_path"]
        w(f"Reference run `{base['label']}`: the load point travels {', '.join(f(x, 2) for x in tr['load_point_travel_mm'])} mm; about the fixed origin the joint reacts")
        w(f"Mx {f(tr['reacted_about_fixed_origin'][3], 0)} N·mm of the {f(base['wrench'][3], 0)} N·mm applied about the undeformed origin: the tongue tilts in its clearances and bends,")
        w("and the span force then relieves the chord couple. Along the pin the applied force is "
          f"{f(ax['applied_fz_n'], 2)} N; the cheek faces carry {f(ax['on_tongue_from_cheek_faces_z_n'], 2)} N, pin friction {f(ax['on_tongue_from_pin_friction_z_n'], 2)} N,")
        w(f"the head {f(ax['on_pin_from_head_z_n'], 2)} N and the retainer {f(ax['on_pin_from_retainer_z_n'], 2)} N.")
        w("")
        sec = base["pin"]["sections"]
        table(["Pin section z [mm]", "Axial [N]", "Shear [N]", "Bending [N·mm]", "Axial stress [MPa]", "Bending stress [MPa]", "Largest shear stress [MPa]"],
              [[f(x["z_mm"], 3), f(x["axial_n"], 2), f(x["shear_n"], 2), f(x["bending_nmm"], 1), f(x["stress_mpa"]["axial"], 2), f(x["stress_mpa"]["bending"], 2),
                f(x["stress_mpa"]["shear_max"], 2)] for x in sec])
    pla = [r for r in s["runs"] if r["usable"] and r["pin"]["material"] == "pla"]
    for r in pla:
        pp = r["pin"]["printed_pin_section"]
        w(f"`{r['label']}` (printed pin Ø{r['pin']['diameter_mm']:g}): nominal section tension {f(pp['across_layer_tension_mpa'], 2)} MPa against {pp['allowable_mpa']:g} MPa across the layers, "
          f"{f(pp['utilisation_with_safety_factor'], 2)} with the safety factor. {pp['status'].capitalize()}. Nodal peaks: "
          + ", ".join(f"{k.replace('_', ' ')} {f(v.get('s_across_layers_max'), 1)} MPa" for k, v in r["pin"]["regions"].items()) + ".")
        w("")
    cmp_ = s["against_base"]
    rows = [[k, f(v["governing"][0], 2) + " → " + f(v["governing"][1], 2), v["zones"][0].replace("_", " ") + " → " + v["zones"][1].replace("_", " "),
             f(v["stop_force_n"][0], 2) + " → " + f(v["stop_force_n"][1], 2), f(v["pin_axial_n"][0], 2) + " → " + f(v["pin_axial_n"][1], 2)]
            for k, v in cmp_.items() if v]
    if rows:
        w("Against the run `rotor` (linear coupling, study mesh) of the same specimen. `_x` is the same run with the beam-spider coupling; a label names")
        w("whatever else differs (pin, friction, load point, hold, mesh):")
        w("")
        table(["Run", "Utilisation with safety factor", "Governing zone", "Stop force [N]", "Largest axial force on a pin section [N]"], rows)

LS = "SB-h231-p8-t20-c18-fwd55-r73-ls28"
if (HERE / "candidates" / LS / "fe_summary.json").exists() and ORDER[0] in runs:
    ls = {r["label"]: r for r in json.loads((HERE / "candidates" / LS / "fe_summary.json").read_text(encoding="utf-8"))["runs"]}
    a_, b_ = runs[ORDER[0]].get("rotor_x"), ls.get("rotor_x")
    w("### Stub length check")
    w("")
    a_ok, b_ok = bool(a_ and a_["usable"]), bool(b_ and b_["usable"])
    if a_ok and b_ok:
        ga, gb = a_["utilisation"]["governing"], b_["utilisation"]["governing"]
        w(f"The forward specimen again with an outboard stub of 28 mm instead of 14 mm (`{LS}`, `rotor_x`): the coupling then starts 23.5 mm beyond the")
        w(f"shoulder instead of 9.5 mm. Governing utilisation with the safety factor {f(ga['utilisation_with_safety_factor'], 3)} → {f(gb['utilisation_with_safety_factor'], 3)}")
        w(f"({ga['zone'].replace('_', ' ')} → {gb['zone'].replace('_', ' ')}), stop force {f(norm(a_['sharing']['stop']['force_n']), 2)} → {f(norm(b_['sharing']['stop']['force_n']), 2)} N, tail-root probe "
          f"{f(a_['probes']['tail_root_low']['s_in_plane_max'], 2)} → {f(b_['probes']['tail_root_low']['s_in_plane_max'], 2)} MPa, tilt {f(a_['tongue_rotation_deg'][0], 2)} → {f(b_['tongue_rotation_deg'][0], 2)}°.")
    else:
        why = ("its run `rotor_x` is not counted: " + "; ".join((b_ or {}).get("reasons") or ["not run"])[:160]) if not b_ok else             "its run is counted, but the 14 mm run with the same coupling (`rotor_x`) is not"
        w(f"The longer-stub specimen (`{LS}`, outboard stub 28 mm) gives no comparison ({why}): **the distance of the coupling from the joint is not")
        w("verified by a second stub length**. What exists is the comparison of two couplings on the 14 mm stub (`rotor` against `rotor_x`, `rotor_c400`).")
    w("")

w("## 5. Stop-tail root: geometry, local mesh study, fillet alternatives")
w("")
w("The tongue is a disc about the pin (the tab) with the stop tail on a sector of ±22°. Where a flank of the tail leaves the tab circle the")
w("two meet at a right angle with no radius: a re-entrant corner of 270° in the plane of the tongue, through its whole thickness. The second")
w("model's governing peak sat on that corner. `fig_tongue_plan.png` shows the outline and the as-built probe points in units of the lap radius;")
w("`fig_root_paths.png` the in-plane principal stress along the fixed path across the tail root for every solved level, against the share of")
w("the path. Neither figure carries a length of the joint: the tab and lap radii and the root width scale with the source blade's chord at")
w("the hinge and are in the private record, as are the places of the peaks below.")
w("")
for n, s in S.items():
    ms = {k: v for k, v in s["mesh_studies"].items() if isinstance(v, dict) and "levels" in v and len([x for x in v["values"] if x is not None]) >= 2
          and "p95" not in k}                         # the 95th percentile depends on how many nodes the region holds: kept in the summary, not judged here
    if not ms:
        continue
    lv = list(dict.fromkeys(lab for v in ms.values() for lab in v["levels"]))                 # every level of every series, in order

    def mark(lab):
        return lab if runs[n].get(lab, {}).get("usable") else f"{lab} (**not counted**)"
    w(f"**`{n}`** ({ROLE[n]}): levels " + ", ".join(mark(x) for x in lv) + ".")
    w("")
    table(["Quantity (fixed region)", "Values, coarse to fine", "Mean element edge in the region [mm]", "Last step", "Verdict", "Why"],
          [[k, ", ".join(f(x, 2) for x in v["values"]), ", ".join(f(x, 2) for x in v["sizes_mm"]), "n/a" if v["last_step_percent"] is None else f"{v['last_step_percent']:+.1f} %",
            "**" + v["verdict"] + "**", v["why"]] for k, v in ms.items()])
    pr = [(mark(lab), runs[n][lab]["probes"]) for lab in lv if lab in runs[n] and runs[n][lab].get("probes")]
    PRIVATE_PLACE = "withheld" in s                    # a source-derived specimen: the peak's place lies on the tab circle and is not published
    table(["Level", "Probe", "Nodes / elements in the region", "Elements across the tongue thickness", "Elements per fillet radius", "Lowest element quality",
           "In-plane tension peak [MPa]" + ("" if PRIVATE_PLACE else " at x, y, z [mm]")],
          [[lab, k, f"{v['nodes']} / {v['elements']}", f(v.get("elements_across_thickness"), 1), f(v.get("elements_per_radius"), 1), f(v.get("quality_min"), 2),
            f(v["s_in_plane_max"], 2) + ("" if PRIVATE_PLACE else f" at {', '.join(f(x, 2) for x in v['at_of_in_plane_max_mm'])}")] for lab, p in pr for k, v in p.items()])

w("## 6. Folding with play")
w("")
w("`real_profile_20261202/candidates/<name>/candidate.json` (play stage of 2026-12-03, `pyfoldable/prototype/clevis_motion.py`). Rigid bodies,")
w("nominal geometry, **sampled** poses on the short joint; the loosest named printed pin, moved with the pose; every face state (axial float,")
w("rocking) alone and combined with the in-plane float in eight directions; seated pose, then 15° steps and 1° over the last 6°.")
w("")
rows = []
for n in (ORDER[0], ORDER[3]):
    c = json.loads((RP / "candidates" / n / "candidate.json").read_text(encoding="utf-8"))
    pl, sw = c.get("play") or {}, c.get("sweep") or {}
    tr = pl.get("played_travel") or {}
    per = tr.get("per_pose_deg") or {}
    unresolved = pl.get("unresolved") or tr.get("unresolved") or {}
    low = min((v for v in per.values() if v is not None), default=None)
    rows.append([f"`{n}`", f(sw.get("clear_to_deg"), 2) + "°", len(per), f(low, 2) + "°" if low is not None else "n/a",
                 min(per, key=lambda k: per[k] if per[k] is not None else 1e9) if per else "n/a", json.dumps(unresolved)[:160] if unresolved else "none recorded"])
table(["Candidate", "Nominal free fold", "Sampled poses", "Lowest played travel", "Limiting pose", "Unresolved states"], rows)
w("The fillet variants were not swept: their fillets lie inside the slot disc, between the cheeks, and do not reach the cheek rims that limit")
w("both folds; this is a geometric argument, not a played check of the variants.")
w("")
w((HERE / "DECISION.md").read_text(encoding="utf-8").strip() if (HERE / "DECISION.md").exists() else "(decision text missing)")
w("")
if "--figures" not in sys.argv:
    (HERE / "README.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("README lines", len(out), "specimens", list(S))

# ---- figures
# Both are drawn without a length of the joint: the tab and lap radii, the tail's reach and the root width scale with the source blade's
# chord at the hinge (private). The plan is in units of the lap radius; the public pin hole is marked, not drawn, because a hole of known
# diameter drawn to scale would give the lap radius back. ``--figures`` writes the two figures and leaves README.md alone.
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

fig, ax = plt.subplots(figsize=(7.5, 7.0))
fe = next(iter((REPO / "outputs/private/source/candidates" / ORDER[0]).glob("fe_*/fe_geometry.json")), None)       # private: absent on a public checkout
if fe:
    geo, rc = json.loads(fe.read_text(encoding="utf-8")), json.loads((fe.parent / "rotor_case.json").read_text(encoding="utf-8"))
    R, Rt, reach, dl = geo["tab_radius_mm"], geo["lap_radius_mm"], geo["tail_reach_mm"], geo["tail_half_angle_deg"]
    r_tab, r_tail = R / Rt, (Rt + reach) / Rt
    t = np.radians(np.linspace(270 + dl, 270 - dl + 360, 200))
    ax.plot(r_tab * np.cos(t), r_tab * np.sin(t), "k-", lw=1.2)
    a = np.radians(np.linspace(270 - dl, 270 + dl, 30))
    ax.plot(r_tail * np.cos(a), r_tail * np.sin(a), "k-", lw=1.2)
    for sg in (-1, 1):
        aa = math.radians(270 + sg * dl)
        ax.plot([r_tab * math.cos(aa), r_tail * math.cos(aa)], [r_tab * math.sin(aa), r_tail * math.sin(aa)], "k-", lw=1.2)
    tt = np.linspace(0, 2 * np.pi, 80)
    ax.plot(np.cos(tt), np.sin(tt), color="0.7", lw=0.8, ls="--")
    ax.plot([0.0], [0.0], "k+", ms=9)
    pr = [q for q in rc.get("probes", []) if q.get("body") == "tongue"]
    ax.plot([q["at_mm"][0] / Rt for q in pr], [q["at_mm"][1] / Rt for q in pr], "o", color="k", ms=5, label=f"probe points: {ROLE[ORDER[0]]}")
    ax.annotate("tab circle", (r_tab * 0.72, r_tab * 0.72), fontsize=8)
    ax.annotate("lap circle (slot disc) = 1", (-0.72, 0.74), fontsize=8, color="0.4")
    ax.annotate(f"tail: ±{dl:g}° about 270°\ntongue {geo['tongue_mm']:g} mm thick", (0.06, -0.86), fontsize=8)
    ax.annotate(f"pin axis (hole Ø{geo['hole_diameter_mm']:g} mm, not drawn to scale)", (0.03, 0.03), fontsize=8)
    ax.legend(fontsize=7, loc="upper right")
else:
    ax.set_title("not drawn: the private joint geometry is not on this machine", fontsize=9)
ax.set_aspect("equal")
ax.set_xlabel("x / lap radius (chord toward the trailing edge)")
ax.set_ylabel("y / lap radius (span outboard)")
ax.set_title("Tongue outline in the hinge plane (inboard of the split) in units of the lap radius, probe points\n"
             "forward Ø8 candidate; the fillet variants' probes sit at the middle of their fillets; design model, not a print", fontsize=9)
ax.grid(alpha=0.3)
fig.tight_layout()
if fe:                                                             # never replace the committed figure by an empty one
    fig.savefig(HERE / "fig_tongue_plan.png", dpi=110)
plt.close(fig)

fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
for ax, n in zip(axes, ORDER[:3]):
    if n not in S:
        ax.set_title(f"{ROLE.get(n, n)}: not solved", fontsize=9)
        continue
    st = next((v for k, v in S[n]["mesh_studies"].items() if isinstance(v, dict) and "levels" in v), None)
    for lab in (st["levels"] if st else ["rotor"]):
        r = runs[n].get(lab)
        if not r or not r["usable"]:
            continue
        p = max(r["probes"].values(), key=lambda v: v["s_in_plane_max"])
        if p.get("path"):
            # corner nodes only: the solver reports no averaged stress at mid-side nodes (they read zero). The path is a sample of at
            # most 160 nodes, so the region's peak is drawn as well (cross at the start of the path)
            along = p["path"].get("s_over_length") or [x / (max(p["path"]["s_mm"]) or 1.0) for x in p["path"]["s_mm"]]
            pts = [(a_, b_) for a_, b_ in zip(along, p["path"]["s_in_plane_mpa"]) if abs(b_) > 1e-9]
            line, = ax.plot([q[0] for q in pts], [q[1] for q in pts], ".", ms=3, label=f"{lab} (edge {p['edge_mean_mm']:.2f} mm, peak {p['s_in_plane_max']:.1f} MPa)")
            ax.plot([0.0], [p["s_in_plane_max"]], "x", ms=7, color=line.get_color())
    ax.set_title(ROLE[n], fontsize=9)
    ax.set_xlabel("place on the path across the tail root [share of the sampled path]")
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)
axes[0].set_ylabel("largest principal stress in the layer plane [MPa]")
fig.suptitle("Stress along the fixed path across the stop-tail root: corner nodes within 0.15 mm of the path, through the thickness; "
             "crosses: the peak of the probe region", fontsize=9)
fig.tight_layout()
fig.savefig(HERE / "fig_root_paths.png", dpi=110)
plt.close(fig)
print("figures written")
