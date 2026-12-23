#!/bin/sh
# Build ./calculator. cairo, FreeType, HarfBuzz, xkbcommon, GLib, MPFR and MPC are linked from the runtime libraries every
# desktop already has: no -dev packages are needed. Their link names are made here, outside the
# package, because the Blood loader only reads a package's own regular files.
set -eu
cd "$(dirname "$0")"
links="${XDG_CACHE_HOME:-$HOME/.cache}/calculator/link"
mkdir -p "$links"
for lib in glib-2.0:0 cairo:2 freetype:6 harfbuzz:0 xkbcommon:0 mpfr:6 mpc:3; do
    name="lib${lib%%:*}.so"
    path=$(/sbin/ldconfig -p | awk -v so="$name.${lib##*:}" '$1 == so && /x86-64|AArch64/ { print $NF; exit }')
    [ -n "$path" ] || { echo "missing $name.${lib##*:}: install the runtime library" >&2; exit 1; }
    [ "$(readlink "$links/$name")" = "$path" ] || ln -sf "$path" "$links/$name"
done
export LIBRARY_PATH="$links${LIBRARY_PATH:+:$LIBRARY_PATH}"
case "${1:-build}" in
    build) exec blood build calculator.main -o calculator ;;
    test) shift; exec blood test "$@" ;;
    *) echo "usage: $0 [build|test [ARGS]]" >&2; exit 2 ;;
esac
