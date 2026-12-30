# TZ Screen-Control 1.2.0 — brillo, color y nitidez para cualquier monitor DDC/CI en KDE Plasma 6

**Publicación lista para GitHub Releases / Reddit / blog.** Adjunta `dist/control-de-pantalla-1.2.0.tar.gz` + `dist/SHA256SUMS.txt` a la release y pega este texto (o la versión corta del final).

---

## Qué es

**TZ Screen-Control** es una alternativa libre a `ddcui` y `vdu_controls` para KDE Plasma 6 (Wayland y X11). Funciona con **cualquier monitor DDC/CI** detectado por `ddcutil`: lee las capacidades MCCS de cada pantalla y adapta la interfaz a lo que realmente soporta, sin perfiles hardcodeados por modelo.

Incluye una interfaz propia con **15 temas de color** y **9 estilos tipográficos**, y añade dos efectos de KWin para lo que el monitor no puede hacer por DDC/CI: saturación/tono y nitidez en todo el escritorio.

![TZ Screen-Control — Neón Cian](docs/screenshots/cyan-1.2.0.png)

## Novedades de la 1.2.0

- **Alemán**: la interfaz ya está traducida a 7 idiomas (español, inglés, alemán, portugués, francés, italiano y ruso), con nombres nativos en el selector.
- **Estilos tipográficos**: selector **ESTILO** con Neón, Orbitron, Rajdhani, Terminal (monoespaciada), Compacto, Clásico, Amplio, Mono Grande y Minimalista. Cambian fuente, tamaños y espaciado sin tocar los colores.
- **Modo recogido**: panel compacto y desplazable para ajustar sin cubrir la pantalla; se recuerda al abrir la app y se restaura al expandir.
- **15 temas de color**: además de Neón Cian y Synthwave, Matrix, Ámbar Solar, Aurora, Crimson, Océano, Bosque, Lavanda, Cobre, Grafito y Blanco, más Turquesa, Fucsia y Lima.
- **Icono**: un monitor con el TZ en verde Matrix y un slider dentro de la pantalla (SVG + PNG 256/128/48) para el menú, la ventana y la release.
- **Perfiles**: exportar/importar JSON, aplicar el perfil a todos los monitores y restablecer todos los monitores (con confirmación).
- **Diagnóstico**: botón **Diagnóstico** en el pie y `control-pantalla --doctor` para revisar ddcutil, permisos I2C, monitores, efectos KWin, HDR y configuración; el informe se puede copiar o guardar.
- **Actualizaciones**: botón **Actualizaciones** para comprobar releases de GitHub, verificar el SHA-256 del tarball, instalar con copia de seguridad y reiniciar; en un repositorio de desarrollo se aborta para no tocar el trabajo local.

### Ya incluida desde la 1.1.0

- **Perfiles con nombre**: sección **PERFILES** para guardar/cargar/borrar perfiles del estado actual (brillo, contraste, temperatura/RGB, saturación/tinte, color y nitidez de software).
- **Atrás / Adelante** (◀/▶ en el pie): deshacer/rehacer los últimos cambios.
- **HDR**: detección del modo HDR de la sesión (KWin/Wayland) con indicador y toggle cuando el entorno lo permite.
- **DDC/CI multi-monitor**: detección automática con `ddcutil detect --brief`, selector de monitor y lectura de `ddcutil capabilities` para mostrar solo lo que cada pantalla soporta.
- **Monitor**: brillo (`0x10`), contraste (`0x12`), saturación (`0x8A`) y tinte (`0x90`) por hardware si existen, preset de color (`0x14`), temperatura 3000–10000 K y RGB manual (`0x16`/`0x18`/`0x1A`).
- **Modo Usuario auto-aprendido**: la app prueba y verifica qué valor de `VCP 0x14` activa el modo Usuario y lo guarda por monitor. Funciona con rarezas de firmware (por ejemplo, el MSI G27CQ4 E2 / FALCON lee `0x0B` como User 1 pero necesita escribir `0x0A`).
- **Color y nitidez por software (KWin)**: `kwin4_effect_color_tune` (saturación 0–200 %, tono −180° a +180°) y `kwin4_effect_sharpener` (nitidez 0–150 %, radio 0.5–5.0, Unsharp Mask / AMD CAS / convolución 3×3), con carga/descarga automática al mover los sliders.
- **Interfaz**: 15 temas, tipografías Orbitron y Rajdhani incluidas (SIL OFL 1.1), configuración persistente en `~/.config/control-pantalla/config.json`.

