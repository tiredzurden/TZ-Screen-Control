#!/usr/bin/env python3
"""TZ Screen-Control: brillo, contraste, color, temperatura y nitidez.

Funciona con cualquier monitor DDC/CI detectado por ddcutil. Los controles de
nitidez y color de software se implementan con dos efectos de KWin para KDE
Plasma 6 (kwin4_effect_sharpener y kwin4_effect_color_tune).
"""

import glob
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

import i18n

from PyQt6.QtCore import QObject, QPointF, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR
from PyQt6.QtGui import (
    QColor,
    QFontDatabase,
    QIcon,
    QLinearGradient,
    QPainter,
    QPalette,
    QPen,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QLineEdit,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QFrame,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

import update_core

from ddc_core import (
    RGB_CODES,
    VCP_BRIGHTNESS,
    VCP_CONTRAST,
    VCP_PRESET,
    VCP_SATURATION,
    VCP_TINT,
    apply_color_gains,
    apply_user_preset,
    detect_hdr_state,
    find_user_presets,
    gains_to_kelvin,
    hdr_session_capable,
    kelvin_to_gains,
    max_of,
    run_cmd,
    scan_monitors,
    set_vcp,
    short_error,
)

SHARP_GROUP = "Effect-kwin4_effect_sharpener"
SHARP_EFFECT = "kwin4_effect_sharpener"
COLOR_GROUP = "Effect-kwin4_effect_color_tune"
COLOR_EFFECT = "kwin4_effect_color_tune"
CONFIG_FILE = Path.home() / ".config" / "control-pantalla" / "config.json"
APP_DIR = Path(__file__).resolve().parent

THEMES = {
    "cyan": {
        "name": "Neón Cian",
        "name_en": "Neon Cyan",
        "bg1": "#050b16",
        "bg2": "#0a1222",
        "panel": "#0b1626",
        "track": "#16283d",
        "accent": "#00e5ff",
        "accent2": "#7c3aed",
        "text": "#e6f7ff",
        "muted": "#7b98b3",
        "success": "#38f5b5",
        "error": "#ff5c8a",
    },
    "synthwave": {
        "name": "Synthwave",
        "name_en": "Synthwave",
        "bg1": "#10061a",
        "bg2": "#1b0b2d",
        "panel": "#1a0f2e",
        "track": "#321a4d",
        "accent": "#ff2bd6",
        "accent2": "#7c4dff",
        "text": "#ffe9ff",
        "muted": "#b996d6",
        "success": "#5ff2c8",
        "error": "#ff6b6b",
    },
    "matrix": {
        "name": "Matrix",
        "name_en": "Matrix",
        "bg1": "#03100a",
        "bg2": "#061a10",
        "panel": "#071c12",
        "track": "#123324",
        "accent": "#00ff9c",
        "accent2": "#37d67a",
        "text": "#e2ffe9",
        "muted": "#7fbd97",
        "success": "#b6ff5c",
        "error": "#ff5f5f",
    },
    "amber": {
        "name": "Ámbar Solar",
        "name_en": "Amber Solar",
        "bg1": "#120b04",
        "bg2": "#1e1307",
        "panel": "#1f1508",
        "track": "#3a2810",
        "accent": "#ffb020",
        "accent2": "#ff5e00",
        "text": "#fff1d6",
        "muted": "#c9a26b",
        "success": "#ffe066",
        "error": "#ff6b4a",
    },
    "aurora": {
        "name": "Aurora",
        "name_en": "Aurora",
        "bg1": "#051018",
        "bg2": "#0a1b26",
        "panel": "#0a1d29",
        "track": "#153a4a",
        "accent": "#3fd0ff",
        "accent2": "#5eead4",
        "text": "#e6fbff",
        "muted": "#86b3c2",
        "success": "#5ef2b8",
        "error": "#ff6b8a",
    },
    "crimson": {
        "name": "Crimson",
        "name_en": "Crimson",
        "bg1": "#100508",
        "bg2": "#1f0a11",
        "panel": "#200b12",
        "track": "#421522",
        "accent": "#ff3b5c",
        "accent2": "#ff8a3d",
        "text": "#ffe9ed",
        "muted": "#c98f9c",
        "success": "#7df2a8",
        "error": "#ffb84d",
    },
    "oceano": {
        "name": "Océano",
        "name_en": "Ocean",
        "bg1": "#03131a",
        "bg2": "#072430",
        "panel": "#082a36",
        "track": "#124454",
        "accent": "#2ee6d6",
        "accent2": "#0ea5b7",
        "text": "#e2fffb",
        "muted": "#8fb9c4",
        "success": "#5eead4",
        "error": "#ff7b8a",
    },
    "bosque": {
        "name": "Bosque",
        "name_en": "Forest",
        "bg1": "#08130c",
        "bg2": "#0d2015",
        "panel": "#0f271a",
        "track": "#1d3f29",
        "accent": "#a6e22e",
        "accent2": "#22a55b",
        "text": "#e9ffec",
        "muted": "#93b8a1",
        "success": "#bef264",
        "error": "#ff8080",
    },
    "lavanda": {
        "name": "Lavanda",
        "name_en": "Lavender",
        "bg1": "#100a18",
        "bg2": "#1c1129",
        "panel": "#221534",
        "track": "#3d2759",
        "accent": "#c78cff",
        "accent2": "#8b5cf6",
        "text": "#f4e9ff",
        "muted": "#b8a4cb",
        "success": "#a7f3d0",
        "error": "#fb8fa8",
    },
    "cobre": {
        "name": "Cobre",
        "name_en": "Copper",
        "bg1": "#170d06",
        "bg2": "#251509",
        "panel": "#2b1b0c",
        "track": "#4d3118",
        "accent": "#ff9d5c",
        "accent2": "#e0703c",
        "text": "#fff1e2",
        "muted": "#cba27f",
        "success": "#ffd166",
        "error": "#ff7b72",
    },
    "grafito": {
        "name": "Grafito",
        "name_en": "Graphite",
        "bg1": "#0c0e11",
        "bg2": "#14191e",
        "panel": "#1b2128",
        "track": "#2b343d",
        "accent": "#d5dae0",
        "accent2": "#9aa6b2",
        "text": "#e9eced",
        "muted": "#9ba5ae",
        "success": "#6ee7b7",
        "error": "#f87171",
    },
    "blanco": {
        "name": "Blanco",
        "name_en": "Light",
        "bg1": "#eef2f6",
        "bg2": "#e2e8ee",
        "panel": "#ffffff",
        "track": "#cfd8de",
        "accent": "#0b6b93",
        "accent2": "#1b7f79",
        "text": "#10202b",
        "muted": "#5a6b76",
        "success": "#1b7f4b",
        "error": "#c62839",
    },
    "turquesa": {
        "name": "Turquesa",
        "name_en": "Turquoise",
        "bg1": "#041416",
        "bg2": "#072024",
        "panel": "#08282c",
        "track": "#12454a",
        "accent": "#00f0d0",
        "accent2": "#00b8a9",
        "text": "#e0fffa",
        "muted": "#8fb9b5",
        "success": "#5ef2c8",
        "error": "#ff7b8a",
    },
    "fucsia": {
        "name": "Fucsia",
        "name_en": "Fuchsia",
        "bg1": "#150612",
        "bg2": "#240b20",
        "panel": "#2a0e28",
        "track": "#4a1b43",
        "accent": "#ff5fb3",
        "accent2": "#c12b8f",
        "text": "#ffeaf5",
        "muted": "#cf9bbd",
        "success": "#8ef0c0",
        "error": "#ff6b7a",
    },
    "lima": {
        "name": "Lima",
        "name_en": "Lime",
        "bg1": "#101404",
        "bg2": "#1b2209",
        "panel": "#232b0d",
        "track": "#3b4a19",
        "accent": "#d4ff00",
        "accent2": "#8fd400",
        "text": "#f4ffdf",
        "muted": "#b8c48a",
        "success": "#c6ff4d",
        "error": "#ff8a8a",
    },
}


STYLES = {
    "neon": {
        "name": "Neón",
        "name_en": "Neon",
        "family": "Rajdhani",
        "title_family": "Orbitron",
        "size": 14,
        "title_size": 21,
        "title_spacing": 3,
        "micro_spacing": 2,
        "value_size": 12,
    },
    "orbitron": {
        "name": "Orbitron",
        "name_en": "Orbitron",
        "family": "Orbitron",
        "title_family": "Orbitron",
        "size": 14,
        "title_size": 20,
        "title_spacing": 2,
        "micro_spacing": 2,
        "value_size": 12,
    },
    "rajdhani": {
        "name": "Rajdhani",
        "name_en": "Rajdhani",
        "family": "Rajdhani",
        "title_family": "Rajdhani",
        "size": 14,
        "title_size": 18,
        "title_spacing": 1,
        "micro_spacing": 1,
        "value_size": 12,
    },
    "terminal": {
        "name": "Terminal",
        "name_en": "Terminal",
        "family": "DejaVu Sans Mono",
        "title_family": "DejaVu Sans Mono",
        "size": 13,
        "title_size": 16,
        "title_spacing": 0,
        "micro_spacing": 0,
        "value_size": 12,
    },
    "compact": {
        "name": "Compacto",
        "name_en": "Compact",
        "family": "Rajdhani",
        "title_family": "Rajdhani",
        "size": 13,
        "title_size": 17,
        "title_spacing": 1,
        "micro_spacing": 1,
        "value_size": 11,
    },
    "classic": {
        "name": "Clásico",
        "name_en": "Classic",
        "family": "DejaVu Sans",
        "title_family": "DejaVu Sans",
        "size": 14,
        "title_size": 18,
        "title_spacing": 0,
        "micro_spacing": 1,
        "value_size": 12,
    },
    "wide": {
        "name": "Amplio",
        "name_en": "Wide",
        "family": "Rajdhani",
        "title_family": "Orbitron",
        "size": 15,
        "title_size": 23,
        "title_spacing": 6,
        "micro_spacing": 4,
        "value_size": 13,
    },
    "big_mono": {
        "name": "Mono Grande",
        "name_en": "Big Mono",
        "family": "DejaVu Sans Mono",
        "title_family": "DejaVu Sans Mono",
        "size": 15,
        "title_size": 21,
        "title_spacing": 2,
        "micro_spacing": 1,
        "value_size": 13,
    },
    "minimal": {
        "name": "Minimalista",
        "name_en": "Minimal",
        "family": "DejaVu Sans",
        "title_family": "DejaVu Sans",
        "size": 13,
        "title_size": 17,
        "title_spacing": 0,
        "micro_spacing": 0,
        "value_size": 11,
    },
}


def rgba(hex_color, alpha):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r}, {g}, {b}, {alpha})"


# ---------------------------------------------------------------------------
# Configuración y fuentes
# ---------------------------------------------------------------------------

def load_config():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            if not isinstance(data.get("monitors"), dict):
                data["monitors"] = {}
            if not isinstance(data.get("profiles"), dict):
                data["profiles"] = {}
            return data
    except Exception:  # noqa: BLE001
        pass
    return {"monitors": {}, "profiles": {}}


def save_config(data):
    for _ in range(3):
        try:
            CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return
        except RuntimeError:
            time.sleep(0.03)
        except Exception:  # noqa: BLE001
            return

# ---------------------------------------------------------------------------
# Perfiles exportables y diagnóstico
# ---------------------------------------------------------------------------

PROFILES_FORMAT = "tz-screen-control-profiles"
PROFILES_VERSION = 1


def app_version():
    here = Path(__file__).resolve().parent
    for candidate in (here / "VERSION", here.parent / "VERSION"):
        try:
            return candidate.read_text(encoding="utf-8").strip()
        except OSError:
            continue
    return "1.2.0"


def profiles_export_payload(profiles):
    return {
        "format": PROFILES_FORMAT,
        "version": PROFILES_VERSION,
        "profiles": profiles,
    }


def parse_profiles_payload(data):
    """Devuelve (profiles, error). Acepta el formato exportado por la app."""
    if not isinstance(data, dict):
        return None, "format"
    if data.get("format") != PROFILES_FORMAT:
        return None, "format"
    raw = data.get("profiles")
    if not isinstance(raw, dict):
        return None, "profiles"
    profiles = {}
    for name, state in raw.items():
        if not isinstance(name, str) or not name.strip():
            continue
        if not isinstance(state, dict):
            continue
        profiles[name] = state
    return profiles, None


def merge_profiles(base, incoming, overwrite=False):
    """Devuelve (merged, added, updated, skipped)."""
    merged = dict(base)
    added, updated, skipped = [], [], []
    for name, state in incoming.items():
        if name in merged:
            if overwrite:
                merged[name] = state
                updated.append(name)
            else:
                skipped.append(name)
        else:
            merged[name] = state
            added.append(name)
    return merged, added, updated, skipped


