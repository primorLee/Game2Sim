#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
pin=75baad4273c9baa79bbafd158a96098831a96b3a
mkdir -p downloads
if [ ! -d downloads/menagerie/.git ]; then
  # A clean clone of just the four model directories, pinned to the reviewed revision.
  if [ -e downloads/menagerie ]; then
      echo 'Existing downloads/menagerie has no git metadata; use a clean directory.' >&2
      exit 1
  fi
  git init -q downloads/menagerie
  git -C downloads/menagerie remote add origin https://github.com/google-deepmind/mujoco_menagerie.git
  git -C downloads/menagerie sparse-checkout init --cone
  git -C downloads/menagerie sparse-checkout set fanuc_crx5ia universal_robots_ur5e universal_robots_ur10e robotiq_2f85
fi
git -C downloads/menagerie fetch --depth 1 --filter=blob:none origin "$pin"
git -C downloads/menagerie checkout --detach FETCH_HEAD
test "$(git -C downloads/menagerie rev-parse HEAD)" = "$pin"
