#!/bin/bash
cd /data/data/com.termux/files/home/
if [ -e "/data/data/com.termux/files/home/storage" ]; then
	rm -rf /data/data/com.termux/files/home/storage
fi
termux-setup-storage
yes | pkg update
. <(curl https://cdn.quanghuynopro.com/store/termux-change-repo.sh)
yes | pkg upgrade
yes | pkg i git
cd /data/data/com.termux/files/home/
if [ -e "/data/data/com.termux/files/home/caylapbu" ]; then
	rm -rf /data/data/com.termux/files/home/caylapbu
fi
ARCH="$(dpkg --print-architecture 2>/dev/null || true)"
if [ -z "$ARCH" ]; then
	ARCH="$(getprop ro.product.cpu.abi 2>/dev/null || true)"
fi
if [ -z "$ARCH" ]; then
	ARCH="$(uname -m 2>/dev/null || true)"
fi
case "$ARCH" in
	aarch64|arm64|arm64-v8a)
		BRANCH="aarch64"
		;;
	arm|armhf|armv7|armv7a|armv7l|armv8l|armeabi-v7a|armeabi)
		BRANCH="arm"
		;;
	x86_64|amd64)
		BRANCH="x86_64"
		;;
	i686|i386|i586|x86)
		BRANCH="i686"
		;;
	*)
		echo "Not support: $ARCH"
		exit 1
		;;
esac
git clone --depth 1 --single-branch --no-tags --branch "$BRANCH" https://github.com/u400822/caylapbu.git
chmod 755 /data/data/com.termux/files/home/caylapbu/main
if [ -f "/data/data/com.termux/files/home/caylapbu/agent" ]; then
	chmod 755 /data/data/com.termux/files/home/caylapbu/agent
fi

run_root() {
	if [ "$(id -u)" = "0" ]; then
		sh -c "$*"
	else
		su -c "$*"
	fi
}

PKG="com.quanghuy.rejoin"
APK="/data/data/com.termux/files/home/caylapbu/app.apk"
if ! run_root "pm list packages $PKG" 2>/dev/null | grep -q "package:$PKG"; then
	echo "INSTALLING AGENT APP"
	run_root "pm install -r $APK"
	echo "LAUNCHING AGENT APP"
	CMP=$(run_root "cmd package resolve-activity --brief $PKG" 2>/dev/null | tail -n1)
	if echo "$CMP" | grep -q "/"; then
		run_root "am start -n $CMP" >/dev/null 2>&1
	fi
fi

stty echo
stty sane
reset