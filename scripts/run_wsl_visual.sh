#!/bin/bash
# Usage: run_wsl_visual.sh <script.py> [args...]
set -e
ROOT=/mnt/c/Users/Israel/.config/freebuff-desktop/local-projects/d45401ff-391f-4edd-9d28-d3d8159618b7
cd "$ROOT"
export SHEPHERD_NO_POLL=1
export KIVY_NO_ARGS=1
xvfb-run -a -s "-screen 0 412x892x24" /root/sdtest-venv/bin/python -u "$@"
