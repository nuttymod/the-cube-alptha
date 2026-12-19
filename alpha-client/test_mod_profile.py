"""Profile safety checks, without downloading or executing any game code."""
from pathlib import Path
import io
import json
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import mod_profile as mods


def package(content=b"pass", api="CubeBeta/1"):
    manifest = {"api": api, "schema": 1, "startup": "python/start.py",
                "files": {"python/start.py": mods.digest(b"pass")}}
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w") as archive:
        for name, payload in (("custom-cube.json", json.dumps(manifest).encode()),
                              ("python/start.py", content)):
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            archive.addfile(info, io.BytesIO(payload))
    return data.getvalue()


class ModProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.game = mods.entry(self.root)

    def test_install_requires_explicit_opt_in(self):
        with patch.object(mods, "download") as download, self.assertRaises(PermissionError):
            mods.install(self.root, print)
        download.assert_not_called()
        self.assertFalse(self.game.parent.exists())

    def test_bad_download_never_reaches_extraction(self):
        with patch.object(mods.core, "fetch", return_value=io.BytesIO(b"invalid")), \
                patch.object(mods.core, "extract_zip") as unpack, self.assertRaisesRegex(ValueError, "SHA-256"):
            mods.install(self.root, lambda message: None, allow_unlock=True)
        unpack.assert_not_called()
        self.assertFalse(self.game.parent.exists())

    def test_custom_cube_hook_validation(self):
        self.assertEqual(mods.custom_hook(package()), b"pass")
        for invalid in (package(b"modified"), package(api="CubeBeta/2")):
            with self.assertRaises(ValueError):
                mods.custom_hook(invalid)

    def test_no_overwrite_and_no_automatic_reunlock(self):
        self.game.parent.mkdir(parents=True)
        self.game.write_bytes(b"existing")
        state = self.game.with_name("cpeloader_state.json")
        state.write_bytes(b'{"unlocked":false}')
        with self.assertRaises(FileExistsError):
            mods.install(self.root, print, allow_unlock=True)
        with self.assertRaises(PermissionError):
            mods.launch(self.root)
        self.assertFalse(json.loads(state.read_bytes())["unlocked"])
        self.assertEqual(self.game.read_bytes(), b"existing")

    def test_launch_uses_profile_python_and_directory(self):
        self.game.parent.mkdir(parents=True)
        self.game.touch()
        self.game.with_name("cpeloader_state.json").write_bytes(b'{"unlocked":true}')
        with patch.object(mods.subprocess, "Popen") as run:
            mods.launch(self.root)
            run.assert_called_once_with([str(mods.interpreter(self.root)), self.game.name], cwd=self.game.parent)
