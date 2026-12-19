#!/usr/bin/env bash
# Build the debug APK in WSL from a copy on the Linux filesystem.
set -u
SRC=/mnt/c/Users/Israel/.config/freebuff-desktop/local-projects/d45401ff-391f-4edd-9d28-d3d8159618b7
DST=/root/shepherdsdesk-build
mkdir -p "$DST"
rm -rf "$DST/shepherd" "$DST/assets" "$DST/native"
cp "$SRC/main.py" "$SRC/buildozer.spec" "$DST/"
cp -r "$SRC/shepherd" "$SRC/assets" "$SRC/native" "$DST/"
cd "$DST"
JAVA_BIN=$(readlink -f "$(command -v java)")
export JAVA_HOME=$(dirname "$(dirname "$JAVA_BIN")")
export PATH="$JAVA_HOME/bin:$PATH"
export PIP_BREAK_SYSTEM_PACKAGES=1
echo "BUILD_START $(date -u +%H:%M:%S) JAVA_HOME=$JAVA_HOME"
/usr/local/bin/buildozer -v android debug
rc=$?
echo "BUILD_EXIT=$rc $(date -u +%H:%M:%S)"
ls -lh "$DST/bin" 2>/dev/null || true
exit $rc