def doctor_report_text(scan=None):
    """Comprueba el entorno y devuelve (informe, código de salida)."""
    if scan is None:
        scan = scan_monitors()
    monitors = scan.get("monitors") or []
    lines = []

    def add(level, message):
        lines.append(f"[{level}] {message}")

    add("INFO", f"TZ Screen-Control {app_version()}")
    add("INFO", f"Python {platform.python_version()} / PyQt6 {PYQT_VERSION_STR} / Qt {QT_VERSION_STR}")
    add(
        "INFO",
        "Escritorio: "
        f"{os.environ.get('XDG_CURRENT_DESKTOP', 'desconocido')} / "
        f"sesión: {os.environ.get('XDG_SESSION_TYPE', 'desconocido')}",
    )

    rc, out, err = run_cmd(["ddcutil", "--version"], timeout=5)
    if rc == 0 and out.strip():
        add("OK", "ddcutil: " + out.strip().splitlines()[0])
    else:
        add("ERROR", "ddcutil no está disponible o no responde: " + (short_error(out, err) if (out or err) else "not found"))

    i2c = sorted(glob.glob("/dev/i2c-*"))
    if not i2c:
        add("WARN", "No se encontraron dispositivos /dev/i2c-*")
    else:
        writable = [path for path in i2c if os.access(path, os.W_OK)]
        add(
            "OK" if writable else "ERROR",
            f"I2C: {len(i2c)} dispositivo(s), {len(writable)} escribible(s)",
        )
        if not writable:
            add("WARN", "Revisa el grupo del usuario y las reglas udev de i2c")

    if scan.get("ok"):
        add("OK", f"Monitores detectados: {len(monitors)}")
        for mon in monitors:
            label = mon.get("label") or mon.get("model") or mon.get("key") or "?"
            caps_ok = bool(mon.get("caps_ok"))
            supported = mon.get("supported") or []
            add(
                "OK" if caps_ok else "WARN",
                f"{label}: {len(supported)} VCP compatibles, capacidades "
                + ("leídas" if caps_ok else "no leídas"),
            )
            if mon.get("values_error"):
                add("WARN", f"{label}: lectura de valores falló: {mon['values_error']}")
    else:
        add("ERROR", f"Escaneo DDC/CI falló: {scan.get('error') or 'error desconocido'}")

    rc, _out, _err = run_cmd(
        [
            "qdbus6",
            "org.kde.KWin",
            "/Effects",
            "org.kde.kwin.Effects.isEffectSupported",
            COLOR_EFFECT,
        ],
        timeout=3,
    )
    if rc != 0:
        add("ERROR", "KWin no responde en org.kde.KWin/Effects (¿sesión KDE/Plasma?)")
    else:
        for label, effect in (("Color Tune", COLOR_EFFECT), ("Sharpener", SHARP_EFFECT)):
            supported = effect_supported(effect)
            loaded = is_effect_loaded(effect)
            if supported:
                add("OK" if loaded else "INFO", f"{label}: instalado; " + ("cargado" if loaded else "no cargado"))
            else:
                add("WARN", f"{label}: no instalado; ejecuta scripts/install.sh")

    state = detect_hdr_state()
    capable = hdr_session_capable()
    add(
        "INFO",
        "HDR: estado="
        + ("activo" if state is True else "desactivado" if state is False else "desconocido")
        + "; sesión compatible=" + ("sí" if capable else "no"),
    )

    try:
        raw = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        add("OK", f"Configuración: {CONFIG_FILE}")
        if not isinstance(raw.get("profiles"), dict):
            add("WARN", "config.json: 'profiles' no es un objeto")
        if not isinstance(raw.get("monitors"), dict):
            add("WARN", "config.json: 'monitors' no es un objeto")
        profiles = raw.get("profiles") or {}
        monitors_cfg = raw.get("monitors") or {}
        learned = sum(1 for value in monitors_cfg.values() if isinstance(value, dict))
        add(
            "INFO",
            f"Perfiles guardados: {len(profiles)}; monitores con perfil aprendido: {learned}",
        )
    except Exception as exc:  # noqa: BLE001
        add("ERROR", f"Configuración no legible ({CONFIG_FILE}): {exc}")

    here = Path(__file__).resolve().parent
    font_dirs = (here / "fonts", here / "assets" / "fonts")
    fonts = [path for base in font_dirs if base.is_dir() for path in base.glob("*.ttf")]
    add("OK" if fonts else "WARN", f"Fuentes: {len(fonts)} TTF encontradas")

    errors = sum(1 for line in lines if line.startswith("[ERROR]"))
    add("INFO", f"Resumen: {len(lines)} comprobaciones, {errors} error(es)")
    return "\n".join(lines), (1 if errors else 0)


class DoctorWorker(QThread):
    finished_report = pyqtSignal(str, int)

    def run(self):
        try:
            text, code = doctor_report_text()
        except Exception as exc:  # noqa: BLE001
            text, code = "[ERROR] " + str(exc), 1
        self.finished_report.emit(text, code)


class UpdateWorker(QThread):
    finished_result = pyqtSignal(dict)

    def run(self):
        try:
            result = update_core.check_for_updates(app_version())
        except Exception as exc:  # noqa: BLE001
            result = {"ok": False, "update": False, "error": str(exc)}
        self.finished_result.emit(result)


class UpdateInstallWorker(QThread):
    finished_result = pyqtSignal(dict)

    def __init__(self, release):
        super().__init__()
        self.release = release

    def run(self):
        temporary = None
        try:
            temporary = update_core.new_temp_directory()
            paths = update_core.download_release(self.release, temporary)
            result = update_core.execute_install(APP_DIR, paths["staging"])
        except Exception as exc:  # noqa: BLE001
            result = {"ok": False, "error": str(exc)}
        finally:
            if temporary:
                shutil.rmtree(temporary, ignore_errors=True)
        self.finished_result.emit(result)


def load_fonts():
    here = Path(__file__).resolve().parent
    candidates = (
        here / "fonts",
        here / "assets" / "fonts",
    )
    for base in candidates:
        if not base.is_dir():
            continue
        for name in (
            "Rajdhani-Regular.ttf",
            "Rajdhani-Medium.ttf",
            "Rajdhani-Bold.ttf",
            "Orbitron.ttf",
        ):
            path = base / name
            if path.exists():
                QFontDatabase.addApplicationFont(str(path))


def find_icon():
    here = Path(__file__).resolve().parent
    for path in (
        here / "control-pantalla.svg",
        here / "assets" / "icons" / "control-pantalla.svg",
    ):
        if path.exists():
            return path
    return None


# ---------------------------------------------------------------------------
# Efectos KWin
# ---------------------------------------------------------------------------

def kread(group, key, default):
    rc, out, _err = run_cmd(
        [
            "kreadconfig6",
            "--file",
            "kwinrc",
            "--group",
            group,
            "--key",
            key,
            "--default",
            str(default),
        ],
        timeout=3,
    )
    if rc == 0 and out.strip() != "":
        return out.strip()
    return str(default)


def kwrite(group, key, value):
    rc, _out, _err = run_cmd(
        [
            "kwriteconfig6",
            "--file",
            "kwinrc",
            "--group",
            group,
            "--key",
            key,
            str(value),
        ],
        timeout=3,
    )
    return rc == 0


def effect_dbus(method, effect_name):
    return run_cmd(
        [
            "qdbus6",
            "org.kde.KWin",
            "/Effects",
            f"org.kde.kwin.Effects.{method}",
            effect_name,
        ],
        timeout=3,
    )


def effect_supported(effect_name):
    rc, out, _err = effect_dbus("isEffectSupported", effect_name)
    return rc == 0 and out.strip().lower() == "true"


def is_effect_loaded(effect_name):
    rc, out, _err = effect_dbus("isEffectLoaded", effect_name)
    return rc == 0 and out.strip().lower() == "true"


def read_sharp():
    cfg = {
        "algorithm": 0,
        "strength": 0.5,
        "radius": 1.0,
        "loaded": False,
        "supported": effect_supported(SHARP_EFFECT),
    }
    try:
        cfg["algorithm"] = int(float(kread(SHARP_GROUP, "Algorithm", 0)))
    except ValueError:
        pass
    try:
        cfg["strength"] = float(kread(SHARP_GROUP, "Strength", 0.5))
    except ValueError:
        pass
    try:
        cfg["radius"] = float(kread(SHARP_GROUP, "Radius", 1.0))
    except ValueError:
        pass
    cfg["loaded"] = is_effect_loaded(SHARP_EFFECT)
    return cfg


def read_color_tune():
    cfg = {
        "saturation": 1.0,
        "hue": 0.0,
        "loaded": False,
        "supported": effect_supported(COLOR_EFFECT),
    }
    try:
        cfg["saturation"] = float(kread(COLOR_GROUP, "Saturation", 1.0))
    except ValueError:
        pass
    try:
        cfg["hue"] = float(kread(COLOR_GROUP, "Hue", 0.0))
    except ValueError:
        pass
    cfg["loaded"] = is_effect_loaded(COLOR_EFFECT)
    return cfg


def apply_sharp(algorithm, strength, radius):
    if not effect_supported(SHARP_EFFECT):
        return (
            False,
            "efecto KWin no instalado (ejecuta scripts/install.sh)",
        )
    kwrite(SHARP_GROUP, "Algorithm", int(algorithm))
    kwrite(SHARP_GROUP, "Strength", f"{max(0.0, min(2.0, float(strength))):.3f}")
    kwrite(SHARP_GROUP, "Radius", f"{max(0.5, min(5.0, float(radius))):.2f}")

    if strength <= 0.001:
        kwrite("Plugins", f"{SHARP_EFFECT}Enabled", "false")
        effect_dbus("unloadEffect", SHARP_EFFECT)
        return True, ""

    kwrite("Plugins", f"{SHARP_EFFECT}Enabled", "true")
    rc, out, err = effect_dbus("loadEffect", SHARP_EFFECT)
    if rc != 0:
        return False, short_error(out, err)
    rc, out, err = effect_dbus("reconfigureEffect", SHARP_EFFECT)
    if rc != 0:
        return False, short_error(out, err)
    return True, ""


def apply_color_tune(saturation, hue):
    if not effect_supported(COLOR_EFFECT):
        return (
            False,
            "efecto KWin no instalado (ejecuta scripts/install.sh)",
        )
    saturation = max(0.0, min(2.0, float(saturation)))
    hue = max(-180.0, min(180.0, float(hue)))
    kwrite(COLOR_GROUP, "Saturation", f"{saturation:.3f}")
    kwrite(COLOR_GROUP, "Hue", f"{hue:.2f}")

    neutral = abs(saturation - 1.0) < 0.001 and abs(hue) < 0.05
    if neutral:
        kwrite("Plugins", f"{COLOR_EFFECT}Enabled", "false")
        effect_dbus("unloadEffect", COLOR_EFFECT)
        return True, ""

    kwrite("Plugins", f"{COLOR_EFFECT}Enabled", "true")
    rc, out, err = effect_dbus("loadEffect", COLOR_EFFECT)
    if rc != 0:
        return False, short_error(out, err)
    rc, out, err = effect_dbus("reconfigureEffect", COLOR_EFFECT)
    if rc != 0:
        return False, short_error(out, err)
    return True, ""


# ---------------------------------------------------------------------------
# Hilos trabajadores
# ---------------------------------------------------------------------------

class DdcBridge(QObject):
    status = pyqtSignal(str, bool)
    job_done = pyqtSignal(str, object)


class DdcWorker(threading.Thread):
    def __init__(self, bridge):
        super().__init__(daemon=True)
        self.bridge = bridge
        self.cond = threading.Condition()
        self.pending = {}

    def submit(self, key, label, func):
        with self.cond:
            self.pending[key] = (label, func)
            self.cond.notify()

    def run(self):
        while True:
            with self.cond:
                while not self.pending:
                    self.cond.wait()
                key = next(iter(self.pending))
                label, func = self.pending.pop(key)
            try:
                result = func()
                if not isinstance(result, dict):
                    result = {"ok": True}
            except Exception as exc:  # noqa: BLE001
                result = {"ok": False, "error": str(exc)}
            ok = bool(result.get("ok", True))
            if ok:
                message = result.get("message") or i18n.t("status.applied", label=label)
            else:
                message = i18n.t(
                    "status.failed",
                    label=label,
                    error=result.get("error") or i18n.t("status.unknown_error"),
                )
            self.bridge.status.emit(message, not ok)
            self.bridge.job_done.emit(key, result)


class KwinBridge(QObject):
    status = pyqtSignal(str, bool)


class KwinWorker(threading.Thread):
    def __init__(self, bridge):
        super().__init__(daemon=True)
        self.bridge = bridge
        self.cond = threading.Condition()
        self.pending = {}

    def submit(self, key, label, func):
        with self.cond:
            self.pending[key] = (label, func)
            self.cond.notify()

    def run(self):
        while True:
            with self.cond:
                while not self.pending:
                    self.cond.wait()
                key = next(iter(self.pending))
                label, func = self.pending.pop(key)
            try:
                ok, err = func()
            except Exception as exc:  # noqa: BLE001
                ok, err = False, str(exc)
            if ok:
                self.bridge.status.emit(
                    i18n.t("status.applied", label=label), False
                )
            else:
                self.bridge.status.emit(
                    i18n.t("status.failed", label=label, error=err), True
                )


# ---------------------------------------------------------------------------
# Fondo futurista y estilos
# ---------------------------------------------------------------------------

