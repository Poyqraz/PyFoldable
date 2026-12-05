"""Toolpath inspection of the two delivered CT4 process-reference projects -> toolpath_inspection.json
Run (WSL, repo venv, about 3 minutes, one process):  ./venv/bin/python -I <package>/tools/inspect_toolpaths.py
Reads only the .3mf projects beside tools/ (G-code and settings from inside the zip), settings/CT4_*.placement.json and
the issued CT4 p2 STL files. Then run render_figures.py for the figures.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))   # python -I does not add the script directory
import inspect_01a  # noqa: E402
import inspect_01b  # noqa: E402
import pr_common as pc  # noqa: E402

out = {
    "status": {
        "kind": "slicing statements (Bambu Studio 02.09.02.62 G-code inside the delivered projects) and CAD statements (issued CT4 p2 meshes)",
        "physical": "none: no part was printed or measured with these projects",
        "operator": "this is a reference process, not the operator's print; operator nozzle, plate type, filament and settings are unknown",
        "figures": "fig_*.jpg are matplotlib renderings of the G-code, not slicer screenshots",
    },
    "plate_01B": inspect_01b.run(),
    "plate_01A": inspect_01a.run(),
}
dst = pc.PKG / "toolpath_inspection.json"
dst.write_text(json.dumps(out, indent=1, allow_nan=False), encoding="utf-8")
print("written", dst.name, dst.stat().st_size)
