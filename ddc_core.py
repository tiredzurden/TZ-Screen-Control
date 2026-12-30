"""Lógica DDC/CI y utilidades sin dependencias de PyQt6.

Este módulo contiene:
- Detección de monitores con `ddcutil detect --brief`.
- Lectura de capacidades MCCS (`ddcutil capabilities`) y de valores VCP.
- Escritura de controles VCP con reintentos.
- Aprendizaje del preset "Usuario" de cada monitor para aplicar ganancias RGB.
- Conversión entre temperatura de color (Kelvin) y ganancias RGB.
"""

from __future__ import annotations

import re
import subprocess
import time

DDCUTIL = "ddcutil"

# Códigos VCP que la app sabe leer y controlar
VCP_BRIGHTNESS = 0x10
VCP_CONTRAST = 0x12
VCP_PRESET = 0x14
VCP_RED = 0x16
VCP_GREEN = 0x18
VCP_BLUE = 0x1A
VCP_SATURATION = 0x8A
VCP_TINT = 0x90

RGB_CODES = (VCP_RED, VCP_GREEN, VCP_BLUE)
READ_CODES = (
    VCP_BRIGHTNESS,
    VCP_CONTRAST,
    VCP_PRESET,
    VCP_RED,
    VCP_GREEN,
    VCP_BLUE,
    VCP_SATURATION,
    VCP_TINT,
)

# Tabla base de temperatura de color.
# Ganancia neutra = 50/50/50 (a 6500 K) con máximo 100 por canal.
# Para otros rangos/neutros se escala proporcionalmente en kelvin_to_gains().
TEMP_TABLE = (
    (3000, (50, 35, 19)),
    (3500, (50, 38, 24)),
    (4000, (50, 41, 28)),
    (4500, (50, 44, 32)),
    (5000, (50, 46, 36)),
    (5500, (50, 48, 40)),
    (6000, (50, 49, 45)),
    (6500, (50, 50, 50)),
    (7000, (47, 49, 50)),
    (7500, (44, 48, 50)),
    (8000, (42, 47, 50)),
    (8500, (40, 46, 50)),
    (9000, (38, 45, 50)),
    (9500, (36, 44, 50)),
    (10000, (34, 43, 50)),
)


# ---------------------------------------------------------------------------
# Utilidades de proceso
# ---------------------------------------------------------------------------

def run_cmd(args, timeout=6):
    """Ejecuta un comando y devuelve (returncode, stdout, stderr)."""
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except FileNotFoundError:
        return 127, "", f"no se encontró el comando {args[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", "tiempo de espera agotado"
    except Exception as exc:  # noqa: BLE001
        return 1, "", str(exc)


def short_error(out, err):
    """Devuelve la última línea útil de un error de ddcutil."""
    text = (err or "").strip() or (out or "").strip()
    if not text:
        return "error desconocido"
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else "error desconocido"


# ---------------------------------------------------------------------------
# Parsers (funciones puras, cubiertas por tests)
# ---------------------------------------------------------------------------

