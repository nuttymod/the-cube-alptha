#!/bin/sh
# Install the Alpha launcher for the current user, independently of the game.
set -eu
cd -P "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
    echo "Install Python 3.11 or newer with Tk and venv, then retry." >&2
    exit 1
fi
exec python3 -B install_client.py
