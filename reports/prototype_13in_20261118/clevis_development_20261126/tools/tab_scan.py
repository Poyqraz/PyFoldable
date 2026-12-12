"""Tab-radius scan of the selected joint on the solids: mass, centrifugal seating and the tab ligament stress.

    ./venv/bin/python reports/prototype_13in_20261118/clevis_development_20261126/tools/tab_scan.py
"""
import json
from pathlib import Path
from pyfoldable.prototype import clevis

d = clevis.reference_design(Path("."))
out = []
for tab in (7.0, 9.0, 11.0, 13.0):
    spec = clevis.with_spec(clevis.ClevisSpec(), name=f"tab{tab:g}", tab_radius_mm=tab)
    errs = clevis.validate(d, spec)
    if errs:
        print(tab, "invalid", errs)
        continue
    try:
        j = clevis.build(d, spec)
    except ValueError as exc:                               # a rejected candidate stays in the table with its reason
        out.append({"tab_radius_mm": tab, "reason": str(exc)})
        print(tab, "rejected:", exc, flush=True)
        continue
    ld = clevis.loads(j, 6000.0)
    rows = {r["key"]: r for r in clevis.strength(j, ld)}
    open_v = clevis.volume(clevis._bool("&", clevis.outer_at(j, 0.0), j["inner"]))
    back_v = clevis.volume(clevis._bool("&", clevis.outer_at(j, -spec.fold * 1.0), j["inner"]))
    mid_v = max(clevis.volume(clevis._bool("&", clevis.outer_at(j, spec.fold * a), j["inner"])) for a in (20.0, 60.0, 100.0))
    low = min((r for r in rows.values() if r["rpm_screening"]), key=lambda r: r["rpm_screening"])
    row = {"tab_radius_mm": tab, "outer_mass_g": ld["outer_mass_g"], "cf_force_n": ld["cf_force_n"], "seating_moment_nmm": ld["seating_moment_nmm"],
           "seated": ld["seated"], "ligament_mm": tab - 0.5 * spec.hole_diameter_mm, "net_tongue_mpa": rows["net_tongue"]["stress_mpa"],
           "shear_out_rpm": rows["shear_out_tongue"]["rpm_screening"], "lowest": [low["key"], low["rpm_screening"]],
           "open_overlap_mm3": open_v, "stop_overlap_at_1deg_mm3": back_v, "max_overlap_20_60_100deg_mm3": mid_v}
    out.append(row)
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items()}, flush=True)
(Path(__file__).resolve().parents[1] / "tab_radius_scan.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
