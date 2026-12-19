"""Install an isolated source edition using Cube Beta's CPELoader v2 profile API."""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import zipfile

import alpha_core as core

EDITION = "alpha-1.1"
BETA = "2757e8139dee52a0a3d3391b8f6d79ab96abd3c4"
NUTTY = "3d93040c29907e0218a8ce682850f4d0ac48f53f"
FLASH = "https://github.com/nuttyinc578/CPE-flashing-tool/releases/download/v1.2.9/"
SOURCES = {
    "Cube Beta": (f"https://codeload.github.com/{core.REPO}/zip/{BETA}",
                  "8880d2d240dab430885ba2ee82f0fd6d0f1f5c40cd19f83c32da19ad0382992e"),
    "NuttyMod Root": (FLASH + "NuttyMod-Root-1.0.0-Packages.zip",
                      "4fa155791c0c4b17569579e6dcf2e8ac8dd476cd9f55b02b1d868e448c13244a"),
    "Ortain engine": (FLASH + "CPE-Series-2-Ortain.zip",
                      "5d898aae785e0464351bea5553f8c699dfb514f3909b68c3c699276d4d2dfc56"),
    "Ortain": (FLASH + "Custom-Cube-Beta-Ortain.tar",
               "bd0a238e04dd884f824ac0e180c6ce69895d20228024667940bee11933409b96"),
    "NuttyMod Client": (
        f"https://raw.githubusercontent.com/nuttyinc578/nuttymod-client-for-the-cube-beta/{NUTTY}/downloads/NuttyMod-Client-1.0.2.tar",
        "55fcd4f6ae6667c60e902736e1e23f6b3974e414b5a55a9183775b5f31b841b5"),
    "Build Mode": (FLASH + "Custom-Cube-Beta-Build-Mode.tar",
                   "c76cb095d2253d590f049e0098602fbd254d88a76b1f411b1584a48e0e5f8160"),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def download(name):
    url, expected = SOURCES[name]
    with core.fetch(url, timeout=60) as response:
        data = response.read(16 * 1024**2 + 1)
    if digest(data) != expected:
        raise ValueError(f"{name} SHA-256 mismatch. No mods were activated.")
    return data


def member(data, name):
    # Read exact names only, never extract arbitrary TAR paths.
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        item = archive.getmember(name)
        if not item.isfile() or item.size > 1024**2:
            raise ValueError(f"Unexpected package entry: {name}")
        return archive.extractfile(item).read()


def custom_hook(data):
    manifest = json.loads(member(data, "custom-cube.json"))
    startup = manifest["startup"]
    script = member(data, startup)
    if (manifest["schema"] != 1 or manifest["api"] != "CubeBeta/1"
            or manifest["files"] != {startup: digest(script)}):
        raise ValueError("Invalid Custom Cube startup manifest.")
    return script


def put(game, name, data):
    path = game / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"The game already has a different {name}.")
    else:
        path.write_bytes(data)
    return digest(data)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def install_root(game, data):
    """Keep the Root inventory and mode checks expected by nuttymod_root_support."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        def read(name):
            return archive.read("NuttyMod-Root/" + name)
        verification = read("nuttymod_cube_verifycation.tar")
        root = read("nuttymod_root.tar")
        mode = read("rootmode.tar")
        loaders = read("NuttyMod-Root-Loader.zip")
        loader = read("nuttymod_loader.py")
    manifest = json.loads(member(verification, "verification.json"))
    if manifest["sha256"] != dict(root_tar=digest(root), rootmode_tar=digest(mode),
                                  loader_py=digest(loader), loader_zip=digest(loaders)):
        raise ValueError("NuttyMod Root package verification failed.")
    put(game, "userdata/nuttymod_cube_verifycation.tar", verification)
    files = {"cp/nuttymod_root.tar": root, "cp/rootmode.tar": mode,
             "cp/root_manifest.json": member(root, "root_manifest.json")}
    with zipfile.ZipFile(io.BytesIO(loaders)) as archive:
        for name in ("nuttymod_loader.py", "README.md"):
            files["loader/" + name] = archive.read("nuttymod_loader/" + name)
    if files["loader/nuttymod_loader.py"] != loader:
        raise ValueError("NuttyMod Root loader mismatch.")
    inventory = {"userdata/nuttymod/" + name: put(game, "userdata/nuttymod/" + name, value)
                 for name, value in files.items()}
    modes = {name: put(game, name, member(mode, name))
             for name in ("root_mode_loader.py", "root_mode_runtime.py", "rootmode_manifest.json")}
    write_json(game / "userdata/userdata.json", {"schema": 1, "edition": EDITION})
    write_json(game / "userdata/nuttymod/settings.json", {
        "schema": 1, "game": {"title": "The Cube Alpha Client", "theme": "christmas"},
        "cpe": {"bridge_enabled": False}})
    return {"schema": 1, "version": manifest["version"], "files": inventory,
            "loader": "userdata/nuttymod/loader/nuttymod_loader.py",
            "root_mode": {"version": "1", "library": "1.2", "files": modes}}


def configure(game, progress):
    progress("Verifying NuttyMod Root and Root Mode…")
    root = install_root(game, download("NuttyMod Root"))
    progress("Installing CPE Series 2 Ortain…")
    with zipfile.ZipFile(io.BytesIO(download("Ortain engine"))) as engine:
        for name in ("__init__.py", "engine.py", "physics.py", "LICENSE", "README.md"):
            prefix = "cpe-series-2-ortain/" + ("cpe_project/" if name.endswith(".py") else "")
            put(game, "cpe_project/" + name, engine.read(prefix + name))
    write_json(game / "cpe-backend.json", {"backend": "project", "version": "2.0.0"})
    # Build Mode wraps NuttyMod, so F8 can consume input before construction tools.
    scripts = []
    for key, filename in (("Ortain", "ortain.py"), ("NuttyMod Client", "nuttymod_client.py"),
                          ("Build Mode", "build_mode.py")):
        progress(f"Verifying {key}…")
        scripts.append("flash_scripts/" + filename)
        put(game, scripts[-1], custom_hook(download(key)))
    scripts.append("flash_scripts/alpha_home.py")
    put(game, scripts[-1], Path(__file__).with_name("alpha_home.py").read_bytes())
    write_json(game / "cpe-flash-profile.json", {
        "schema": 1, "edition": EDITION, "full_rewrite": True, "safety_cube_alerts": True,
        "scripts": scripts, "nuttymod_root": root})


def interpreter(root):
    return root / EDITION / "python" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def entry(root):
    return root / EDITION / "game" / "the_cube_beta_summer.py"


def prepare_python(root, progress):
    progress("Preparing a private Python environment…")
    base = os.environ.get("CUBE_GAME_PYTHON") or sys.executable
    python = interpreter(root)
    if not python.exists():
        subprocess.run([base, "-m", "venv", str(python.parent.parent)], check=True, timeout=120)
    progress("Installing pygame-ce and Pymunk from PyPI…")
    subprocess.run([str(python), "-m", "pip", "install", "--disable-pip-version-check",
                    "--only-binary=:all:", "pygame-ce==2.5.8", "pymunk==7.3.1"],
                   check=True, timeout=300)
    return python


def install(root, progress, *, allow_unlock=False):
    if not allow_unlock:
        raise PermissionError("Enable CPELoader in a new Alpha copy to use these mods.")
    destination = entry(root).parent
    base = destination.parent
    base.mkdir(parents=True, exist_ok=True)
    if core.redirected(base) or destination.exists() or core.redirected(destination):
        raise FileExistsError("An Alpha installation already exists. No files were replaced.")
    with tempfile.TemporaryDirectory(dir=base) as temp:
        progress("Downloading and verifying Cube Beta 6.4.3-nightly.3…")
        core.extract_zip(io.BytesIO(download("Cube Beta")), Path(temp))
        game = Path(temp) / ("the-cube-" + BETA)
        configure(game, progress)
        python = prepare_python(root, progress)
        progress("Initializing CPELoader and testing the Ortain engine…")
        # Only the fresh, verified staging copy can be unlocked here.
        subprocess.run([str(python), "-c",
                        "from pathlib import Path; from cpeloader import CPELoader; CPELoader(Path.cwd()).unlock()"],
                       cwd=game, check=True, timeout=60)
        env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                   PYGAME_HIDE_SUPPORT_PROMPT="1", CPE_DISABLE_BRIDGE="1")
        subprocess.run([str(python), "the_cube_beta_summer.py", "--release-smoke-test"],
                       cwd=game, env=env, check=True, timeout=60)
        game.rename(destination)
    return entry(root)


def launch(root):
    game = entry(root)
    state = json.loads(game.with_name("cpeloader_state.json").read_text(encoding="utf-8"))
    if not isinstance(state, dict) or state.get("unlocked") is not True:
        raise PermissionError("This Alpha profile was relocked. A locked loader cannot run mods.")
    return subprocess.Popen([str(interpreter(root)), game.name], cwd=game.parent)
