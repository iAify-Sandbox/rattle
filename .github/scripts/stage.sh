#!/bin/bash
# Runs one stage of rattle/bootstrap.sh so that a stage fits in one GitHub-hosted job (6 h limit).
# Usage: stage.sh 1|2|3|4|5   (stage 1 includes stage 0). Mirrors rattle/bootstrap.sh without a given compiler.
set -euo pipefail
cd "$(dirname "$0")/../../rattle"
source bootstrap/steps.sh
export ANTT_CACHE_DIR=$PWD/build/stage1/antt-cache
# Every job runs on a fresh runner, so install the musl target for the toolchain pinned by ../antt each time.
(cd ../antt && rustup target add $musl)

case "$1" in
  1)
    rm -rf build/stage{1..5}
    rm -f build/rattle
    mkdir -p build/stage{1..5}
    build_antt
    generate_sources
    bootstrap/mounts/generate.sh
    compile_with_antt build/stage1/bootstrap
    ;;
  2)
    # Later jobs build offline, so fetch crates now (the registry is not carried between jobs).
    env -C ../antt cargo fetch --locked --target $musl
    compile_with_prover build/stage1/bootstrap build/stage2
    build_image
    link build/stage1/bootstrap build/stage2 rattle --image $image
    ;;
  3)
    env -C ../antt cargo fetch --locked --target $musl
    optimize build/stage2/rattle build/stage3
    link build/stage2/rattle build/stage3 rattle --image $image
    ;;
  4|5)
    optimize build/stage$(($1 - 1))/rattle build/stage$1 -O3 --profile compiler/cli/rattle/profile.txt
    link build/stage$(($1 - 1))/rattle build/stage$1 rattle --image $image
    if [ "$1" = 5 ]; then
      diff --recursive --brief build/stage4 build/stage5
      install build/stage5/rattle build/rattle
      sha256sum build/rattle
    fi
    ;;
esac
