#!/usr/bin/env bash
set -eu
root=$(pwd)
method=$1
binary=$(realpath "$2")
for name in curved_tube bent_plate ring rib femur pelvis branch scapula; do
    dir="$root/runs/phase1-official/$method/$name"
    source="$root/benchmarks/phase0-v2/meshes/$name/baseline.obj"
    mkdir -p "$dir"
    cd "$dir"
    if [[ -e resources.txt ]]; then echo "Existing run $dir" >&2; exit 3; fi
    if [[ "$method" == cgal ]]; then
        args=("$binary" "$source" "$dir")
    elif [[ "$method" == qmat ]]; then
        raw="$root/benchmarks/phase1-cpu-baseline/voronoi/$name/result.ma"
        awk '/^v /{v[++n]=$2" "$3" "$4} /^f /{f[++m]="3 "($2-1)" "($3-1)" "($4-1)} END{print "OFF";print n,m,0;for(i=1;i<=n;i++)print v[i];for(i=1;i<=m;i++)print f[i]}' "$source" > input.off
        target=$(awk 'NR==1{n=int($1/2);print n<200?n:200;exit}' "$raw")
        args=("$binary" input.off "$raw" "$target")
    else
        exit 2
    fi
    /usr/bin/time -v -o resources.txt "${args[@]}" >stdout.log 2>stderr.log
    if [[ "$method" == qmat ]]; then cp export_half*.ma result.ma; fi
done
