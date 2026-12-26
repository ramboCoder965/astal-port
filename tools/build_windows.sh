#!/bin/sh
# Cross-build the port and its static dependencies. Does not launch any program.
set -eu
cd "$(dirname "$0")/.."
root=$(pwd)
toolchain="$root/cmake/mingw64.cmake"
if [ -d third_party/eval/SDL ]; then
    cmake -S third_party/eval/SDL -B build/SDL-windows -G Ninja \
        -DCMAKE_TOOLCHAIN_FILE="$toolchain" -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX="$root/work/deps/SDL-windows" \
        -DSDL_SHARED=OFF -DSDL_STATIC=ON -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF -DSDL_TEST_LIBRARY=OFF
    cmake --build build/SDL-windows --parallel "${JOBS:-4}"
    cmake --install build/SDL-windows
elif [ ! -d "$root/work/deps/SDL-windows/lib/cmake/SDL3" ]; then
    echo "Missing third_party/eval/SDL and prebuilt work/deps/SDL-windows" >&2
    exit 1
fi
if [ -d third_party/eval/zlib ]; then
    cmake -S third_party/eval/zlib -B build/zlib-windows -G Ninja \
        -DCMAKE_TOOLCHAIN_FILE="$toolchain" -DCMAKE_BUILD_TYPE=Release
    cmake --build build/zlib-windows --target zlibstatic --parallel "${JOBS:-4}"
    cmake -E copy third_party/eval/zlib/zlib.h build/zlib-windows/zlib.h
    zlib_include="$root/build/zlib-windows"
    zlib_lib="$root/build/zlib-windows/libzlibstatic.a"
elif [ -f "$root/work/deps/zlib-windows/lib/libzlibstatic.a" ]; then
    zlib_include="$root/work/deps/zlib-windows/include"
    zlib_lib="$root/work/deps/zlib-windows/lib/libzlibstatic.a"
else
    echo "Missing third_party/eval/zlib and prebuilt work/deps/zlib-windows" >&2
    exit 1
fi
# Use exactly the Linux translation settings and current block database.
make gen
cmake -S third_party/eval/satrecomp -B build/astal-windows -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$toolchain" -DCMAKE_BUILD_TYPE=Release \
    -DGAME=astal -DGAME_DIR="$root/games/astal" -DWORK_DIR="$root/work/astal" \
    -DSDL3_DIR="$root/work/deps/SDL-windows/lib/cmake/SDL3" \
    -DZLIB_INCLUDE_DIR="$zlib_include" \
    -DZLIB_LIBRARY="$zlib_lib"
cmake --build build/astal-windows --parallel "${JOBS:-4}"
if [ -n "${ASTAL_MINGW_ROOT:-}" ]; then
    compiler="$ASTAL_MINGW_ROOT/bin/x86_64-w64-mingw32-g++-posix"
else
    compiler=x86_64-w64-mingw32-g++-posix
fi
for dll in libgcc_s_seh-1.dll libstdc++-6.dll libwinpthread-1.dll; do
    source=$("$compiler" -print-file-name="$dll")
    [ -f "$source" ] || { echo "Cannot find $dll" >&2; exit 1; }
    cp "$source" build/astal-windows/
done
