#!/bin/bash
source ~/.bashrc >/dev/null 2>&1 || true
echo "head: $(head -1 /usr/local/bin/buildozer 2>/dev/null)"
echo "which python3: $(which python3) $(python3 --version 2>&1)"
for p in /usr/bin/python3 /usr/bin/python3.11 /usr/bin/python3.12 /usr/local/bin/python3; do
  [ -x "$p" ] && echo "$p: $($p --version 2>&1)"
done
echo "xvfb: $(which Xvfb || true)"
echo "xdotool: $(which xdotool || true)"
echo "import: $(which import || true)"
echo "pip kivy: $(python3 -c 'import kivy; print(kivy.__version__)' 2>&1 | tail -1)"
ls /root/.local/bin 2>/dev/null | head
ls /opt 2>/dev/null | head
grep -n "buildozer" /root/.bashrc 2>/dev/null | head -5
