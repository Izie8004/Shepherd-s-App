#!/bin/bash
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq xvfb xauth x11-utils xdotool imagemagick libgl1-mesa-dri libgles2 libegl1 libsdl2-2.0-0 libsdl2-image-2.0-0 libsdl2-mixer-2.0-0 libsdl2-ttf-2.0-0 >/tmp/apt_sd.log 2>&1
PY=/root/.local/share/uv/python/cpython-3.12.16-linux-x86_64-gnu/bin/python3.12
if [ ! -x /root/sdtest-venv/bin/python ]; then
  "$PY" -m venv /root/sdtest-venv
fi
/root/sdtest-venv/bin/pip install -q --disable-pip-version-check "kivy==2.3.1" pillow 2>&1 | tail -3
echo "DISPLAY_SETUP_OK"
xvfb-run -a /root/sdtest-venv/bin/python -c "import kivy; print('kivy', kivy.__version__)" 2>&1 | tail -2
