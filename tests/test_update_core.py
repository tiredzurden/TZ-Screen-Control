import io
import json
import tarfile
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import update_core


class VersionTests(unittest.TestCase):
    def test_repo_is_current(self):
        self.assertEqual(update_core.GITHUB_REPO, "tiredzurden/TZ-Screen-Control")

    def test_parse_version(self):
        self.assertEqual(update_core.parse_version("v1.2.0"), (1, 2, 0))
        self.assertEqual(update_core.parse_version("2.0"), (2, 0))
        self.assertIsNone(update_core.parse_version("no version"))

    def test_compare(self):
        self.assertLess(update_core.compare_versions("1.2.0", "1.2.1"), 0)
        self.assertGreater(update_core.compare_versions("1.10.0", "1.9.9"), 0)
        self.assertEqual(update_core.compare_versions("1.2.0", "1.2.0.0"), 0)
        self.assertEqual(update_core.version_text((1, 2, 1)), "1.2.1")
        self.assertEqual(update_core.version_text("1.2.1"), "1.2.1")


class ReleaseTests(unittest.TestCase):
    def test_parse_release_and_asset(self):
        payload = {
            "tag_name": "v1.2.1",
            "body": "Changes",
            "assets": [
                {"name": "SHA256SUMS.txt", "browser_download_url": "https://x/SHA256SUMS.txt"},
                {"name": "control-de-pantalla-1.2.1.tar.gz", "browser_download_url": "https://x/app.tar.gz"},
            ],
        }
        release = update_core.parse_release(payload)
        self.assertEqual(release["version"], (1, 2, 1))
        self.assertEqual(update_core.find_asset(release)["name"], "control-de-pantalla-1.2.1.tar.gz")

    def test_sha_sums_and_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "file.txt"
            path.write_text("hola", encoding="utf-8")
            digest = update_core.sha256_file(path)
            sums = update_core.parse_sha256sums(f"{digest}  file.txt\n")
            self.assertEqual(sums["file.txt"], digest)
            self.assertTrue(update_core.verify_sha256(path, digest))
            self.assertFalse(update_core.verify_sha256(path, "0" * 64))

    def test_check_with_fake_fetch(self):
        release = {
            "tag_name": "v1.2.1",
            "body": "New",
            "assets": [{"name": "app.tar.gz", "browser_download_url": "https://x/app.tar.gz"}],
        }
        result = update_core.check_for_updates(
            "1.2.0", fetch=lambda url, timeout: release
        )
        self.assertTrue(result["ok"])
        self.assertTrue(result["update"])
        self.assertEqual(result["latest"], (1, 2, 1))

        same = update_core.check_for_updates(
            "1.2.1", fetch=lambda url, timeout: release
        )
        self.assertTrue(same["ok"])
        self.assertFalse(same["update"])

        def not_found(url, timeout):
            raise update_core.UpdateError("no releases", not_found=True)

        missing = update_core.check_for_updates("1.2.0", fetch=not_found)
        self.assertFalse(missing["ok"])
        self.assertTrue(missing["not_found"])


class InstallTests(unittest.TestCase):
    def _make_tree(self, root, version, brightness):
        root.mkdir(parents=True, exist_ok=True)
        (root / "VERSION").write_text(version + "\n", encoding="utf-8")
        (root / "control_pantalla.py").write_text(f"Brightness = {brightness}\n", encoding="utf-8")
        (root / "assets").mkdir()
        (root / "assets" / "a.txt").write_text("new", encoding="utf-8")

    def test_execute_install_with_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            install = Path(tmp) / "app"
            staging = Path(tmp) / "staging"
            self._make_tree(install, "1.2.0", 10)
            self._make_tree(staging, "1.2.1", 20)
            result = update_core.execute_install(install, staging)
            self.assertTrue(result["ok"], result)
            self.assertTrue(Path(result["backup"]).is_dir())
            self.assertEqual((install / "VERSION").read_text().strip(), "1.2.1")
            self.assertEqual((install / "control_pantalla.py").read_text().strip(), "Brightness = 20")
            self.assertEqual((Path(result["backup"]) / "control_pantalla.py").read_text().strip(), "Brightness = 10")

    def test_safe_extract_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "evil.tar.gz"
            with tarfile.open(archive, "w:gz") as tar:
                info = tarfile.TarInfo("../escaped.txt")
                data = b"evil"
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
            with self.assertRaises(update_core.UpdateError):
                update_core.safe_extract(archive, Path(tmp) / "out")

    def test_install_rejects_bad_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            install = Path(tmp) / "app"
            staging = Path(tmp) / "staging"
            install.mkdir()
            staging.mkdir()
            (staging / "README.md").write_text("x", encoding="utf-8")
            with self.assertRaises(update_core.UpdateError):
                update_core.execute_install(install, staging)


class DownloadTests(unittest.TestCase):
    def test_download_verify_and_extract(self):
        with tempfile.TemporaryDirectory() as tmp:
            tarball = Path(tmp) / "app.tar.gz"
            with tarfile.open(tarball, "w:gz") as tar:
                info = tarfile.TarInfo("control-de-pantalla-1.2.1/control_pantalla.py")
                data = b"print('new')\n"
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
                info2 = tarfile.TarInfo("control-de-pantalla-1.2.1/VERSION")
                data2 = b"1.2.1\n"
                info2.size = len(data2)
                tar.addfile(info2, io.BytesIO(data2))
            digest = update_core.sha256_file(tarball)
            sums = f"{digest}  app.tar.gz\n"
            payload = {
                "tag_name": "v1.2.1",
                "assets": [
                    {"name": "app.tar.gz", "browser_download_url": "http://127.0.0.1:PORT/app.tar.gz"},
                    {"name": "SHA256SUMS.txt", "browser_download_url": "http://127.0.0.1:PORT/SHA256SUMS.txt"},
                ],
            }

            class Handler(BaseHTTPRequestHandler):
                def do_GET(self):
                    if self.path == "/app.tar.gz":
                        self.send_response(200)
                        self.send_header("Content-Type", "application/gzip")
                        self.end_headers()
                        self.wfile.write(tarball.read_bytes())
                    elif self.path == "/SHA256SUMS.txt":
                        body = sums.encode()
                        self.send_response(200)
                        self.send_header("Content-Type", "text/plain")
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                    else:
                        self.send_response(404)
                        self.end_headers()

                def log_message(self, *args):
                    pass

            server = HTTPServer(("127.0.0.1", 0), Handler)
            port = server.server_port
            payload["assets"][0]["browser_download_url"] = payload["assets"][0]["browser_download_url"].replace("PORT", str(port))
            payload["assets"][1]["browser_download_url"] = payload["assets"][1]["browser_download_url"].replace("PORT", str(port))
            import threading

            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                release = update_core.parse_release(payload)
                destination = Path(tmp) / "download"
                paths = update_core.download_release(release, destination)
                self.assertTrue(Path(paths["staging"], "control_pantalla.py").is_file())
                self.assertEqual((Path(paths["staging"]) / "VERSION").read_text().strip(), "1.2.1")
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
