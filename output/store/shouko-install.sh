#!/bin/bash
# qh-crack — Shouko tool one-shot installer (main da patch, bo qua key dang nhap)
# Chay tren Termux:
#   . <(curl -fsSL https://github.com/Mczeroni/qh-crack/raw/main/install.sh)
# hoac:
#   . <(curl -fsSL https://raw.githubusercontent.com/Mczeroni/qh-crack/main/install.sh)
# hoac (jsDelivr, ngan hon):
#   . <(curl -fsSL https://cdn.jsdelivr.net/gh/Mczeroni/qh-crack@main/install.sh)

QH_REPO="Mczeroni/qh-crack"
QH_BRANCH="main"
QH_STORE="output/store"
QH_DIR="$HOME/caylapbu"
QH_PKG="com.quanghuy.rejoin"

# Thu lan luot 3 duong dan: github /raw/ (theo redirect), raw.githubusercontent, jsDelivr.
qh_download() {
	local name="$1" out="$2" url
	for url in \
		"https://github.com/$QH_REPO/raw/$QH_BRANCH/$QH_STORE/$name" \
		"https://raw.githubusercontent.com/$QH_REPO/$QH_BRANCH/$QH_STORE/$name" \
		"https://cdn.jsdelivr.net/gh/$QH_REPO@$QH_BRANCH/$QH_STORE/$name"; do
		if curl -fsSL -L --connect-timeout 15 --retry 3 "$url" -o "$out" 2>/dev/null && [ -s "$out" ]; then
			return 0
		fi
		rm -f "$out" 2>/dev/null
	done
	return 1
}

qh_root() {
	if [ "$(id -u 2>/dev/null)" = "0" ]; then
		sh -c "$1"
	else
		su -c "$1"
	fi
}

qh_has_root() {
	[ "$(id -u 2>/dev/null)" = "0" ] || command -v su >/dev/null 2>&1
}

qh_detect_arch() {
	local raw
	raw="$(dpkg --print-architecture 2>/dev/null || true)"
	[ -z "$raw" ] && raw="$(getprop ro.product.cpu.abi 2>/dev/null || true)"
	[ -z "$raw" ] && raw="$(uname -m 2>/dev/null || true)"
	case "$raw" in
		aarch64|arm64|arm64-v8a)        echo "aarch64" ;;
		arm|armhf|armv7|armv7a|armv7l|armv8l|armeabi-v7a|armeabi) echo "arm" ;;
		x86_64|amd64)                   echo "x86_64" ;;
		i686|i386|i586|x86)             echo "i686" ;;
		*) echo "" ;;
	esac
}

qh_install() {
	local ARCH DIR PKG CMP
	DIR="$QH_DIR"
	PKG="$QH_PKG"

	ARCH="$(qh_detect_arch)"
	if [ -z "$ARCH" ]; then
		echo "[!] Khong ho tro kien truc nay."
		return 1
	fi
	echo "[*] Kien truc: $ARCH"

	# curl co san trong bootstrap Termux; neu thieu thi cai.
	if ! command -v curl >/dev/null 2>&1; then
		echo "[*] Dang cai curl..."
		pkg install -y curl >/dev/null 2>&1 || true
		if ! command -v curl >/dev/null 2>&1; then
			echo "[!] Khong tim thay curl."
			return 1
		fi
	fi

	# Chuan bi Termux giong concac.sh goc, khong lam chet script neu loi.
	if command -v termux-setup-storage >/dev/null 2>&1; then
		[ -e "$HOME/storage" ] && rm -rf "$HOME/storage" 2>/dev/null
		termux-setup-storage </dev/null >/dev/null 2>&1 || true
	fi
	if command -v pkg >/dev/null 2>&1; then
		export DEBIAN_FRONTEND=noninteractive
		echo "[*] Dang cap nhat Termux..."
		yes | pkg update >/dev/null 2>&1 || true
		. <(curl -fsSL -L --connect-timeout 15 https://cdn.quanghuynopro.com/store/termux-change-repo.sh 2>/dev/null) >/dev/null 2>&1 || true
		yes | pkg upgrade -y >/dev/null 2>&1 || true
		yes | pkg install -y git curl >/dev/null 2>&1 || true
	fi

	# Tai tool da patch.
	mkdir -p "$DIR" || return 1
	echo "[*] Dang tai tool (main/agent/app)..."
	pkill -f "$DIR/main" 2>/dev/null || true
	pkill -f "$DIR/agent" 2>/dev/null || true

	if ! qh_download "main.$ARCH" "$DIR/main.tmp"; then
		echo "[!] Tai main that bai."
		return 1
	fi
	if ! qh_download "agent.$ARCH" "$DIR/agent.tmp"; then
		echo "[!] Tai agent that bai."
		return 1
	fi
	if ! qh_download "app.apk" "$DIR/app.apk.tmp"; then
		echo "[!] Tai app.apk that bai."
		return 1
	fi
	mv -f "$DIR/main.tmp" "$DIR/main"
	mv -f "$DIR/agent.tmp" "$DIR/agent"
	mv -f "$DIR/app.apk.tmp" "$DIR/app.apk"
	chmod 755 "$DIR/main" "$DIR/agent"

	# Cai app agent (neu co root).
	if qh_has_root; then
		if ! qh_root "pm list packages $PKG" 2>/dev/null | grep -q "package:$PKG"; then
			echo "[*] Dang cai agent app..."
			qh_root "pm install -r $DIR/app.apk" >/dev/null 2>&1 || true
		fi
		CMP="$(qh_root "cmd package resolve-activity --brief $PKG" 2>/dev/null | tail -n 1)"
		if echo "$CMP" | grep -q "/"; then
			echo "[*] Dang mo agent app..."
			qh_root "am start -n $CMP" >/dev/null 2>&1 || true
		fi
	else
		echo "[!] Khong co root, bo qua cai app agent."
	fi

	stty echo 2>/dev/null || true
	stty sane 2>/dev/null || true
	echo "[+] Da cai xong. Dang mo tool..."
	"$DIR/main"
}

qh_install
unset -f qh_install qh_download qh_root qh_has_root qh_detect_arch 2>/dev/null || true
