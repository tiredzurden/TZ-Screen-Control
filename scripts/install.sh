#!/usr/bin/env bash
# Instala TZ Screen-Control en ~/.local y (opcionalmente) los efectos KWin en /usr.
# Uso:
#   scripts/install.sh                # app + intenta compilar e instalar efectos KWin
#   scripts/install.sh --no-effects   # solo la app (funciona sin los efectos)
#   scripts/install.sh --effects-only # solo compila e instala los efectos KWin
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/control-pantalla"
BIN_DIR="$HOME/.local/bin"
WRAPPER="$BIN_DIR/control-pantalla"
DESKTOP_DIR="$DATA_HOME/applications"
DESKTOP_FILE="$DESKTOP_DIR/control-pantalla.desktop"
ICON_DIR="$DATA_HOME/icons/hicolor/scalable/apps"
ICON_PATH="$ICON_DIR/control-pantalla.svg"

INSTALL_EFFECTS=1
ONLY_EFFECTS=0

usage() {
    sed -n '2,7p' "$0"
}

while [ $# -gt 0 ]; do
    case "$1" in
        --no-effects) INSTALL_EFFECTS=0; shift ;;
        --effects-only) ONLY_EFFECTS=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Opción desconocida: $1" >&2; usage >&2; exit 2 ;;
    esac
done

run_root() {
    if [ "$(id -u)" -eq 0 ]; then
        "$@"
        return
    fi
    if command -v sudo >/dev/null 2>&1 && sudo -n true >/dev/null 2>&1; then
        sudo "$@"
        return
    fi
    if command -v pkexec >/dev/null 2>&1; then
        pkexec "$@"
        return
    fi
    if command -v sudo >/dev/null 2>&1; then
        sudo "$@"
        return
    fi
    echo "ERROR: se necesitan permisos de administrador (root, sudo o pkexec)." >&2
    return 1
}

ensure_pyqt() {
    if [ -x "$APP_DIR/venv/bin/python" ] && "$APP_DIR/venv/bin/python" -c 'import PyQt6' >/dev/null 2>&1; then
        echo "PyQt6: usando el entorno virtual existente ($APP_DIR/venv)"
        return 0
    fi
    if [ -d "$APP_DIR/pylibs" ] && PYTHONPATH="$APP_DIR/pylibs${PYTHONPATH:+:$PYTHONPATH}" python3 -c 'import PyQt6' >/dev/null 2>&1; then
        echo "PyQt6: usando pylibs locales ($APP_DIR/pylibs)"
        return 0
    fi
    if python3 -c 'import PyQt6' >/dev/null 2>&1; then
        echo "PyQt6: usando el del sistema"
        return 0
    fi

    echo "==> PyQt6 no encontrado; creando un entorno virtual en $APP_DIR/venv"
    if ! python3 -m venv "$APP_DIR/venv"; then
        cat >&2 <<'EOF'
ERROR: no se pudo crear el entorno virtual (puede faltar python3-venv).
Instala PyQt6 con tu gestor de paquetes:
  Arch:        sudo pacman -S python-pyqt6
  Debian/Ubuntu: sudo apt install python3-pyqt6
  Fedora:      sudo dnf install python3-pyqt6
Vuelve a ejecutar este script.
EOF
        return 1
    fi
    if ! "$APP_DIR/venv/bin/python" -m pip install --upgrade pip >/dev/null 2>&1 \
        || ! "$APP_DIR/venv/bin/python" -m pip install -r "$ROOT/requirements.txt"; then
        echo "ERROR: falló pip al instalar PyQt6. Revisa tu conexión o instala python-pyqt6 del sistema." >&2
        return 1
    fi
}