class Backdrop(QWidget):
    def __init__(self, theme):
        super().__init__()
        self.theme = theme
        self.setObjectName("root")

    def set_theme(self, theme):
        self.theme = theme
        self.update()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        t = self.theme

        grad = QLinearGradient(0, 0, rect.width(), rect.height())
        grad.setColorAt(0.0, QColor(t["bg1"]))
        grad.setColorAt(1.0, QColor(t["bg2"]))
        p.fillRect(rect, grad)

        grid = QColor(t["accent"])
        grid.setAlpha(16)
        p.setPen(QPen(grid, 1))
        step = 44
        for x in range(0, rect.width(), step):
            p.drawLine(x, 0, x, rect.height())
        for y in range(0, rect.height(), step):
            p.drawLine(0, y, rect.width(), y)

        for cx, cy, radius, color, alpha in (
            (rect.width() * 0.12, rect.height() * 0.02, 300, t["accent"], 52),
            (rect.width() * 0.92, rect.height() * 0.96, 340, t["accent2"], 58),
        ):
            rg = QRadialGradient(QPointF(cx, cy), radius)
            c0 = QColor(color)
            c0.setAlpha(alpha)
            c1 = QColor(color)
            c1.setAlpha(0)
            rg.setColorAt(0.0, c0)
            rg.setColorAt(1.0, c1)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(rg)
            p.drawEllipse(QPointF(cx, cy), radius, radius)

        p.setPen(QPen(QColor(t["accent"]), 2))
        p.drawLine(0, 0, int(rect.width() * 0.32), 0)
        p.drawLine(int(rect.width() * 0.68), rect.height() - 1, rect.width(), rect.height() - 1)
        p.end()


def build_qss(t, style):
    family = style["family"]
    title_family = style["title_family"]
    size = style["size"]
    title_size = style["title_size"]
    title_spacing = style["title_spacing"]
    micro_spacing = style["micro_spacing"]
    value_size = style["value_size"]
    micro_size = max(9, size - 2)
    panel = rgba(t["panel"], 236)
    panel_soft = rgba(t["panel"], 190)
    border = rgba(t["accent"], 70)
    border_soft = rgba(t["muted"], 55)
    hover = rgba(t["accent"], 26)
    return f"""
    QWidget {{
        color: {t['text']};
        font-family: '{family}';
        font-size: {size}px;
    }}
    QLabel {{
        background: transparent;
    }}
    QLabel#title {{
        font-family: '{title_family}';
        font-size: {title_size}px;
        font-weight: 900;
        letter-spacing: {title_spacing}px;
        color: {t['accent']};
    }}
    QLabel#subtitle {{
        font-size: {micro_size}px;
        font-weight: 600;
        letter-spacing: {micro_spacing}px;
        color: {t['muted']};
    }}
    QLabel#micro {{
        font-size: {micro_size}px;
        font-weight: 700;
        letter-spacing: {micro_spacing}px;
        color: {t['muted']};
    }}
    QLabel#value {{
        font-family: '{title_family}';
        font-size: {value_size}px;
        font-weight: 700;
        color: {t['accent']};
    }}
    QLabel#muted {{
        font-size: 12px;
        color: {t['muted']};
    }}
    QLabel#status {{
        font-size: 12px;
        font-weight: 600;
    }}
    QGroupBox {{
        background-color: {panel};
        border: 1px solid {border};
        border-radius: 16px;
        margin-top: 14px;
        padding: 18px 16px 14px 16px;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 2px;
        color: {t['accent']};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        left: 18px;
        padding: 2px 10px;
        background-color: {t['bg2']};
        border: 1px solid {border};
        border-radius: 8px;
        color: {t['accent']};
    }}
    QGroupBox:disabled {{
        color: {t['muted']};
        border: 1px solid {border_soft};
    }}
    QSlider::groove:horizontal {{
        height: 6px;
        background: {t['track']};
        border-radius: 3px;
    }}
    QSlider::sub-page:horizontal {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {t['accent2']}, stop:1 {t['accent']});
        border-radius: 3px;
    }}
    QSlider::add-page:horizontal {{
        background: {t['track']};
        border-radius: 3px;
    }}
    QSlider::handle:horizontal {{
        width: 16px;
        height: 16px;
        margin: -6px 0;
        border-radius: 9px;
        background: {t['text']};
        border: 2px solid {t['accent']};
    }}
    QSlider::handle:horizontal:hover {{
        background: {t['accent']};
        border: 2px solid {t['text']};
    }}
    QSlider::groove:horizontal:disabled {{
        background: {rgba(t['muted'], 40)};
    }}
    QSlider::sub-page:horizontal:disabled {{
        background: {rgba(t['muted'], 80)};
    }}
    QSlider::handle:horizontal:disabled {{
        background: {rgba(t['muted'], 110)};
        border: 2px solid {rgba(t['muted'], 150)};
    }}
    QPushButton {{
        background-color: {panel_soft};
        border: 1px solid {border_soft};
        border-radius: 9px;
        padding: 6px 10px;
        color: {t['text']};
        font-weight: 700;
        letter-spacing: 0.5px;
    }}
    QPushButton:hover {{
        border: 1px solid {t['accent']};
        color: {t['accent']};
        background-color: {hover};
    }}
    QPushButton:pressed {{
        background-color: {t['accent']};
        color: {t['bg1']};
    }}
    QPushButton:disabled {{
        color: {t['muted']};
        border: 1px solid {border_soft};
    }}
    QPushButton[accent="true"] {{
        border: 1px solid {t['accent']};
        color: {t['accent']};
    }}
    QPushButton[accent="true"]:hover {{
        background-color: {t['accent']};
        color: {t['bg1']};
    }}
    QComboBox {{
        background-color: {panel_soft};
        border: 1px solid {border_soft};
        border-radius: 9px;
        padding: 6px 10px;
        color: {t['text']};
        font-weight: 600;
    }}
    QComboBox:hover {{
        border: 1px solid {t['accent']};
    }}
    QComboBox:disabled {{
        color: {t['muted']};
        border: 1px solid {border_soft};
    }}
    QComboBox QAbstractItemView {{
        background-color: {t['panel']};
        border: 1px solid {t['accent']};
        selection-background-color: {t['accent']};
        selection-color: {t['bg1']};
        outline: 0;
    }}
    QToolTip {{
        background-color: {t['panel']};
        color: {t['text']};
        border: 1px solid {t['accent']};
        padding: 4px;
    }}
    """


def build_palette(t):
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor(t["bg1"]))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Base, QColor(t["panel"]))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor(t["bg2"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Button, QColor(t["panel"]))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(t["text"]))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(t["accent"]))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor(t["bg1"]))
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor(t["panel"]))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor(t["text"]))
    return pal


