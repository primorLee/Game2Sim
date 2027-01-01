#!/usr/bin/env bash
# Run from anywhere. This reads the log, never the live policy.
set -euo pipefail
cd "$(dirname "$0")/.."
plan=${1:-win}
case "$plan" in win|lose) ;; *) echo 'Choose win or lose' >&2; exit 2;; esac
clip="recordings/$plan-0.json.gz"
work="preview/movie-$plan"
mkdir -p "$work/frames"
python -m env.export "$clip"
cp preview/cache/{world.npy,robot.npz,scene.json} "$work/"
python video/timeline.py "$clip" "$plan" "$work/queue.json"
renderer="${BLENDER:-blender}"
"$renderer" -b --python-exit-code 1 -P video/replay.py -- \
  --cache "$work" --queue "$work/queue.json" --out "$work/frames" \
  --width 1600 --inset 416 --samples 12
python video/compose.py "$clip" "$plan" "$work" "$work/$plan.mp4" --target-mb 29 --preset veryslow
python video/validate.py "$clip" "$plan" "$work" "$work/$plan.mp4"