install_app() {
    echo "==> Instalando TZ Screen-Control en $APP_DIR"
    install -d "$APP_DIR/fonts" "$BIN_DIR" "$DESKTOP_DIR" "$ICON_DIR"
    install -m 755 "$ROOT/control_pantalla.py" "$APP_DIR/control_pantalla.py"
    install -m 644 "$ROOT/i18n.py" "$APP_DIR/i18n.py"
    install -m 644 "$ROOT/ddc_core.py" "$APP_DIR/ddc_core.py"
    install -m 644 "$ROOT/update_core.py" "$APP_DIR/update_core.py"
    install -m 644 "$ROOT/assets/fonts/"*.ttf "$APP_DIR/fonts/"
    install -m 644 "$ROOT/assets/icons/control-pantalla.svg" "$APP_DIR/control-pantalla.svg"
    install -m 644 "$ROOT/assets/icons/control-pantalla.svg" "$ICON_PATH"

    ensure_pyqt

    cat > "$WRAPPER" <<'SH'
#!/bin/sh
APPDIR="${XDG_DATA_HOME:-$HOME/.local/share}/control-pantalla"
if [ -x "$APPDIR/venv/bin/python" ]; then
    exec "$APPDIR/venv/bin/python" "$APPDIR/control_pantalla.py" "$@"
fi
if [ -d "$APPDIR/pylibs" ]; then
    export PYTHONPATH="$APPDIR/pylibs${PYTHONPATH:+:$PYTHONPATH}"
fi
exec python3 "$APPDIR/control_pantalla.py" "$@"
SH
    chmod 755 "$WRAPPER"

    cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=TZ Screen-Control
Name[es]=TZ Screen-Control
Name[en]=TZ Screen-Control
Comment=Brillo, contraste, color, temperatura y nitidez para monitores DDC/CI
Exec="$WRAPPER"
Icon=$ICON_PATH
Terminal=false
Categories=Settings;HardwareSettings;
Keywords=monitor;pantalla;brillo;contraste;temperatura;color;saturacion;nitidez;ddc;ddcutil;
StartupNotify=true
EOF
    chmod 644 "$DESKTOP_FILE"
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true
    fi

    if ! command -v ddcutil >/dev/null 2>&1; then
        echo "AVISO: no se encontró ddcutil. Instálalo con tu gestor de paquetes (Arch: ddcutil; Debian/Ubuntu: ddcutil)."
    fi
    echo "App instalada. Lanzador: $WRAPPER"
}

install_effects() {
    local stage="$ROOT/build/effects-stage"
    echo "==> Compilando efectos KWin (sharpener + color-tune)"
    if ! "$ROOT/scripts/build-effects.sh" --stage "$stage"; then
        cat >&2 <<'EOF'
AVISO: no se pudieron compilar los efectos KWin.
La app DDC/CI (brillo, contraste, color de monitor) funciona igualmente.
Para instalar los efectos más tarde, instala las dependencias de compilación
(cmake, ninja, extra-cmake-modules, cabeceras de KWin y KF6; ver README) y ejecuta:
  scripts/install.sh --effects-only
EOF
        return 1
    fi

    echo "==> Instalando plugins y shaders de KWin en /usr"
    if ! run_root cp -R "$stage/usr/." /usr/; then
        echo "AVISO: no se pudo copiar a /usr (permisos denegados)." >&2
        return 1
    fi

    install -d "$HOME/.local/share/kwin/shaders/sharpener" "$HOME/.local/share/kwin/shaders/color_tune"
    install -m 644 "$ROOT/kwin-effects/sharpener/src/shaders/"*.frag "$HOME/.local/share/kwin/shaders/sharpener/"
    install -m 644 "$ROOT/kwin-effects/color-tune/src/shaders/color.frag" "$HOME/.local/share/kwin/shaders/color_tune/"
    echo "Efectos KWin instalados: kwin4_effect_sharpener y kwin4_effect_color_tune"
    echo "Se cargan automáticamente al usarlos desde la app o al ajustarlos en"
    echo "Configuración del sistema → Gestión de ventanas → Efectos de escritorio."
}

if [ "$ONLY_EFFECTS" -eq 1 ]; then
    install_effects || exit 1
    exit 0
fi

install_app

EFFECTS_STATE="no instalados (revisa el aviso anterior)"
if [ "$INSTALL_EFFECTS" -eq 1 ]; then
    if install_effects; then
        EFFECTS_STATE="instalados"
    fi
else
    echo "==> Efectos KWin omitidos (--no-effects)"
    EFFECTS_STATE="omitidos en esta ejecución (--no-effects); si ya estaban instalados siguen disponibles"
fi

cat <<EOF

Instalación completada.
  App:      $WRAPPER
  Menú:     "TZ Screen-Control" (categoría Configuración)
  Config:   ${XDG_CONFIG_HOME:-$HOME/.config}/control-pantalla/config.json
  Efectos:  $EFFECTS_STATE

Comprobación rápida de DDC/CI:
  ddcutil detect --brief

Si ddcutil no detecta el monitor o da error de permisos:
  sudo usermod -aG i2c,video "\$USER"   # cierra sesión y vuelve a entrar
  (o instala packaging/60-ddcutil-i2c.rules en /etc/udev/rules.d/)
EOF
