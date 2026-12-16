#!/bin/bash
# Cai dat tool da patch (bo qua key) - 1 dong:
# . <(curl https://cdn.quanghuynopro.com/store/shouko-install.sh)
set -e

BASE="https://cdn.quanghuynopro.com/store"
DIR="$HOME/caylapbu"

ARCH="$(dpkg --print-architecture 2>/dev/null || true)"
case "$ARCH" in
	aarch64|arm64|arm64-v8a)      ARCH="aarch64" ;;
	arm|armhf|armv7|armv7a|armv7l|armv8l|armeabi-v7a|armeabi) ARCH="arm" ;;
	x86_64|amd64)                 ARCH="x86_64" ;;
	i686|i386|i586|x86)           ARCH="i686" ;;
	*)
		echo "Khong ho tro kien truc: $ARCH"
		exit 1
		;;
esac

echo "[*] Kien truc: $ARCH"
mkdir -p "$DIR"

echo "[*] Tai main (da patch) tu CDN..."
curl -fsSL --retry 3 "$BASE/main.$ARCH" -o "$DIR/main"
chmod 755 "$DIR/main"

# Neu co root, co gang cai app agent goc (khong bat buoc)
APK="$DIR/app.apk"
if [ -f "$APK" ] && [ "$(id -u)" != "0" ] && command -v su >/dev/null 2>&1; then
	if ! su -c "pm list packages com.quanghuy.rejoin" 2>/dev/null | grep -q "package:com.quanghuy.rejoin"; then
		echo "[*] Cai app agent (can root)..."
		su -c "pm install -r $APK" 2>/dev/null || true
	fi
fi

echo "[+] Xong. Chay tool:"
echo "    $DIR/main"
echo "[*] Dang khoi dong..."
exec "$DIR/main"