## Instalación

### Requisitos

- Linux con KDE Plasma 6 / KWin 6 y Python 3.10+.
- `ddcutil` 2.x o 3.x.
- PyQt6 (paquete del sistema o el instalador crea un venv local).
- Para los efectos KWin: `cmake`, `ninja`, `extra-cmake-modules`, `kwin` (cabeceras) y Frameworks KF6 de desarrollo. En Arch/CachyOS:

```bash
sudo pacman -S --needed base-devel cmake ninja extra-cmake-modules \
    ddcutil python-pyqt6 kwin kconfig kconfigwidgets kcoreaddons kwindowsystem \
    ki18n kglobalaccel kcmutils qt6-base qt6-tools
```

En Debian/Ubuntu los nombres habituales son `ddcutil`, `python3-pyqt6`, `cmake`, `ninja-build`, `extra-cmake-modules` y los paquetes de desarrollo de KWin/KF6 (`libkf6*-dev`, `kwin-dev`).

### Instalar desde el tarball o el repositorio

```bash
tar -xzf control-de-pantalla-1.2.0.tar.gz
cd control-de-pantalla-1.2.0

# App + efectos KWin (pide permisos de administrador para copiar los plugins a /usr)
./scripts/install.sh

# Solo la app (sin efectos de software)
./scripts/install.sh --no-effects

# Solo los efectos KWin
./scripts/install.sh --effects-only
```

El instalador deja:

- App en `~/.local/share/control-pantalla/`
- Lanzador `~/.local/bin/control-pantalla` y entrada de menú **TZ Screen-Control**
- Icono en `~/.local/share/icons/hicolor/scalable/apps/control-pantalla.svg`
- Plugins KWin en `/usr/lib/qt6/plugins/kwin/effects/...` y shaders en `/usr/share/kwin/shaders/` y `~/.local/share/kwin/shaders/`

### Permisos DDC/CI

Si `ddcutil detect --brief` da error de permisos sobre `/dev/i2c-*`:

```bash
ls -l /dev/i2c-*
sudo usermod -aG i2c "$USER"    # o el grupo que tenga tu /dev/i2c-*, p. ej. video
# Cierra sesión y vuelve a entrar
```

También hay una regla udev de ejemplo en `packaging/60-ddcutil-i2c.rules`. Comprueba con:

```bash
ddcutil detect --brief
ddcutil capabilities
```

## Uso

1. Abre **TZ Screen-Control** desde el menú o ejecuta `control-pantalla`.
2. Si tienes varios monitores, elige uno en **MONITOR** (en la cabecera).
3. Ajusta **Brillo**, **Contraste**, **Preset color**, **Temperatura** o **RGB** en la columna izquierda.
4. Usa **COLOR · SOFTWARE (KWIN)** para saturación y tono del escritorio, y **NITIDEZ · KWIN** para el filtro de nitidez.
5. **SINCRONIZAR** vuelve a detectar monitores y relee valores y efectos.
6. Cambia de idioma con **IDIOMA** y de tipografía con **ESTILO**; ambas opciones se guardan. El botón **Recogido** reduce la ventana a un panel desplazable.

Si un control no está soportado por tu monitor, aparece desactivado u oculto con una nota indicando el código VCP que falta.

## Notas de la build 1.2.0

