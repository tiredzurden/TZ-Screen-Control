# TZ Screen-Control

<p align="center">
  <img src="assets/icons/control-pantalla-256.png" alt="Icono de TZ Screen-Control" width="96">
</p>

Aplicación de escritorio para **KDE Plasma 6 (Wayland/X11)** que controla cualquier monitor compatible con **DDC/CI** y añade ajustes de imagen por software mediante efectos de KWin.

Sustituye a herramientas como `ddcui` o `vdu_controls` con una interfaz propia, tematizable y traducible a siete idiomas (español, inglés, alemán, portugués, francés, italiano y ruso).

![TZ Screen-Control](docs/screenshots/cyan-1.2.0.png)

## Características

- **Detección automática de monitores** con `ddcutil detect --brief`:
  - Selector de monitor si hay más de uno.
  - Lee las capacidades MCCS de cada monitor (`ddcutil capabilities`) y muestra/oculta cada control según lo que soporte.
  - Respeta los máximos VCP reales de cada control (por ejemplo, RGB 0–100 o 0–255).
- **Brillo y contraste** por DDC/CI (`VCP 0x10`, `0x12`).
- **Saturación y tinte por hardware** (`VCP 0x8A`, `0x90`) si el monitor los soporta.
- **Preset de color** (`VCP 0x14`) leyendo los valores declarados por el monitor (sRGB, 6500 K, User 1, etc.).
- **Temperatura de color** (3000–10000 K) y **RGB manual** (`VCP 0x16`, `0x18`, `0x1A`):
  - La app **aprende automáticamente** cómo activar el modo Usuario de cada monitor, sin depender de un modelo concreto.
  - Escala las ganancias respecto al valor neutro y máximo reales del monitor.
  - Guarda el perfil aprendido por monitor (modelo + serie/connector) en `~/.config/control-pantalla/config.json`.
- **Color por software en todo el escritorio (KWin)**:
  - Saturación 0–200 % y tono −180° a +180°.
  - Efecto propio `kwin4_effect_color_tune` (shader de espacio YIQ).
- **Nitidez en todo el escritorio (KWin)**:
  - 0–150 % de intensidad, radio 0.5–5.0, tres algoritmos: **Unsharp Mask**, **AMD CAS** y **Convolución 3×3**.
  - Efecto `kwin4_effect_sharpener` (adaptado del proyecto GPL `gnuts/kwin-effects-sharpener`), configurable también desde *Configuración del sistema → Gestión de ventanas → Efectos de escritorio → Sharpen*.
- **Estilos tipográficos**: 9 estilos (Neón, Orbitron, Rajdhani, Terminal, Compacto, Clásico, Amplio, Mono Grande y Minimalista) con fuentes y espaciado distintos, independientes de los 15 temas de color.
- **Modo recogido**: panel compacto y desplazable para ajustar sin cubrir la pantalla.
- **Interfaz futurista** con 15 temas (Neón Cian, Synthwave, Matrix, Ámbar Solar, Aurora, Crimson, Océano, Bosque, Lavanda, Cobre, Grafito, Blanco, Turquesa, Fucsia y Lima) y fuentes Orbitron/Rajdhani incluidas.
- **Sin dependencias de Python fuera de PyQt6**: todo el acceso a DDC/CI se hace llamando a `ddcutil`.
- **Perfiles con nombre**: la sección **PERFILES** guarda el estado actual (brillo, contraste, temperatura/RGB, saturación/tinte, color y nitidez de software) como un perfil nombrado; carga, cambia y borra perfiles. También puedes exportar/importar perfiles en JSON, aplicar un perfil a todos los monitores y restablecer todos los monitores. Se guardan en `~/.config/control-pantalla/config.json`.
- **Atrás / Adelante** (en el pie): retrocede o avanza en el historial de cambios, es decir, deshace o redobla el último cambio aplicado.
- **HDR**: la app detecta el modo HDR de la sesión (KWin/Wayland) y muestra su estado en la cabecera. Si el entorno lo permite (por ejemplo, el compositor arrancó con `--enable-hdr` o la sesión expone un gestor de color Wayland), aparece el botón *Cambiar* para alternar el modo; en ese caso hay que reiniciar KWin para que el cambio surta efecto.

