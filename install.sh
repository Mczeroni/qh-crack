#!/bin/bash
# Shouko auto installer (main đã patch, bỏ qua key đăng nhập)
# Chạy:
#   . <(curl -fsSL https://raw.githubusercontent.com/Mczeroni/qh-crack/main/install.sh)

_shouko_download() {
	# $1 = tên file, $2 = file đích
	curl -fsSL --retry 3 "https://raw.githubusercontent.com/Mczeroni/qh-crack/main/output/store/$1" -o "$2" 2>/dev/null && return 0
	curl -fsSL --retry 3 "https://cdn.jsdelivr.net/gh/Mczeroni/qh-crack@main/output/store/$1" -o "$2"
}

_shouko_install() {
	local ARCH DIR PKG CMP
	DIR="$HOME/caylapbu"

	ARCH="$(dpkg --print-architecture 2>/dev/null || true)"
	if [ -z "$ARCH" ]; then
		ARCH="$(getprop ro.product.cpu.abi 2>/dev/null || true)"
	fi
	if [ -z "$ARCH" ]; then
		ARCH="$(uname -m 2>/dev/null || true)"
	fi
	case "$ARCH" in
		aarch64|arm64|arm64-v8a)
			ARCH="aarch64"
			;;
		arm|armhf|armv7|armv7a|armv7l|armv8l|armeabi-v7a|armeabi)
			ARCH="arm"
			;;
		x86_64|amd64)
			ARCH="x86_64"
			;;
		i686|i386|i586|x86)
			ARCH="i686"
			;;
		*)
			echo "[!] Khong ho tro kien truc: $ARCH"
			return 1
			;;
	esac
	echo "[*] Kien truc: $ARCH"

	# Chuẩn bị Termux giống concac.sh gốc
	cd "$HOME" || return 1
	if [ -e "$HOME/storage" ]; then
		rm -rf "$HOME/storage"
	fi
	termux-setup-storage
	yes | pkg update
	. <(curl -fsSL https://cdn.quanghuynopro.com/store/termux-change-repo.sh)
	yes | pkg upgrade
	yes | pkg install -y git curl

	# Tải tool đã patch
	mkdir -p "$DIR"
	echo "[*] Dang tai tool (main/agent/app)..."
	pkill -f "$DIR/main" 2>/dev/null || true
	pkill -f "$DIR/agent" 2>/dev/null || true

	if ! _shouko_download "main.$ARCH" "$DIR/main.tmp"; then
		echo "[!] Tai main that bai"
		return 1
	fi
	if ! _shouko_download "agent.$ARCH" "$DIR/agent.tmp"; then
		echo "[!] Tai agent that bai"
		return 1
	fi
	if ! _shouko_download "app.apk" "$DIR/app.apk.tmp"; then
		echo "[!] Tai app.apk that bai"
		return 1
	fi
	mv "$DIR/main.tmp" "$DIR/main"
	mv "$DIR/agent.tmp" "$DIR/agent"
	mv "$DIR/app.apk.tmp" "$DIR/app.apk"
	chmod 755 "$DIR/main" "$DIR/agent"

	# Cài app agent (nếu có root)
	if [ "$(id -u)" = "0" ]; then
		_shouko_root() { sh -c "$1"; }
		_shouko_has_root=1
	elif command -v su >/dev/null 2>&1; then
		_shouko_root() { su -c "$1"; }
		_shouko_has_root=1
	else
		_shouko_has_root=0
	fi

	PKG="com.quanghuy.rejoin"
	if [ "$_shouko_has_root" = "1" ]; then
		if ! _shouko_root "pm list packages $PKG" 2>/dev/null | grep -q "package:$PKG"; then
			echo "[*] Dang cai agent app..."
			_shouko_root "pm install -r $DIR/app.apk" || true
		fi
		CMP="$(_shouko_root "cmd package resolve-activity --brief $PKG" 2>/dev/null | tail -n 1)"
		if echo "$CMP" | grep -q "/"; then
			echo "[*] Dang mo agent app..."
			_shouko_root "am start -n $CMP" >/dev/null 2>&1 || true
		fi
	else
		echo "[!] Khong co root, bo qua cai app agent."
	fi

	stty echo 2>/dev/null || true
	stty sane 2>/dev/null || true
	echo "[+] Da cai xong. Dang mo tool..."
	"$DIR/main"
}

_shouko_install
unset -f _shouko_install _shouko_download _shouko_root 2>/dev/null || true
