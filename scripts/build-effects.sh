#!/usr/bin/env bash
# Compila los dos efectos de KWin (sharpener y color-tune) para KDE Plasma 6.
# Uso:
#   scripts/build-effects.sh [--stage DIR] [--no-color-tune] [--no-sharpener]
# Variables opcionales:
#   CMAKE=/ruta/cmake            (por defecto: cmake)
#   CMAKE_PREFIX_PATH=/ruta      (p. ej. si ECM/KF6 están en una prefijo local)
#   ECM_DIR=/ruta/ECM/cmake
#   BUILD_ROOT=/ruta/build       (por defecto: <repo>/build/effects)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STAGE=""
BUILD_SHARPENER=1
BUILD_COLOR=1

while [ $# -gt 0 ]; do
    case "$1" in
        --stage)
            STAGE="${2:-}"
            [ -n "$STAGE" ] || { echo "ERROR: --stage requiere un directorio" >&2; exit 2; }
            shift 2
            ;;
        --no-color-tune)
            BUILD_COLOR=0
            shift
            ;;
        --no-sharpener)
            BUILD_SHARPENER=0
            shift
            ;;
        -h|--help)
            sed -n '2,12p' "$0"
            exit 0
            ;;
        *)
            echo "Opción desconocida: $1" >&2
            exit 2
            ;;
    esac
done

CMAKE_BIN="${CMAKE:-cmake}"
if ! command -v "$CMAKE_BIN" >/dev/null 2>&1 && [ ! -x "$CMAKE_BIN" ]; then
    cat >&2 <<'EOF'
ERROR: no se encontró cmake.
Instálalo con tu gestor de paquetes (Arch: sudo pacman -S cmake ninja extra-cmake-modules;
Debian/Ubuntu: sudo apt install cmake ninja-build extra-cmake-modules).
EOF
    exit 1
fi

if [ -z "${CMAKE_PREFIX_PATH:-}" ] && [ -z "${ECM_DIR:-}" ]; then
    ECM_FOUND=0
    for d in /usr/share/ECM/cmake /usr/lib/cmake/ECM /usr/lib64/cmake/ECM /usr/local/share/ECM/cmake; do
        if [ -f "$d/ECMConfig.cmake" ]; then
            ECM_FOUND=1
            break
        fi
    done
    if [ "$ECM_FOUND" -ne 1 ]; then
        cat >&2 <<'EOF'
ERROR: no se encontró Extra CMake Modules (ECMConfig.cmake).
Instala el paquete extra-cmake-modules (Arch: extra-cmake-modules; Debian/Ubuntu: extra-cmake-modules)
o indica su ruta con ECM_DIR=/ruta/ECM/cmake o CMAKE_PREFIX_PATH=/ruta/prefijo.
EOF
        exit 1
    fi
fi

CMAKE_ARGS=(-DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr)
if command -v ninja >/dev/null 2>&1; then
    CMAKE_ARGS+=(-G Ninja)
fi
if [ -n "${CMAKE_PREFIX_PATH:-}" ]; then
    CMAKE_ARGS+=(-DCMAKE_PREFIX_PATH="$CMAKE_PREFIX_PATH")
fi
if [ -n "${ECM_DIR:-}" ]; then
    CMAKE_ARGS+=(-DECM_DIR="$ECM_DIR")
fi

BUILD_ROOT="${BUILD_ROOT:-$ROOT/build/effects}"
mkdir -p "$BUILD_ROOT"
if [ -n "$STAGE" ]; then
    rm -rf "$STAGE"
    mkdir -p "$STAGE"
fi

JB="$(nproc 2>/dev/null || echo 2)"
COMPONENTS=()
[ "$BUILD_SHARPENER" -eq 1 ] && COMPONENTS+=(sharpener)
[ "$BUILD_COLOR" -eq 1 ] && COMPONENTS+=(color-tune)

for component in "${COMPONENTS[@]}"; do
    src="$ROOT/kwin-effects/$component"
    build="$BUILD_ROOT/$component"
    echo "==> Configurando $component"
    "$CMAKE_BIN" -S "$src" -B "$build" "${CMAKE_ARGS[@]}"
    echo "==> Compilando $component"
    "$CMAKE_BIN" --build "$build" -j "$JB"
    if [ -n "$STAGE" ]; then
        echo "==> Instalando $component en $STAGE (staging)"
        DESTDIR="$STAGE" "$CMAKE_BIN" --install "$build"
    fi
done

if [ -n "$STAGE" ]; then
    echo "Build completado. Contenido instalable en: $STAGE"
    find "$STAGE" -type f -printf '  %P\n' | sort
else
    echo "Build completado. Usa --stage DIR o scripts/install.sh para instalar."
fi
