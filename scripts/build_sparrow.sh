#!/usr/bin/env bash
# Build the patched sparrow on Linux or macOS, e.g. in Render's build step.
#
#   bash scripts/build_sparrow.sh            plain build + SIMD build (x86-64-v3, AVX2; x86-64 only)
#   bash scripts/build_sparrow.sh --simd     SIMD build only (a CPU without AVX2 then gets the fallback solver)
#
# Installs Rust with rustup when cargo is missing, clones sparrow into engines/sparrow at the commit the patch
# is made for, applies patches/sparrow-target-width.patch (skipped when already applied) and builds:
#   engines/sparrow/target/release/sparrow       plain
#   engines/sparrow/target-v3/release/sparrow    SIMD, ~1.7x faster; the solver uses it when the CPU has AVX2
# On Windows build by hand as in the README (GNU toolchain).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/engines/sparrow"
PATCH="$ROOT/patches/sparrow-target-width.patch"
URL="https://github.com/JeroenGar/sparrow.git"
COMMIT=6186a79
PLAIN=1
[ "${1:-}" = "--simd" ] && PLAIN=0

say() { echo "[build_sparrow] $*"; }

export PATH="${CARGO_HOME:-$HOME/.cargo}/bin:$PATH"
if ! command -v cargo >/dev/null 2>&1; then
    say "installing Rust (rustup, stable, minimal)"
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --no-modify-path
fi
say "$(cargo --version)"

if [ ! -d "$SRC/.git" ]; then
    say "cloning sparrow"
    git clone --quiet "$URL" "$SRC"
    git -C "$SRC" checkout --quiet "$COMMIT"
fi
cd "$SRC"
if git apply --check "$PATCH" 2>/dev/null; then
    say "applying the patch"
    git apply "$PATCH"
elif git apply --reverse --check "$PATCH" 2>/dev/null; then
    say "patch already applied"
else
    say "the patch does not apply to engines/sparrow: it should be a clean checkout of $COMMIT"
    exit 1
fi

if [ "$PLAIN" = 1 ]; then
    say "plain build"
    cargo build --release --features only_final_svg
fi
if [ "$(uname -m)" = "x86_64" ]; then
    say "SIMD build"
    RUSTC_BOOTSTRAP=1 RUSTFLAGS="-C target-cpu=x86-64-v3" CARGO_TARGET_DIR=target-v3 \
        cargo build --release --features only_final_svg,simd
elif [ "$PLAIN" = 0 ]; then
    say "not an x86-64 CPU: no SIMD build, doing the plain one"
    cargo build --release --features only_final_svg
fi

check() {    # the binary runs and knows --tune (an older patch does not)
    local help
    help="$("$1" --help)"
    if grep -q -- "--tune" <<<"$help"; then say "ok: $SRC/$1"; else say "$1 lacks --tune"; exit 1; fi
}
[ -x target/release/sparrow ] && check target/release/sparrow
if [ -x target-v3/release/sparrow ]; then
    if grep -qw avx2 /proc/cpuinfo 2>/dev/null; then check target-v3/release/sparrow
    else say "built target-v3/release/sparrow; this CPU has no AVX2, so it was not run"; fi
fi
