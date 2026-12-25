#!/bin/sh
# vm.sh akuma|linux SERIAL_LOG: the same microvm for both kernels, vCPUs on the 8 physical cores, /bench/run.sh as init.
set -eu
cd "$(dirname "$0")"
echo $$ > qemu-$1.pid
case "$1" in
  akuma) K=akuma-headless; M=microvm
         A="virtio_mmio.device=512@0xfeb00000:5 init=/bin/busybox initargs=sh,/bench/run.sh" ;;
  linux) K=vmlinuz; M=microvm,acpi=off
         A="console=ttyS0 root=/dev/vda rw rootfstype=ext4 init=/bench/linux-init.sh panic=-1 virtio_mmio.device=512@0xfeb00000:5" ;;
esac
exec taskset -c 0,2,4,6,8,10,12,14 qemu-system-x86_64 -M "$M" -accel kvm -cpu host -m 6144 -smp 8 \
    -global virtio-mmio.force-legacy=false -kernel "$K" \
    -drive id=d0,file=../sol-pages-data/root.img,format=raw,if=none,snapshot=on \
    -device virtio-blk-device,drive=d0,bus=virtio-mmio-bus.0 \
    -append "$A" -serial "file:$2" -display none -no-reboot
