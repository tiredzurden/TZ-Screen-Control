# KWin Effects Sharpener

Real-time display sharpening for KDE Plasma / KWin (Wayland & X11).

> **Screenshot coming soon** — a before/after comparison showing each algorithm.

## Features

- Three sharpening algorithms: Unsharp Mask, AMD CAS (Contrast Adaptive Sharpening), 3x3 Convolution
- Adjustable strength and radius parameters
- Per-window-class filtering (apply sharpening only to specific applications)
- KCM settings module with slider-based configuration
- Hot-reloadable via D-Bus (no KWin restart required)
- Works on both Wayland and X11

## Requirements

- KDE Plasma 6
- CMake >= 3.20
- Qt 6 (Core, Gui, Widgets, DBus)
- KDE Frameworks 6: KConfig, KConfigWidgets, KCoreAddons, KWindowSystem, KI18n
- KWin development headers
- Extra CMake Modules (ECM) >= 6.0.0

## Installation

<details>
<summary><b>Arch Linux (makepkg)</b></summary>

```bash
git clone https://github.com/gnuts/kwin-effects-sharpener.git
cd kwin-effects-sharpener
makepkg -si
```

Or using the Makefile wrapper:

```bash
make pkg-install
```

</details>

<details>
<summary><b>Build from source</b></summary>

```bash
git clone https://github.com/gnuts/kwin-effects-sharpener.git
cd kwin-effects-sharpener
cmake -B build -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_BUILD_TYPE=Release
cmake --build build
sudo cmake --install build
```

Or using the Makefile wrapper:

```bash
make install
```

</details>

## Usage

### Enable the effect

After installation, enable the effect and reload KWin:

```bash
make enable
make reload
```

Or manually:

```bash
kwriteconfig6 --file kwinrc --group Plugins --key kwin4_effect_sharpenerEnabled true
qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect kwin4_effect_sharpener
```

### Configure

Open **System Settings > Window Management > Desktop Effects** and find "Sharpen" in the Appearance category, or edit `~/.config/kwinrc` directly under the `[Effect-kwin4_effect_sharpener]` group.

### Algorithms

| Algorithm | Description |
|-----------|-------------|
| **Unsharp Mask** | Classic sharpening via blurred-image subtraction. Good general-purpose choice. |
| **CAS** | AMD FidelityFX Contrast Adaptive Sharpening. Adapts intensity based on local contrast. |
| **Convolution** | 3x3 convolution kernel sharpening. Simple and fast. |

## Configuration Reference

| Setting | Type | Default | Range | Description |
|---------|------|---------|-------|-------------|
| `Algorithm` | Enum | `UnsharpMask` | `UnsharpMask`, `CAS`, `Convolution` | Sharpening algorithm to use |
| `Strength` | Double | `0.5` | 0.0 - 2.0 | Sharpening intensity |
| `Radius` | Double | `1.0` | 0.5 - 5.0 | Sampling radius (Unsharp Mask only; disabled for other algorithms) |
| `WindowClasses` | StringList | *(empty)* | | Comma-separated window classes to sharpen (empty = no windows sharpened) |

## Make Targets

| Command | Description |
|---------|-------------|
| `make build` | Configure + incremental build |
| `make install` | Install to system (requires sudo) |
| `make reload` | Hot-reload effect via D-Bus |
| `make dev` | Build package + install + reload |
| `make enable` | Enable the effect in kwinrc |
| `make reconfigure-effect` | Re-read settings without reload |
| `make pkg` | Build Arch pacman package |
| `make pkg-install` | Build + install pacman package |

## Troubleshooting

**Effect not showing up in settings:**
Check that the plugin is installed correctly:
```bash
ls /usr/lib/qt6/plugins/kwin/effects/plugins/kwin4_effect_sharpener.so
```

**Effect enabled but no visual change:**
Check KWin logs for shader compilation errors:
```bash
journalctl --user -u plasma-kwin_wayland -n 200 --no-pager | grep -i -E "sharpener|shader|glsl"
```

**Effect causes visual glitches:**
Try switching to a different algorithm or reducing the strength value.

## Uninstalling

If installed via makepkg:

```bash
pacman -R kwin-effect-sharpener
```

If installed from source:

```bash
sudo cmake --build build --target uninstall
# or manually:
sudo rm /usr/lib/qt6/plugins/kwin/effects/plugins/kwin4_effect_sharpener.so
sudo rm -r /usr/share/kwin/shaders/sharpener/
```

## License

[GPL-3.0-or-later](LICENSE)
