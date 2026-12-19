"""Exercise the distributed Alpha package on both platforms in the CI matrix."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DOWNLOADS = ROOT / "downloads"
PACKAGE = "The-Cube-Alpha-Client.vfdn"


class ClientInstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "Alpha Test"
        with zipfile.ZipFile(DOWNLOADS / "The-Cube-Alpha-Client.zip") as archive:
            archive.extractall(self.root)
        self.client = self.root / "alpha-client"
        self.env = dict(os.environ, HOME=str(self.root), APPDATA=str(self.root / "Roaming"),
                        LOCALAPPDATA=str(self.root / "Local"), CI="true")

    def test_shipped_launcher_and_queue_regression(self):
        for p in self.client.iterdir():
            if p.is_file():
                source = ROOT / "alpha-client" / p.name
                self.assertEqual(p.read_bytes().replace(b"\r\n", b"\n"),
                                 source.read_bytes().replace(b"\r\n", b"\n"), p.name)
        subprocess.run([sys.executable, "-B", "-m", "unittest", "test_progress"], cwd=self.client,
                       check=True, env=self.env, timeout=30)

    def test_repeated_install(self):
        if os.name == "nt":
            command = ["cmd.exe", "/d", "/c", "install.cmd"]
            shortcut = self.root / "Roaming/Microsoft/Windows/Start Menu/Programs/The Cube Alpha Client.cmd"
            versions = self.root / "Local/Programs"
        else:
            command = ["sh", str(self.client / "install.sh")]
            shortcut = self.root / ".local/bin/cube-alpha-client"
            versions = self.root / ".local/share/the-cube-alpha-client"
        for _ in range(2):
            subprocess.run(command, cwd=self.client, check=True, env=self.env, timeout=60)
            self.assertTrue(shortcut.is_file())
            folders = list(versions.iterdir())
            self.assertEqual(len(folders), 1)
            self.assertIn(folders[0].name, shortcut.read_text())
            self.assertEqual((folders[0] / "client.py").read_bytes(), (self.client / "client.py").read_bytes())
        if os.name != "nt":
            self.assertTrue(os.access(shortcut, os.X_OK))
            subprocess.run(["sh", "-n", str(shortcut)], check=True)

    def test_vfdn_round_trip_and_reject_tampering(self):
        tools = self.client / "windows"
        package = tools / PACKAGE
        data = package.read_bytes()
        flow = json.loads((tools / "flow.json").read_bytes())
        self.assertEqual(data, (DOWNLOADS / PACKAGE).read_bytes())
        self.assertEqual(hashlib.sha256(data).hexdigest(), flow["sha256"])
        programs = self.root / "Programs"
        command = ["node", "scripts/vfdn.mjs", "extract", "--vfnd", PACKAGE, "-n", flow["id"],
                   "----method-download.net", "-----plugin-download.net", "--sha256", flow["sha256"],
                   "--out", str(programs)]
        package.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
        result = subprocess.run(command, cwd=tools, capture_output=True, text=True, timeout=30)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("verification failed", result.stderr)
        self.assertEqual(list(programs.iterdir()), [])
        package.write_bytes(data)
        for repeat in (False, True):
            result = json.loads(subprocess.check_output(command, cwd=tools, timeout=30))
            self.assertEqual(result["cached"], repeat)
            dest = Path(result["path"])
            self.assertTrue((dest / "Launch The Cube Alpha Client.cmd").is_file())
            for installed in dest.iterdir():
                self.assertEqual(installed.read_bytes(), (self.client / installed.name).read_bytes())
