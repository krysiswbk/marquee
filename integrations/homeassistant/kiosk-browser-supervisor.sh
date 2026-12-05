#!/bin/sh
# Relaunch Firefox if absent, and recycle it before memory pressure kills it.
limit_bytes=5905580032  # 5.5 GiB; prior oomd kills occurred near 6.5 GiB.
over_limit=0
launcher_pid=
while :; do
  firefox_pid=$(pgrep -u "$(id -un)" -x firefox | head -n 1 || true)
  if [ -z "$firefox_pid" ]; then
    if [ -n "$launcher_pid" ]; then
      wait "$launcher_pid" 2>/dev/null || true
    fi
    over_limit=0
    echo 'Firefox is absent; starting the existing HA kiosk session'
    /snap/bin/firefox --kiosk 'http://10.10.9.5:8123/dashboard-homepage/0?BrowserID=a38e5c41-b99f0451' &
    launcher_pid=$!
  else
    cgroup=$(sed -n 's/^0:://p' "/proc/$firefox_pid/cgroup" 2>/dev/null || true)
    case "$cgroup" in
      /user.slice/*/app.slice/snap.firefox.firefox-*.scope)
        memory_file="/sys/fs/cgroup$cgroup/memory.current"
        if [ -r "$memory_file" ]; then
          read -r memory_bytes < "$memory_file"
          if [ "$memory_bytes" -ge "$limit_bytes" ]; then
            over_limit=$((over_limit + 1))
            if [ "$over_limit" -ge 2 ]; then
              echo "Firefox scope reached $((memory_bytes / 1048576)) MiB; requesting a clean restart before OOM"
              kill -TERM "$firefox_pid"
              over_limit=0
            fi
          else
            over_limit=0
          fi
        fi
        ;;
      *) over_limit=0 ;;
    esac
  fi
  sleep 15
done
