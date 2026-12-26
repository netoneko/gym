#!/bin/sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sys /sys
/bin/busybox mount -t devtmpfs dev /dev 2>/dev/null
/bin/busybox mount -t tmpfs tmp /tmp
echo "THP: $(cat /sys/kernel/mm/transparent_hugepage/enabled)"
/bin/busybox sh /bench/run.sh
/bin/busybox grep -E 'AnonHugePages' /proc/meminfo
/bin/busybox poweroff -f
