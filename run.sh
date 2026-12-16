#!/data/data/com.termux/files/usr/bin/bash
# qh-crack launcher - chay file main bang quyen root voi day du moi truong Termux.
# Dung: bash run.sh [duong_dan_file_main]
# Mac dinh: /data/data/com.termux/files/home/caylapbu/main

set -u

PREFIX_DIR="${PREFIX:-/data/data/com.termux/files/usr}"
HOME_DIR="${HOME:-/data/data/com.termux/files/home}"
TARGET="${1:-${SHOUKO_MAIN:-$HOME_DIR/caylapbu/main}}"
WORKDIR="${SHOUKO_WORKDIR:-/storage/emulated/0/Download}"

if [ ! -f "$TARGET" ]; then
	echo "[!] Khong tim thay file: $TARGET" >&2
	exit 1
fi
chmod 755 "$TARGET" 2>/dev/null || true

if [ ! -d "$WORKDIR" ]; then
	WORKDIR="$HOME_DIR"
fi

# Quote 1 doi so cho shell cua root (sh/mksh).
sh_quote() {
	case "$1" in
		*\'*) printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")" ;;
		*) printf "'%s'" "$1" ;;
	esac
}

CMD="export PATH=${PREFIX_DIR}/bin:\$PATH; export TERM=xterm-256color; export TMPDIR=${PREFIX_DIR}/tmp; export LD_LIBRARY_PATH=${PREFIX_DIR}/lib; export HOME=${HOME_DIR}; cd $(sh_quote "$WORKDIR") && exec $(sh_quote "$TARGET")"

# Neu dang la root thi chay thang.
if [ "$(id -u 2>/dev/null)" = "0" ]; then
	exec sh -c "$CMD"
fi

# Tim su tren cac ROM pho bien (Magisk, KernelSU, APatch, stock).
SU_BIN=""
for cand in /system/bin/su /system/xbin/su /sbin/su /data/adb/ksu/bin/su /data/adb/magisk/su /data/adb/ap/bin/su; do
	if [ -x "$cand" ]; then
		SU_BIN="$cand"
		break
	fi
done
[ -z "$SU_BIN" ] && SU_BIN="$(command -v su 2>/dev/null || true)"

if [ -n "$SU_BIN" ]; then
	exec "$SU_BIN" -c "$CMD"
fi

echo "[!] Khong co su - chay khong root." >&2
export PATH="${PREFIX_DIR}/bin:$PATH"
export TERM=xterm-256color
export TMPDIR="${PREFIX_DIR}/tmp"
export LD_LIBRARY_PATH="${PREFIX_DIR}/lib"
export HOME="$HOME_DIR"
cd "$WORKDIR" || exit 1
exec "$TARGET"