## Idiomas

La interfaz está traducida a **español**, **inglés**, **alemán**, **portugués**, **francés**, **italiano** y **ruso**. Se cambia desde el desplegable **IDIOMA** de la cabecera y la elección se guarda en `~/.config/control-pantalla/config.json`; el cambio se aplica al instante sin reiniciar la app.

### Estilos tipográficos

El desplegable **ESTILO** cambia la tipografía sin tocar los colores: **Neón** (Rajdhani + Orbitron), **Orbitron**, **Rajdhani**, **Terminal** (monoespaciada), **Compacto**, **Clásico** (DejaVu Sans), **Amplio**, **Mono Grande** y **Minimalista**. Cambia fuente, tamaños y espaciado, se guarda en `config.json` (`"style"`) y se aplica al instante. Los colores siguen gobernados por **TEMA**.

### Modo recogido

El botón de la cabecera (**Recogido** / **Expandir**) reduce la ventana a un panel estrecho con desplazamiento que mantiene los controles, para ajustar sin cubrir la pantalla. Al volver a pulsarlo se restaura el tamaño y la disposición anteriores, y la elección se guarda en la configuración (`compact`), también se aplica al abrir la app.

Los textos viven en `i18n.py` (bloques de idioma dentro de `STRINGS`). Para añadir un idioma: duplica un bloque, pon su código en `LANGUAGES` y añade sus traducciones con las mismas claves; el test `tests/test_i18n.py` falla si algún idioma le falta una.

## Capturas

| Neón Cian | Synthwave |
| --- | --- |
| ![Neón Cian](docs/screenshots/cyan-1.2.0.png) | ![Synthwave](docs/screenshots/synthwave-1.2.0.png) |

Estas capturas corresponden a la 1.2.0. Si cambias la interfaz, regréezalas y commitea los PNG; los enlaces son relativos y deben existir en la rama o etiqueta que estés publicando.

## Requisitos

### Para la app (DDC/CI)

