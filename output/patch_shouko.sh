#!/data/data/com.termux/files/usr/bin/sh
# Patch Shouko tool (main) de bo qua key dang nhap.
set -e

MAIN="${1:-$HOME/caylapbu/main}"

if [ ! -f "$MAIN" ]; then
  echo "Khong tim thay: $MAIN"
  exit 1
fi

ARCH="$(dpkg --print-architecture 2>/dev/null || true)"
case "$ARCH" in
  aarch64|arm64|arm64-v8a) ARCH="aarch64" ;;
  arm|armhf|armv7|armv7a|armv7l|armv8l|armeabi-v7a|armeabi) ARCH="arm" ;;
  x86_64|amd64) ARCH="x86_64" ;;
  i686|i386|i586|x86) ARCH="i686" ;;
  *) echo "Kien truc khong ho tro: $ARCH"; exit 1 ;;
esac

read4() {
  dd if="$MAIN" bs=1 skip="$1" count=4 2>/dev/null | od -An -tx1 | tr -d ' \n'
}

check_site() {
  off="$1"
  orig="$2"
  patched="$3"
  got="$(read4 "$off")"
  if [ "$got" != "$orig" ] && [ "$got" != "$patched" ]; then
    echo "File khong dung phien ban (offset $off: $got)"
    exit 1
  fi
}

patch_at() {
  off="$1"
  fmt="$2"
  printf "$fmt" | dd of="$MAIN" bs=1 seek="$off" conv=notrunc 2>/dev/null
}

case "$ARCH" in
  aarch64)
    check_site 3687356 fd7bbaa9 20008052
    check_site 3644832 fd7bbba9 20008052
    patch_at 3687356 '\040\000\200\122\300\003\137\326'
    patch_at 3644832 '\040\000\200\122\300\003\137\326'
    ;;
  arm)
    check_site 2384800 2de9f04f 01207047
    check_site 2348052 2de9f04f 01207047
    patch_at 2384800 '\001\040\160\107'
    patch_at 2348052 '\001\040\160\107'
    ;;
  x86_64)
    check_site 4365200 55415741 b8010000
    check_site 4305072 55415741 b8010000
    patch_at 4365200 '\270\001\000\000\000\303'
    patch_at 4305072 '\270\001\000\000\000\303'
    ;;
  i686)
    check_site 4169481 55535756 b8010000
    check_site 4108551 55535756 b8010000
    patch_at 4169481 '\270\001\000\000\000\303'
    patch_at 4108551 '\270\001\000\000\000\303'
    ;;
esac

chmod 755 "$MAIN"
echo "Da patch xong: $MAIN ($ARCH)"
