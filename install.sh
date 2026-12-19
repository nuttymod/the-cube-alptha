#!/bin/sh
# Repository entry point for The Cube Alpha Client.
set -eu
cd -P "$(dirname "$0")"
exec sh alpha-client/install.sh
