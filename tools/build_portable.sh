#!/bin/sh
# Build the port to run on other people's machines, from this one, with Zig's compiler (work/deps/zig):
#   tools/build_portable.sh linux         x86_64, glibc 2.35 or newer (Ubuntu 22.04 and later), with its own SDL
#   tools/build_portable.sh macos-arm64   Apple Silicon, macOS 13 or newer
#   tools/build_portable.sh macos-x86_64  Intel Macs, macOS 13 or newer
# The translated game code must be there (make gen), as for any build. Nothing is run. JOBS: how many at once.
# The macOS builds link SDL's own release (SDL3-3.4.20.dmg, unpacked to work/deps/SDL-dmg).
set -eu
cd "$(dirname "$0")/.."
root=$(pwd)
kind="${1:?linux, macos-arm64 or macos-x86_64}"
jobs="${JOBS:-8}"
zig="${ZIG:-$root/work/deps/zig/zig}"
base="${PORTABLE_BUILD_ROOT:-$root/build}" # (elsewhere, if there is little room here: some GB)
out="$base/portable-$kind"
export ZIG_GLOBAL_CACHE_DIR="${ZIG_GLOBAL_CACHE_DIR:-$base/zig-cache}"
mkdir -p "$out/tools" "$ZIG_GLOBAL_CACHE_DIR"
# (the same sums on every processor: no fused multiply-add)
flags="-ffp-contract=off -fno-sanitize=undefined"
case "$kind" in
linux) target="x86_64-linux-gnu.2.35"; flags="$flags -ffile-prefix-map=$root=. -idirafter /usr/include -idirafter /usr/include/x86_64-linux-gnu" ;;
macos-arm64) target="aarch64-macos.13.0" ;;
macos-x86_64) target="x86_64-macos.13.0" ;;
*) echo "Unknown build: $kind" >&2; exit 2 ;;
esac
wrap() {
    printf '#!/bin/sh\nexec "%s" %s "$@"\n' "$zig" "$2" > "$out/tools/$1"
    chmod +x "$out/tools/$1"
}
wrap cc "cc -target $target $flags"
wrap c++ "c++ -target $target $flags"
wrap ar ar
wrap ranlib ranlib
common="-G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_SCAN_FOR_MODULES=OFF -DCMAKE_C_COMPILER=$out/tools/cc -DCMAKE_CXX_COMPILER=$out/tools/c++
    -DCMAKE_AR=$out/tools/ar -DCMAKE_RANLIB=$out/tools/ranlib"
case "$kind" in
linux)
    # (the program finds its SDL beside it: bin/astal, lib/libSDL3.so.0)
    common="$common -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON -DCMAKE_INSTALL_RPATH=\$ORIGIN/../lib"
    ;;
macos-*)
    common="$common -DCMAKE_SYSTEM_NAME=Darwin -DCMAKE_SYSTEM_PROCESSOR=${kind#macos-} -DCMAKE_OSX_SYSROOT= -DCMAKE_OSX_DEPLOYMENT_TARGET=
        -DCMAKE_INSTALL_NAME_TOOL=/bin/true -DCMAKE_FIND_ROOT_PATH_MODE_LIBRARY=NEVER -DCMAKE_EXE_LINKER_FLAGS=-s"
    ;;
esac

cmake -S third_party/eval/zlib -B "$out/zlib" $common > "$out/zlib.log"
cmake --build "$out/zlib" --target zlibstatic --parallel "$jobs" >> "$out/zlib.log"
cp third_party/eval/zlib/zlib.h "$out/zlib/zlib.h"
zlib=$(find "$out/zlib" -maxdepth 1 -name '*.a' | head -1)

if [ "$kind" = linux ]; then
    cmake -S third_party/eval/SDL -B "$out/SDL-build" $common -DCMAKE_INSTALL_PREFIX="$out/SDL" -DCMAKE_INSTALL_LIBDIR=lib \
        -DCMAKE_LIBRARY_ARCHITECTURE=x86_64-linux-gnu -DSDL_SHARED=ON -DSDL_STATIC=OFF -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF -DSDL_TEST_LIBRARY=OFF > "$out/SDL.log"
    # (SDL leaves out what it does not find here, and says no more: none of these may be missing)
    for driver in 'Video drivers:.*wayland' 'Video drivers:.*x11' 'GPU drivers:.*vulkan' 'Audio drivers:.*alsa' 'Audio drivers:.*pipewire' \
        'Audio drivers:.*pulseaudio' 'Joystick drivers:.*hidapi'; do
        grep -q "$driver" "$out/SDL.log" || { echo "SDL would be built without $driver" >&2; exit 1; }
    done
    cmake --build "$out/SDL-build" --parallel "$jobs" >> "$out/SDL.log"
    cmake --install "$out/SDL-build" >> "$out/SDL.log"
    sdl="$out/SDL/lib/cmake/SDL3"
else
    # (the framework has no CMake files of its own for this)
    frameworks="$root/work/deps/SDL-dmg/SDL3/SDL3.xcframework/macos-arm64_x86_64"
    [ -d "$frameworks/SDL3.framework" ] || { echo "Missing $frameworks/SDL3.framework" >&2; exit 1; }
    sdl="$out/SDL"
    mkdir -p "$sdl"
    cat > "$sdl/SDL3Config.cmake" <<EOF
add_library(SDL3::SDL3 INTERFACE IMPORTED)
target_compile_options(SDL3::SDL3 INTERFACE "-F$frameworks")
target_link_options(SDL3::SDL3 INTERFACE "-F$frameworks" -framework SDL3 -Wl,-rpath,@executable_path/../Frameworks)
EOF
fi

# (libchdr's source as an earlier build downloaded it, if one did)
chdr=""
[ -d build/astal-dev/_deps/libchdr-src ] && chdr="$root/build/astal-dev/_deps/libchdr-src"
cmake -S third_party/eval/satrecomp -B "$out/astal" $common -DGAME=astal -DGAME_DIR="$root/games/astal" -DWORK_DIR="$root/work/astal" \
    -DSDL3_DIR="$sdl" -DZLIB_INCLUDE_DIR="$out/zlib" -DZLIB_LIBRARY="$zlib" \
    ${chdr:+-DFETCHCONTENT_SOURCE_DIR_LIBCHDR="$chdr"}
cmake --build "$out/astal" --parallel "$jobs"
echo "Built $out/astal/astal"