- **Compilación de efectos**: `kwin4_effect_sharpener` y `kwin4_effect_color_tune` se compilan contra las cabeceras de tu KWin/KF6/Qt y se instalan en `/usr`. No se envían binarios genéricos porque la ABI de KWin cambia entre versiones de Plasma; tras una actualización grande de KDE conviene ejecutar `./scripts/install.sh --effects-only`.
- **Origen del sharpener**: adaptación de [`gnuts/kwin-effects-sharpener`](https://github.com/gnuts/kwin-effects-sharpener) v0.4.1 (GPL-3.0-or-later, © 2026 Matthias Nüßle). Cambios: lista `WindowClasses` vacía = todas las ventanas (antes = ninguna) y eliminado `Id` del `metadata.json` para KWin 6.8.
- **`kwin4_effect_color_tune`**: efecto propio (GPL-3.0-or-later) con shader YIQ para saturación y rotación de tono.
- **Temperatura de color**: se calcula con una tabla de ganancias RGB relativa a 6500 K. El neutro y el máximo por canal se leen del monitor y se guardan por modelo/serie/connector en `config.json`, de modo que funciona con monitores de 0–100, 0–255 o cualquier rango.
- **Aprendizaje del preset Usuario**: la primera vez se prueban los códigos de usuario declarados en `ddcutil capabilities` y alternativas (p. ej. `0x0B → 0x0A`), verificando la lectura de `VCP 0x14`; el resultado se guarda para los siguientes arranques. Puede tardar unos segundos la primera vez.
- **Privacidad**: la app no usa red ni telemetría; solo ejecuta `ddcutil`, `kreadconfig6`/`kwriteconfig6` y `qdbus6` locales.
- **Tests**: `python3 -m unittest discover -s tests -v` cubre parsers de `ddcutil`, Kelvin ↔ RGB, paridad de los 7 idiomas y la estructura de los 15 temas/9 estilos.
- **Verificado en**: CachyOS, KDE Plasma 6.8.4 / KWin 6.8.4 (Wayland), Python 3.14, PyQt6 6.12, ddcutil 3.0.2, monitor MSI G27CQ4 E2 (firmware FALCON) por DisplayPort. El resto de monitores DDC/CI deberían funcionar mediante detección de capacidades, aunque aún no se han probado todos los modelos.

## Limitaciones conocidas

- La temperatura y el RGB por DDC/CI requieren que el monitor exponga `0x16`/`0x18`/`0x1A`. Si solo ofrece presets, usa el combo **Preset color** o el color por software.
- La saturación/tinte por hardware (`0x8A`/`0x90`) no existe en todos los monitores; en ese caso se usan los ajustes de software de KWin.
- Los efectos KWin están pensados para KDE Plasma 6; en otros entornos (GNOME, XFCE...) la app DDC/CI funciona, pero los controles de software aparecen desactivados.
- El perfil del monitor se guarda por `modelo + serie/connector`; si cambias de puerto en un monitor sin serie, se creará un perfil nuevo.

## Capturas

| Neón Cian | Synthwave |
| --- | --- |
| ![Neón Cian](docs/screenshots/cyan-1.2.0.png) | ![Synthwave](docs/screenshots/synthwave-1.2.0.png) |

## Descarga y verificación

- `control-de-pantalla-1.2.0.tar.gz` — código fuente + assets + scripts.
- `SHA256SUMS.txt` — suma SHA-256 del tarball.

```bash
sha256sum -c SHA256SUMS.txt
```

## Licencia y créditos

- **GPL-3.0-or-later** (ver `LICENSE`).
- Sharpener basado en `gnuts/kwin-effects-sharpener` de Matthias Nüßle (GPL-3.0-or-later).
- Fuentes Orbitron y Rajdhani bajo SIL Open Font License 1.1 (licencias en `assets/fonts/licenses/`).

---

### Versión corta para redes

> **TZ Screen-Control 1.2.0** — alternativa a ddcui/vdu_controls para KDE Plasma 6. Brillo, contraste, presets, temperatura RGB y RGB manual por DDC/CI para **cualquier monitor**, más saturación/tono y nitidez (Unsharp Mask, AMD CAS, convolución) en todo el escritorio con efectos de KWin. **15 temas, 7 idiomas, 9 estilos tipográficos y modo recogido**, con detección automática de monitores y aprendizaje del modo Usuario. GPL-3.0. Descarga, instrucciones y notas de build: [enlace a la release]