def parse_detect(text):
    """Parsea la salida de `ddcutil detect --brief`.

    Devuelve una lista de diccionarios con display, bus, connector, mfg,
    model, serial, key y label.
    """
    displays = []
    cur = None

    def finish(item):
        if not item or not item.get("_valid"):
            return
        item.pop("_valid", None)
        mfg = item.get("mfg", "") or "Desconocido"
        model = item.get("model", "") or f"Monitor {item['display']}"
        serial = item.get("serial", "") or ""
        connector = item.get("connector", "") or ""
        bus = item.get("bus", "") or ""
        item["mfg"] = mfg
        item["model"] = model
        item["serial"] = serial
        item["key"] = f"{mfg}|{model}|{serial or connector or bus or item['display']}"
        extras = []
        extras.append(f"Display {item['display']}")
        if connector:
            extras.append(connector)
        item["label"] = f"{model} · {' · '.join(extras)}"
        displays.append(item)

    for raw in str(text or "").splitlines():
        line = raw.rstrip()
        m = re.match(r"^\s*Display\s+(\d+)\s*$", line)
        if m:
            finish(cur)
            cur = {"display": int(m.group(1)), "_valid": True}
            continue
        if cur is None:
            continue
        if re.match(r"^\s*Invalid display\b", line, re.IGNORECASE):
            cur["_valid"] = False
            continue
        m = re.match(r"^\s*([^:]+?):\s*(.*)$", line)
        if not m:
            continue
        key = m.group(1).strip().lower()
        val = m.group(2).strip()
        if key == "i2c bus":
            cur["bus"] = val
        elif key == "drm connector":
            cur["connector"] = val
        elif key == "monitor":
            parts = [p.strip() for p in val.split(":")]
            cur["mfg"] = parts[0] if len(parts) > 0 else ""
            cur["model"] = parts[1] if len(parts) > 1 and parts[1] else val
            cur["serial"] = parts[2] if len(parts) > 2 else ""
        elif key == "serial number" and val and not cur.get("serial"):
            cur["serial"] = val
        elif key == "mfg id" and val:
            cur["mfg"] = val.split(" - ")[0].strip()
        elif key == "model" and val and not cur.get("model"):
            cur["model"] = val
    finish(cur)
    return displays


def parse_capabilities(text):
    """Parsea `ddcutil capabilities` y devuelve {codigo: {name, values}}."""
    features = {}
    cur = None
    in_values = False
    for raw in str(text or "").splitlines():
        line = raw.rstrip()
        m = re.match(r"^\s*Feature:\s*([0-9A-Fa-f]{2})\s*(?:\((.*)\))?\s*$", line)
        if m:
            code = int(m.group(1), 16)
            cur = {"name": (m.group(2) or "").strip(), "values": []}
            features[code] = cur
            in_values = False
            continue
        if cur is None:
            continue
        if re.match(r"^\s*Values:\s*$", line):
            in_values = True
            continue
        if in_values:
            mv = re.match(r"^\s*([0-9A-Fa-f]{2}):\s*(.+?)\s*$", line)
            if mv:
                cur["values"].append((int(mv.group(1), 16), mv.group(2).strip()))
            elif line.strip() == "":
                continue
            else:
                in_values = False
    return features


def parse_getvcp(text):
    """Parsea la salida breve de `ddcutil getvcp`.

    Devuelve {codigo: {"type", "value", "max"}}. Las líneas ERR se ignoran.
    """
    result = {}

    def parse_token(tok):
        tok = tok.strip()
        if not tok:
            return None
        if tok.lower().startswith("x"):
            try:
                return int(tok[1:], 16)
            except ValueError:
                return None
        try:
            return int(tok)
        except ValueError:
            return None

    for raw in str(text or "").splitlines():
        line = raw.strip()
        m = re.match(r"^VCP\s+([0-9A-Fa-f]{2})\s+(\S+)\s*(.*)$", line)
        if not m:
            continue
        code = int(m.group(1), 16)
        vtype = m.group(2).upper()
        rest = m.group(3).strip()
        if not rest or rest.upper().startswith("ERR"):
            continue
        parts = rest.split()
        value = parse_token(parts[0])
        if value is None:
            continue
        maxv = parse_token(parts[1]) if len(parts) > 1 else None
        result[code] = {"type": vtype, "value": value, "max": maxv}
    return result


# ---------------------------------------------------------------------------
# Temperatura de color <-> ganancias RGB
# ---------------------------------------------------------------------------

def _clamp(value, low, high):
    return max(low, min(high, value))


