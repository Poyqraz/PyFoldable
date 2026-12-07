"""The slicer study's public summary, copied into this record without the counts that give a feature's length.

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/slicer_public.py

Reads ``outputs/private/tip_fold_refinement_20261206/slicer_C1/work/slicer_summary_C1.json`` (written by the slicing study's
own tools, private) and writes ``slicer_summary_C1.json`` here. Left out: the number of layers of the pad, the bite face and
the facet. With the layer height they are those features' extents, and the bite's and the pad's sizes are lengths of the
source-derived joint. Everything else is copied as it is. No kernel, no slicer.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SOURCE = HERE.parents[2] / "outputs/private/tip_fold_refinement_20261206/slicer_C1/work/slicer_summary_C1.json"
LEFT_OUT = ("layers",)


def main():
    d = json.loads(SOURCE.read_text(encoding="utf-8"))
    for name in ("pad", "bite_face", "facet"):
        for key in LEFT_OUT:
            d["fold_stop_features"][name].pop(key)
    d["fold_stop_features"]["left_out_of_this_copy"] = "the layer counts of pad, bite face and facet (with the layer height: lengths of the joint)"
    (HERE / "slicer_summary_C1.json").write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("written", len(json.dumps(d)))


if __name__ == "__main__":
    main()
