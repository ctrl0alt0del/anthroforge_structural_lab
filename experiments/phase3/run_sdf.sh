#!/usr/bin/env bash
set -euo pipefail
run=${1:?provide a fresh directory}
controls=${2:?provide the generated control directory}
mkdir -p "$(dirname "$run")"
mkdir "$run"
g++ -std=c++17 -O2 experiments/phase3/sdf.cpp -o "$run/sdf" -lmpfr -lgmp
for name in bent_plate branch curved_tube ring rib femur pelvis scapula; do
    "$run/sdf" "benchmarks/phase0-v2/meshes/$name/baseline.obj" "$run/$name.txt" 2>"$run/$name.log"
done
for name in sphere bulb_sweep; do
    "$run/sdf" "$controls/$name.obj" "$run/$name.txt" 2>"$run/$name.log"
done
