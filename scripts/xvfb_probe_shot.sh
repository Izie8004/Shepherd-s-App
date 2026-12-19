#!/bin/bash
ROOT=/mnt/c/Users/Israel/.config/freebuff-desktop/local-projects/d45401ff-391f-4edd-9d28-d3d8159618b7
cd "$ROOT"
export SHEPHERD_NO_POLL=1 KIVY_NO_ARGS=1
xvfb-run -a -s "-screen 0 412x892x24" bash -c '
  /root/sdtest-venv/bin/python scripts/xvfb_probe_hold.py > /tmp/probe_hold.log 2>&1 &
  pid=$!
  sleep 4
  import -window root /tmp/sd_root_probe.png
  echo "IMPORT_DONE"
  wait $pid
'
ls -l /tmp/sd_root_probe.png
