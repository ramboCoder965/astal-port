#!/bin/sh
# Build the native macOS port (Apple Silicon arm64 or Intel x86_64) using Metal via SDL 3.
set -eu
cd "$(dirname "$0")/.."
root=$(pwd)

if [ "$(uname -s)" != "Darwin" ]; then
    echo "build_macos.sh must be run on macOS (Darwin)." >&2
    exit 1
fi

# Build pinned SDL 3 from source if present and not yet installed under work/deps/SDL-macos.
if [ -d third_party/eval/SDL ] && [ ! -d "$root/work/deps/SDL-macos/lib/cmake/SDL3" ]; then
    cmake -S third_party/eval/SDL -B build/SDL-macos -G Ninja \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_OSX_DEPLOYMENT_TARGET=13.0 \
        -DCMAKE_INSTALL_PREFIX="$root/work/deps/SDL-macos" \
        -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF -DSDL_TEST_LIBRARY=OFF
    cmake --build build/SDL-macos --parallel "$(sysctl -n hw.ncpu)"
    cmake --install build/SDL-macos
fi

sdl_prefix=""
if [ -d "$root/work/deps/SDL-macos/lib/cmake/SDL3" ]; then
    sdl_prefix="$root/work/deps/SDL-macos"
elif command -v brew >/dev/null 2>&1 && brew --prefix sdl3 >/dev/null 2>&1; then
    sdl_prefix="$(brew --prefix sdl3)"
fi

make gen
cmake -S third_party/eval/satrecomp -B build/astal-macos -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=13.0 \
    -DGAME=astal -DGAME_DIR="$root/games/astal" -DWORK_DIR="$root/work/astal" \
    ${sdl_prefix:+-DCMAKE_PREFIX_PATH="$sdl_prefix"}
cmake --build build/astal-macos --parallel "$(sysctl -n hw.ncpu)"
echo "Built build/astal-macos/astal"
