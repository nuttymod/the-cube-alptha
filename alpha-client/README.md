# The Cube Alpha Client

A standalone launcher for [The Cube Beta](https://nuttyinc578.github.io/the-cube/). Version 1.1.0 adds a modded **Alpha** edition with an animated title screen, Build Mode, Ortain physics and the NuttyMod Client. You can move the launcher folder on its own. The game and third-party mods download separately.

[Title screen](https://github.com/nuttymod/the-cube-alptha/blob/main/docs/alpha-client/title.png) · [Build Mode](https://github.com/nuttymod/the-cube-alptha/blob/main/docs/alpha-client/build.png) · [NuttyMod menu](https://github.com/nuttymod/the-cube-alptha/blob/main/docs/alpha-client/nuttymod.png)

## Start

Install Python 3.11 or newer with Tk. The launcher uses the Python standard library. Extract the entire ZIP before launching.

- **Windows** — double-click **Launch The Cube Alpha Client.cmd**.
- **Linux or macOS** — open a terminal in the client folder and run `sh launch.sh`. On Debian or Ubuntu, the system Tk package is `python3-tk`.
- **From a Python environment** — run `python client.py`.

## Play Alpha

1. Select **Alpha → Install Alpha**. The first setup needs an internet connection, Python with venv and pip, and your confirmation. On Linux you may need the `python3-venv` package. Python 3.12 and 3.14 were tested on Linux.
2. Select **Play game**. Review the game licence and CPELoader warnings. The unlocked loader pauses at 50%. Press **Enter** to continue if you trust the installed mods.
3. Choose **Solo sandbox** or **Build Mode** on the Alpha title screen. **Cube Beta menu** opens the original menu, including multiplayer, themes and settings.

| Control | Action |
| --- | --- |
| B | Start Build Mode from the title or toggle it during solo play |
| 1 / 2 / 3 | Select a block, ball or fixed beam |
| Left click | Place the selected piece on the grid |
| R / Z | Rotate the beam / undo the last placement |
| Esc | Close the current panel or exit Build Mode, then return to the menu |
| F8 | NuttyMod HUD, physics and CPE settings |
| Ctrl+Shift+R | Game-level Root settings |

**Solo optimizer** on the title screen and **F8 → Root → NuttyMod Optimizer** control the same saved preference. It starts off. Enabling it caps solver work at six iterations and particles at 800, keeps a 120 Hz physics step and caps the title menu at 30 FPS. Lower particle settings still apply. This trades collision precision and visual detail for less processing. The client restores physics settings on leaving solo play.

### What Alpha installs

Alpha downloads [Cube Beta 6.4.3-nightly.3](https://github.com/nuttyinc578/the-cube/tree/2757e8139dee52a0a3d3391b8f6d79ab96abd3c4), [NuttyMod Client 1.0.2](https://github.com/nuttyinc578/nuttymod-client-for-the-cube-beta) and the [CPE Flasher Tool v1.2.9 release packages](https://github.com/nuttyinc578/CPE-flashing-tool/releases/tag/v1.2.9). These include `Custom-Cube-Beta-Build-Mode.tar`, `Custom-Cube-Beta-Ortain.tar`, CPE Series 2 Ortain 2.0.0 for spawn pulses and trails, and NuttyMod Root with Root Mode for the optimizer. Alpha verifies the pinned SHA-256 hashes in `mod_profile.py` before extraction and checks the Custom Cube manifests.

The private Python environment under `alpha-1.1/python` uses pygame-ce 2.5.8 and Pymunk 7.3.1. The new copy under `alpha-1.1/game` has its own settings and userdata. Only this copy is initialized with unlocked CPELoader. The mods execute Python with your user permissions. Root is a game feature and does not need administrator privileges. In-game updates remain blocked. Back up saves before replacing an installation. Alpha never unlocks a linked game or automatically unlocks a relocked profile.

## Other game options

1. On Windows x64, choose **Stable** for regular play or **Nightly** for experimental builds. Select **Install portable** and confirm the download. These official builds are unsigned.
2. Optionally choose **Add pack** to enable Mint Prism, Violet Core and the Orbital Drift event for that version. Close the game before changing the pack. **Remove pack** leaves edited files alone.
3. Select **Play game**. The game handles its own first-run prompts, settings and saves.

**Local game** links a trusted existing Cube Beta game executable on Windows or a source installation's `the_cube_beta_summer.py` on any supported desktop. Choose the game itself, not the installer or launcher. The link is saved on this computer. Alpha does not install files into a linked copy. To add the pack manually, select **View pack**, drag `alpha_pack.py` into Cube Beta's Add-on Dock, then choose **Reload**.

Linux and macOS can download and inspect the Windows packages. To play on those systems, choose **Alpha** or use **Local game** with a working Python installation of [the upstream game](https://github.com/nuttyinc578/the-cube#run-from-source). Activate its environment before launching Alpha or set `CUBE_GAME_PYTHON` to the absolute path of the game's Python executable. Linked Python games need their own dependencies.

## Downloads and storage

At startup and on **Refresh**, Alpha matches the [official website's portable links](https://nuttyinc578.github.io/the-cube/#downloads) against the [GitHub releases](https://github.com/nuttyinc578/the-cube/releases). If Pages is inaccessible it reads the site's `docs/index.html` from the same repository. Only matching portable assets with a published size and SHA-256 digest are offered. Alpha verifies both before extracting to a staging folder. Installed games remain available if discovery fails or GitHub rate-limits requests.

Each portable version has its own `games/<tag>` folder. **Install newer** keeps the old version and its saves intact. The newest installed version of each channel is shown. Use **Local game** to reopen an older version. **Game files** opens the selected folder or the data directory if no game is selected.

| System | Default data directory |
| --- | --- |
| Windows | `%LOCALAPPDATA%\CubeAlphaClient` |
| Linux | `~/.local/share/cube-alpha-client` (respects `XDG_DATA_HOME`) |
| macOS | `~/Library/Application Support/CubeAlphaClient` |

Back up saves before removing game folders. Deleting the client itself leaves these folders intact.

## Development

Run `python -m unittest discover -v` in this folder for offline tests. Run `python smoke_mods.py` for an opt-in live installation in a temporary directory. This test downloads the packages, enables the loader in that disposable copy, and exercises the real loading screen, title, optimizer, Ortain, NuttyMod and building tools with dummy SDL drivers. Pass an existing output folder to save three screenshots.

The client is MIT licensed. The game and downloaded content keep their own licenses.
