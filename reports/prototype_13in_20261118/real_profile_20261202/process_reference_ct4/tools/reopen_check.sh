#!/bin/bash
# Run (WSL): bash tools/reopen_check.sh        -> writes reopen_check.json in the package folder
# Loads each DELIVERED project with the Bambu Studio CLI (no --load-settings, no other input) and writes into a
# clean, git-ignored directory: re-slice + export (twice, to separate run-to-run noise from reopen effects) and
# export without slicing. reopen_compare.py then compares each result with the delivered file.
# Needs the Bambu Studio 02.09.02.62 Windows portable build at <repo>/outputs/tools/bambustudio_win/x.
T=$(cd "$(dirname "$0")" && pwd)
PKG=$(dirname "$T")
R=$(cd "$PKG/../../../.." && pwd)
X=$R/outputs/tools/bambustudio_win/x
for PLATE in 01B 01A; do
  for MODE in reslice reslice_again export_only; do
    O=$R/outputs/manufacturing/process_reference_ct4/reopen_${PLATE}_$MODE
    rm -rf "$O"; mkdir -p "$O"
    SL=(--slice 0); [ $MODE = export_only ] && SL=()
    CMD=(./bambu-studio.exe --debug 2 "${SL[@]}" --export-3mf reopened.3mf --outputdir "$(wslpath -w "$O")"
         "$(wslpath -w "$PKG/CT4_${PLATE}_process_reference.3mf")")
    (cd "$X" && "${CMD[@]}" > "$O/stdout.log" 2>&1; echo "$?" > "$O/exit_code.txt")
    printf '%s ' "${CMD[@]}" | sed -e "s#$(wslpath -w "$R" | sed 's#\\#\\\\#g')\\\\#<repo>/#g" -e 's#\\#/#g' > "$O/cmdline.txt"
    echo "$PLATE $MODE exit=$(cat "$O/exit_code.txt") $(ls "$O" | tr '\n' ' ')"
  done
done
"$R/venv/bin/python" -I "$T/reopen_compare.py" "$PKG" "$R/outputs/manufacturing/process_reference_ct4" "$PKG/reopen_check.json"
