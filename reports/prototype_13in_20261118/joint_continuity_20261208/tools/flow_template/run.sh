#!/bin/bash
# run.sh mesh NP | solve NP [iterations] | more NP iterations | serial | sample NP [all]    (OpenFOAM 12; the case is written by flow_case.py)
# mesh and solve run on the same NP subdomains; "more" continues a solved case to a later end; "serial" rebuilds the
# undecomposed mesh and the latest fields (for pictures).
source /opt/openfoam12/etc/bashrc
cd "$(dirname "$(readlink -f "$0")")" || exit 1
np=${2:-4}
case "$1" in
mesh)
    rm -rf processor* 0 postProcessing constant/polyMesh
    cp -r 0.orig 0
    foamDictionary -entry numberOfSubdomains -set "$np" system/decomposeParDict > /dev/null
    blockMesh > log.blockMesh 2>&1 || exit 1
    decomposePar -copyZero > log.decomposePar 2>&1 || exit 1
    mpirun -np "$np" snappyHexMesh -parallel -overwrite > log.snappyHexMesh 2>&1 || exit 1
    mpirun -np "$np" checkMesh -parallel -latestTime > log.checkMesh 2>&1
    ;;
solve)
    # fields, y+ and wall shear stress are written once, at the last iteration; with WRITE_EVERY=n in the environment every n
    # iterations instead, the last three kept (n must divide the iterations): snapshots inside the averaging window
    [ -n "$3" ] && { foamDictionary -entry endTime -set "$3" system/controlDict; foamDictionary -entry writeInterval -set "${WRITE_EVERY:-$3}" system/controlDict
                     foamDictionary -entry purgeWrite -set "$([ -n "$WRITE_EVERY" ] && echo 3 || echo 1)" system/controlDict; } > /dev/null
    rm -rf postProcessing processor*/[1-9]*
    for p in processor*; do rm -rf "$p/0"; cp -r 0.orig "$p/0"; done      # the fields as written, whatever ran on this mesh before
    mpirun -np "$np" potentialFoam -parallel > log.potentialFoam 2>&1
    mpirun -np "$np" foamRun -parallel > log.foamRun 2>&1 || exit 1
    ;;
more)
    foamDictionary -entry endTime -set "$3" system/controlDict > /dev/null
    mv log.foamRun "log.foamRun.$(date +%H%M%S)"
    mpirun -np "$np" foamRun -parallel > log.foamRun 2>&1 || exit 1
    ;;
serial)
    reconstructParMesh -constant > log.reconstructParMesh 2>&1 && reconstructPar -latestTime > log.reconstructPar 2>&1
    ;;
sample)     # pressure and wall shear stress on the blade's faces as x y z value rows (postProcessing/bladeSample/<time>/) and
            # the window's faces with their corners (postProcessing/bladeFaces/<time>/)
            # "sample NP all": every written time instead of the last one
    t=-latestTime; [ "$3" = all ] && t=-noZero
    mpirun -np "$np" foamPostProcess -parallel $t -func bladeSample > log.bladeSample 2>&1
    mpirun -np "$np" foamPostProcess -parallel $t -func bladeFaces > log.bladeFaces 2>&1
    ;;
*)
    echo "usage: run.sh mesh NP | solve NP [iterations] | more NP iterations | serial"; exit 2
    ;;
esac
