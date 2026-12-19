"""Offline tests. No game checkout, display, or GitHub credentials needed."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
import zipfile

import alpha_core as core
import alpha_pack


def portable(*names):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as package:
        for name in names:
            package.writestr(name, b"test fixture")
    return data.getvalue()


def build(tag="6.4.2", data=b"payload"):
    return core.Release(tag, f"The-Cube-Beta-Test-{tag}-Portable.zip",
                        len(data), "sha256:" + hashlib.sha256(data).hexdigest())


def metadata(release):
    return {"tag_name": release.tag, "prerelease": "-nightly" in release.tag,
            "assets": [{"name": release.name, "size": release.size,
                        "browser_download_url": release.url, "digest": release.digest}]}


def page(*releases):
    return "".join(f'<a href="{r.url}">Portable ZIP</a>' for r in releases)


class CatalogTests(unittest.TestCase):
    def test_only_site_listings_with_matching_github_metadata(self):
        stable = build()
        nightly = build("6.4.3-nightly.3")
        hidden = build("6.5.0")
        releases = [metadata(r) for r in (hidden, stable, nightly)]
        self.assertEqual(core.catalog(releases, page(stable, nightly)),
                         {"Stable": stable, "Nightly": nightly})

    def test_reject_missing_digest_wrong_repo_draft_or_channel(self):
        release = build()
        for key, value in [("digest", None), ("browser_download_url", "https://example.org/x.zip"),
                           ("size", 0), ("draft", True), ("prerelease", True)]:
            with self.subTest(key=key):
                item = metadata(release)
                target = item if key in ("draft", "prerelease") else item["assets"][0]
                target[key] = value
                with self.assertRaises(ValueError):
                    core.catalog([item], page(release))

    def test_uses_website_source_if_pages_is_down(self):
        release = build()
        with patch.object(core, "metadata", side_effect=[
            json.dumps([metadata(release)]), OSError("offline"), page(release)
        ]) as read:
            self.assertEqual(core.discover()["Stable"], release)
            self.assertEqual([c.args[0] for c in read.call_args_list],
                             [core.RELEASES, core.SITE, core.SITE_SOURCE])

    def test_untrusted_redirect_rejected(self):
        with self.assertRaises(ValueError):
            core.Redirects().redirect_request(None, None, 302, "", {}, "https://github.com.example.org/foo")


class ClientTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def install(self, tag="6.4.2"):
        data = portable("The Cube Beta Halloween Update.exe", "cpe.exe", "addons/example.py")
        with patch.object(core, "fetch", return_value=io.BytesIO(data)):
            return core.install(self.root, build(tag, data))

    def test_side_by_side_and_offline_discovery(self):
        stable = self.install()
        nightly = self.install("6.4.3-nightly.3")
        save = stable.parent / "save"
        save.write_bytes(b"mine")
        with self.assertRaises(FileExistsError):
            self.install()
        self.assertEqual(core.installed(self.root), {"Nightly": nightly, "Stable": stable})
        newer = self.install("6.4.10")
        self.assertEqual(core.installed(self.root)["Stable"], newer)
        self.assertEqual(save.read_bytes(), b"mine")

    def test_reject_corrupt_and_incomplete_downloads_without_residue(self):
        for bad in (b"payloae", b"part", b"too long"):
            with patch.object(core, "fetch", return_value=io.BytesIO(bad)):
                with self.assertRaises(ValueError):
                    core.install(self.root, build())
            self.assertEqual(list((self.root / "games").iterdir()), [])

    def test_reject_unsafe_archives_before_extraction(self):
        for bad in ("../escape", "C:/evil", "dir\\file", "/absolute", "nul.txt",
                    "file:stream", "the cube beta.exe"):
            with self.subTest(name=bad):
                data = portable("The Cube Beta.exe", bad)
                with self.assertRaises(ValueError):
                    core.unpack(io.BytesIO(data), self.root / "stage")
                self.assertFalse((self.root / "stage").exists())

    def test_no_launch_of_installer_or_unrelated_script(self):
        for name in ("The Cube Beta Setup.exe", "cpe.exe", "launcher.py"):
            path = self.root / name
            path.touch()
            with self.assertRaises(ValueError):
                core.launch_command(path)

    def test_windows_launch_uses_game_directory_and_no_shell(self):
        game = self.install()
        with patch.object(sys, "platform", "win32"), patch.object(core.subprocess, "Popen") as run:
            core.launch(game)
            run.assert_called_once_with([str(game)], cwd=game.parent)

    def test_real_python_child_and_working_directory(self):
        script = self.root / "the_cube_beta_summer.py"
        script.write_text("from pathlib import Path\nPath('ran').touch()\n")
        with patch.dict(os.environ, CUBE_GAME_PYTHON=sys.executable):
            self.assertEqual(core.launch(script).wait(timeout=10), 0)
        self.assertTrue((self.root / "ran").exists())

    def test_pack_is_optional_and_preserves_edits(self):
        game = self.install()
        path = game.parent / "addons" / "alpha_pack.py"
        self.assertFalse(path.exists())
        core.set_pack(game, True)
        self.assertEqual(path.read_bytes(), core.PACK.read_bytes())
        core.set_pack(game, False)
        self.assertFalse(path.exists())
        path.write_bytes(b"edited")
        with self.assertRaises(FileExistsError):
            core.set_pack(game, True)
        with self.assertRaises(ValueError):
            core.set_pack(game, False)
        self.assertEqual(path.read_bytes(), b"edited")

    def test_pack_registers_shapes_and_event(self):
        api = Mock(spec=["about", "shape", "event"])
        alpha_pack.register(api)
        self.assertEqual([call.kwargs["name"] for call in api.shape.call_args_list],
                         ["Mint Prism", "Violet Core"])
        self.assertEqual(api.event.call_args.kwargs["name"], "Orbital Drift")


if __name__ == "__main__":
    unittest.main()
