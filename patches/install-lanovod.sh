#!/bin/sh
# Installs a lanovod binary on the kitchen display.
# Usage: install-lanovod.sh FILE   (undo: install-lanovod.sh your saved copy of the original /system/bin/lanovod)
export MSYS_NO_PATHCONV=1
S="adb -s ${DISPLAY_SERIAL:?set it to the serial shown by adb devices}"; F=$(cygpath -m "$1"); H=$(sha256sum "$1" | cut -c1-64)
$S push "$F" /data/local/tmp/lanovod.new >/dev/null || exit 1
[ "$($S shell sha256sum /data/local/tmp/lanovod.new | cut -c1-64)" = "$H" ] || { echo "copy is damaged, nothing changed"; exit 1; }
$S shell 'D=/dev/block/bootdevice/by-name/system$(getprop ro.boot.slot_suffix)
setprop ctl.stop lanovod; sleep 2
blockdev --setrw $D && mount -o remount,rw / && cat /data/local/tmp/lanovod.new > /system/bin/lanovod
chmod 700 /system/bin/lanovod; restorecon /system/bin/lanovod; sync; mount -o remount,ro /
rm /data/local/tmp/lanovod.new; ls -lZ /system/bin/lanovod; sha256sum /system/bin/lanovod
setprop ctl.start lanovod; sleep 25; getprop init.svc.lanovod; lanovod ctl device version; lanovod ctl device ready'
