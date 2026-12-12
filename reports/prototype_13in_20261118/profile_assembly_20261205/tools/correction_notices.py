"""Put the dated tensile-coverage correction notice into the older records it concerns (running it again rewrites the notices only).

    python reports/prototype_13in_20261118/profile_assembly_20261205/tools/correction_notices.py

Each record gets the notice after the first paragraph of its introduction (``README.md``, and ``INTRO.md`` where the
README is generated from one) and after the first paragraph of its decision text (``DECISION.md``, and the same place
in the README that includes it): the two places where a reader meets "inside the limit" sentences. The notice names
how many of that record's runs change and points at ``TENSILE_COVERAGE_CORRECTION.md``. No stored solution, issued kit
or number of those records is touched. The older generators read ``DECISION.md`` (and ``INTRO.md`` where there is
one), so a regenerated README carries those notices; where a generator writes the README's introduction itself
(``real_profile_20261202``, ``ct4_test_readiness_20261127``) the introduction's notice lives in the README only:
run this tool again after regenerating one of those.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
P13 = HERE.parent
MARK = "**Correction, 2026-12-05 (tensile coverage).**"
# record -> (files that get the notice after their first paragraph, decision file, prefixes of the correction table's records)
FILES = {"rotor_loads_20261203": (["README.md", "INTRO.md"], "DECISION.md", ["seat_retention_20261204/audit_of_20261203/"]),
         "real_profile_20261202": (["README.md"], "DECISION.md", ["real_profile_20261202/"]),
         "ct4_test_readiness_20261127": (["README.md"], None, ["ct4_test_readiness_20261127/"])}
# full_rotor_20261202 (the flat-printed CT4 solve): its three judged runs keep their figures, so it gets no notice
NL = chr(10)


def paragraphs(path: Path) -> list:
    return [p for p in path.read_text(encoding="utf-8").split(NL * 2) if not p.startswith(MARK)]


def after_first(parts: list, note: str) -> str:
    """The paragraph the notice follows: the first one, or the first one under a title line."""
    k = 1 if parts[0].lstrip().startswith("#") and len(parts) > 1 else 0
    anchor = parts[k]
    parts.insert(k + 1, note)
    return anchor


def main():
    table = json.loads((HERE / "tensile_coverage_correction.json").read_text(encoding="utf-8"))["records"]
    for record, (names, decision, prefixes) in FILES.items():
        rows = [r for k, b in table.items() if any(k.startswith(p) for p in prefixes) for r in b["rows"] if r["new"] is not None]
        changed = sum(abs(r["new"] - r["old"]) > 5e-4 for r in rows)
        crossed = sum(r["old"] <= 1.0 < r["new"] for r in rows)
        note = (f"{MARK} The governing tensile figures of this record's contact solutions were taken over a fixed list of zones that left out the "
                f"tongue's hole wall inside the pin's bearing zone, the tail at the wall, the cheek roots' outer fibre and the two whole-body zones. "
                f"Read again over every structural zone, {changed} of this record's {len(rows)} judged runs change and {crossed} move from at most 1.00 "
                f"to above 1.00 with the safety factor (runs the evidence contract does not count included); old and new figures stand side by side in "
                f"[TENSILE_COVERAGE_CORRECTION.md](../profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md). Where a sentence below says a governing "
                f"value is inside or under the exploratory limit, that table decides. The peaks concerned are contact peaks at a hole rim and are not "
                f"mesh-converged: they are neither a failure prediction nor a margin. The stored solutions and every other number of this record "
                f"are unchanged.")
        anchor = None
        if decision:
            parts = paragraphs(P13 / record / decision)
            anchor = after_first(parts, note)
            (P13 / record / decision).write_text((NL * 2).join(parts), encoding="utf-8", newline=NL)
        for name in names:
            parts = paragraphs(P13 / record / name)
            after_first(parts, note)
            # the README holds the decision text as it was generated: its first paragraph is matched by its opening words (line breaks may differ)
            key = None if anchor is None else " ".join(anchor.split())[:60]
            where = [i for i, p in enumerate(parts) if key and " ".join(p.split()).startswith(key)]
            if name == "README.md" and anchor is not None:
                if len(where) != 1:
                    raise SystemExit(f"{record}/{name}: the decision text's first paragraph is found {len(where)} times: the notice cannot be placed")
                parts.insert(where[0] + 1, note)
            (P13 / record / name).write_text((NL * 2).join(parts), encoding="utf-8", newline=NL)
            print(record, name, changed, len(rows), crossed, "| in the decision text too" if where else "")


if __name__ == "__main__":
    main()
