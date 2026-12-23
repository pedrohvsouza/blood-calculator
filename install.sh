#!/bin/sh
# Build Calculator and install it, with its icon and its entry in the applications menu.
set -eu
cd "$(dirname "$0")"

usage() {
    cat <<'END'
Usage: ./install.sh [OPTION…]

  --system       Install for every user, in /usr/local (asks for the sudo password)
  --prefix DIR   Install in DIR instead of ~/.local
  --uninstall    Remove what was installed there; settings are kept
  -h, --help     Show this help
END
}

fail() { echo "install.sh: $*" >&2; exit 1; }

id=org.blood.Calculator
prefix="$HOME/.local"
[ "$(id -u)" -ne 0 ] || prefix=/usr/local
as=
remove=
while [ $# -gt 0 ]; do
    case "$1" in
        --system) prefix=/usr/local; [ "$(id -u)" -eq 0 ] || as=sudo ;;
        --prefix) [ $# -gt 1 ] || fail "--prefix needs a folder"; prefix=$2; shift ;;
        --uninstall) remove=1 ;;
        -h|--help) usage; exit ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done
case "$prefix" in
    /*) ;;
    *) fail "the folder must be a full path: $prefix" ;;
esac
# They would need escaping in the menu entry.
case "$prefix" in *[!A-Za-z0-9/._@+-]*) fail "the folder can only have letters, digits and / . _ @ + -" ;; esac

program="$prefix/bin/calculator"
brush="$prefix/libexec/calculator-brush"
entry="$prefix/share/applications/$id.desktop"
icons="$prefix/share/icons/hicolor"
icon="$icons/scalable/apps/$id.svg"

# Menus notice by themselves sooner or later; this makes it sooner.
refresh() {
    if command -v update-desktop-database >/dev/null; then
        $as update-desktop-database -q "$prefix/share/applications" 2>/dev/null || true
    fi
    [ ! -d "$icons" ] || $as touch "$icons"
    if [ -f "$icons/icon-theme.cache" ] && command -v gtk-update-icon-cache >/dev/null; then
        $as gtk-update-icon-cache -q -t -f "$icons" || true
    fi
    # KDE's panel and menu only know the icon folders there were when they started, until told to look again.
    if [ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ] && command -v dbus-send >/dev/null; then
        dbus-send --session --type=signal /KIconLoader org.kde.KIconLoader.iconChanged int32:0 || true
    fi
}

if [ -n "$remove" ]; then
    [ -e "$entry" ] || fail "Calculator is not installed in $prefix"
    $as rm -f "$program" "$brush" "$entry" "$icon"
    refresh
    echo "Removed from $prefix. Your settings are still in ~/.config/calculator and ~/.local/share/calculator."
    exit
fi

# Another program may have such a common name.
if [ -e "$program" ] && [ ! -e "$entry" ]; then
    fail "$program already exists and is not this Calculator; remove it or choose another --prefix"
fi

if command -v blood >/dev/null; then
    ./build.sh
elif [ ! -x calculator ] || [ ! -x calculator-brush ]; then
    fail "Blood is not in the PATH: run ./build.sh as the user who has it, then try again"
fi

menu=$(mktemp)
trap 'rm -f "$menu"' EXIT
sed "s|^Exec=.*|Exec=$program|" "data/$id.desktop" > "$menu"
$as install -D -m 755 calculator-brush "$brush"
$as install -D -m 755 calculator "$program"
$as install -D -m 644 "$menu" "$entry"
$as install -D -m 644 "data/$id.svg" "$icon"
refresh

# Settings from when it was called blood-calculator.
for base in "${XDG_CONFIG_HOME:-$HOME/.config}" "${XDG_DATA_HOME:-$HOME/.local/share}"; do
    if [ -d "$base/blood-calculator" ] && [ ! -e "$base/calculator" ]; then
        mv "$base/blood-calculator" "$base/calculator"
    fi
done

echo "Installed in $prefix. Look for Calculator in the applications menu, or run: calculator"
case ":$PATH:" in
    *":$prefix/bin:"*) ;;
    *) echo "To run it by name in a terminal, add $prefix/bin to the PATH." ;;
esac
