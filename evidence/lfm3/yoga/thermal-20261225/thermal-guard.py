#!/usr/bin/env python3
"""Thermal guard for a yoga7 Akuma run: every 5 s ask the SMU for its metrics, log /proc/power's
smu_thermal= and smu_metrics= lines, and if the hottest core reaches CORE_TRIP or skin reaches
SKIN_TRIP, kill llama-server and reboot the box (the user's instruction). Runs until killed or
until STOP_FILE exists. usage: thermal-guard.py LOG"""
import re, subprocess, sys, time, os

HOST, PORT = "192.168.1.183", "2222"
CORE_TRIP, SKIN_TRIP, SOC_TRIP = 102.0, 47.0, 96.0
STOP_FILE = "/tmp/claude-1001/s/557341086524/scratchpad/tbench/thermal-guard.stop"
log = open(sys.argv[1], "a", buffering=1)

def ssh(cmd, t=15):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-p", PORT, f"root@{HOST}", cmd],
                          capture_output=True, text=True, timeout=t).stdout

def field(line, key):
    m = re.search(rf"\b{key}:([0-9.]+)", line)
    return float(m.group(1)) if m else None

while not os.path.exists(STOP_FILE):
    t = time.strftime("%H:%M:%S")
    try:
        out = ssh("echo smu_metrics=1 > /dev/power; echo fans=1 > /dev/power; grep -E '^(smu_(thermal|metrics)|fans_rpm)=' /proc/power")
    except subprocess.TimeoutExpired:
        log.write(f"{t} ssh timeout\n"); time.sleep(5); continue
    th = next((l for l in out.splitlines() if l.startswith("smu_thermal=")), "")
    me = next((l for l in out.splitlines() if l.startswith("smu_metrics=")), "")
    core, skin, soc = field(th, "core_max_c"), field(th, "skin_c"), field(th, "soc_c")
    fans = next((l for l in out.splitlines() if l.startswith("fans_rpm=")), "fans_rpm=?")
    log.write(f"{t} {th} | socket_mw:{field(me, 'socket_mw')} {fans}\n")
    # /proc/power is truncated mid core_max_c on this kernel: soc_c (earlier in the line) is the backstop.
    if (core is not None and core >= CORE_TRIP) or (skin is not None and skin >= SKIN_TRIP) or (soc is not None and soc >= SOC_TRIP):
        log.write(f"{t} TRIP core={core} skin={skin} soc={soc}: killing llama-server, rebooting\n")
        try:
            ssh("for p in $(ps | grep -E 'llama-(serve[r]|bench)' | awk '{print $1}'); do kill -9 $p; done; "
                "(sleep 1; /bin/busybox reboot -f) >/dev/null 2>&1 &")
        except subprocess.TimeoutExpired:
            pass
        break
    time.sleep(5)
log.write(f"{time.strftime('%H:%M:%S')} guard exit\n")
