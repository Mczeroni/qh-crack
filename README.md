# qh-crack — Shouko tool (đã bỏ key đăng nhập)

## Cài tự động trên Termux — một dòng

Dán nguyên dòng này vào Termux (dùng đúng đường dẫn raw, **không** dán URL trang GitHub):

```sh
. <(curl -fsSL https://github.com/Mczeroni/qh-crack/raw/main/install.sh)
```

Hoặc bản ngắn dùng jsDelivr:

```sh
. <(curl -fsSL https://cdn.jsdelivr.net/gh/Mczeroni/qh-crack@main/install.sh)
```

Hoặc raw.githubusercontent:

```sh
. <(curl -fsSL https://raw.githubusercontent.com/Mczeroni/qh-crack/main/install.sh)
```

Script tự động toàn bộ:

1. Nhận kiến trúc máy (`aarch64`, `arm`, `x86_64`, `i686`).
2. Cập nhật Termux, đổi repo, cài `git`, `curl`.
3. Tải `main` đã patch, `agent` và `app.apk` về `~/caylapbu/` (tự thử 3 mirror: github raw → raw.githubusercontent → jsDelivr).
4. Cài và mở app agent (nếu có root).
5. Chạy tool luôn (không hỏi key).

## File đã patch

Nằm trong `output/store/`:

- `main.aarch64`, `main.arm`, `main.x86_64`, `main.i686`
- `agent.*`, `app.apk`
- `shouko-install.sh`

## Ghi chú

- URL `https://github.com/Mczeroni/qh-crack` là trang HTML, `curl` sẽ trả về HTML nên `. <(...)` sẽ lỗi. Phải dùng `/raw/main/install.sh` như trên.
- Đã sửa 2 hàm trong `main`: hàm check version + hỏi key và hàm `verify_license` chạy nền, để luôn trả về `true`.
- Nếu chạy lại script cài đặt, tool sẽ được tải lại bản đã patch.
- Chưa test thực tế trên Android/Termux; đã kiểm tra syntax script (`bash -n`) và byte/disassembly của binary.
