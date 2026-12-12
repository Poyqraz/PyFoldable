#!/bin/bash
# Run (WSL, from anywhere): bash tools/slice_reference.sh <01B|01A>
# Builds one Bambu Studio project of the CT4 process reference from the ISSUED p2 geometry and copies the
# project, flattened settings, overrides and command line next to this folder. Needs the Bambu Studio
# 02.09.02.62 Windows portable build extracted at <repo>/outputs/tools/bambustudio_win/x (not in the package).
# Re-running replaces the delivered project: run reopen_check.sh, inspect_toolpaths.py, render_figures.py and
# build_manifest.py again afterwards.
set -e
T=$(cd "$(dirname "$0")" && pwd)
PKG=$(dirname "$T")
R=$(cd "$PKG/../../../.." && pwd)
X=$R/outputs/tools/bambustudio_win/x
P=$X/resources/profiles/BBL
PK=$R/reports/prototype_13in_20261118/CT4_clevis_specimen_p2
PY="$R/venv/bin/python -I"
PLATE=$1
J=$R/outputs/manufacturing/process_reference_ct4/$PLATE      # git-ignored job directory
NAME=CT4_${PLATE}_process_reference
SYS="0.20mm Standard @BBL X1C"                               # the P1S 0.4 default process profile
BASE="wall_loops=3 sparse_infill_density=100% sparse_infill_pattern=zig-zag xy_hole_compensation=0 xy_contour_compensation=0"
rm -rf "$J"; mkdir -p "$J"
if [ "$PLATE" = 01B ]; then
  # issued STLs, issued on-edge orientation (rotation 0), translated to fixed bed positions (as case (e))
  OVR="$BASE brim_type=outer_only brim_width=3 wall_generator=arachne enable_support=1 support_type=tree(auto) support_on_build_plate_only=1"
  ARR=0
  $PY "$T/make_stl.py" "$PK/stl/CT4_catal.stl" "$J/CT4_catal.stl" 0 95 90 > "$J/CT4_catal.placement.json"
  $PY "$T/make_stl.py" "$PK/stl/CT4_dil.stl" "$J/CT4_dil.stl" 0 150 90 > "$J/CT4_dil.placement.json"
  INPUTS=("$J/CT4_catal.stl" "$J/CT4_dil.stl")
else
  # issued small-parts 3mf, slicer arrangement (the issued file stores the parts in the excluded bed corner)
  OVR="$BASE enable_support=0 brim_type=no_brim"
  ARR=1
  cp "$PK/3mf/01A_kucuk_parcalar.3mf" "$J/"
  INPUTS=("$J/01A_kucuk_parcalar.3mf")
fi
$PY "$T/flatten_profile.py" "$P" machine "Bambu Lab P1S 0.4 nozzle" "$J/machine.json" > /dev/null
$PY "$T/flatten_profile.py" "$P" filament "Generic PLA" "$J/filament.json" > /dev/null
$PY "$T/flatten_profile.py" "$P" process "$SYS" "$J/process_profile_default.json" > /dev/null
$PY "$T/flatten_profile.py" "$P" process "$SYS" "$J/process.json" $OVR > "$J/overrides.json"
# store the process as a named user preset that inherits the system one, so that the project records its parent
# (inherits_group) and is not labelled as the unmodified system preset
$PY -c 'import json,sys; p=json.load(open(sys.argv[1])); p.update({"name": sys.argv[2], "from": "User", "inherits": sys.argv[3]}); json.dump(p, open(sys.argv[1], "w"), indent=1)' \
  "$J/process.json" "CT4 process reference $PLATE" "$SYS"
W=()
for f in "${INPUTS[@]}"; do W+=("$(wslpath -w "$f")"); done
cd "$X"
CMD=(./bambu-studio.exe --debug 2 --orient 0 --arrange $ARR
  --load-settings "$(wslpath -w "$J/machine.json");$(wslpath -w "$J/process.json")"
  --load-filaments "$(wslpath -w "$J/filament.json")"
  --slice 0 --export-3mf $NAME.3mf --outputdir "$(wslpath -w "$J")" "${W[@]}")
set +e
"${CMD[@]}" > "$J/stdout.log" 2>&1
echo "exit=$?" | tee -a "$J/stdout.log"
set -e
# command line with the machine-specific prefix replaced by <repo>/
printf '%s ' "${CMD[@]}" | sed -e "s#$(wslpath -w "$R" | sed 's#\\#\\\\#g')\\\\#<repo>/#g" -e 's#\\#/#g' > "$J/cmdline.txt"
echo >> "$J/cmdline.txt"
[ -f "$J/$NAME.3mf" ] || { echo "no project written"; head -c 600 "$J/result.json" 2>/dev/null; exit 1; }
cp "$J/$NAME.3mf" "$PKG/"
mkdir -p "$PKG/settings"
for f in machine process filament overrides process_profile_default; do cp "$J/$f.json" "$PKG/settings/${PLATE}_$f.json"; done
cp "$J/result.json" "$PKG/settings/${PLATE}_slicer_result.json"
cp "$J/cmdline.txt" "$PKG/settings/${PLATE}_cmdline.txt"
unzip -p "$J/$NAME.3mf" Metadata/project_settings.config > "$PKG/settings/${PLATE}_project_settings_as_saved.json"
if [ "$PLATE" = 01B ]; then cp "$J"/CT4_*.placement.json "$PKG/settings/"; fi
cat "$J/cmdline.txt"; cat "$J/overrides.json"; echo; head -c 120 "$J/result.json"
