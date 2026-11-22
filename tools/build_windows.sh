#!/bin/sh
# Cross-build the port and its static dependencies. Does not launch any program.
set -eu
cd "$(dirname "$0")/.."
root=$(pwd)
toolchain="$root/cmake/mingw64.cmake"
cmake -S third_party/eval/SDL -B build/SDL-windows -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$toolchain" -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$root/work/deps/SDL-windows" \
    -DSDL_SHARED=OFF -DSDL_STATIC=ON -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF -DSDL_TEST_LIBRARY=OFF
cmake --build build/SDL-windows --parallel 4
cmake --install build/SDL-windows
cmake -S third_party/eval/zlib -B build/zlib-windows -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$toolchain" -DCMAKE_BUILD_TYPE=Release
cmake --build build/zlib-windows --target zlibstatic --parallel 4
cmake -E copy third_party/eval/zlib/zlib.h build/zlib-windows/zlib.h
mkdir -p work/astal/gen
python3 third_party/eval/satrecomp/tools/gamecfg.py --header work/astal/gen/game_info.h astal
cmake -S third_party/eval/satrecomp -B build/astal-windows -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$toolchain" -DCMAKE_BUILD_TYPE=Release \
    -DGAME=astal -DGAME_DIR="$root/games/astal" -DWORK_DIR="$root/work/astal" \
    -DSDL3_DIR="$root/work/deps/SDL-windows/lib/cmake/SDL3" \
    -DZLIB_INCLUDE_DIR="$root/build/zlib-windows" \
    -DZLIB_LIBRARY="$root/build/zlib-windows/libzlibstatic.a"
cmake --build build/astal-windows --parallel 4
if [ -n "${ASTAL_MINGW_ROOT:-}" ]; then
    compiler="$ASTAL_MINGW_ROOT/bin/x86_64-w64-mingw32-g++-posix"
else
    compiler=x86_64-w64-mingw32-g++
fi
for dll in libgcc_s_seh-1.dll libstdc++-6.dll libwinpthread-1.dll; do
    source=$("$compiler" -print-file-name="$dll")
    [ -f "$source" ] || { echo "Cannot find $dll" >&2; exit 1; }
    cp "$source" build/astal-windows/
done
