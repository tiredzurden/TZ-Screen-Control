#!/usr/bin/env bash
# Desinstala Control de Pantalla.
# Uso:
#   scripts/uninstall.sh                 # app (deja la configuración)
#   scripts/uninstall.sh --with-effects  # app + efectos KWin de /usr (requiere root)
#   scripts/uninstall.sh --purge         # app + configuración del usuario
set -euo pipefail

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/control-pantalla"
BIN_DIR="$HOME/.local/bin"
WRAPPER="$BIN_DIR/control-pantalla"
DESKTOP_FILE="$DATA_HOME/applications/control-pantalla.desktop"
ICON_PATH="$DATA_HOME/icons/hicolor/scalable/apps/control-pantalla.svg"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/control-pantalla"
KSHARE="$HOME/.local/share/kwin/shaders"

WITH_EFFECTS=0
PURGE=0
while [ $# -gt 0 ]; do
    case "$1" in
        --with-effects) WITH_EFFECTS=1; shift ;;
        --purge) PURGE=1; shift ;;
        -h|--help) sed -n '2,6p' "$0"; exit 0 ;;
        *) echo "Opción desconocida: $1" >&2; exit 2 ;;
    esac
done

run_root() {
    if [ "$(id -u)" -eq 0 ]; then "$@"; return; fi
    if command -v sudo >/dev/null 2>&1 && sudo -n true >/dev/null 2>&1; then sudo "$@"; return; fi
    if command -v pkexec >/dev/null 2>&1; then pkexec "$@"; return; fi
    if command -v sudo >/dev/null 2>&1; then sudo "$@"; return; fi
    echo "ERROR: se necesitan permisos de administrador." >&2
    return 1
}

rm -f "$WRAPPER" "$DESKTOP_FILE" "$ICON_PATH"
rm -rf "$APP_DIR" "$KSHARE/sharpener" "$KSHARE/color_tune"
if [ "$PURGE" -eq 1 ]; then
    rm -rf "$CONFIG_DIR"
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$DATA_HOME/applications" >/dev/null 2>&1 || true
fi

if [ "$WITH_EFFECTS" -eq 1 ]; then
    echo "==> Eliminando plugins y shaders de KWin de /usr"
    run_root rm -f \
        /usr/lib/qt6/plugins/kwin/effects/plugins/kwin4_effect_sharpener.so \
        /usr/lib/qt6/plugins/kwin/effects/plugins/kwin4_effect_color_tune.so \
        /usr/lib/qt6/plugins/kwin/effects/configs/kwin_sharpener_config.so \
        /usr/share/kwin/shaders/sharpener/*.frag \
        /usr/share/kwin/shaders/color_tune/color.frag
fi

echo "Desinstalación completada."
[ "$PURGE" -eq 1 ] || echo "La configuración de usuario se conserva en $CONFIG_DIR (usa --purge para borrarla)."
