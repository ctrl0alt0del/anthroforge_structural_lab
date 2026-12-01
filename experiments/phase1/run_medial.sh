#!/usr/bin/env bash
# Run inside the project root using the patched upstream binaries.
set -eu
method=$1
bin=$(realpath "$2")
root=$(pwd)
export OMP_NUM_THREADS=4
for name in bent_plate ring curved_tube branch pelvis femur rib scapula; do
    dir="$root/runs/phase1-official/$method/$name"
    mkdir -p "$dir/work" "$dir/out"/{mesh,input_scaled,mat,tet,sph}
    if [[ -e "$dir/work/resources.txt" ]]; then echo "Existing run $dir" >&2; exit 3; fi
    source="$root/benchmarks/phase0-v2/meshes/$name/baseline.obj"
    cd "$dir/work"
    if [[ "$method" == mattopo ]]; then
        args=("$bin" "$dir/quality.msh" 2048 non_cad 0.1)
    elif [[ "$method" == matfp ]]; then
        prep="$(dirname "$bin")/MATFP_PRE"
        "$prep" "$source" --sub=0 --concave=0.18 --convex=30 --save=1 --scaled=1 --show=0 >pre.log 2>&1
        args=("$bin" "$dir/out/mesh/mesh_baseline.geogram" --ds=0.1)
    else
        exit 2
    fi
    printf '%q ' "${args[@]}" > command.txt
    /usr/bin/time -v -o resources.txt timeout 900 "${args[@]}" >stdout.log 2>stderr.log && code=0 || code=$?
    echo "$code" > exit-code.txt
    if [[ "$code" != 0 ]]; then exit "$code"; fi
done
