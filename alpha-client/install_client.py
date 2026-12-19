"""User-level client installation. Never install mods or edit game profiles here."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().parent
APP_ID = "the-cube-alpha-client"
PACKAGE = "The-Cube-Alpha-Client.vfdn"
START = "Launch The Cube Alpha Client.cmd"
APP_FILES = ("client.py", "art.py", "alpha_core.py", "alpha_home.py",
             "mod_profile.py", "alpha_pack.py", "LICENSE", "README.md")


def shortcut(path, content, marker):
    """Only update shortcuts created by this installer."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or (path.exists() and not path.read_bytes().startswith(marker)):
        raise FileExistsError(f"Existing shortcut is not managed by Alpha: {path}")
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        staged = Path(temp) / path.name
        staged.write_bytes(marker + content)
        staged.chmod(0o755)
        staged.replace(path)


def install_unix(prefix):
    files = {name: (SOURCE / name).read_bytes() for name in (*APP_FILES, "launch.sh")}
    digest = hashlib.sha256()
    for name, data in files.items():
        digest.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    base = prefix / "share" / APP_ID
    base.mkdir(parents=True, exist_ok=True)
    dest = base / digest.hexdigest()[:16]
    if dest.is_symlink():
        raise ValueError(f"Refusing redirected installation: {dest}")
    if dest.exists():
        for name, data in files.items():
            path = dest / name
            if path.is_symlink() or not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"Existing install has changed. Preserved {path}")
    else:
        with tempfile.TemporaryDirectory(dir=base) as temp:
            stage = Path(temp) / "client"
            stage.mkdir()
            for name, data in files.items():
                (stage / name).write_bytes(data)
            (stage / "launch.sh").chmod(0o755)
            stage.rename(dest)
    command = prefix / "bin" / "cube-alpha-client"
    wrapper = f'exec sh {shlex.quote(str(dest / "launch.sh"))} "$@"\n'
    shortcut(command, wrapper.encode(), b"#!/bin/sh\n# The Cube Alpha Client launcher\n")
    print(f"Installed in {dest}\nStart with {shlex.quote(str(command))}")
    return command


def extract_windows(tools, programs):
    """Use download.net's own CLI and its verified, side-by-side installer."""
    node = shutil.which("node")
    if not node or int(subprocess.check_output([node, "-p", "process.versions.node.split('.')[0]"])) < 22:
        raise RuntimeError("Install Node.js 22 or newer to run the download.net installer.")
    flow = json.loads((tools / "flow.json").read_text(encoding="utf-8"))
    if flow["protocol"] != 1 or flow["id"] != APP_ID:
        raise ValueError("Unknown Vned installation configuration.")
    print(flow["installing"], flush=True)
    # Same entry point as vnedfordownloaddotnet.cmd, without a shell.
    result = subprocess.check_output([
        node, str(tools / "scripts/vfdn.mjs"), "extract", "--vfnd", str(tools / PACKAGE),
        "-n", flow["id"], "----method-download.net", "-----plugin-download.net",
        "--out", str(programs), "--sha256", flow["sha256"]], cwd=tools)
    dest = Path(json.loads(result)["path"])
    if dest != programs / (APP_ID + "-" + flow["sha256"][:16]) or not (dest / START).is_file():
        raise ValueError("Unexpected download.net installation folder.")
    print(flow["complete"], dest)
    return dest


def install_windows(local, roaming):
    tools = SOURCE / "windows"
    programs = local / "Programs"
    if tools.is_dir():
        dest = extract_windows(tools, programs)
    else:
        # Source checkout. The release ZIP contains the pinned, MIT-licensed CLI.
        import alpha_core
        archive = SOURCE.parent / "downloads/The-Cube-Alpha-Client.zip"
        if not archive.is_file():
            raise FileNotFoundError("Extract the complete Alpha Client release ZIP and run install.cmd.")
        with tempfile.TemporaryDirectory() as temp:
            alpha_core.extract_zip(archive, Path(temp))
            dest = extract_windows(Path(temp) / "alpha-client/windows", programs)
    menu = roaming / "Microsoft/Windows/Start Menu/Programs/The Cube Alpha Client.cmd"
    launcher = f'@"%LOCALAPPDATA%\\Programs\\{dest.name}\\{START}"\r\n'
    shortcut(menu, launcher.encode("ascii"), b"@rem The Cube Alpha Client launcher\r\n")
    print("Open The Cube Alpha Client from the Start menu.")
    return menu


def main():
    if sys.version_info < (3, 11):
        raise RuntimeError("Install Python 3.11 or newer.")
    try:
        import tkinter
        import venv
    except ImportError as exc:
        raise RuntimeError("Install Python with Tk and venv (python3-tk and python3-venv on Debian/Ubuntu).") from exc
    if sys.platform == "win32":
        install_windows(Path(os.environ["LOCALAPPDATA"]), Path(os.environ["APPDATA"]))
    else:
        install_unix(Path.home() / ".local")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Install failed: {exc}")