# ---------------------------------------------------------------------------
# Interfaz
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TZ Screen-Control")
        icon_path = find_icon()
        if icon_path:
            self.setWindowIcon(QIcon(str(icon_path)))
        else:
            self.setWindowIcon(QIcon.fromTheme("video-display"))
        self._loading = True
        self._status_error = False
        self._status_text = ""
        self.monitors = []
        self.current_monitor = None
        self.user_confirmed = {}

        self.config = load_config()
        self.lang = self.config.get("language", "es")
        if self.lang not in i18n.LANGUAGES:
            self.lang = "es"
        i18n.set_language(self.lang)
        self._i18n_texts = {}
        self._i18n_groups = {}
        self._i18n_tips = {}
        self._i18n_ph = {}
        self._i18n_dyn = {}
        self._monitor_note_key = "note.monitor_sat"
        self._color_note_key = "note.color_rgb"
        self._soft_note_key = "note.soft_ok"
        self._sharp_note_key = "note.sharp_ok"
        self._status_key = None
        self._status_kwargs = {}
        self._status_text = ""
        self._status_kind = "ok"
        self.compact = bool(self.config.get("compact", False))
        self._compact_scroll = None
        self._normal_size = None
        self._boxes = []
        self._doctor_worker = None
        self._update_worker = None
        self._install_worker = None
        self.profiles = self.config["monitors"]
        self.theme_key = self.config.get("theme", "cyan")
        if self.theme_key not in THEMES:
            self.theme_key = "cyan"
        self.style_key = self.config.get("style", "neon")
        if self.style_key not in STYLES:
            self.style_key = "neon"

        # Perfiles con nombre (guardar/cargar/borrar)
        self.named_profiles = self.config.get("profiles")
        if not isinstance(self.named_profiles, dict):
            self.named_profiles = {}
            self.config["profiles"] = self.named_profiles
        # Historial de cambios (botones Atrás/Adelante)
        self._undo_stack = []
        self._undo_idx = 0
        # Durante restauraciones (perfil, undo/redo) no se registran
        self._restoring = False
        # Estado HDR de la sesión
        self.hdr_state = detect_hdr_state()
        self.hdr_capable = hdr_session_capable()

        self.ddc_bridge = DdcBridge()
        self.ddc_bridge.status.connect(self.set_status)
        self.ddc_bridge.job_done.connect(self._on_ddc_job)
        self.ddc_worker = DdcWorker(self.ddc_bridge)
        self.ddc_worker.start()

        self.kwin_bridge = KwinBridge()
        self.kwin_bridge.status.connect(self.set_status)
        self.kwin_worker = KwinWorker(self.kwin_bridge)
        self.kwin_worker.start()

        self._build_ui()
        self._update_hdr_ui()
        self._build_timers()
        self._connect_signals()
        self.apply_theme(self.theme_key, save=False)
        self._loading = False
        self._refresh()

    # -- helpers UI ---------------------------------------------------------
    def _slider(self, minimum, maximum, value, step=1):
        s = QSlider(Qt.Orientation.Horizontal)
        s.setRange(minimum, maximum)
        s.setValue(value)
        s.setSingleStep(step)
        s.setPageStep(max(step, (maximum - minimum) // 10))
        s.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        return s

    @staticmethod
    def _value_label(label, width, object_name="value"):
        label.setObjectName(object_name)
        label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        label.setFixedWidth(width)

    # -- internacionalización ------------------------------------------------
    def L(self, key, **kwargs):
        return i18n.t(key, self.lang, **kwargs)

    def _txt(self, key, widget):
        widget.setText(self.L(key))
        self._i18n_texts[key] = widget
        return widget

    def _tip(self, key, widget, **kwargs):
        widget.setToolTip(self.L(key, **kwargs))
        self._i18n_tips[key] = (widget, kwargs)
        return widget

    def _ph(self, key, widget):
        widget.setPlaceholderText(self.L(key))
        self._i18n_ph[key] = widget
        return widget

    def _dyn(self, key, fn):
        self._i18n_dyn[key] = fn
        return fn

    def _fill_theme_combo(self):
        self.theme_combo.blockSignals(True)
        self.theme_combo.clear()
        for key, theme in THEMES.items():
            name = theme.get("name_en", theme["name"]) if self.lang == "en" else theme["name"]
            self.theme_combo.addItem(name, key)
        idx = self.theme_combo.findData(self.theme_key)
        self.theme_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.theme_combo.blockSignals(False)

    def _fill_algorithm_combo(self):
        current = self.algorithm.currentIndex()
        self.algorithm.blockSignals(True)
        self.algorithm.clear()
        for data, key in ((0, "algo_unsharp"), (1, "algo_cas"), (2, "algo_conv")):
            self.algorithm.addItem(self.L(key), data)
        self.algorithm.setCurrentIndex(min(current, self.algorithm.count() - 1))
        self.algorithm.blockSignals(False)

    def _fill_monitor_combo(self):
        self.monitor_combo.blockSignals(True)
        self.monitor_combo.clear()
        if not self.monitors:
            self.monitor_combo.addItem(self.L("status.no_monitors"), None)
            self.monitor_combo.setEnabled(False)
        else:
            for mon in self.monitors:
                self.monitor_combo.addItem(mon["label"], mon["key"])
            self.monitor_combo.setEnabled(len(self.monitors) > 1)
            last_key = self.config.get("last_monitor")
            idx = self.monitor_combo.findData(last_key) if last_key else -1
            if idx < 0:
                idx = 0
            self.monitor_combo.setCurrentIndex(idx)
        self.monitor_combo.blockSignals(False)

    def _refresh_profile_combo(self):
        current = None
        idx = self.profile_combo.currentIndex()
        if idx > 0:
            current = self.profile_combo.itemData(idx)
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        self.profile_combo.addItem(self.L("profile_none"), None)
        for name in self.named_profiles:
            self.profile_combo.addItem(name, name)
        if current is not None and current in self.named_profiles:
            for i in range(self.profile_combo.count()):
                if self.profile_combo.itemData(i) == current:
                    self.profile_combo.setCurrentIndex(i)
                    break
        self.profile_combo.blockSignals(False)

    # -- retranslation -------------------------------------------------------
    def retranslate(self):
        i18n.set_language(self.lang)
        for key, widget in self._i18n_texts.items():
            widget.setText(self.L(key))
        for key, box in self._i18n_groups.items():
            box.setTitle(self.L(key))
        for key, value in self._i18n_tips.items():
            widget, kwargs = value if isinstance(value, tuple) else (value, {})
            widget.setToolTip(self.L(key, **kwargs))
        for key, widget in self._i18n_ph.items():
            widget.setPlaceholderText(self.L(key))
        for key, fn in self._i18n_dyn.items():
            fn()
        if hasattr(self, "compact_btn"):
            self.compact_btn.setText(
                self.L("action.expand") if self.compact else self.L("action.compact")
            )
            self.compact_btn.setToolTip(self.L("header.compact_tooltip"))
        self._update_hdr_ui()
        self._render_status()

    def _render_status(self):
        if self._status_key is not None:
            text = self.L(self._status_key, **self._status_kwargs)
        else:
            text = self._status_text
        prefix = "▲ " if self._status_error else "ⓘ " if self._status_kind == "info" else "◆ "
        self.status_label.setText(prefix + text)
        self.status_label.setToolTip(text)
        self._style_status()

    def set_status(self, text="", is_error=False, key=None, kind="ok", **kwargs):
        self._status_error = bool(is_error)
        self._status_kind = kind
        if key is not None:
            self._status_key = key
            self._status_kwargs = kwargs
            text = self.L(key, **kwargs)
        else:
            self._status_key = None
            self._status_text = text
        self._render_status()

    def _on_language_changed(self, index):
        code = self.lang_combo.itemData(index)
        if not code or code == self.lang:
            return
        self.lang = code
        i18n.set_language(code)
        self.config["language"] = code
        save_config(self.config)
        self.retranslate()

    def _render_monitor_note(self):
        self.monitor_note.setText(self.L(self._monitor_note_key))

    def _render_color_note(self):
        self.color_note.setText(self.L(self._color_note_key))

    def _render_soft_note(self):
        self.soft_note.setText(self.L(self._soft_note_key))

    def _render_sharp_note(self):
        self.sharp_note.setText(self.L(self._sharp_note_key))

    def _group(self, key):
        box = QGroupBox(self.L(key))
        self._i18n_groups[key] = box
        return box

    def _build_ui(self):
        self.backdrop = Backdrop(THEMES[self.theme_key])
        self.setCentralWidget(self.backdrop)
        outer = QVBoxLayout(self.backdrop)
        self.outer_layout = outer
        outer.setContentsMargins(22, 16, 22, 12)
        outer.setSpacing(12)

        # Cabecera
        header_top = QHBoxLayout()
        header_top.setSpacing(8)
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title = self._txt("app.title", QLabel())
        title.setObjectName("title")
        self.title_label = title
        subtitle = self._txt("app.subtitle", QLabel())
        subtitle.setObjectName("subtitle")
        self.subtitle_label = subtitle
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header_top.addLayout(title_col)
        header_top.addStretch(1)

        monitor_label = self._txt("header.monitor", QLabel())
        monitor_label.setObjectName("micro")
        self.monitor_label = monitor_label
        self.monitor_combo = QComboBox()
        self.monitor_combo.setMinimumWidth(230)
        self.monitor_combo.setToolTip(self.L("header.monitor_tooltip"))
        header_top.addWidget(monitor_label)
        header_top.addWidget(self.monitor_combo)
        header_top.addSpacing(8)

        hdr_label = self._txt("header.hdr", QLabel())
        hdr_label.setObjectName("micro")
        self.hdr_state_label = QLabel(self.L("header.hdr_unknown"))
        self.hdr_state_label.setObjectName("micro")
        self.hdr_toggle_btn = QPushButton(self.L("header.hdr_change"))
        self.hdr_toggle_btn.setToolTip(self.L("header.hdr_tooltip"))
        header_top.addWidget(hdr_label)
        header_top.addWidget(self.hdr_state_label)
        header_top.addWidget(self.hdr_toggle_btn)

        self.compact_btn = QPushButton(
            self.L("action.expand") if self.compact else self.L("action.compact")
        )
        self._tip("header.compact_tooltip", self.compact_btn)
        self.compact_btn.clicked.connect(self._toggle_compact)
        header_top.addWidget(self.compact_btn)

        header_bottom = QHBoxLayout()
        header_bottom.setSpacing(8)
        header_bottom.addStretch(1)
        theme_label = self._txt("header.theme", QLabel())
        theme_label.setObjectName("micro")
        self.theme_label = theme_label
        self.theme_combo = QComboBox()
        self.theme_combo.setMinimumWidth(150)
        self._fill_theme_combo()
        header_bottom.addWidget(theme_label)
        header_bottom.addWidget(self.theme_combo)
        header_bottom.addSpacing(8)

        style_label = self._txt("header.style", QLabel())
        style_label.setObjectName("micro")
        self.style_label = style_label
        self.style_combo = QComboBox()
        self.style_combo.setMinimumWidth(150)
        self._fill_style_combo()
        self.style_combo.currentIndexChanged.connect(self._on_style_changed)
        header_bottom.addWidget(style_label)
        header_bottom.addWidget(self.style_combo)
        header_bottom.addSpacing(8)

        lang_label = self._txt("header.language", QLabel())
        lang_label.setObjectName("micro")
        self.lang_label = lang_label
        self.lang_combo = QComboBox()
        self.lang_combo.setMinimumWidth(110)
        for code, name in i18n.LANGUAGES.items():
            self.lang_combo.addItem(name, code)
        idx = self.lang_combo.findData(self.lang)
        self.lang_combo.setCurrentIndex(max(0, idx))
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)
        header_bottom.addWidget(lang_label)
        header_bottom.addWidget(self.lang_combo)

        header = QVBoxLayout()
        header.setSpacing(6)
        header.addLayout(header_top)
        header.addLayout(header_bottom)
        self.header_bottom = header_bottom
        outer.addLayout(header)

        # Cuerpo en dos columnas
        body = QHBoxLayout()
        self.body = body
        body.setSpacing(14)
        left_col = QVBoxLayout()
        left_col.setSpacing(2)
        self.left_col = left_col
        right_col = QVBoxLayout()
        right_col.setSpacing(2)
        self.right_col = right_col
        body.addLayout(left_col, 1)
        body.addLayout(right_col, 1)
        outer.addLayout(body, 1)

        # ---------------- MONITOR · DDC/CI ----------------
        self.mon_box = self._group("sec.monitor")
        mgrid = QGridLayout(self.mon_box)
        mgrid.setHorizontalSpacing(10)
        mgrid.setVerticalSpacing(7)
        mgrid.setColumnStretch(1, 1)

        self.brillo_lbl = self._txt("brightness", QLabel())
        self.brillo = self._slider(0, 100, 70)
        self.brillo_val = QLabel("—")
        self._value_label(self.brillo_val, 46)
        self.contraste_lbl = self._txt("contrast", QLabel())
        self.contraste = self._slider(0, 100, 70)
        self.contraste_val = QLabel("—")
        self._value_label(self.contraste_val, 46)

        mgrid.addWidget(self.brillo_lbl, 0, 0)
        mgrid.addWidget(self.brillo, 0, 1)
        mgrid.addWidget(self.brillo_val, 0, 2)
        mgrid.addWidget(self.contraste_lbl, 1, 0)
        mgrid.addWidget(self.contraste, 1, 1)
        mgrid.addWidget(self.contraste_val, 1, 2)

        # Saturación y tinte por DDC/CI (solo visibles si el monitor los soporta)
        self.sat_ddc_lbl = self._txt("sat_ddc", QLabel())
        self.sat_ddc = self._slider(0, 100, 50)
        self.sat_ddc_val = QLabel("—")
        self._value_label(self.sat_ddc_val, 46)
        self.tint_ddc_lbl = self._txt("tint_ddc", QLabel())
        self.tint_ddc = self._slider(0, 100, 50)
        self.tint_ddc_val = QLabel("—")
        self._value_label(self.tint_ddc_val, 46)
        self._ddc_color_widgets = (
            self.sat_ddc_lbl,
            self.sat_ddc,
            self.sat_ddc_val,
            self.tint_ddc_lbl,
            self.tint_ddc,
            self.tint_ddc_val,
        )
        mgrid.addWidget(self.sat_ddc_lbl, 2, 0)
        mgrid.addWidget(self.sat_ddc, 2, 1)
        mgrid.addWidget(self.sat_ddc_val, 2, 2)
        mgrid.addWidget(self.tint_ddc_lbl, 3, 0)
        mgrid.addWidget(self.tint_ddc, 3, 1)
        mgrid.addWidget(self.tint_ddc_val, 3, 2)
        for w in self._ddc_color_widgets:
            w.setVisible(False)

        self.monitor_note = QLabel("")
        self.monitor_note.setObjectName("muted")
        self.monitor_note.setWordWrap(True)
        mgrid.addWidget(self.monitor_note, 4, 0, 1, 3)
        self._dyn("monitor_note", self._render_monitor_note)
        left_col.addWidget(self.mon_box)

        # ---------------- COLOR · MONITOR ----------------
        self.col_box = self._group("sec.color")
        cgrid = QGridLayout(self.col_box)
        cgrid.setHorizontalSpacing(10)
        cgrid.setVerticalSpacing(6)
        cgrid.setColumnStretch(1, 1)

        self.preset_lbl = self._txt("preset", QLabel())
        self.preset_combo = QComboBox()
        self.preset_lbl.setMinimumWidth(78)
        self.preset_widgets = (self.preset_lbl, self.preset_combo)
        cgrid.addWidget(self.preset_lbl, 0, 0)
        cgrid.addWidget(self.preset_combo, 0, 1, 1, 2)
        for w in self.preset_widgets:
            w.setVisible(False)

        self.temp_lbl = self._txt("temperature", QLabel())
        self.temp = self._slider(3000, 10000, 6500, 100)
        self.temp.setPageStep(500)
        self.temp_val = QLabel("6500 K")
        self._value_label(self.temp_val, 68)
        cgrid.addWidget(self.temp_lbl, 1, 0)
        cgrid.addWidget(self.temp, 1, 1)
        cgrid.addWidget(self.temp_val, 1, 2)

        self.quick_btns = []
        quick_row = QHBoxLayout()
        quick_row.setSpacing(6)
        for key, kelvin in (
            ("quick_warm", 4000),
            ("quick_neutral", 6500),
            ("quick_cold", 9000),
        ):
            b = QPushButton(self.L(key))
            self._tip("temp_tooltip", b, kelvin=kelvin)
            b.clicked.connect(lambda _=False, k=kelvin: self.temp.setValue(k))
            quick_row.addWidget(b)
            self.quick_btns.append(b)
        cgrid.addLayout(quick_row, 2, 0, 1, 3)

        sep = self._txt("rgb_manual", QLabel())
        sep.setObjectName("micro")
        cgrid.addWidget(sep, 3, 0, 1, 3)

        self.rgb_sliders = {}
        self.rgb_labels = {}
        rgb_row_widgets = []
        for row, (key, name_key) in enumerate(
            (("r", "rgb_r"), ("g", "rgb_g"), ("b", "rgb_b")), start=4
        ):
            s = self._slider(0, 100, 50)
            val = QLabel("50")
            self._value_label(val, 36)
            lbl = self._txt(name_key, QLabel())
            lbl.setMinimumWidth(58)
            self.rgb_sliders[key] = s
            self.rgb_labels[key] = val
            cgrid.addWidget(lbl, row, 0)
            cgrid.addWidget(s, row, 1)
            cgrid.addWidget(val, row, 2)
            rgb_row_widgets.extend((lbl, s, val))

        self.rgb_widgets = [
            self.temp_lbl,
            self.temp,
            self.temp_val,
            *self.quick_btns,
            sep,
            *rgb_row_widgets,
        ]

        self.color_note = QLabel("")
        self.color_note.setObjectName("muted")
        self.color_note.setWordWrap(True)
        cgrid.addWidget(self.color_note, 7, 0, 1, 3)
        self._dyn("color_note", self._render_color_note)
        left_col.addWidget(self.col_box)

        # ---------------- PERFILES ----------------
        self.prof_box = self._group("sec.profiles")
        pgrid = QGridLayout(self.prof_box)
        pgrid.setHorizontalSpacing(10)
        pgrid.setVerticalSpacing(7)
        pgrid.setColumnStretch(1, 1)

        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(220)
        pgrid.addWidget(self._txt("profile_label", QLabel()), 0, 0)
        pgrid.addWidget(self.profile_combo, 0, 1, 1, 2)

        self.profile_name_edit = QLineEdit()
        self.profile_name_edit.setMinimumWidth(180)
        self._ph("name_placeholder", self.profile_name_edit)
        pgrid.addWidget(self._txt("name_label", QLabel()), 1, 0)
        pgrid.addWidget(self.profile_name_edit, 1, 1, 1, 2)

        prof_row = QHBoxLayout()
        prof_row.setSpacing(6)
        self.save_profile_btn = self._txt("save_profile", QPushButton())
        self.load_profile_btn = self._txt("load_profile", QPushButton())
        self.delete_profile_btn = self._txt("delete_profile", QPushButton())
        prof_row.addWidget(self.save_profile_btn)
        prof_row.addWidget(self.load_profile_btn)
        prof_row.addWidget(self.delete_profile_btn)
        pgrid.addLayout(prof_row, 2, 0, 1, 3)

        prof_row2 = QHBoxLayout()
        prof_row2.setSpacing(6)
        self.export_profiles_btn = self._txt("export_profiles", QPushButton())
        self.import_profiles_btn = self._txt("import_profiles", QPushButton())
        self.apply_all_btn = self._txt("apply_all", QPushButton())
        self.reset_all_btn = self._txt("reset_all", QPushButton())
        self._tip("export_profiles_tooltip", self.export_profiles_btn)
        self._tip("import_profiles_tooltip", self.import_profiles_btn)
        self._tip("apply_all_tooltip", self.apply_all_btn)
        self._tip("reset_all_tooltip", self.reset_all_btn)
        prof_row2.addWidget(self.export_profiles_btn)
        prof_row2.addWidget(self.import_profiles_btn)
        prof_row2.addWidget(self.apply_all_btn)
        prof_row2.addWidget(self.reset_all_btn)
        pgrid.addLayout(prof_row2, 3, 0, 1, 3)

        self.export_profiles_btn.clicked.connect(self._export_profiles)
        self.import_profiles_btn.clicked.connect(self._import_profiles)
        self.apply_all_btn.clicked.connect(self._apply_profile_to_all)
        self.reset_all_btn.clicked.connect(self._reset_all_monitors)
        left_col.addWidget(self.prof_box)
        left_col.addStretch(1)

        # ---------------- COLOR · SOFTWARE (KWIN) ----------------
        self.soft_box = self._group("sec.soft")
        sgrid = QGridLayout(self.soft_box)
        sgrid.setHorizontalSpacing(10)
        sgrid.setVerticalSpacing(7)
        sgrid.setColumnStretch(1, 1)

        self.saturation = self._slider(0, 200, 100)
        self.saturation_val = QLabel("100 %")
        self._value_label(self.saturation_val, 56)
        self.hue = self._slider(-180, 180, 0)
        self.hue_val = QLabel("0°")
        self._value_label(self.hue_val, 56)

        sgrid.addWidget(self._txt("saturation", QLabel()), 0, 0)
        sgrid.addWidget(self.saturation, 0, 1)
        sgrid.addWidget(self.saturation_val, 0, 2)
        sgrid.addWidget(self._txt("hue", QLabel()), 1, 0)
        sgrid.addWidget(self.hue, 1, 1)
        sgrid.addWidget(self.hue_val, 1, 2)

        self.soft_note = QLabel("")
        self.soft_note.setObjectName("muted")
        self.soft_note.setWordWrap(True)
        self.reset_color_btn = self._txt("neutral", QPushButton("Neutro"))
        self._tip("reset_tooltip", self.reset_color_btn)
        self.reset_color_btn.clicked.connect(self._reset_software_color)
        sgrid.addWidget(self.soft_note, 2, 0, 1, 2)
        sgrid.addWidget(self.reset_color_btn, 2, 2)
        self.soft_controls = [self.saturation, self.hue, self.reset_color_btn]
        self._dyn("soft_note", self._render_soft_note)
        right_col.addWidget(self.soft_box)

        # ---------------- NITIDEZ · KWIN ----------------
        self.sharp_box = self._group("sec.sharp")
        shgrid = QGridLayout(self.sharp_box)
        shgrid.setHorizontalSpacing(10)
        shgrid.setVerticalSpacing(7)
        shgrid.setColumnStretch(1, 1)

        self.sharp = self._slider(0, 150, 50)
        self.sharp_val = QLabel("50 %")
        self._value_label(self.sharp_val, 56)
        self.algorithm = QComboBox()
        self._fill_algorithm_combo()
        self.radius = self._slider(5, 50, 10)
        self.radius_val = QLabel("1.0")
        self._value_label(self.radius_val, 56)

        shgrid.addWidget(self._txt("sharpness", QLabel()), 0, 0)
        shgrid.addWidget(self.sharp, 0, 1)
        shgrid.addWidget(self.sharp_val, 0, 2)
        shgrid.addWidget(self._txt("algorithm_label", QLabel()), 1, 0)
        shgrid.addWidget(self.algorithm, 1, 1, 1, 2)
        shgrid.addWidget(self._txt("radius", QLabel()), 2, 0)
        shgrid.addWidget(self.radius, 2, 1)
        shgrid.addWidget(self.radius_val, 2, 2)

        self.sharp_note = QLabel("")
        self.sharp_note.setObjectName("muted")
        self.sharp_note.setWordWrap(True)
        shgrid.addWidget(self.sharp_note, 3, 0, 1, 3)
        self._dyn("sharp_note", self._render_sharp_note)
        self.sharp_controls = [self.sharp, self.algorithm, self.radius]
        right_col.addWidget(self.sharp_box)
        right_col.addStretch(1)

        # Pie
        foot = QHBoxLayout()
        self.status_label = QLabel(self.L("status.detecting"))
        self.status_label.setObjectName("status")
        self.status_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.refresh_btn = self._txt("footer.refresh", QPushButton("SINCRONIZAR"))
        self.refresh_btn.setProperty("accent", "true")
        self._tip("footer.refresh_tooltip", self.refresh_btn)
        self.undo_btn = self._txt("footer.undo", QPushButton("◀ Atrás"))
        self._tip("footer.undo_tooltip", self.undo_btn)
        self.redo_btn = self._txt("footer.redo", QPushButton("▶ Adelante"))
        self._tip("footer.redo_tooltip", self.redo_btn)
        self.doctor_btn = self._txt("doctor", QPushButton())
        self._tip("doctor_tooltip", self.doctor_btn)
        self.updates_btn = self._txt("updates", QPushButton())
        self._tip("updates_tooltip", self.updates_btn)
        foot.addWidget(self.status_label, 1)
        foot.addWidget(self.undo_btn)
        foot.addWidget(self.redo_btn)
        foot.addWidget(self.refresh_btn)
        foot.addWidget(self.doctor_btn)
        foot.addWidget(self.updates_btn)
        outer.addLayout(foot)

        self._dyn("profile_combo", self._refresh_profile_combo)
        self._dyn("theme_combo", self._fill_theme_combo)
        self._dyn("algorithm_combo", self._fill_algorithm_combo)
        self._dyn("monitor_combo", self._fill_monitor_combo)
        self._dyn("style_combo", self._fill_style_combo)
        self._refresh_profile_combo()
        self._fill_monitor_combo()

        self._boxes = [
            (self.mon_box, self.left_col),
            (self.col_box, self.left_col),
            (self.prof_box, self.left_col),
            (self.soft_box, self.right_col),
            (self.sharp_box, self.right_col),
        ]
        if self.compact:
            self.setMinimumSize(1000, 580)
            self.resize(1120, 620)
            self.compact = False
            self._set_compact(True, save=False)
        else:
            self.setMinimumSize(1000, 580)
            self.resize(1120, 620)

    def _toggle_compact(self):
        self._set_compact(not self.compact)

    def _set_compact(self, enabled, save=True):
        if enabled == self.compact:
            return
        self.compact = enabled
        if save:
            self.config["compact"] = enabled
            save_config(self.config)
        hidden = (
            self.title_label,
            self.subtitle_label,
            self.monitor_label,
        )
        if enabled:
            self._normal_size = self.size()
            self._body_item = self.outer_layout.takeAt(self.outer_layout.indexOf(self.body))
            scroll = QScrollArea(self)
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            inner = QWidget()
            layout = QVBoxLayout(inner)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(10)
            for box, owner in self._boxes:
                owner.removeWidget(box)
                layout.addWidget(box)
            layout.addStretch(1)
            scroll.setWidget(inner)
            self.outer_layout.insertWidget(1, scroll)
            self._compact_scroll = scroll
            for widget in hidden:
                widget.setVisible(False)
            self.setMinimumSize(520, 560)
            self.resize(720, 860)
            self.compact_btn.setText(self.L("action.expand"))
        else:
            if self._compact_scroll is None:
                self.compact = False
                self.setMinimumSize(1000, 580)
                self.compact_btn.setText(self.L("action.compact"))
                return
            self.outer_layout.removeWidget(self._compact_scroll)
            self._compact_scroll.setParent(None)
            self._compact_scroll.deleteLater()
            self._compact_scroll = None
            for box, owner in self._boxes:
                owner.addWidget(box)
            self.outer_layout.insertLayout(1, self.body)
            for widget in hidden:
                widget.setVisible(True)
            if self._normal_size is not None:
                self.resize(self._normal_size)
            self.setMinimumSize(1000, 580)
            self.compact_btn.setText(self.L("action.compact"))

    def _build_timers(self):
        self.brillo_timer = QTimer(self)
        self.brillo_timer.setSingleShot(True)
        self.brillo_timer.setInterval(110)
        self.brillo_timer.timeout.connect(self._send_brightness)

        self.contraste_timer = QTimer(self)
        self.contraste_timer.setSingleShot(True)
        self.contraste_timer.setInterval(110)
        self.contraste_timer.timeout.connect(self._send_contrast)

        self.sat_ddc_timer = QTimer(self)
        self.sat_ddc_timer.setSingleShot(True)
        self.sat_ddc_timer.setInterval(160)
        self.sat_ddc_timer.timeout.connect(self._send_sat_ddc)

        self.tint_ddc_timer = QTimer(self)
        self.tint_ddc_timer.setSingleShot(True)
        self.tint_ddc_timer.setInterval(160)
        self.tint_ddc_timer.timeout.connect(self._send_tint_ddc)

        self.color_ddc_timer = QTimer(self)
        self.color_ddc_timer.setSingleShot(True)
        self.color_ddc_timer.setInterval(170)
        self.color_ddc_timer.timeout.connect(self._send_color_ddc)

        self.color_kwin_timer = QTimer(self)
        self.color_kwin_timer.setSingleShot(True)
        self.color_kwin_timer.setInterval(120)
        self.color_kwin_timer.timeout.connect(self._send_color_kwin)

        self.sharp_timer = QTimer(self)
        self.sharp_timer.setSingleShot(True)
        self.sharp_timer.setInterval(120)
        self.sharp_timer.timeout.connect(self._send_sharp)

    def _connect_signals(self):
        self.brillo.valueChanged.connect(self._on_brightness_changed)
        self.contraste.valueChanged.connect(self._on_contrast_changed)
        self.sat_ddc.valueChanged.connect(self._on_sat_ddc_changed)
        self.tint_ddc.valueChanged.connect(self._on_tint_ddc_changed)
        self.temp.valueChanged.connect(self._on_temp_changed)
        self.rgb_sliders["r"].valueChanged.connect(self._on_rgb_changed)
        self.rgb_sliders["g"].valueChanged.connect(self._on_rgb_changed)
        self.rgb_sliders["b"].valueChanged.connect(self._on_rgb_changed)
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        self.saturation.valueChanged.connect(self._on_saturation_changed)
        self.hue.valueChanged.connect(self._on_hue_changed)
        self.sharp.valueChanged.connect(self._on_sharp_changed)
        self.radius.valueChanged.connect(self._on_radius_changed)
        self.algorithm.currentIndexChanged.connect(self._on_algorithm_changed)
        self.refresh_btn.clicked.connect(self._refresh)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        self.monitor_combo.currentIndexChanged.connect(self._on_monitor_changed)
        self.hdr_toggle_btn.clicked.connect(self._toggle_hdr)
        self.undo_btn.clicked.connect(self._undo)
        self.redo_btn.clicked.connect(self._redo)
        self.doctor_btn.clicked.connect(self._run_doctor)
        self.updates_btn.clicked.connect(self._check_updates)
        self.save_profile_btn.clicked.connect(self._save_named_profile)
        self.load_profile_btn.clicked.connect(self._load_named_profile)
        self.delete_profile_btn.clicked.connect(self._delete_named_profile)
        self.profile_combo.currentIndexChanged.connect(self._on_profile_selected)

    # -- temas --------------------------------------------------------------
    def _apply_stylesheet(self):
        app = QApplication.instance()
        t = THEMES[self.theme_key]
        if app is not None:
            app.setStyleSheet(build_qss(t, STYLES[self.style_key]))
            app.setPalette(build_palette(t))
        self.backdrop.set_theme(t)

    def apply_theme(self, key, save=True):
        if key not in THEMES:
            key = "cyan"
        self.theme_key = key
        self._apply_stylesheet()
        if hasattr(self, "theme_combo"):
            idx = self.theme_combo.findData(key)
            if idx >= 0 and self.theme_combo.currentIndex() != idx:
                self.theme_combo.blockSignals(True)
                self.theme_combo.setCurrentIndex(idx)
                self.theme_combo.blockSignals(False)
        self._style_status()
        if save:
            self.config["theme"] = key
            save_config(self.config)

    def _on_theme_changed(self, index):
        key = self.theme_combo.itemData(index)
        if key:
            self.apply_theme(key)

    def apply_style(self, key, save=True):
        if key not in STYLES:
            key = "neon"
        self.style_key = key
        self._apply_stylesheet()
        if hasattr(self, "style_combo"):
            idx = self.style_combo.findData(key)
            if idx >= 0 and self.style_combo.currentIndex() != idx:
                self.style_combo.blockSignals(True)
                self.style_combo.setCurrentIndex(idx)
                self.style_combo.blockSignals(False)
        if save:
            self.config["style"] = key
            save_config(self.config)

    def _on_style_changed(self, index):
        key = self.style_combo.itemData(index)
        if key:
            self.apply_style(key)

    def _fill_style_combo(self):
        current = self.style_key
        self.style_combo.blockSignals(True)
        self.style_combo.clear()
        for key, style in STYLES.items():
            name = style.get("name_en", style["name"]) if self.lang == "en" else style["name"]
            self.style_combo.addItem(name, key)
        idx = self.style_combo.findData(current)
        self.style_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.style_combo.blockSignals(False)

    # -- estado -------------------------------------------------------------
    def _style_status(self):
        t = THEMES[self.theme_key]
        if self._status_error:
            color = t["error"]
        elif self._status_kind == "info":
            color = t["text"]
        else:
            color = t["success"]
        self.status_label.setStyleSheet(f"color: {color};")

    # -- perfiles / RGB -----------------------------------------------------
    def _profile(self, key):
        prof = self.profiles.get(key)
        if not isinstance(prof, dict):
            prof = {}
            self.profiles[key] = prof
        return prof

    def _rgb_context(self):
        mon = self.current_monitor
        if not mon:
            return (50, 50, 50), (100, 100, 100)
        prof = self._profile(mon["key"])
        neutral = prof.get("rgb_neutral")
        maxs = prof.get("rgb_max")
        if not (isinstance(neutral, list) and len(neutral) == 3):
            neutral = [50, 50, 50]
        if not (isinstance(maxs, list) and len(maxs) == 3):
            maxs = [100, 100, 100]
        return (
            tuple(int(v) if v else 50 for v in neutral),
            tuple(int(v) if v else 100 for v in maxs),
        )

    def _set_rgb_controls(self, r, g, b):
        for key, value in (("r", r), ("g", g), ("b", b)):
            s = self.rgb_sliders[key]
            s.blockSignals(True)
            s.setValue(max(s.minimum(), min(s.maximum(), int(value))))
            s.blockSignals(False)
            self.rgb_labels[key].setText(str(s.value()))

    def _set_rgb_rows_visible(self, visible):
        for w in self.rgb_widgets:
            w.setVisible(visible)

    # -- perfiles con nombre (guardar/cargar/borrar) ----------------------
    def _save_named_profile(self):
        name = self.profile_name_edit.text().strip()
        if not name:
            name = self.L("default_profile_name", n=len(self.named_profiles) + 1)
        self.named_profiles[name] = self._snapshot_state()
        if not isinstance(self.config.get("profiles"), dict):
            self.config["profiles"] = self.named_profiles
        save_config(self.config)
        self._refresh_profile_combo()
        self.set_status("", False, key="status.profile_saved", name=name)

    def _apply_named_profile(self, name):
        prof = self.named_profiles.get(name)
        if not isinstance(prof, dict):
            return
        self._restore_state(prof)
        self._push_history()
        self._refresh_profile_combo()

    def _load_named_profile(self):
        idx = self.profile_combo.currentIndex()
        if idx > 0:
            name = self.profile_combo.itemData(idx)
            if name:
                self._apply_named_profile(name)
                return
        name = self.profile_name_edit.text().strip()
        if name and name in self.named_profiles:
            self._apply_named_profile(name)

    def _delete_named_profile(self):
        idx = self.profile_combo.currentIndex()
        if idx <= 0:
            return
        name = self.profile_combo.itemData(idx)
        if not name or name not in self.named_profiles:
            return
        del self.named_profiles[name]
        save_config(self.config)
        self._refresh_profile_combo()
        self.set_status("", False, key="status.profile_deleted", name=name)

    def _on_profile_selected(self, index):
        if self._loading or self._restoring:
            return
        if index <= 0:
            return
        name = self.profile_combo.itemData(index)
        if name:
            self._apply_named_profile(name)

    def _select_monitor_quiet(self, key):
        for i in range(self.monitor_combo.count()):
            if self.monitor_combo.itemData(i) == key:
                self.monitor_combo.blockSignals(True)
                self.monitor_combo.setCurrentIndex(i)
                self.monitor_combo.blockSignals(False)
                if i < len(self.monitors):
                    self.current_monitor = self.monitors[i]
                    self._apply_monitor(self.monitors[i])
                return True
        return False

    def _default_state(self, key):
        return {
            "monitor": key,
            "brightness": 70,
            "contrast": 70,
            "sat": 50,
            "tint": 50,
            "temp": 6500,
            "rgb": [50, 50, 50],
            "saturation": 100,
            "hue": 0,
            "sharp": 50,
            "radius": 10,
            "algorithm": 0,
        }

    def _export_profiles(self):
        if not self.named_profiles:
            self.set_status("", True, key="status.export_empty")
            return
        default_name = time.strftime("profiles-%Y%m%d-%H%M%S.json")
        path, _sel = QFileDialog.getSaveFileName(
            self, self.L("export_profiles"), default_name, "JSON (*.json)"
        )
        if not path:
            return
        try:
            Path(path).write_text(
                json.dumps(profiles_export_payload(self.named_profiles), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as exc:
            self.set_status("", True, key="status.export_failed", error=str(exc))
            return
        self.set_status("", False, key="status.profile_exported", file=Path(path).name)

    def _import_profiles(self):
        path, _sel = QFileDialog.getOpenFileName(
            self, self.L("import_profiles"), "", "JSON (*.json)"
        )
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            self.set_status("", True, key="status.import_failed", error=str(exc))
            return
        incoming, error = parse_profiles_payload(data)
        if error:
            self.set_status("", True, key="status.profile_import_invalid")
            return
        conflicts = [name for name in incoming if name in self.named_profiles]
        if conflicts:
            answer = QMessageBox.question(
                self,
                self.L("import_profiles"),
                self.L("import_overwrite"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        merged, _added, _updated, _skipped = merge_profiles(
            self.named_profiles, incoming, overwrite=bool(conflicts)
        )
        self.named_profiles = merged
        self.config["profiles"] = merged
        save_config(self.config)
        self._refresh_profile_combo()
        self.set_status("", False, key="status.profile_imported", n=len(incoming))

    def _apply_profile_to_all(self):
        name = self.profile_combo.currentData()
        if not name or name not in self.named_profiles:
            self.set_status("", True, key="status.profile_select")
            return
        if not self.monitors:
            self.set_status("", True, key="status.no_monitors")
            return
        prof = self.named_profiles[name]
        original_key = self.current_monitor.get("key") if self.current_monitor else None
        self._push_history()
        try:
            for mon in self.monitors:
                if not self._select_monitor_quiet(mon["key"]):
                    continue
                state = dict(prof)
                state["monitor"] = mon["key"]
                self._restore_state(state, switch_monitor=False)
            if original_key:
                self._select_monitor_quiet(original_key)
                state = dict(prof)
                state["monitor"] = original_key
                self._restore_state(state, switch_monitor=False)
        except Exception as exc:  # noqa: BLE001
            self.set_status("", True, key="status.failed", label=self.L("apply_all"), error=str(exc))
            return
        self._push_history()
        self.set_status("", False, key="status.profile_applied_all", n=len(self.monitors))

    def _reset_all_monitors(self):
        if not self.monitors:
            self.set_status("", True, key="status.no_monitors")
            return
        answer = QMessageBox.question(
            self,
            self.L("reset_all"),
            self.L("reset_all_confirm", n=len(self.monitors)),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        original_key = self.current_monitor.get("key") if self.current_monitor else None
        self._push_history()
        try:
            for mon in self.monitors:
                if not self._select_monitor_quiet(mon["key"]):
                    continue
                self._restore_state(self._default_state(mon["key"]), switch_monitor=False)
            if original_key:
                self._select_monitor_quiet(original_key)
                self._restore_state(self._default_state(original_key), switch_monitor=False)
        except Exception as exc:  # noqa: BLE001
            self.set_status("", True, key="status.failed", label=self.L("reset_all"), error=str(exc))
            return
        self._push_history()
        self.set_status("", False, key="status.reset_all_done", n=len(self.monitors))

    def closeEvent(self, event):
        for worker in (
            getattr(self, "_doctor_worker", None),
            getattr(self, "_update_worker", None),
            getattr(self, "_install_worker", None),
        ):
            if worker is not None and worker.isRunning():
                worker.wait(3000)
        super().closeEvent(event)

    def _run_doctor(self):
        worker = getattr(self, "_doctor_worker", None)
        if worker is not None and worker.isRunning():
            return
        self.doctor_btn.setEnabled(False)
        self.set_status("", False, key="status.doctor_running", kind="info")
        worker = DoctorWorker()
        self._doctor_worker = worker
        worker.finished_report.connect(self._show_doctor_report)
        worker.start()

    def _show_doctor_report(self, text, code):
        self._doctor_worker = None
        self.doctor_btn.setEnabled(True)
        self.set_status(
            "",
            code != 0,
            key="status.doctor_ok" if code == 0 else "status.doctor_errors",
            kind="info" if code == 0 else "error",
        )
        dlg = QDialog(self)
        dlg.setWindowTitle(self.L("doctor_title"))
        dlg.resize(760, 540)
        layout = QVBoxLayout(dlg)
        edit = QTextEdit(text)
        edit.setReadOnly(True)
        edit.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        layout.addWidget(edit)
        buttons = QHBoxLayout()
        copy_btn = QPushButton(self.L("doctor_copy"))
        save_btn = QPushButton(self.L("doctor_save"))
        close_btn = QPushButton(self.L("doctor_close"))
        buttons.addStretch(1)
        buttons.addWidget(copy_btn)
        buttons.addWidget(save_btn)
        buttons.addWidget(close_btn)
        layout.addLayout(buttons)

        def save_report():
            path, _sel = QFileDialog.getSaveFileName(
                dlg, self.L("doctor_save"), "doctor-report.txt", "Texto (*.txt)"
            )
            if not path:
                return
            try:
                Path(path).write_text(text, encoding="utf-8")
            except OSError as exc:
                QMessageBox.warning(dlg, self.L("doctor_title"), str(exc))
                return
            dlg.accept()

        copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(text))
        save_btn.clicked.connect(save_report)
        close_btn.clicked.connect(dlg.accept)
        dlg.exec()

    def _check_updates(self):
        worker = getattr(self, "_update_worker", None)
        if worker is not None and worker.isRunning():
            return
        self.updates_btn.setEnabled(False)
        self.set_status("", False, key="status.updates_checking", kind="info")
        worker = UpdateWorker()
        self._update_worker = worker
        worker.finished_result.connect(self._show_update_result)
        worker.start()

    def _show_update_result(self, result):
        self._update_worker = None
        self.updates_btn.setEnabled(True)
        if not result.get("ok"):
            self.set_status("", True, key="status.updates_error")
            self._show_update_dialog(result)
            return
        if result.get("update"):
            self.set_status(
                "",
                False,
                key="status.updates_available",
                version=result.get("latest"),
                kind="info",
            )
        else:
            self.set_status(
                "",
                False,
                key="status.updates_current",
                version=result.get("latest"),
                kind="info",
            )
        self._show_update_dialog(result)

    def _show_update_dialog(self, result):
        dlg = QDialog(self)
        dlg.setWindowTitle(self.L("updates_title"))
        dlg.resize(820, 640)
        layout = QVBoxLayout(dlg)

        if not result.get("ok"):
            message = self.L("updates_no_release") if result.get("not_found") else self.L("updates_error")
            if result.get("error"):
                message += "\n\n" + result["error"]
            label = QLabel(message)
            label.setWordWrap(True)
            layout.addWidget(label)
            buttons = QHBoxLayout()
            buttons.addStretch(1)
            if result.get("repo"):
                open_btn = QPushButton(self.L("updates_open_repo"))
                buttons.addWidget(open_btn)
                open_btn.clicked.connect(
                    lambda: webbrowser.open(f"https://github.com/{result['repo']}")
                )
            close_btn = QPushButton(self.L("doctor_close"))
            buttons.addWidget(close_btn)
            layout.addLayout(buttons)
            close_btn.clicked.connect(dlg.accept)
            dlg.exec()
            return

        release = result.get("release") or {}
        current = result.get("current_version") or update_core.version_text(
            result.get("current") or app_version()
        )
        latest = result.get("latest_version") or update_core.version_text(result.get("latest") or "")
        info = QVBoxLayout()
        info.addWidget(QLabel(self.L("updates_current", version=current)))
        info.addWidget(QLabel(self.L("updates_latest", version=latest)))
        layout.addLayout(info)
        layout.addWidget(QLabel(self.L("updates_available") if result.get("update") else self.L("updates_up_to_date")))
        layout.addWidget(QLabel(self.L("updates_changelog")))
        edit = QTextEdit(release.get("body") or "")
        edit.setReadOnly(True)
        edit.setMaximumHeight(260)
        layout.addWidget(edit)
        note = QLabel("")
        note.setWordWrap(True)
        layout.addWidget(note)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        install_btn = None
        if result.get("update"):
            install_btn = QPushButton(self.L("updates_download"))
            buttons.addWidget(install_btn)
        open_btn = QPushButton(
            self.L("updates_open_release") if result.get("update") else self.L("updates_open_repo")
        )
        buttons.addWidget(open_btn)
        close_btn = QPushButton(self.L("doctor_close"))
        buttons.addWidget(close_btn)
        layout.addLayout(buttons)

        def open_link():
            url = release.get("html_url") or ""
            if not url and result.get("repo"):
                url = f"https://github.com/{result['repo']}"
            if url:
                webbrowser.open(url)

        open_btn.clicked.connect(open_link)
        close_btn.clicked.connect(dlg.accept)
        if install_btn is not None:
            install_btn.clicked.connect(
                lambda: self._install_update(release, dlg, install_btn, open_btn, note)
            )
        dlg.exec()

    def _install_update(self, release, dlg, install_btn, open_btn, note):
        if (APP_DIR / ".git").exists():
            QMessageBox.warning(
                dlg,
                self.L("updates_title"),
                "Estás ejecutando desde un repositorio de desarrollo; usa git pull en lugar de actualizar.",
            )
            return
        if not os.access(APP_DIR, os.W_OK):
            QMessageBox.warning(
                dlg,
                self.L("updates_title"),
                "El directorio de instalación no es escribible. Usa el instalador o ejecuta con los permisos necesarios.",
            )
            return
        install_btn.setEnabled(False)
        open_btn.setEnabled(False)
        note.setText(self.L("updates_installing"))
        worker = UpdateInstallWorker(release)
        self._install_worker = worker
        worker.finished_result.connect(
            lambda result: self._on_update_installed(result, dlg, install_btn, open_btn, note)
        )
        worker.start()

    def _on_update_installed(self, result, dlg, install_btn, open_btn, note):
        self._install_worker = None
        backup = result.get("backup")
        if result.get("ok"):
            install_btn.setText(self.L("updates_install_ok"))
            install_btn.setEnabled(False)
            open_btn.setEnabled(False)
            message = self.L("updates_install_ok")
            if backup:
                message += "\n\n" + self.L("updates_backup", path=backup)
            note.setText(message)
            QTimer.singleShot(1500, self._restart_app)
            return
        install_btn.setEnabled(True)
        install_btn.setText(self.L("updates_retry"))
        open_btn.setEnabled(True)
        message = self.L("updates_install_error")
        if result.get("error"):
            message += "\n\n" + result["error"]
        if backup:
            message += "\n\n" + self.L("updates_backup", path=backup)
        note.setText(message)

    def _restart_app(self):
        launcher = shutil.which("control-pantalla")
        if not launcher:
            candidate = Path.home() / ".local" / "bin" / "control-pantalla"
            if candidate.exists():
                launcher = str(candidate)
        if launcher:
            try:
                os.execv(launcher, [launcher])
                return
            except OSError:
                pass
        subprocess.Popen([sys.executable, str(APP_DIR / "control_pantalla.py")])
        QApplication.quit()

    # -- snapshot / restaurar estado (para perfiles y undo/redo) -----------
    def _snapshot_state(self):
        state = {
            "monitor": None,
            "brightness": None,
            "contrast": None,
            "sat": None,
            "tint": None,
            "temp": None,
            "rgb": None,
            "saturation": None,
            "hue": None,
            "sharp": None,
            "radius": None,
            "algorithm": None,
            "preset": None,
        }
        if self.current_monitor is not None:
            state["monitor"] = self.current_monitor.get("key")
        if self.brillo.isVisible():
            state["brightness"] = self.brillo.value()
        if self.contraste.isVisible():
            state["contrast"] = self.contraste.value()
        if self.sat_ddc.isVisible():
            state["sat"] = self.sat_ddc.value()
        if self.tint_ddc.isVisible():
            state["tint"] = self.tint_ddc.value()
        if self.temp.isVisible():
            state["temp"] = self.temp.value()
            state["rgb"] = [self.rgb_sliders[k].value() for k in ("r", "g", "b")]
        if self.saturation.isVisible():
            state["saturation"] = self.saturation.value()
            state["hue"] = self.hue.value()
        if self.sharp.isVisible():
            state["sharp"] = self.sharp.value()
            state["radius"] = self.radius.value()
            state["algorithm"] = self.algorithm.currentIndex()
        if self.preset_combo.count() > 0:
            code = self.preset_combo.currentData()
            if isinstance(code, int):
                state["preset"] = code
        return state

    def _restore_state(self, state, switch_monitor=True):
        self._restoring = True
        try:
            mon_key = state.get("monitor")
            if switch_monitor and mon_key is not None and self.monitors:
                for i in range(self.monitor_combo.count()):
                    if self.monitor_combo.itemData(i) == mon_key:
                        self.monitor_combo.blockSignals(True)
                        self.monitor_combo.setCurrentIndex(i)
                        self.monitor_combo.blockSignals(False)
                        self.current_monitor = self.monitors[i]
                        break

            if isinstance(state.get("brightness"), int):
                self.brillo.blockSignals(True)
                self.brillo.setValue(int(state["brightness"]))
                self.brillo.blockSignals(False)
                self.brillo_val.setText(str(self.brillo.value()))
            if isinstance(state.get("contrast"), int):
                self.contraste.blockSignals(True)
                self.contraste.setValue(int(state["contrast"]))
                self.contraste.blockSignals(False)
                self.contraste_val.setText(str(self.contraste.value()))
            if isinstance(state.get("sat"), int):
                self.sat_ddc.blockSignals(True)
                self.sat_ddc.setValue(int(state["sat"]))
                self.sat_ddc.blockSignals(False)
                self.sat_ddc_val.setText(str(self.sat_ddc.value()))
            if isinstance(state.get("tint"), int):
                self.tint_ddc.blockSignals(True)
                self.tint_ddc.setValue(int(state["tint"]))
                self.tint_ddc.blockSignals(False)
                self.tint_ddc_val.setText(str(self.tint_ddc.value()))
            if isinstance(state.get("temp"), int):
                self.temp.blockSignals(True)
                self.temp.setValue(max(3000, min(10000, int(state["temp"]))))
                self.temp.blockSignals(False)
                self.temp_val.setText(f"{self.temp.value()} K")
            if isinstance(state.get("rgb"), (list, tuple)) and len(state["rgb"]) == 3:
                for key, v in zip(("r", "g", "b"), state["rgb"]):
                    s = self.rgb_sliders[key]
                    s.blockSignals(True)
                    s.setValue(max(s.minimum(), min(s.maximum(), int(v))))
                    s.blockSignals(False)
                    self.rgb_labels[key].setText(str(s.value()))
            elif self.temp.isVisible():
                neutral, maxs = self._rgb_context()
                r, g, b = kelvin_to_gains(self.temp.value(), neutral, maxs)
                for key, v in zip(("r", "g", "b"), (r, g, b)):
                    s = self.rgb_sliders[key]
                    s.blockSignals(True)
                    s.setValue(max(s.minimum(), min(s.maximum(), int(v))))
                    s.blockSignals(False)
                    self.rgb_labels[key].setText(str(s.value()))
            if isinstance(state.get("saturation"), int):
                self.saturation.blockSignals(True)
                self.saturation.setValue(int(state["saturation"]))
                self.saturation.blockSignals(False)
                self.saturation_val.setText(f"{self.saturation.value()} %")
            if isinstance(state.get("hue"), int):
                self.hue.blockSignals(True)
                self.hue.setValue(int(state["hue"]))
                self.hue.blockSignals(False)
                self.hue_val.setText(f"{self.hue.value()}°")
            if isinstance(state.get("sharp"), int):
                self.sharp.blockSignals(True)
                self.sharp.setValue(int(state["sharp"]))
                self.sharp.blockSignals(False)
                self.sharp_val.setText(f"{self.sharp.value()} %")
            if isinstance(state.get("radius"), int):
                self.radius.blockSignals(True)
                self.radius.setValue(int(state["radius"]))
                self.radius.blockSignals(False)
                self.radius_val.setText(f"{self.radius.value() / 10.0:.1f}")
            if isinstance(state.get("algorithm"), int):
                self.algorithm.blockSignals(True)
                self.algorithm.setCurrentIndex(int(state["algorithm"]))
                self.algorithm.blockSignals(False)
            if isinstance(state.get("preset"), int):
                idx = self.preset_combo.findData(state["preset"])
                if idx >= 0:
                    self.preset_combo.setCurrentIndex(idx)

            # Aplicar los cambios restaurados a los controles de hardware.
            if isinstance(state.get("brightness"), int):
                self._send_brightness()
            if isinstance(state.get("contrast"), int):
                self._send_contrast()
            if isinstance(state.get("sat"), int):
                self._send_sat_ddc()
            if isinstance(state.get("tint"), int):
                self._send_tint_ddc()
            if (isinstance(state.get("temp"), int) or isinstance(state.get("rgb"), (list, tuple))) and self.temp.isVisible():
                self._send_color_ddc()
            if (isinstance(state.get("saturation"), int) or isinstance(state.get("hue"), int)) and self.saturation.isVisible():
                self._send_color_kwin()
            if (isinstance(state.get("sharp"), int) or isinstance(state.get("radius"), int) or isinstance(state.get("algorithm"), int)) and self.sharp.isVisible():
                self._send_sharp()
        finally:
            self._restoring = False

    # -- historial: Atrás / Adelante (hacer / deshacer cambios) -----------
    def _push_history(self):
        if self._restoring:
            return
        snap = self._snapshot_state()
        if not self._undo_stack:
            self._undo_stack.append(snap)
            self._undo_idx = 0
            return
        if snap != self._undo_stack[-1]:
            self._undo_stack.append(snap)
        self._undo_idx = len(self._undo_stack) - 1

    def _undo(self):
        if self._undo_idx > 0:
            self._undo_idx -= 1
            self._restore_state(self._undo_stack[self._undo_idx])

    def _redo(self):
        if self._undo_idx < len(self._undo_stack) - 1:
            self._undo_idx += 1
            self._restore_state(self._undo_stack[self._undo_idx])

    # -- HDR ----------------------------------------------------------------
    def _update_hdr_ui(self):
        if self.hdr_state is None:
            text = self.L("header.hdr_unknown")
        elif self.hdr_state:
            text = self.L("header.hdr_on")
        else:
            text = self.L("header.hdr_off")
        self.hdr_state_label.setText(text)
        self.hdr_toggle_btn.setEnabled(self.hdr_capable)
        self.hdr_toggle_btn.setText(
            self.L("header.hdr_change") if self.hdr_capable else self.L("header.hdr_unavailable")
        )

    def _toggle_hdr(self):
        if not self.hdr_capable:
            return
        new_state = not bool(self.hdr_state)
        self.hdr_state = new_state
        self._update_hdr_ui()
        key = "status.hdr_on" if new_state else "status.hdr_off"
        self.set_status("", False, key=key)

    # -- carga de un monitor ------------------------------------------------
    def _configure_scalar(self, code, supported, vals, label_w, slider, val_label, visible):
        info = vals.get(code) or {}
        value = info.get("value")
        widgets = (label_w, slider, val_label)
        if code not in supported:
            slider.setEnabled(False)
            slider.setToolTip(self.L("unsupported.vcp", code=code))
            val_label.setText("—")
            for w in widgets:
                w.setVisible(visible)
            return
        if not visible and not isinstance(value, int):
            for w in widgets:
                w.setVisible(False)
            return
        for w in widgets:
            w.setVisible(True)
        maxv = max_of(vals, code, 100)
        slider.blockSignals(True)
        slider.setRange(0, maxv)
        if isinstance(value, int):
            slider.setValue(max(0, min(maxv, value)))
            val_label.setText(str(slider.value()))
        else:
            val_label.setText("—")
        slider.setEnabled(True)
        slider.setToolTip("")
        slider.blockSignals(False)

    def _apply_monitor(self, mon):
        self.current_monitor = mon
        key = mon["key"]
        self.user_confirmed[key] = False
        supported = set(mon.get("supported") or [])
        vals = mon.get("values") or {}
        caps = mon.get("caps") or {}
        prof = self._profile(key)
        changed = False
        self._loading = True
        try:
            self._configure_scalar(
                VCP_BRIGHTNESS, supported, vals,
                self.brillo_lbl, self.brillo, self.brillo_val, visible=True,
            )
            self._configure_scalar(
                VCP_CONTRAST, supported, vals,
                self.contraste_lbl, self.contraste, self.contraste_val, visible=True,
            )
            self._configure_scalar(
                VCP_SATURATION, supported, vals,
                self.sat_ddc_lbl, self.sat_ddc, self.sat_ddc_val, visible=False,
            )
            self._configure_scalar(
                VCP_TINT, supported, vals,
                self.tint_ddc_lbl, self.tint_ddc, self.tint_ddc_val, visible=False,
            )
            any_ddc_color = any(
                code in supported and code in vals
                for code in (VCP_SATURATION, VCP_TINT)
            )
            self._monitor_note_key = (
                "note.monitor_sat" if any_ddc_color else "note.monitor_sat_missing"
            )
            self._render_monitor_note()

            # Preset de color (VCP 0x14)
            preset_values = []
            if VCP_PRESET in supported:
                preset_values = list(
                    (caps.get(VCP_PRESET) or {}).get("values") or []
                )
            has_preset = bool(preset_values)
            for w in self.preset_widgets:
                w.setVisible(has_preset)
            if has_preset:
                cur_preset = (vals.get(VCP_PRESET) or {}).get("value")
                self.preset_combo.blockSignals(True)
                self.preset_combo.clear()
                for code, label in preset_values:
                    self.preset_combo.addItem(f"{label} (0x{code:02X})", code)
                if cur_preset is not None:
                    idx = self.preset_combo.findData(cur_preset)
                    if idx < 0:
                        self.preset_combo.addItem(
                            f"Actual (0x{cur_preset:02X})", cur_preset
                        )
                        idx = self.preset_combo.count() - 1
                    self.preset_combo.setCurrentIndex(idx)
                else:
                    self.preset_combo.setCurrentIndex(-1)
                self.preset_combo.blockSignals(False)

            # RGB / temperatura
            has_rgb = all(code in supported for code in RGB_CODES)
            cur_rgb = [
                (vals.get(code) or {}).get("value") for code in RGB_CODES
            ]
            if has_rgb and all(isinstance(v, int) for v in cur_rgb):
                maxs = [max_of(vals, code, 100) for code in RGB_CODES]
                neutral = prof.get("rgb_neutral")
                if not (isinstance(neutral, list) and len(neutral) == 3):
                    neutral = list(cur_rgb)
                    prof["rgb_neutral"] = neutral
                    changed = True
                if prof.get("rgb_max") != maxs:
                    prof["rgb_max"] = maxs
                    changed = True
            else:
                neutral, maxs = self._rgb_context()

            self._set_rgb_rows_visible(has_rgb)
            if has_rgb:
                for i, ch in enumerate(("r", "g", "b")):
                    s = self.rgb_sliders[ch]
                    s.blockSignals(True)
                    s.setRange(0, int(maxs[i]))
                    if isinstance(cur_rgb[i], int):
                        s.setValue(max(0, min(int(maxs[i]), cur_rgb[i])))
                    s.blockSignals(False)
                if all(isinstance(v, int) for v in cur_rgb):
                    self._set_rgb_controls(*cur_rgb)
                    kelvin = gains_to_kelvin(
                        cur_rgb[0], cur_rgb[1], cur_rgb[2], neutral, maxs
                    )
                    self.temp.blockSignals(True)
                    self.temp.setValue(max(3000, min(10000, kelvin)))
                    self.temp.blockSignals(False)
                    self.temp_val.setText(f"{self.temp.value()} K")
                else:
                    r, g, b = kelvin_to_gains(self.temp.value(), neutral, maxs)
                    self._set_rgb_controls(r, g, b)
                self._color_note_key = "note.color_rgb"
            else:
                self._color_note_key = "note.color_rgb_missing"
            self._render_color_note()
            self.col_box.setVisible(has_rgb or has_preset)
        finally:
            self._loading = False
        if changed:
            save_config(self.config)

    def _disable_all_ddc(self):
        for w in (
            self.brillo,
            self.contraste,
            self.sat_ddc,
            self.tint_ddc,
            self.temp,
            self.preset_combo,
            *self.rgb_sliders.values(),
        ):
            w.setEnabled(False)
        self.brillo_val.setText("—")
        self.contraste_val.setText("—")
        self.col_box.setVisible(False)

    # -- escaneo / refresco ------------------------------------------------
    def _scan_job(self):
        scan = scan_monitors()
        data = {
            "monitors": scan.get("monitors", []),
            "sharp": read_sharp(),
            "color_tune": read_color_tune(),
        }
        if not scan["ok"]:
            return {"ok": False, "error": scan["error"], "data": data}
        n = len(scan["monitors"])
        return {
            "ok": True,
            "data": data,
            "message": i18n.t("status.scan_found", self.lang, count=n),
        }

    def _refresh(self):
        self.set_status("", False, key="status.detecting_ddc")
        self.ddc_worker.submit("scan", self.L("status.scanning"), self._scan_job)

    def _handle_scan(self, res):
        data = res.get("data") or {}
        self._apply_kwin_state(data.get("sharp") or {}, data.get("color_tune") or {})

        if not res.get("ok"):
            self.monitors = []
            self.current_monitor = None
            self._loading = True
            try:
                self._fill_monitor_combo()
                self._disable_all_ddc()
            finally:
                self._loading = False
            self.set_status(
                "",
                True,
                key="status.ddc_unavailable",
                error=res.get("error") or self.L("status.no_monitors"),
            )
            return

        self.monitors = data.get("monitors") or []
        self._fill_monitor_combo()
        mon = self.monitors[self.monitor_combo.currentIndex()]
        self._apply_monitor(mon)
        if self.config.get("last_monitor") != mon["key"]:
            self.config["last_monitor"] = mon["key"]
            save_config(self.config)
        if mon.get("values_error") and not mon.get("supported"):
            self.set_status(
                "",
                True,
                key="status.monitor_read_error",
                error=mon["values_error"],
            )
        else:
            self.set_status("", False, key="status.ready", model=mon["model"])

    def _on_monitor_changed(self, _index):
        if self._loading:
            return
        idx = self.monitor_combo.currentIndex()
        if idx < 0 or idx >= len(self.monitors):
            return
        mon = self.monitors[idx]
        self.config["last_monitor"] = mon["key"]
        save_config(self.config)
        self._apply_monitor(mon)
        self._push_history()
        self.set_status("", False, key="status.monitor_selected", model=mon["model"])

    def _on_ddc_job(self, key, res):
        if key == "scan":
            self._handle_scan(res)
        elif key == "color" and res.get("ok"):
            data = res.get("data") or {}
            mkey = data.get("key")
            if mkey:
                self.user_confirmed[mkey] = True
                save_config(self.config)
        elif key == "preset" and res.get("ok"):
            data = res.get("data") or {}
            mkey = data.get("key")
            if mkey and data.get("user"):
                self.user_confirmed[mkey] = True
                save_config(self.config)

    # -- DDC ---------------------------------------------------------------
    def _submit_set_vcp(self, key, code, value, label):
        mon = self.current_monitor
        if not mon:
            return
        display = mon["display"]

        def job():
            ok, err = set_vcp(display, code, value)
            if not ok:
                return {"ok": False, "error": err}
            return {"ok": True, "message": i18n.t("status.applied", self.lang, label=label)}

        self.ddc_worker.submit(key, label, job)

    def _on_brightness_changed(self, value):
        self.brillo_val.setText(str(value))
        if not self._loading:
            self.brillo_timer.start()

    def _on_contrast_changed(self, value):
        self.contraste_val.setText(str(value))
        if not self._loading:
            self.contraste_timer.start()

    def _on_sat_ddc_changed(self, value):
        self.sat_ddc_val.setText(str(value))
        if not self._loading:
            self.sat_ddc_timer.start()

    def _on_tint_ddc_changed(self, value):
        self.tint_ddc_val.setText(str(value))
        if not self._loading:
            self.tint_ddc_timer.start()

    def _send_brightness(self):
        self._push_history()
        value = self.brillo.value()
        self._submit_set_vcp("brightness", VCP_BRIGHTNESS, value, f"{self.L('brightness')} {value}")

    def _send_contrast(self):
        self._push_history()
        value = self.contraste.value()
        self._submit_set_vcp("contrast", VCP_CONTRAST, value, f"{self.L('contrast')} {value}")

    def _send_sat_ddc(self):
        self._push_history()
        value = self.sat_ddc.value()
        self._submit_set_vcp("sat_ddc", VCP_SATURATION, value, f"{self.L('sat_ddc')} {value}")

    def _send_tint_ddc(self):
        self._push_history()
        value = self.tint_ddc.value()
        self._submit_set_vcp("tint_ddc", VCP_TINT, value, f"{self.L('tint_ddc')} {value}")

    def _submit_color_ddc(self, label, r, g, b):
        mon = self.current_monitor
        if not mon:
            return
        display = mon["display"]
        caps = mon.get("caps") or {}
        key = mon["key"]
        prof = self._profile(key)
        confirmed = self.user_confirmed.get(key, False)
        rgb = (int(r), int(g), int(b))

        def job():
            ok, err, info = apply_color_gains(
                display, caps, prof, rgb, confirmed=confirmed
            )
            if not ok:
                return {"ok": False, "error": err, "data": {"key": key}}
            message = i18n.t(
                "status.rgb_applied", self.lang,
                r=rgb[0], g=rgb[1], b=rgb[2],
            )
            if not info.get("verified"):
                message += " " + i18n.t("status.rgb_unverified", self.lang)
            return {
                "ok": True,
                "message": message,
                "data": {"key": key, "info": info},
            }

        self.ddc_worker.submit("color", label, job)

    def _send_color_ddc(self):
        self._push_history()
        r = self.rgb_sliders["r"].value()
        g = self.rgb_sliders["g"].value()
        b = self.rgb_sliders["b"].value()
        self._submit_color_ddc(self.L("op.rgb", r=r, g=g, b=b), r, g, b)

    def _on_temp_changed(self, value):
        self.temp_val.setText(f"{value} K")
        neutral, maxs = self._rgb_context()
        r, g, b = kelvin_to_gains(value, neutral, maxs)
        self._set_rgb_controls(r, g, b)
        if not self._loading:
            self.color_ddc_timer.start()

    def _on_rgb_changed(self, _value):
        r = self.rgb_sliders["r"].value()
        g = self.rgb_sliders["g"].value()
        b = self.rgb_sliders["b"].value()
        for key, value in (("r", r), ("g", g), ("b", b)):
            self.rgb_labels[key].setText(str(value))
        if not self._loading:
            neutral, maxs = self._rgb_context()
            kelvin = gains_to_kelvin(r, g, b, neutral, maxs)
            self.temp.blockSignals(True)
            self.temp.setValue(kelvin)
            self.temp.blockSignals(False)
            self.temp_val.setText(f"{self.temp.value()} K")
            self.color_ddc_timer.start()

    def _on_preset_changed(self, index):
        if self._loading:
            return
        mon = self.current_monitor
        if not mon or index < 0:
            return
        code = self.preset_combo.itemData(index)
        if not isinstance(code, int):
            return
        self._push_history()
        label = self.preset_combo.itemText(index)
        display = mon["display"]
        caps = mon.get("caps") or {}
        key = mon["key"]
        prof = self._profile(key)
        user_codes = find_user_presets(caps)
        self.user_confirmed[key] = False

        if code in user_codes:
            def job():
                ok, err, learned = apply_user_preset(
                    display, caps, prof, confirmed=False
                )
                if not ok:
                    return {"ok": False, "error": err, "data": {"key": key}}
                return {
                    "ok": True,
                    "message": i18n.t("status.preset_user", self.lang, code=code),
                    "data": {"key": key, "user": True, "learned": learned},
                }

            self.ddc_worker.submit("preset", self.L("preset"), job)
        else:
            def job():
                ok, err = set_vcp(display, VCP_PRESET, code, hex_value=True)
                if not ok:
                    return {"ok": False, "error": err, "data": {"key": key}}
                return {
                    "ok": True,
                    "message": i18n.t("status.preset_applied", self.lang, label=label),
                    "data": {"key": key},
                }

            self.ddc_worker.submit("preset", self.L("preset"), job)

    # -- color software KWin ------------------------------------------------
    def _on_saturation_changed(self, value):
        self.saturation_val.setText(f"{value} %")
        if not self._loading:
            self.color_kwin_timer.start()

    def _on_hue_changed(self, value):
        self.hue_val.setText(f"{value}°")
        if not self._loading:
            self.color_kwin_timer.start()

    def _reset_software_color(self):
        self.saturation.setValue(100)
        self.hue.setValue(0)

    def _send_color_kwin(self):
        self._push_history()
        sat = self.saturation.value() / 100.0
        hue = float(self.hue.value())
        if self.saturation.value() == 100 and self.hue.value() == 0:
            label = self.L("status.software_neutral")
        else:
            label = self.L(
                "status.software",
                sat=self.saturation.value(),
                hue=self.hue.value(),
            )
        self.kwin_worker.submit(
            "color_tune",
            label,
            lambda s=sat, h=hue: apply_color_tune(s, h),
        )

    # -- nitidez KWin -------------------------------------------------------
    def _on_sharp_changed(self, value):
        self.sharp_val.setText(f"{value} %")
        if not self._loading:
            self.sharp_timer.start()

    def _on_radius_changed(self, value):
        self.radius_val.setText(f"{value / 10.0:.1f}")
        if not self._loading:
            self.sharp_timer.start()

    def _on_algorithm_changed(self, _index):
        if not self._loading:
            self.sharp_timer.stop()
            self._send_sharp()

    def _send_sharp(self):
        self._push_history()
        strength = self.sharp.value() / 100.0
        radius = self.radius.value() / 10.0
        algorithm = self.algorithm.currentIndex()
        label = (
            self.L("status.sharp_off")
            if self.sharp.value() == 0
            else self.L("status.sharp", value=self.sharp.value())
        )
        self.kwin_worker.submit(
            "sharp",
            label,
            lambda a=algorithm, s=strength, r=radius: apply_sharp(a, s, r),
        )

    # -- estado KWin --------------------------------------------------------
    def _apply_kwin_state(self, sharp, color):
        sharp = sharp or {}
        color = color or {}
        sharp_supported = bool(sharp.get("supported", False))
        color_supported = bool(color.get("supported", False))

        for w in self.soft_controls:
            w.setEnabled(color_supported)
        for w in self.sharp_controls:
            w.setEnabled(sharp_supported)
        self._soft_note_key = "note.soft_ok" if color_supported else "note.soft_missing"
        self._render_soft_note()
        self._sharp_note_key = "note.sharp_ok" if sharp_supported else "note.sharp_missing"
        self._render_sharp_note()

        was_loading = self._loading
        self._loading = True
        try:
            alg = max(0, min(2, int(sharp.get("algorithm", 0))))
            self.algorithm.setCurrentIndex(alg)
            strength = max(0.0, min(1.5, float(sharp.get("strength", 0.5))))
            self.sharp.setValue(int(round(strength * 100)))
            self.sharp_val.setText(f"{self.sharp.value()} %")
            rad = max(0.5, min(5.0, float(sharp.get("radius", 1.0))))
            self.radius.setValue(int(round(rad * 10)))
            self.radius_val.setText(f"{rad:.1f}")

            sat = max(0.0, min(2.0, float(color.get("saturation", 1.0))))
            hue = max(-180.0, min(180.0, float(color.get("hue", 0.0))))
            hue_i = int(round(hue))
            self.saturation.blockSignals(True)
            self.saturation.setValue(int(round(sat * 100)))
            self.saturation.blockSignals(False)
            self.saturation_val.setText(f"{self.saturation.value()} %")
            self.hue.blockSignals(True)
            self.hue.setValue(hue_i)
            self.hue.blockSignals(False)
            self.hue_val.setText(f"{hue_i}°")
        finally:
            self._loading = was_loading

        # Sincroniza efectos cargados con la configuración guardada
        loaded = bool(sharp.get("loaded", False))
        strength = float(sharp.get("strength", 0.5))
        if sharp_supported and (strength > 0.001) != loaded:
            self._send_sharp()

        color_loaded = bool(color.get("loaded", False))
        sat_v = float(color.get("saturation", 1.0))
        hue_v = float(color.get("hue", 0.0))
        color_active = not (abs(sat_v - 1.0) < 0.001 and abs(hue_v) < 0.05)
        if color_supported and color_active != color_loaded:
            self._send_color_kwin()


def main():
    if "--doctor" in sys.argv:
        text, code = doctor_report_text()
        print(text)
        sys.exit(code)
    if "--version" in sys.argv:
        print(f"TZ Screen-Control {app_version()}")
        sys.exit(0)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("control-pantalla")
    app.setApplicationDisplayName("TZ Screen-Control")
    app.setDesktopFileName("control-pantalla")
    load_fonts()
    icon_path = find_icon()
    if icon_path:
        app.setWindowIcon(QIcon(str(icon_path)))
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
