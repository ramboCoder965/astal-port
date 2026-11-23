#!/bin/sh
# Fetch the reviewed revisions; all downloads and build products stay ignored.
set -eu
cd "$(dirname "$0")/.."
checkout() {
    name=$1 url=$2 revision=$3
    target="third_party/eval/$name"
    if [ ! -d "$target/.git" ]; then
        git clone --no-checkout --filter=blob:none "$url" "$target"
        git -C "$target" checkout --detach "$revision"
    fi
    actual=$(git -C "$target" rev-parse HEAD)
    [ "$actual" = "$revision" ] || { echo "Unexpected $name revision: $actual" >&2; exit 1; }
}
checkout satrecomp https://github.com/tmcleroy/satrecomp.git b258214c29e12186ba85e4a8984a0407ea9d9479
checkout saturnkit https://github.com/vs-sr-dev/saturnkit.git 3e03fb9f838b229d959f9f15f31b49fafbce4c04
checkout saturn-recomp https://github.com/callumjenkins/saturn-recomp.git 2c162134c6fb5eb1c66596d9c30226089aed33c5
checkout SDL https://github.com/libsdl-org/SDL.git f00dc919ca35b9756316e86c4777392de442f9b2
checkout zlib https://github.com/madler/zlib.git 51b7f2abdade71cd9bb0e7a373ef2610ec6f9daf
while IFS= read -r name || [ -n "$name" ]; do
    case "$name" in
        ''|'#'*) continue ;;
    esac
    patch="$(pwd)/tools/patches/$name"
    if git -C third_party/eval/satrecomp apply --check "$patch" 2>/dev/null; then
        git -C third_party/eval/satrecomp apply "$patch"
    else
        git -C third_party/eval/satrecomp apply --reverse --check "$patch"
    fi
done < "$(pwd)/tools/patches/series"
cmake -S third_party/eval/SDL -B build/SDL -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$(pwd)/work/deps/SDL" -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF
cmake --build build/SDL --parallel 4
cmake --install build/SDL
echo "Build with: CMAKE_PREFIX_PATH=$(pwd)/work/deps/SDL make"
