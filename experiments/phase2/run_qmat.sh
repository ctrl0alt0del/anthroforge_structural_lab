#!/usr/bin/env bash
# Compare upstream Q-MAT on the same aligned MATTopo inputs and vertex target.
set -eu
root=$(pwd)
run=$1
binary=$(realpath "$2")
for name in bent_plate branch curved_tube femur pelvis rib ring scapula; do
    out="$root/$run/qmat-$name"
    mkdir "$out"
    source="$root/benchmarks/phase0-v2/meshes/$name/baseline.obj"
    input="$root/$run/$name-mattopo-baseline/original.ma"
    awk '/^v /{v[++n]=$2" "$3" "$4} /^f /{f[++m]="3 "($2-1)" "($3-1)" "($4-1)} END{print "OFF";print n,m,0;for(i=1;i<=n;i++)print v[i];for(i=1;i<=m;i++)print f[i]}' "$source" > "$out/source.off"
    target=$(awk 'NR==1{print int(($1+1)/2); exit}' "$input")
    cd "$out"
    code=0
    /usr/bin/time -v -o resources.txt timeout 300 "$binary" source.off "$input" "$target" >stdout.log 2>stderr.log || code=$?
    echo "$code" > exit-code.txt
    if [[ $code == 0 ]]; then cp export_half*.ma result.ma; fi
    cd "$root"
done
