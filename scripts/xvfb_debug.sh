#!/bin/bash
ROOT=/mnt/c/Users/Israel/.config/freebuff-desktop/local-projects/d45401ff-391f-4edd-9d28-d3d8159618b7
cd "$ROOT"
export SHEPHERD_NO_POLL=1 KIVY_NO_ARGS=1
xvfb-run -a -s "-screen 0 412x892x24" bash -c '
  /root/sdtest-venv/bin/python scripts/xvfb_probe_hold.py > /tmp/probe_hold.log 2>&1 &
  pid=$!
  sleep 4
  echo "--- xwininfo tree ---"
  xwininfo -root -tree | head -30
  echo "--- xdotool search ---"
  xdotool search --name "Probe" 2>&1 || true
  xdotool search --onlyvisible --class "" 2>&1 | head -10 || true
  wid=$(xdotool search --onlyvisible --name "Probe" 2>/dev/null | head -1)
  echo "wid=$wid"
  if [ -n "$wid" ]; then
    import -window "$wid" /tmp/sd_win_probe.png 2>&1 || true
  fi
  import -window root /tmp/sd_root_probe2.png 2>&1 || true
  xwd -root -silent > /tmp/sd_root_probe.xwd 2>/tmp/xwd.err || cat /tmp/xwd.err
  wait $pid
'
ls -l /tmp/sd_win_probe.png /tmp/sd_root_probe2.png /tmp/sd_root_probe.xwd 2>&1
