"""Independent Cube Beta release discovery, installation and launch."""
from __future__ import annotations

import hashlib
import json
import ntpath
import os
import re
import stat
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path, PureWindowsPath
from urllib.parse import urlsplit

REPO = "nuttyinc578/the-cube"
GITHUB = f"https://github.com/{REPO}"
SITE = "https://nuttyinc578.github.io/the-cube/"
SITE_SOURCE = f"https://raw.githubusercontent.com/{REPO}/main/docs/index.html"
RELEASES = f"https://api.github.com/repos/{REPO}/releases?per_page=30"
PACK = Path(__file__).with_name("alpha_pack.py")
TAG = re.compile(r"v?[0-9]{1,5}(?:\.[0-9]{1,5}){2}(?:-nightly(?:\.[0-9]{1,5})?)?")
EXE = re.compile(r"The Cube Beta(?: [\w -]+)?\.exe", re.IGNORECASE)
MAX_DOWNLOAD = 512 * 1024**2


def reserved(part):
    if hasattr(ntpath, "isreserved"):
        return ntpath.isreserved(part)
    return PureWindowsPath(part).is_reserved()


def redirected(path):
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def data_dir():
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "CubeAlphaClient"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/CubeAlphaClient"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "cube-alpha-client"


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        dest = urlsplit(newurl)
        if dest.scheme != "https" or dest.netloc not in {
            "github.com", "api.github.com", "release-assets.githubusercontent.com",
            "objects.githubusercontent.com", "raw.githubusercontent.com", "nuttyinc578.github.io"
        }:
            raise ValueError("Unexpected redirect from the official download server.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, timeout=30):
    request = urllib.request.Request(url, headers={"User-Agent": "The-Cube-Alpha-Client/1.0"})
    return urllib.request.build_opener(Redirects()).open(request, timeout=timeout)


def metadata(url):
    with fetch(url, timeout=9) as response:
        data = response.read(4_000_001)
    if len(data) > 4_000_000:
        raise ValueError("Release metadata is too large.")
    return data.decode("utf-8")


class DownloadLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.add(dict(attrs).get("href"))


@dataclass(frozen=True)
class Release:
    tag: str
    name: str
    size: int
    digest: str

    @property
    def url(self):
        return f"{GITHUB}/releases/download/{self.tag}/{self.name}"

    def validate(self):
        if not (TAG.fullmatch(self.tag) and
                re.fullmatch(r"The-Cube-Beta-[A-Za-z0-9_.-]+-Portable\.zip", self.name) and
                type(self.size) is int and 0 < self.size <= MAX_DOWNLOAD and
                re.fullmatch(r"sha256:[0-9a-f]{64}", self.digest)):
            raise ValueError("Invalid Cube Beta release metadata.")


def channel(tag):
    return "Nightly" if "-nightly" in tag else "Stable"


def version(tag):
    return tuple(map(int, re.findall(r"[0-9]+", tag)))


def catalog(releases, html):
    """Only offer portables linked by the site and independently listed by GitHub."""
    parser = DownloadLinks()
    parser.feed(html)
    result = {}
    for item in releases:
        if item.get("draft"):
            continue
        tag = item.get("tag_name") or ""
        if not TAG.fullmatch(tag) or item.get("prerelease") != (channel(tag) == "Nightly"):
            continue
        for asset in item.get("assets", []):
            release = Release(tag, asset.get("name") or "", asset.get("size"), asset.get("digest") or "")
            if release.url != asset.get("browser_download_url") or release.url not in parser.links:
                continue
            try:
                release.validate()
            except ValueError:
                continue
            key = channel(tag)
            if key not in result or version(tag) > version(result[key].tag):
                result[key] = release
    if not result:
        raise ValueError("No matching portable builds with GitHub checksums were found.")
    return result


def discover():
    releases = json.loads(metadata(RELEASES))
    try:
        return catalog(releases, metadata(SITE))
    except (OSError, ValueError):
        # GitHub Pages publishes docs/index.html from this repository.
        return catalog(releases, metadata(SITE_SOURCE))


def is_game_exe(path):
    return EXE.fullmatch(path.name) and not re.search("setup|install|launcher|updater", path.name, re.I)


def game_exe(folder):
    matches = [p for p in folder.iterdir() if is_game_exe(p) and p.is_file() and not redirected(p)]
    if len(matches) != 1:
        raise ValueError("Expected one Cube Beta game executable.")
    return matches[0]


def extract_zip(archive, folder):
    """Extract into a new, private staging folder only."""
    with zipfile.ZipFile(archive) as bundle:
        if len(bundle.infolist()) > 20_000:
            raise ValueError("Too many files in the portable ZIP.")
        size = 0
        seen = set()
        for entry in bundle.infolist():
            name = entry.filename.removesuffix("/")
            parts = name.split("/")
            size += entry.file_size
            if (size > 2 * 1024**3 or name.casefold() in seen or
                    stat.S_ISLNK(entry.external_attr >> 16) or entry.flag_bits & 1 or
                    re.search(r'[\\:*?"<>|\x00-\x1f]', name) or
                    any(not p or p.endswith((" ", ".")) or reserved(p)
                        for p in parts)):
                raise ValueError("Unsafe or oversized portable ZIP.")
            seen.add(name.casefold())
        bundle.extractall(folder)


def unpack(archive, folder):
    extract_zip(archive, folder)
    return game_exe(folder)


def install(root, release, progress=lambda percent: None):
    release.validate()
    games = root / "games"
    games.mkdir(parents=True, exist_ok=True)
    if redirected(games):
        raise ValueError("The games folder has been redirected.")
    target = games / release.tag
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"Version {release.tag} already exists. No files were replaced.")
    with tempfile.TemporaryDirectory(dir=games) as temp:
        archive = Path(temp) / "download.zip"
        stage = Path(temp) / "unpacked"
        sha = hashlib.sha256()
        total = 0
        with fetch(release.url) as response, archive.open("xb") as output:
            while block := response.read(512 * 1024):
                total += len(block)
                if total > release.size:
                    raise ValueError("Download exceeds the size published by GitHub.")
                sha.update(block)
                output.write(block)
                progress(total * 100 // release.size)
        if total != release.size or f"sha256:{sha.hexdigest()}" != release.digest:
            raise ValueError("Download failed size or SHA-256 verification. Please retry.")
        stage.mkdir()
        exe = unpack(archive, stage)
        stage.rename(target)
        return target / exe.name


def installed(root):
    games = root / "games"
    result = {}
    if games.is_dir() and not redirected(games):
        for folder in games.iterdir():
            if not TAG.fullmatch(folder.name) or redirected(folder) or not folder.is_dir():
                continue
            key = channel(folder.name)
            if key in result and version(folder.name) <= version(result[key].parent.name):
                continue
            try:
                result[key] = game_exe(folder)
            except (ValueError, OSError):
                continue
    return result


def set_pack(game, enabled):
    """For Alpha-managed copies only. Never replace a user's add-on."""
    addons = game.parent / "addons"
    addons.mkdir(exist_ok=True)
    path = addons / PACK.name
    if addons.resolve() != game.parent.resolve() / "addons" or path.is_symlink():
        raise ValueError("The add-on path has been redirected.")
    data = PACK.read_bytes()
    if enabled:
        with path.open("xb") as output:
            output.write(data)
    elif path.read_bytes() == data:
        path.unlink()
    else:
        raise ValueError("This pack was modified. Remove it manually to keep your changes.")


def launch_command(path):
    if not path.is_file():
        raise FileNotFoundError("Game file missing. Select the game again.")
    if path.name == "the_cube_beta_summer.py":
        return [os.environ.get("CUBE_GAME_PYTHON") or sys.executable, str(path)]
    if is_game_exe(path):
        if sys.platform != "win32":
            raise OSError("This build requires Windows. Use Local to choose a Python copy.")
        return [str(path)]
    raise ValueError("Choose the Cube Beta game EXE or the_cube_beta_summer.py.")


def launch(path):
    return subprocess.Popen(launch_command(path), cwd=path.parent)
