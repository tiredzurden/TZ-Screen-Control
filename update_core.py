"""Comprobación, descarga e instalación de actualizaciones (sin PyQt).

El módulo separa la lógica descargable/instalable de la interfaz para poder
probarla con Python del sistema y sin Qt.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

GITHUB_REPO = "tiredzurden/control-de-pantalla"
RELEASES_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
USER_AGENT = "TZ-Screen-Control/updater"
TARBALL_SUFFIXES = (".tar.gz", ".tgz")
INSTALL_ITEMS = (
    "control_pantalla.py",
    "i18n.py",
    "ddc_core.py",
    "update_core.py",
    "assets",
    "scripts",
    "packaging",
    "tests",
    "docs",
    "README.md",
    "POST.md",
    "CHANGELOG.md",
    "LICENSE",
    "VERSION",
    "Makefile",
    "requirements.txt",
    ".gitignore",
)


class UpdateError(Exception):
    def __init__(self, message, not_found=False):
        super().__init__(message)
        self.not_found = not_found


def parse_version(text):
    """Devuelve una tupla de enteros (1, 2, 0) o None si no es una versión."""
    if not isinstance(text, str):
        return None
    match = re.search(r"v?(\d+(?:\.\d+)+)", text.strip())
    if not match:
        return None
    try:
        return tuple(int(part) for part in match.group(1).split("."))
    except ValueError:
        return None


def _version_tuple(value):
    if isinstance(value, (tuple, list)):
        try:
            return tuple(int(part) for part in value)
        except (TypeError, ValueError):
            return None
    return parse_version(value)


def version_text(value):
    """Formatea una tupla o cadena de versión para mostrarla."""
    if isinstance(value, (tuple, list)):
        return ".".join(str(int(part)) for part in value)
    return str(value)


def compare_versions(left, right):
    """-1, 0 o 1. Versiones no reconocibles se consideran iguales."""
    left_v = _version_tuple(left)
    right_v = _version_tuple(right)
    if left_v is None or right_v is None:
        return 0
    length = max(len(left_v), len(right_v))
    left_v = left_v + (0,) * (length - len(left_v))
    right_v = right_v + (0,) * (length - len(right_v))
    if left_v > right_v:
        return 1
    if left_v < right_v:
        return -1
    return 0


def parse_release(payload):
    """Normaliza la respuesta de /releases/latest."""
    if not isinstance(payload, dict):
        return None
    tag = payload.get("tag_name") or payload.get("tag")
    version = parse_version(tag)
    if version is None:
        return None
    assets = payload.get("assets")
    if not isinstance(assets, list):
        assets = []
    return {
        "tag": tag,
        "version": version,
        "name": payload.get("name") or tag,
        "body": payload.get("body") or "",
        "published": payload.get("published_at") or "",
        "html_url": payload.get("html_url") or "",
        "assets": [asset for asset in assets if isinstance(asset, dict)],
    }


def find_asset(release, suffixes=TARBALL_SUFFIXES):
    for asset in release.get("assets", []):
        name = (asset.get("name") or "").lower()
        if any(name.endswith(suffix) for suffix in suffixes) and "sha256" not in name:
            return asset
    return None


def parse_sha256sums(text):
    sums = {}
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$", line)
        if match:
            sums[match.group(2)] = match.group(1).lower()
    return sums


def sha256_file(path, chunk_size=1024 * 1024):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_sha256(path, expected):
    if not expected:
        return False
    return sha256_file(path) == expected.lower()


def fetch_json(url, timeout=15):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/vnd.github+json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise UpdateError(
                "No hay publicaciones en GitHub (o el repositorio no es público).",
                not_found=True,
            ) from exc
        raise UpdateError(f"GitHub respondió con el código {exc.code}.") from exc
    except urllib.error.URLError as exc:
        raise UpdateError(f"No se pudo conectar con GitHub: {exc.reason}") from exc
    except Exception as exc:  # noqa: BLE001
        raise UpdateError(f"Error al leer la respuesta de GitHub: {exc}") from exc


def download_file(url, destination, timeout=60):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response, open(
            destination, "wb"
        ) as handle:
            shutil.copyfileobj(response, handle)
    except urllib.error.HTTPError as exc:
        raise UpdateError(f"Descarga falló (HTTP {exc.code}).") from exc
    except urllib.error.URLError as exc:
        raise UpdateError(f"No se pudo descargar: {exc.reason}") from exc
    except Exception as exc:  # noqa: BLE001
        raise UpdateError(f"Error en la descarga: {exc}") from exc


def safe_extract(archive, destination):
    destination = Path(destination).resolve()
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar.getmembers():
            target = (destination / member.name).resolve()
            if target != destination and destination not in target.parents:
                raise UpdateError(f"El archivo contiene una ruta no permitida: {member.name}")
            if member.issym() or member.islnk():
                raise UpdateError("El archivo contiene enlaces simbólicos.")
        tar.extractall(destination)


def _single_app_root(staging):
    root = Path(staging)
    if (root / "control_pantalla.py").is_file() and (root / "VERSION").is_file():
        return root
    candidates = [
        path
        for path in root.iterdir()
        if path.is_dir()
        and (path / "control_pantalla.py").is_file()
        and (path / "VERSION").is_file()
    ]
    if len(candidates) == 1:
        return candidates[0]
    raise UpdateError("El tarball no contiene la estructura de la aplicación.")


def download_release(release, destination, timeout=60):
    """Descarga y valida el tarball. Devuelve rutas del despliegue temporal."""
    if not isinstance(release, dict):
        raise UpdateError("Release inválida.")
    asset = find_asset(release)
    if asset is None:
        raise UpdateError("El release no incluye un archivo .tar.gz.")
    sums_asset = next(
        (
            item
            for item in release.get("assets", [])
            if (item.get("name") or "").lower() == "sha256sums.txt"
        ),
        None,
    )
    if sums_asset is None:
        raise UpdateError("El release no incluye SHA256SUMS.txt.")
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    tarball = destination / asset["name"]
    download_file(asset["browser_download_url"], tarball, timeout=timeout)
    sums_path = destination / "SHA256SUMS.txt"
    download_file(sums_asset["browser_download_url"], sums_path, timeout=timeout)
    sums = parse_sha256sums(sums_path.read_text(encoding="utf-8"))
    expected = sums.get(asset["name"])
    if not expected:
        raise UpdateError("SHA256SUMS.txt no incluye el archivo descargado.")
    if not verify_sha256(tarball, expected):
        raise UpdateError("La suma SHA-256 del tarball no coincide.")
    staging = destination / "staging"
    staging.mkdir(exist_ok=True)
    safe_extract(tarball, staging)
    root = _single_app_root(staging)
    return {
        "tarball": str(tarball),
        "sums": str(sums_path),
        "staging": str(root),
        "asset": asset["name"],
    }


def execute_install(install_dir, staging_dir, items=None):
    """Reemplaza la app por la staging, con copia de seguridad y rollback."""
    install = Path(install_dir)
    staging = Path(staging_dir)
    items = tuple(items or INSTALL_ITEMS)
    if not (staging / "control_pantalla.py").is_file() or not (staging / "VERSION").is_file():
        raise UpdateError("El paquete no parece una instalación de la aplicación.")
    if not install.is_dir():
        raise UpdateError(f"No existe el directorio de instalación: {install}")

    backup = install.parent / f".control-pantalla-backup-{time.strftime('%Y%m%d-%H%M%S')}"
    suffix = 1
    while backup.exists():
        backup = install.parent / f".control-pantalla-backup-{time.strftime('%Y%m%d-%H%M%S')}-{suffix}"
        suffix += 1
    backup.mkdir()
    backed_up = []
    try:
        for item in items:
            source = install / item
            if source.exists():
                target = backup / item
                if source.is_dir():
                    shutil.copytree(source, target)
                else:
                    shutil.copy2(source, target)
                backed_up.append(item)

        for item in items:
            source = staging / item
            if not source.exists():
                continue
            target = install / item
            if source.is_dir():
                if target.exists():
                    shutil.copytree(source, target, dirs_exist_ok=True)
                else:
                    shutil.copytree(source, target)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
        return {"ok": True, "backup": str(backup)}
    except Exception as exc:  # noqa: BLE001
        errors = []
        for item in reversed(backed_up):
            try:
                source = backup / item
                target = install / item
                if source.is_dir():
                    if target.exists():
                        shutil.copytree(source, target, dirs_exist_ok=True)
                    else:
                        shutil.copytree(source, target)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)
            except Exception as restore_error:  # noqa: BLE001
                errors.append(str(restore_error))
        message = str(exc)
        if errors:
            message += f"; restauración parcial: {'; '.join(errors)}"
        return {"ok": False, "error": message, "backup": str(backup)}


def check_for_updates(current_version, repo=None, timeout=15, fetch=None):
    """Devuelve un resultado dict; no lanza excepciones de red."""
    fetch = fetch or fetch_json
    repo = repo or GITHUB_REPO
    url = f"https://api.github.com/repos/{repo}/releases/latest"
    try:
        payload = fetch(url, timeout=timeout)
    except UpdateError as exc:
        return {
            "ok": False,
            "update": False,
            "error": str(exc),
            "not_found": exc.not_found,
            "repo": repo,
        }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "update": False, "error": str(exc), "repo": repo}

    release = parse_release(payload)
    if release is None:
        return {"ok": False, "update": False, "error": "La respuesta de GitHub no es una release válida."}
    current = parse_version(current_version)
    if current is None:
        return {"ok": False, "update": False, "error": "La versión actual no es reconocible."}
    if compare_versions(current, release["version"]) < 0:
        return {
            "ok": True,
            "update": True,
            "current": current,
            "latest": release["version"],
            "current_version": version_text(current),
            "latest_version": version_text(release["version"]),
            "release": release,
            "repo": repo,
        }
    return {
        "ok": True,
        "update": False,
        "current": current,
        "latest": release["version"],
        "current_version": version_text(current),
        "latest_version": version_text(release["version"]),
        "release": release,
        "repo": repo,
    }


def new_temp_directory(prefix="tz-update-"):
    return tempfile.mkdtemp(prefix=prefix)
