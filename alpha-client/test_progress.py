"""Exercise the install button, worker callbacks and event pump without a display."""
from pathlib import Path
from queue import Queue
import tempfile
import unittest
from unittest.mock import Mock, call, patch

from client import Client


class ProgressTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        client = self.client = Client.__new__(Client)
        client.root = Path(folder.name)
        client.queue = Queue()
        client.process = None
        client.status = Mock()
        client.window = Mock()
        client.render = Mock()

    def run_install(self, action):
        # Keep the real worker and event producers, running synchronously for the test.
        with patch("client.messagebox.askokcancel", return_value=True), \
                patch("client.threading.Thread", side_effect=lambda target, daemon: Mock(start=target)), \
                patch("client.mod_profile.install", side_effect=action):
            self.client.install_alpha()
        self.assertTrue(self.client.downloading)
        self.client.poll()
        self.assertFalse(self.client.downloading)
        self.client.window.after.assert_called_once_with(80, self.client.poll)

    def test_alpha_stage_and_completion_keep_polling(self):
        def install(root, progress, *, allow_unlock):
            self.assertTrue(allow_unlock)
            progress("Downloading Cube Beta")
            progress("Verifying mods")
            return root / "game"

        self.run_install(install)
        updates = self.client.status.configure.call_args_list
        self.assertEqual(updates[:2], [call(text="Downloading Cube Beta"), call(text="Verifying mods")])
        self.assertIn("Installed", updates[-1].kwargs["text"])

    def test_alpha_stage_and_failure_allow_retry(self):
        def fail(root, progress, *, allow_unlock):
            progress("Verifying mods")
            raise ValueError("Invalid mod")

        with patch("client.messagebox.showerror") as error:
            self.run_install(fail)
            error.assert_called_once_with("Install failed", "Invalid mod")
        self.client.status.configure.assert_called_with(text="Installation failed.")
