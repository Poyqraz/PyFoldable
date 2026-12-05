"""Trim the slicing pipeline's public summaries to what this record publishes: verdicts, the pose table, the checks, hashes.

    python reports/prototype_13in_20261118/profile_assembly_20261205/tools/slicer_public.py

The pipeline (``outputs/private/profile_assembly_20261205/slicer_<TAG>/tools/run_all.sh``, private with the specimen)
writes ``slicer_summary_<TAG>.json`` here with every candidate's full inspection. That per-candidate block is some
220 kB of toolpath statistics of a source-derived part; it stays in the private package (``pose_comparison.json``).
Running this again changes nothing.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DROP = {"candidates": "private: every candidate's full inspection is in the package's pose_comparison.json"}

for path in sorted(HERE.glob("slicer_summary_*.json")):
    s = json.loads(path.read_text(encoding="utf-8"))
    ids = sorted(s["candidates"]) if isinstance(s.get("candidates"), dict) else None
    for key, why in DROP.items():
        if isinstance(s.get(key), (dict, list)):
            s[key] = why
    if ids:
        s["candidate_ids"] = ids
    path.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(path.name, path.stat().st_size, "bytes", len(s.get("candidate_ids") or []), "candidates named")
