"""Build the standalone ZIP and Windows VFDN using download.net's pinned tools."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CLIENT = ROOT / "alpha-client"
sys.path.insert(0, str(CLIENT))
from install_client import APP_FILES, APP_ID, PACKAGE, START

DOWNLOAD_NET = "4792034b7845d0fc709623663161a71ebe78de37"
VNED = "ca943f962c468b6d1d35025672aa14cec30b4c53"
CLI_FILES = ("LICENSE", "vnedfordownloaddotnet.cmd", "scripts/vfdn.mjs",
             "shared/folder-package.mjs", "shared/fs-operations.mjs",
             "shared/manifest.mjs", "shared/vfdn-extract.mjs")
ZIP_FILES = (*APP_FILES, START, "launch.sh", "install.sh", "install.cmd", "install_client.py",
             "test_alpha.py", "test_mod_profile.py", "test_progress.py", "smoke_mods.py")


def fetch(url, destination, expected):
    with urllib.request.urlopen(url, timeout=60) as response:
        data = response.read(16 * 1024**2)
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected tool checksum for {url}")
    destination.write_bytes(data)


def get_tools(work, windows):
    source = work / "download.net.zip"
    fetch(f"https://codeload.github.com/nuttyinc578/download.net/zip/{DOWNLOAD_NET}", source,
          "a81970b1bde21b2d305fcb1f7c149990a399102a304dd4ddf2f9500c66687f13")
    with zipfile.ZipFile(source) as archive:
        for name in CLI_FILES:
            path = windows / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.read(f"download.net-{DOWNLOAD_NET}/{name}"))

    # The Vned runtime evaluates trusted source expressions. Use only our own
    # installer flow at build time and never distribute or run it on the user's PC.
    runtime = work / "Vned Runtime.py"
    fetch(f"https://raw.githubusercontent.com/nuttyinc578/Vned-progeraiming-lingerge/{VNED}/"
          "68c9f55e4dc1f/vned/Vned%20Runtime.py", runtime,
          "c2f87518a3eb4395385983ff6b4d5d499606152106fd030c1f33483e0cde9bc8")
    flow = json.loads(subprocess.check_output(
        [sys.executable, "-I", str(runtime), str(ROOT / "tools/alpha_installer.vned")],
        cwd=work, timeout=10))
    if flow["protocol"] != 1 or flow["id"] != APP_ID:
        raise ValueError("Unexpected Vned output")
    return flow


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as folder:
        work = Path(folder)
        windows = work / "windows"
        flow = get_tools(work, windows)
        app = work / "app"
        app.mkdir()
        # Stage an explicit inventory. VFDN packs every file, including hidden files.
        for name in ZIP_FILES:
            data = (CLIENT / name).read_bytes().replace(b"\r\n", b"\n")
            (app / name).write_bytes(data.replace(b"\n", b"\r\n") if name.endswith(".cmd") else data)
        payload = work / "payload"
        payload.mkdir()
        for name in (*APP_FILES, START):
            shutil.copyfile(app / name, payload / name)
        cli = ["node", str(windows / "scripts/vfdn.mjs")]
        package = windows / PACKAGE
        subprocess.run([*cli, "build", str(payload), "--out", str(package)], check=True)
        info = json.loads(subprocess.check_output([*cli, "inspect", str(package)]))
        if info["sha256"] != hashlib.sha256(package.read_bytes()).hexdigest():
            raise ValueError("VFDN inspection failed")
        flow["sha256"] = info["sha256"]
        (windows / "flow.json").write_text(json.dumps(flow, indent=2) + "\n", encoding="utf-8", newline="\n")
        bundle = work / "The-Cube-Alpha-Client.zip"
        with zipfile.ZipFile(bundle, "w") as archive:
            for prefix, source, files in (("", app, ZIP_FILES), ("windows/", windows, (*CLI_FILES, "flow.json", PACKAGE))):
                for name in files:
                    entry = zipfile.ZipInfo(f"alpha-client/{prefix}{name}")
                    entry.create_system = 3
                    entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
                    archive.writestr(entry, (source / name).read_bytes(), zipfile.ZIP_DEFLATED)
        for path in (package, bundle):
            print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())
            path.replace(output / path.name)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "downloads")
