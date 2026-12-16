# qh-crack — Shouko tool (đã bỏ key đăng nhập)

## Cài tự động trên Termux

```sh
. <(curl -fsSL https://raw.githubusercontent.com/Mczeroni/qh-crack/main/install.sh)
```

Hoặc dùng CDN jsDelivr (ngắn hơn, không cần `-L`):

```sh
. <(curl https://cdn.jsdelivr.net/gh/Mczeroni/qh-crack@main/install.sh)
```

Script tự động:

1. Nhận kiến trúc máy (`aarch64`, `arm`, `x86_64`, `i686`).
2. Cập nhật Termux, cài `git`, `curl`.
3. Tải `main` đã patch, `agent` và `app.apk` về `~/caylapbu/`.
4. Cài và mở app agent (nếu có root).
5. Chạy tool luôn (không hỏi key).

## File đã patch

Nằm trong `output/store/`:

- `main.aarch64`, `main.arm`, `main.x86_64`, `main.i686`
- `agent.*`, `app.apk`
- `shouko-install.sh`

## Ghi chú

- GitHub repo URL (`https://github.com/Mczeroni/qh-crack`) trả về trang HTML, nên phải dùng đường dẫn raw hoặc jsDelivr như trên.
- Đã sửa 2 hàm trong `main`: hàm check version + hỏi key và hàm `verify_license` chạy nền, để luôn trả về `true`.
- Nếu chạy lại script cài đặt, tool sẽ được tải lại bản đã patch.
- Chưa test thực tế trên Android/Termux; đã kiểm tra syntax script và byte/disassembly của binary.