def kelvin_to_gains(kelvin, neutral=(50, 50, 50), maxs=(100, 100, 100)):
    """Convierte Kelvin a ganancias RGB escaladas al neutro y máximos del monitor."""
    k = _clamp(int(kelvin), TEMP_TABLE[0][0], TEMP_TABLE[-1][0])
    base = TEMP_TABLE[-1][1]
    if k <= TEMP_TABLE[0][0]:
        base = TEMP_TABLE[0][1]
    elif k >= TEMP_TABLE[-1][0]:
        base = TEMP_TABLE[-1][1]
    else:
        for (k1, c1), (k2, c2) in zip(TEMP_TABLE, TEMP_TABLE[1:]):
            if k1 <= k <= k2:
                t = (k - k1) / (k2 - k1)
                base = tuple(a + (b - a) * t for a, b in zip(c1, c2))
                break
    gains = []
    for index in range(3):
        neut = float(neutral[index]) if neutral[index] else 50.0
        maxv = float(maxs[index]) if maxs[index] else 100.0
        value = base[index] * neut / 50.0
        gains.append(int(round(_clamp(value, 0.0, maxv))))
    return tuple(gains)


def gains_to_kelvin(r, g, b, neutral=(50, 50, 50), maxs=(100, 100, 100)):
    """Estima el Kelvin más cercano para unas ganancias RGB dadas."""
    base = []
    for value, neut in zip((r, g, b), neutral):
        neut = float(neut) if neut else 50.0
        base.append(float(value) * 50.0 / neut)
    best_k = 6500
    best_d = None
    for kelvin, gains in TEMP_TABLE:
        dist = sum((base[i] - gains[i]) ** 2 for i in range(3))
        if best_d is None or dist < best_d:
            best_d = dist
            best_k = kelvin
    return best_k


# ---------------------------------------------------------------------------
# Aprendizaje del preset Usuario (VCP 0x14)
# ---------------------------------------------------------------------------

def find_user_presets(caps):
    """Devuelve los códigos de preset cuyo nombre contiene 'user'/'usuario'."""
    info = (caps or {}).get(VCP_PRESET) or {}
    codes = []
    for code, label in info.get("values", []):
        low = str(label).lower()
        if "user" in low or "usuario" in low:
            codes.append(code)
    return codes


def user_preset_candidates(caps):
    """Lista ordenada de valores a probar al escribir VCP 0x14 para modo Usuario.

    Algunos firmwares (p. ej. MSI FALCON) leen 0x0b como User 1 pero necesitan
    que se escriba 0x0a para activarlo. Por eso se prueban primero los códigos
    de usuario declarados en capacidades, luego su predecesor y alternativas.
    """
    user_codes = find_user_presets(caps)
    candidates = []

    def add(value):
        if isinstance(value, int) and 0 <= value <= 0xFF and value not in candidates:
            candidates.append(value)

    for code in user_codes:
        add(code)
    if user_codes:
        add(user_codes[0] - 1)
    for fallback in (0x0B, 0x0A, 0x0C, 0x0F):
        add(fallback)
    return candidates, user_codes


# ---------------------------------------------------------------------------
# Operaciones con ddcutil
# ---------------------------------------------------------------------------

def detect_displays():
    """Ejecuta `ddcutil detect --brief` y devuelve monitores detectados."""
    rc, out, err = run_cmd([DDCUTIL, "detect", "--brief"], timeout=20)
    displays = parse_detect(out)
    if not displays:
        raw = (out + "\n" + err).strip()
        msg = short_error(out, err)
        low = raw.lower()
        if "permission" in low or "permissions" in low or "access denied" in low:
            msg += " · sin permisos sobre /dev/i2c-*"
        elif rc == 0 and not raw:
            msg = "ddcutil no devolvió monitores"
        return {"ok": False, "displays": [], "error": msg, "raw": raw}
    return {"ok": True, "displays": displays, "error": ""}


