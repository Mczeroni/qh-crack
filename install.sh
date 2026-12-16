#!/bin/bash
# qh-crack — Shouko tool one-shot installer (main da patch, bo qua key dang nhap)
# Chay tren Termux (mot dong):
#   . <(curl -fsSL https://github.com/Mczeroni/qh-crack/raw/main/install.sh)
# hoac:
#   . <(curl -fsSL https://raw.githubusercontent.com/Mczeroni/qh-crack/main/install.sh)
# hoac (jsDelivr):
#   . <(curl -fsSL https://cdn.jsdelivr.net/gh/Mczeroni/qh-crack@main/install.sh)

QH_REPO="Mczeroni/qh-crack"
QH_BRANCH="main"
QH_STORE="output/store"
QH_DIR="$HOME/caylapbu"
QH_PKG="com.quanghuy.rejoin"
QH_CDN="https://cdn.quanghuynopro.com/store"

# Tai 1 file trong output/store; thu lan luot 3 mirror: github /raw/, raw.githubusercontent, jsDelivr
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

# Doi mirror Termux (giong termux-change-repo.sh tren CDN, co fallback inline neu CDN chet)
qh_change_repo() {
	local base="$PREFIX/etc/termux/mirrors"
	[ -n "$PREFIX" ] && [ -e "$base/all" ] || return 1
	[ -L "$PREFIX/etc/termux/chosen_mirrors" ] && rm -f "$PREFIX/etc/termux/chosen_mirrors" 2>/dev/null
	[ -e "$PREFIX/etc/termux/chosen_mirrors" ] && rm -f "$PREFIX/etc/termux/chosen_mirrors" 2>/dev/null
	ln -s "$base/all" "$PREFIX/etc/termux/chosen_mirrors" 2>/dev/null || return 1
	return 0
}

qh_install() {
	local ARCH DIR PKG CMP TMP QH_LAUNCHER
	DIR="$QH_DIR"
	PKG="$QH_PKG"
	TMP="$DIR/.tmp.$$"

	ARCH="$(qh_detect_arch)"
	if [ -z "$ARCH" ]; then
		echo "[!] Khong ho tro kien truc nay."
		return 1
	fi
	echo "[*] Kien truc: $ARCH"

	# curl co san trong bootstrap Termux; neu thieu thi cai.
	if ! command -v curl >/dev/null 2>&1; then
		echo "[*] Dang cai curl..."
		command -v pkg >/dev/null 2>&1 && { yes | pkg update >/dev/null 2>&1 || true; yes | pkg install curl >/dev/null 2>&1 || true; }
		if ! command -v curl >/dev/null 2>&1; then
			echo "[!] Khong tim thay curl."
			return 1
		fi
	fi

	# --- Phan chuan bi Termux giong concac.sh goc ---
	[ -e "$HOME/storage" ] && rm -rf "$HOME/storage" 2>/dev/null
	if command -v termux-setup-storage >/dev/null 2>&1; then
		termux-setup-storage >/dev/null 2>&1 || true
	fi

	if command -v pkg >/dev/null 2>&1; then
		echo "[*] Dang cap nhat Termux..."
		yes | pkg update >/dev/null 2>&1 || true
		# Thu doi repo bang script CDN truoc, loi thi dung mirror group 'all' co san.
		local repo_sh="$HOME/.qh-change-repo.sh"
		if curl -fsSL -L --connect-timeout 15 "$QH_CDN/termux-change-repo.sh" -o "$repo_sh" 2>/dev/null && [ -s "$repo_sh" ]; then
			. "$repo_sh" >/dev/null 2>&1 || qh_change_repo || true
			rm -f "$repo_sh" 2>/dev/null || true
		else
			qh_change_repo || true
		fi
		yes | pkg upgrade >/dev/null 2>&1 || true
		yes | pkg install git curl >/dev/null 2>&1 || true
		echo "[*] Da cap nhat moi truong Termux."
	else
		echo "[!] Khong co pkg (khong phai Termux?) - van tiep tuc tai tool."
	fi

	# --- Xoa sach caylapbu cu de cai lai day du (giong concac.sh goc) ---
	pkill -f "$DIR/main" 2>/dev/null || true
	pkill -f "$DIR/agent" 2>/dev/null || true
	if [ -d "$DIR" ]; then
		rm -rf "$DIR" 2>/dev/null || true
	fi
	mkdir -p "$TMP" || { echo "[!] Khong tao duoc thu muc $DIR"; return 1; }

	echo "[*] Dang tai tool (main/agent/app)..."
	if ! qh_download "main.$ARCH" "$TMP/main"; then
		echo "[!] Tai main that bai."
		rm -rf "$TMP" 2>/dev/null; return 1
	fi
	if ! qh_download "agent.$ARCH" "$TMP/agent"; then
		echo "[!] Tai agent that bai."
		rm -rf "$TMP" 2>/dev/null; return 1
	fi
	if ! qh_download "app.apk" "$TMP/app.apk"; then
		echo "[!] Tai app.apk that bai."
		rm -rf "$TMP" 2>/dev/null; return 1
	fi

	# Kiem tra magic byte truoc khi dat vao cho.
	if ! head -c 4 "$TMP/main" | grep -q "ELF"; then
		echo "[!] main khong phai ELF hop le."
		rm -rf "$TMP" 2>/dev/null; return 1
	fi
	if ! head -c 4 "$TMP/agent" | grep -q "ELF"; then
		echo "[!] agent khong phai ELF hop le."
		rm -rf "$TMP" 2>/dev/null; return 1
	fi
	if [ "$(head -c 2 "$TMP/app.apk")" != "PK" ]; then
		echo "[!] app.apk khong hop le."
		rm -rf "$TMP" 2>/dev/null; return 1
	fi

	mv -f "$TMP/main" "$DIR/main"
	mv -f "$TMP/agent" "$DIR/agent"
	mv -f "$TMP/app.apk" "$DIR/app.apk"
	rm -rf "$TMP" 2>/dev/null || true
	chmod 755 "$DIR/main" "$DIR/agent"

	# Tai launcher chay bang root; neu lo tai that bai thi khong chet o buoc cuoi.
	if qh_download "run.sh" "$DIR/run.sh"; then
		chmod 755 "$DIR/run.sh"
		QH_LAUNCHER="$DIR/run.sh"
	else
		echo "[!] Khong tai duoc run.sh, se chay main truc tiep."
		QH_LAUNCHER=""
	fi

	# --- Cai app agent (neu co root) ---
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
		echo "[!] Khong co root, bo qua cai app agent (app.apk da tai ve $DIR/app.apk)."
	fi

	stty echo 2>/dev/null || true
	stty sane 2>/dev/null || true
	echo "[+] Da cai xong day du vao $DIR (main, agent, app.apk, run.sh). Dang mo tool..."
	if [ -n "$QH_LAUNCHER" ]; then
		bash "$QH_LAUNCHER" "$DIR/main"
	else
		"$DIR/main"
	fi
}

qh_install
unset -f qh_install qh_download qh_root qh_has_root qh_detect_arch qh_change_repo 2>/dev/null || true