- Linux con entorno de escritorio (probado en KDE Plasma 6.8 / KWin 6.8.4, Wayland).
- [`ddcutil`](https://www.ddcutil.com/) 2.x/3.x en el `PATH`:
  - Arch/CachyOS: `sudo pacman -S ddcutil`
  - Debian/Ubuntu: `sudo apt install ddcutil`
  - Fedora: `sudo dnf install ddcutil`
- Python 3.10 o superior con **PyQt6**:
  - Arch/CachyOS: `sudo pacman -S python-pyqt6`
  - Debian/Ubuntu: `sudo apt install python3-pyqt6`
  - Fedora: `sudo dnf install python3-pyqt6`
  - Alternativa: el instalador crea un entorno virtual con `pip install PyQt6` si no encuentra PyQt6 en el sistema.
- Acceso de lectura/escritura a `/dev/i2c-*` (ver [Permisos DDC/CI](#permisos-ddc-para-i2c)).

### Para compilar los efectos KWin (opcional)

Los ajustes de **Color · Software** y **Nitidez** necesitan dos plugins de KWin compilados para tu versión de KDE Plasma 6:

- `cmake` ≥ 3.20, `ninja` (o `make`), compilador C++20 (`g++`).
- `extra-cmake-modules` (ECM ≥ 6.0).
- Cabeceras de desarrollo de **KWin 6** (`kwin` en Arch incluye `/usr/include/kwin` y `/usr/lib/cmake/KWin`).
- Frameworks KDE 6: `kconfig`, `kconfigwidgets`, `kcoreaddons`, `kwindowsystem`, `ki18n`, `kglobalaccel`, `kcmutils`.
- Qt 6: `Core`, `Gui`, `Widgets`, `DBus`.

En Arch/CachyOS:

```bash
sudo pacman -S --needed base-devel cmake ninja extra-cmake-modules \
    kwin kconfig kconfigwidgets kcoreaddons kwindowsystem ki18n kglobalaccel kcmutils \
    qt6-base qt6-tools
```

> Los plugins se compilan contra las cabeceras de tu KWin y se instalan en `/usr/lib/qt6/plugins/kwin/effects/` y `/usr/share/kwin/shaders/`. No se distribuyen binarios genéricos porque la ABI de KWin cambia entre versiones.

## Instalación

```bash
git clone https://github.com/tiredzurden/TZ-Screen-Control.git
cd control-de-pantalla

# App + efectos KWin (pide permisos de administrador para copiar los plugins a /usr)
./scripts/install.sh

# Solo la app (sin efectos de software)
./scripts/install.sh --no-effects

# Solo compilar/instalar los efectos KWin
./scripts/install.sh --effects-only
```

El instalador:

1. Copia la app a `~/.local/share/control-pantalla/`.
2. Instala el lanzador `~/.local/bin/control-pantalla`, la entrada de menú y el icono.
3. Comprueba PyQt6; si falta, crea un venv local e instala `requirements.txt`.
4. Compila los efectos KWin en `build/effects-stage/`, los copia a `/usr` usando `sudo`/`pkexec` y copia los shaders a `~/.local/share/kwin/shaders/`.

Después abre **TZ Screen-Control** desde el menú de aplicaciones o ejecuta:

```bash
control-pantalla
```

Para desinstalar:

```bash
./scripts/uninstall.sh                 # app (conserva la configuración)
./scripts/uninstall.sh --purge         # app + configuración
./scripts/uninstall.sh --with-effects  # app + plugins/shaders de /usr (root)
```

## Permisos DDC para i2c

`ddcutil` necesita leer y escribir en `/dev/i2c-*`. Si `ddcutil detect --brief` falla con un error de permisos:

### Opción A: grupos del sistema (recomendado)

En muchos sistemas (Arch/CachyOS incluido) los dispositivos `/dev/i2c-*` pertenecen al grupo `i2c` o `video`:

```bash
# Comprueba el grupo real
ls -l /dev/i2c-*

# Añade tu usuario al grupo que corresponda (i2c, video, ...)
sudo usermod -aG i2c "$USER"    # o: sudo usermod -aG video "$USER"
# Cierra sesión y vuelve a entrar
```

### Opción B: regla udev

```bash
sudo groupadd -r i2c 2>/dev/null || true
sudo usermod -aG i2c "$USER"
sudo install -m 644 packaging/60-ddcutil-i2c.rules /etc/udev/rules.d/60-ddcutil-i2c.rules
sudo udevadm control --reload-rules && sudo udevadm trigger
# Cierra sesión y vuelve a entrar
```

Comprueba que todo está listo con:

```bash
ddcutil detect --brief
ddcutil capabilities
```

## Uso

- **MONITOR** (en la cabecera): si hay varios monitores DDC/CI, elige el que quieres controlar. La app recuerda el último usado.
- **SINCRONIZAR**: vuelve a detectar monitores (útil tras conectar/desconectar pantallas) y relee valores, capacidades y estado de los efectos KWin.
- **MONITOR · DDC/CI**:
  - Brillo y contraste.
  - Saturación DDC y Tinte DDC solo aparecen si el monitor declara `VCP 0x8A`/`0x90` y responden.
  - Los controles no soportados quedan desactivados con un tooltip indicando el código VCP que falta.
- **COLOR · MONITOR**:
  - **Preset color**: lista de presets `VCP 0x14` leída de las capacidades del monitor.
  - **Temperatura**: 3000–10000 K. Al moverla se calculan las ganancias RGB. La primera vez que se usa, la app entra en modo Usuario y aprende qué valor de `VCP 0x14` activa realmente ese modo en tu monitor.
  - **RGB manual**: sliders Rojo/Verde/Azul con el máximo real del monitor.
  - La temperatura se recalcula al mover RGB y viceversa.
  - Los botones rápidos *Cálido 4000 K*, *Neutro 6500 K* y *Frío 9000 K* ajustan la temperatura.
- **COLOR · SOFTWARE (KWIN)**:
  - Saturación (0–200 %), Tono (−180° a +180°) y botón *Neutro*.
  - Afecta a todas las ventanas de KDE Plasma mediante `kwin4_effect_color_tune`.
  - Si el efecto no está instalado, los controles se desactivan y la nota indica cómo instalarlo.
- **NITIDEZ · KWIN**:
  - Intensidad (0–150 %), algoritmo y radio (solo Unsharp Mask).
  - A 0 % el efecto se descarga por completo; a partir de 1 % se carga y se aplica a todas las ventanas (excepto escritorio y docks).
  - También se puede configurar desde *Configuración del sistema → Gestión de ventanas → Efectos de escritorio → Sharpen*.

### Perfiles con nombre

En la columna izquierda hay un grupo **PERFILES**:

- **Nombre** + **Guardar perfil**: guarda el estado actual de todos los ajustes (solo los visibles para el monitor seleccionado) como un perfil con ese nombre.
- El combo **Perfil** lista los perfiles guardados; seleccionar uno lo carga.
- **Cargar** aplica el perfil seleccionado; **Borrar** elimina el perfil seleccionado.

Los perfiles se guardan en `~/.config/control-pantalla/config.json` (clave `profiles`).

### Exportar, importar y aplicar a todos

- **Exportar** guarda todos los perfiles en un JSON con formato `tz-screen-control-profiles`; **Importar** lee ese formato y pide confirmación antes de sobrescribir nombres repetidos.
- **A todos** aplica el perfil seleccionado a cada monitor detectado y vuelve a mostrarlo en el monitor anterior. Los valores se adaptan a los rangos y a las capacidades de cada pantalla.
- **Restablecer todos** pide confirmación y aplica valores por defecto (brillo/contraste 70, saturación/tinte DDC 50, 6500 K, software 100 %/0°, nitidez 50 %/radio 1.0) a todos los monitores, incluido el actual.

Los perfiles son solo configuración de la app; no modifican los perfiles aprendidos de hardware por monitor.

### Diagnóstico

El botón **Diagnóstico** del pie ejecuta una comprobación del entorno: versión de la app y de PyQt6/Qt, `ddcutil`, dispositivos `/dev/i2c-*` y permisos de escritura, monitores detectados/capacidades, efectos KWin (Color Tune y Sharpener), estado HDR, configuración y fuentes. El informe se puede copiar o guardar y usa `[OK]`, `[WARN]` y `[ERROR]`.

También puedes lanzarlo desde terminal:

```sh
control-pantalla --doctor
```

Devuelve el informe por stdout y un código de salida distinto de cero si hay errores. `--version` muestra la versión.

### Actualizaciones

El botón **Actualizaciones** del pie consulta las releases públicas de `tiredzurden/control-de-pantalla` en GitHub. Si hay una versión nueva, muestra el changelog y permite **Descargar e instalar**. La instalación:

1. Descarga el tarball y `SHA256SUMS.txt`.
2. Verifica la suma SHA-256 antes de extraer.
3. Copia la aplicación a un temporal, comprueba que es un paquete válido y crea una copia de seguridad en `~/.local/share/.control-pantalla-backup-<fecha>`.
4. Reemplaza los archivos de la aplicación (no `pylibs`/`venv`) y reinicia el programa.

Solo funciona en una instalación por usuario escribible. Si estás en un repositorio de desarrollo (`.git`), se aborta para no sobrescribir tu trabajo; si la instalación es del sistema o no es escribible, usa el instalador o el paquete. Si la versión nueva añade dependencias, ejecuta `scripts/install.sh` después de actualizar. Mientras el repositorio no tenga releases, el botón indicará que aún no hay publicaciones.

### Atrás / Adelante

Los botones **◀ Atrás** y **▶ Adelante** recorren el historial de cambios: *Atrás* revierte el último cambio aplicado y *Adelante* lo vuelve a aplicar. Los cambios se registran al aplicar cada ajuste (los sliders tienen debounce, así que cada ajuste final genera un paso).

### Notas sobre el modo HDR

- La app muestra si la sesión está en modo HDR o no (o si no puede detectarlo).
- El modo HDR de KWin Wayland se activa al arrancar el compositor (`kwin_wayland --enable-hdr`); la app solo lo detecta y ofrece alternar el estado cuando el entorno lo permite. Al cambiar el modo hay que reiniciar KWin.
- Los efectos KWin (Color · Software y Nitidez) siguen aplicándose con normalidad en modo HDR.

### Notas sobre la temperatura de color

- El valor neutro de referencia (6500 K) se toma de las ganancias RGB que el monitor tenga en la primera lectura; por eso se guarda por monitor en `config.json` (`rgb_neutral`) junto con el máximo (`rgb_max`). Así funciona igual en monitores con RGB 0–100, 0–255 o con neutro 50/100.
- Si tu monitor aplica las ganancias RGB solo en modo Usuario, la app lo activa antes de escribirlas. En firmwares con comportamientos particulares (por ejemplo, el MSI G27CQ4 E2 con firmware FALCON, que lee `0x0B` como *User 1* pero necesita que se escriba `0x0A`), el aprendizaje automático prueba primero los valores de usuario declarados y luego alternativas hasta verificar la lectura de `VCP 0x14`.
- El perfil aprendido se puede borrar eliminando la entrada del monitor en `~/.config/control-pantalla/config.json` (o todo el archivo) y pulsando *SINCRONIZAR*.
- El primer cambio de temperatura en un monitor nuevo puede tardar unos segundos mientras aprende el preset Usuario; los siguientes son inmediatos.

### Notas sobre los efectos KWin

- `kwin4_effect_sharpener` es una adaptación de [gnuts/kwin-effects-sharpener](https://github.com/gnuts/kwin-effects-sharpener) v0.4.1 (GPL-3.0-or-later). Cambios respecto al original:
  - Lista `WindowClasses` vacía = aplicar a **todas** las ventanas normales (el original la interpretaba como "ninguna").
  - Eliminado el campo `Id` del `metadata.json` para evitar el aviso de KWin 6.8.
- `kwin4_effect_color_tune` es un efecto propio (GPL-3.0-or-later) que aplica saturación y rotación de tono en espacio YIQ a todas las ventanas.
- Los shaders se buscan en `~/.local/share/kwin/shaders/` y `/usr/share/kwin/shaders/`.
- Si un efecto no carga, revisa el log de KWin:
  ```bash
  journalctl --user -u plasma-kwin_wayland --since '5 min ago' | grep -iE 'kwin|shader|color_tune|sharpener'
  ```
- Al compilar los efectos tú mismo, la app detecta si están instalados mediante D-Bus (`isEffectSupported`). No hace falta reiniciar KWin tras instalarlos; se cargan al usar la app.

## Solución de problemas

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| `DDC/CI no disponible: Permission denied` | Tu usuario no puede acceder a `/dev/i2c-*` | Añade tu usuario al grupo `i2c`/`video` o instala la regla udev y vuelve a iniciar sesión. |
| `ddcutil no encontrado` | Falta el paquete | Instala `ddcutil` y pulsa *SINCRONIZAR*. |
| El monitor aparece pero brillo/contraste desactivados | El monitor no declara ni responde a `VCP 0x10`/`0x12` | Comprueba `ddcutil capabilities`; algunos monitores solo exponen DDC/CI en DisplayPort o con una opción del OSD activada. |
| La temperatura no cambia el color | El monitor no tiene ganancias RGB o el modo Usuario no se activa | Revisa `ddcutil capabilities`; usa el **Preset color** o los ajustes de **Color · Software**. Borra el perfil del monitor en `config.json` y vuelve a probar. |
| `Color · Software` o `Nitidez` desactivados | Efectos KWin no instalados | Ejecuta `./scripts/install.sh --effects-only` (requiere dependencias de compilación). |
| La app no arranca y menciona `PyQt6` | Falta PyQt6 o el venv | Instala `python-pyqt6` o vuelve a ejecutar `./scripts/install.sh`. |
| Un monitor nuevo no aparece | Está apagado, en suspensión o sin enlace DDC/CI | Enciéndelo, conecta el cable y pulsa *SINCRONIZAR*. |

## Publicación en GitHub

El remoto del proyecto es `https://github.com/tiredzurden/TZ-Screen-Control.git`. Para publicar:

1. Commit y push:
   ```sh
   git add -A
   git commit -m "docs: capturas actuales y enlaces de la release para 1.2.0"
   git push -u origin main
   ```
2. Etiqueta y release:
   ```sh
   git tag -a v1.2.0 -m "TZ Screen-Control 1.2.0"
   git push origin v1.2.0
   ```
   Si `v1.2.0` ya está publicada, no la recortes ni la muevas: corrige en una release nueva o crea una versión posterior (por ejemplo `v1.2.1`).
3. En GitHub: *Releases → Draft a new release*, selecciona `v1.2.0`, adjunta `dist/control-de-pantalla-1.2.0.tar.gz` y `dist/SHA256SUMS.txt`, y pega como texto `POST.md`.
4. Comprueba que la rama por defecto es `main` y que `LICENSE` está presente.

Para generar el tarball de release (incluido en la release):

```bash
./scripts/make-release.sh
```

Esto crea `dist/control-de-pantalla-<versión>.tar.gz` y `dist/SHA256SUMS.txt` (y ejecuta la suite de tests primero). El tarball incluye el icono SVG/PNG, las fuentes y los scripts, pero excluye `build/`, `dist/` y `__pycache__/`.

## Estructura del proyecto

```text
control-de-pantalla/
├── control_pantalla.py          # App PyQt6 (interfaz + DDC + KWin)
├── update_core.py               # Descarga/verificación/instalación de actualizaciones (sin PyQt)
├── i18n.py                      # Traducciones de los 7 idiomas (textos de la interfaz)
├── ddc_core.py                  # Lógica DDC/CI, parsers y temperatura (sin PyQt)
├── assets/
│   ├── fonts/                   # Orbitron y Rajdhani (SIL OFL 1.1)
│   └── icons/                   # Icono: monitor con TZ verde Matrix y slider (SVG + PNG 256/128/48)
│       ├── control-pantalla.svg
│       └── control-pantalla-{256,128,48}.png
├── kwin-effects/
│   ├── sharpener/               # Efecto KWin (fork de gnuts/kwin-effects-sharpener)
│   └── color-tune/              # Efecto KWin de saturación/tono
├── scripts/
│   ├── install.sh
│   ├── uninstall.sh
│   ├── build-effects.sh
│   └── make-release.sh
├── packaging/
│   ├── control-pantalla.desktop.in
│   └── 60-ddcutil-i2c.rules
├── tests/test_ddc_core.py
├── tests/test_update_core.py       # Versiones, releases, SHA-256 e instalación
├── tests/test_i18n.py            # Paridad de claves y formato de traducciones
├── tests/test_themes.py          # Temas: estructura y contraste de color
├── tests/test_styles.py          # Estilos tipográficos: claves y QSS
├── docs/screenshots/
├── POST.md                      # Texto para publicar la release
├── CHANGELOG.md
├── LICENSE                      # GPL-3.0-or-later
├── Makefile
├── requirements.txt
└── VERSION
```

`build/` y `dist/` se generan y están en `.gitignore`; no se suben al repositorio.

## Desarrollo y tests

```bash
# Tests unitarios (sin PyQt6)
python3 -m unittest discover -s tests -v

# Compilar efectos en staging sin tocar /usr
CMAKE_PREFIX_PATH=/ruta/a/ecm ./scripts/build-effects.sh --stage build/effects-stage

# Generar tarball de release + SHA256 en dist/
./scripts/make-release.sh
```

Si el `cmake` del sistema no encuentra ECM o KF6 instalados en una ruta no estándar:

```bash
CMAKE=/ruta/cmake CMAKE_PREFIX_PATH=/ruta/prefijo ECM_DIR=/ruta/ECM/cmake \
    ./scripts/build-effects.sh --stage build/effects-stage
```

## Créditos y licencia

- Proyecto: **TZ Screen-Control** © 2026.
- `kwin-effects/sharpener`: basado en [gnuts/kwin-effects-sharpener](https://github.com/gnuts/kwin-effects-sharpener) © 2026 Matthias Nüßle, GPL-3.0-or-later. Licencia original en `LICENSE`.
- Fuentes **Orbitron** (© The Orbitron Project Authors) y **Rajdhani** (© Indian Type Foundry), SIL Open Font License 1.1; textos en `assets/fonts/licenses/`.
- Este proyecto se distribuye bajo **GPL-3.0-or-later** (ver `LICENSE`).