def read_capabilities(display):
    """Lee y parsea las capacidades MCCS del monitor indicado."""
    rc, out, err = run_cmd(
        [DDCUTIL, "--display", str(display), "capabilities"], timeout=12
    )
    if rc != 0 and not out.strip():
        return {"ok": False, "vcp": {}, "error": short_error(out, err)}
    return {"ok": True, "vcp": parse_capabilities(out), "error": ""}


def read_vcp(display, codes):
    """Lee varios códigos VCP en una sola llamada.

    Devuelve (valores, error). Aunque algún código no exista (rc=1), se
    conservan los valores que sí respondieron.
    """
    cmd = [
        DDCUTIL,
        "--display",
        str(display),
        "--brief",
        "getvcp",
        *[f"{code:x}" for code in codes],
    ]
    rc, out, err = run_cmd(cmd, timeout=14)
    values = parse_getvcp(out)
    if not values and rc != 0:
        time.sleep(0.2)
        rc, out, err = run_cmd(cmd, timeout=14)
        values = parse_getvcp(out)
    return values, ("" if values else short_error(out, err))


def set_vcp(display, code, value, hex_value=False, retries=2):
    """Escribe un código VCP. Devuelve (ok, error)."""
    val_str = f"0x{int(value):02x}" if hex_value else str(int(value))
    cmd = [
        DDCUTIL,
        "--display",
        str(display),
        "--noverify",
        "setvcp",
        f"{code:02x}",
        val_str,
    ]
    last = ""
    for attempt in range(max(1, retries)):
        rc, out, err = run_cmd(cmd, timeout=8)
        if rc == 0:
            return True, ""
        last = short_error(out, err)
        if attempt + 1 < retries:
            time.sleep(0.16)
    return False, last


def _read_preset(display):
    vals, _ = read_vcp(display, [VCP_PRESET])
    info = vals.get(VCP_PRESET)
    return info.get("value") if info else None


def apply_user_preset(display, caps, profile, confirmed=False):
    """Activa el preset Usuario del monitor y aprende cómo hacerlo.

    - Si `profile` ya tiene user_write/user_read y `confirmed` es True, no
      vuelve a escribir VCP 0x14 (optimización para cambios seguidos).
    - Si no está confirmado, escribe el código aprendido y verifica lectura.
    - Si no hay códigos aprendidos (o fallan), prueba candidatos y guarda el
      par (user_write, user_read) en `profile`.

    Devuelve (ok, error, learned).
    """
    learned = False
    user_codes = find_user_presets(caps)
    write_code = profile.get("user_write")
    read_code = profile.get("user_read")
    known = isinstance(write_code, int) and isinstance(read_code, int)

    if known and confirmed:
        return True, "", False

    if known:
        ok, _ = set_vcp(display, VCP_PRESET, write_code, hex_value=True)
        if ok:
            readback = None
            for delay in (0.55, 0.75):
                time.sleep(delay)
                readback = _read_preset(display)
                if readback == read_code or (user_codes and readback in user_codes):
                    return True, "", False

    original = _read_preset(display)
    candidates, _ = user_preset_candidates(caps)
    for candidate in candidates:
        ok, _ = set_vcp(display, VCP_PRESET, candidate, hex_value=True)
        if not ok:
            continue
        for delay in (0.5, 0.7):
            time.sleep(delay)
            readback = _read_preset(display)
            matched = (
                readback in user_codes
                if user_codes
                else (readback == candidate)
            )
            if matched:
                profile["user_write"] = candidate
                profile["user_read"] = readback
                learned = True
                return True, "", learned

    if original is not None:
        set_vcp(display, VCP_PRESET, original, hex_value=True)
    return (
        False,
        "no se pudo activar el modo Usuario del monitor (VCP 0x14)",
        learned,
    )


