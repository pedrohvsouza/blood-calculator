#!/bin/sh
# Build ./calc. GTK, libadwaita, MPFR and MPC are linked from the runtime libraries every GNOME
# desktop already has: no -dev packages are needed. Their link names are made here, outside the
# package, because the Blood loader only reads a package's own regular files.
set -eu
cd "$(dirname "$0")"
links="${XDG_CACHE_HOME:-$HOME/.cache}/blood-calculator/link"
mkdir -p "$links"
for lib in gtk-4:1 adwaita-1:0 pango-1.0:0 gio-2.0:0 gobject-2.0:0 glib-2.0:0 cairo:2 freetype:6 harfbuzz:0 xkbcommon:0 mpfr:6 mpc:3; do
    name="lib${lib%%:*}.so"
    path=$(/sbin/ldconfig -p | awk -v so="$name.${lib##*:}" '$1 == so && /x86-64|AArch64/ { print $NF; exit }')
    [ -n "$path" ] || { echo "missing $name.${lib##*:}: install the runtime library" >&2; exit 1; }
    [ "$(readlink "$links/$name")" = "$path" ] || ln -sf "$path" "$links/$name"
done
export LIBRARY_PATH="$links${LIBRARY_PATH:+:$LIBRARY_PATH}"
case "${1:-build}" in
    build) exec blood build calc.main -o calc ;;
    test) shift; exec blood test "$@" ;;
    *) echo "usage: $0 [build|test [ARGS]]" >&2; exit 2 ;;
esac
