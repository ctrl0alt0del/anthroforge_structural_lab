#!/usr/bin/env bash
# Execute with an ext4 scratch directory and copy evidence back to the project.
set -eu
root=$(pwd)
name=$1
bin=$(realpath "$2")
scratch=$(realpath -m "$3")/$name
output=$root/${4:-runs/phase1-final}/mattopo/$name
[[ ! -e "$scratch" && ! -e "$output/work" ]]
mkdir -p "$scratch/work" "$scratch/out"/{mat,tet,sph} "$output"
input=${5:-$root/runs/phase1-official/mattopo/$name/quality.msh}
cp "$input" "$scratch/quality.msh"
cd "$scratch/work"
export OMP_NUM_THREADS=4
printf '%q ' "$bin" "$scratch/quality.msh" 2048 non_cad 0.1 > command.txt
/usr/bin/time -v -o resources.txt timeout 1800 "$bin" "$scratch/quality.msh" 2048 non_cad 0.1 >stdout.log 2>stderr.log && code=0 || code=$?
echo "$code" > exit-code.txt
cp -r "$scratch/work" "$scratch/out" "$output/"
if [[ -e "$scratch/quality_sf.obj" ]]; then cp "$scratch/quality_sf.obj" "$output/"; fi
exit "$code"