def apply_color_gains(display, caps, profile, rgb, confirmed=False):
    """Aplica ganancias RGB (0x16/0x18/0x1A), entrando antes en modo Usuario.

    `profile` se modifica in-place con los códigos aprendidos del preset.
    Devuelve (ok, error, info) donde info incluye user_confirmed y verified.
    """
    info = {"user_confirmed": bool(confirmed), "verified": False, "learned": False}

    if VCP_PRESET in (caps or {}):
        ok, err, learned = apply_user_preset(display, caps, profile, confirmed)
        if not ok:
            return False, err, info
        info["user_confirmed"] = True
        info["learned"] = learned
        if learned:
            # El cambio de preset en algunos monitores tarda en asentarse.
            time.sleep(0.25)

    targets = {
        VCP_RED: int(rgb[0]),
        VCP_GREEN: int(rgb[1]),
        VCP_BLUE: int(rgb[2]),
    }
    for code, value in targets.items():
        ok, err = set_vcp(display, code, value)
        if not ok:
            return False, f"error al escribir VCP 0x{code:02X}: {err}", info

    time.sleep(0.2)
    vals, _ = read_vcp(display, list(targets))
    verified = all(
        code in vals and vals[code].get("value") == value
        for code, value in targets.items()
    )
    if not verified:
        for code, value in targets.items():
            set_vcp(display, code, value)
        time.sleep(0.2)
        vals, _ = read_vcp(display, list(targets))
        verified = all(
            code in vals and vals[code].get("value") == value
            for code, value in targets.items()
        )
    info["verified"] = verified
    return True, "", info


def max_of(values, code, default=100):
    """Máximo VCP informado por el monitor (o `default`)."""
    info = (values or {}).get(code)
    if isinstance(info, dict):
        maxv = info.get("max")
        if isinstance(maxv, int) and maxv > 0:
            return maxv
    return default


def scan_monitors():
    """Detecta monitores, sus capacidades y valores VCP actuales."""
    detection = detect_displays()
    if not detection["ok"]:
        return {"ok": False, "error": detection["error"], "monitors": []}

    monitors = []
    for base in detection["displays"]:
        display = base["display"]
        caps_info = read_capabilities(display)
        caps = caps_info.get("vcp", {}) if caps_info.get("ok") else {}
        values, values_error = read_vcp(display, list(READ_CODES))
        supported = sorted(
            code for code in READ_CODES if code in caps or code in values
        )
        mon = dict(base)
        mon["caps"] = caps
        mon["caps_ok"] = bool(caps_info.get("ok"))
        mon["caps_error"] = caps_info.get("error", "")
        mon["values"] = values
        mon["values_error"] = values_error
        mon["supported"] = supported
        monitors.append(mon)
    return {"ok": True, "error": "", "monitors": monitors}


# ---------------------------------------------------------------------------
# Detección de modo HDR (KWin / Wayland)
# ---------------------------------------------------------------------------

def _hdr_from_proc():
    """Busca --enable-hdr/--disable-hdr en el cmdline de los procesos."""
    try:
        out = subprocess.run(
            ["ps", "-eo", "args"], capture_output=True, text=True, timeout=5
        ).stdout
    except Exception:  # noqa: BLE001
        return None
    if "--enable-hdr" in out:
        return True
    if "--disable-hdr" in out:
        return False
    return None


def _hdr_capable():
    """True si la sesión Wayland expone un gestor de color (HDR posible)."""
    rc, out, _err = run_cmd(
        [
            "gdbus",
            "call",
            "--session",
            "--dest",
            "org.freedesktop.DBus",
            "--object-path",
            "/org/freedesktop/DBus",
            "--method",
            "org.freedesktop.DBus.ListNames",
        ],
        timeout=5,
    )
    if rc != 0:
        return False
    return "org.wl.ColorManager" in out


def detect_hdr_state():
    """Devuelve True (HDR activo), False (SDR) o None (desconocido)."""
    return _hdr_from_proc()


def hdr_session_capable():
    """True si el entorno podría soportar modo HDR."""
    if _hdr_from_proc() is not None:
        return True
    return _hdr_capable()
