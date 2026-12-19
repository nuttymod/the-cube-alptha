#!/bin/sh
set -eu
cd "$(dirname "$0")"
# Some standalone Python builds on Linux ship Tk without scalable font support.
if [ "$(uname -s)" = Linux ] && /usr/bin/python3 -c 'import tkinter, sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    export CUBE_GAME_PYTHON="${CUBE_GAME_PYTHON:-$(command -v python3)}"
    exec /usr/bin/python3 client.py
fi
exec python3 client.py
