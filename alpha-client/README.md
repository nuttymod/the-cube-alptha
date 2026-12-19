# The Cube Alpha Client

A standalone desktop launcher and optional gameplay pack for [The Cube Beta](https://nuttyinc578.github.io/the-cube/). The client folder can be moved or distributed on its own. It contains no game files and does not import the game, Alptha, or NuttyMod.

## Start

Install Python 3.11 or newer with Tk. The launcher uses the Python standard library. Extract the entire ZIP before launching.

- **Windows** — double-click **Launch The Cube Alpha Client.cmd**.
- **Linux or macOS** — open a terminal in the client folder and run `sh launch.sh`. On Debian or Ubuntu, the system Tk package is `python3-tk`.
- **From a Python environment** — run `python client.py`.

## Play

1. On Windows x64, choose **Stable** for regular play or **Nightly** for experimental builds. Select **Install portable** and confirm the download. These official builds are unsigned.
2. Optionally choose **Add pack** to enable Mint Prism, Violet Core and the Orbital Drift event for that version. Close the game before changing the pack. **Remove pack** leaves edited files alone.
3. Select **Play game**. The game handles its own first-run prompts, settings and saves.

**Local game** links a trusted existing Cube Beta game executable on Windows or a source installation's `the_cube_beta_summer.py` on any supported desktop. Choose the game itself, not the installer or launcher. The link is saved on this computer. Alpha does not install files into a linked copy. To add the pack manually, select **View pack**, drag `alpha_pack.py` into Cube Beta's Add-on Dock, then choose **Reload**.

Linux and macOS can download and inspect the Windows packages. To play on those systems, use **Local game** with a working Python installation of [the upstream game](https://github.com/nuttyinc578/the-cube#run-from-source). Activate its environment before launching Alpha or set `CUBE_GAME_PYTHON` to the absolute path of the game's Python executable. The game needs its own dependencies. The launcher never runs an installer or downloads Python packages.

## Downloads and storage

At startup and on **Refresh**, Alpha matches the [official website's portable links](https://nuttyinc578.github.io/the-cube/#downloads) against the [GitHub releases](https://github.com/nuttyinc578/the-cube/releases). If Pages is inaccessible it reads the site's `docs/index.html` from the same repository. Only matching portable assets with a published size and SHA-256 digest are offered. Alpha verifies both before extracting to a staging folder. Installed games remain available if discovery fails or GitHub rate-limits requests.

Each version has its own `games/<tag>` folder. **Install newer** keeps the old version and its saves intact. The newest installed version of each channel is shown. Use **Local game** to reopen an older version. **Game files** opens the selected folder or the data directory if no game is selected.

| System | Default data directory |
| --- | --- |
| Windows | `%LOCALAPPDATA%\CubeAlphaClient` |
| Linux | `~/.local/share/cube-alpha-client` (respects `XDG_DATA_HOME`) |
| macOS | `~/Library/Application Support/CubeAlphaClient` |

Back up saves before removing game folders. Deleting the client itself leaves these folders intact.

## Development

Run `python -m unittest -v test_alpha` in this folder. Tests run offline using temporary archives, a Python child process, and a mock Windows process launch. The client is MIT licensed. The game and downloaded content keep their own licenses.
