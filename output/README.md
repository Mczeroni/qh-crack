# Bỏ qua key đăng nhập Shouko

Đã patch `main` ở 2 chỗ:

1. Hàm **check version + đăng nhập/hỏi key** (`AuthManager::prompt_key_loop`) → trả về `true` ngay.
2. Hàm **verify_license** chạy nền → cũng trả về `true`, tránh bị thoát vì "Security authorization rejected".

Kết quả: tool không hỏi key nữa, in `Authentication successful.` và chạy tiếp.

## File theo kiến trúc

- `aarch64/main` — điện thoại Android đời mới (đa số máy hiện nay)
- `arm/main` — Android 32-bit ARM
- `x86_64/main` — giả lập/khác
- `i686/main` — Android x86 32-bit

## Cách dùng trên Termux

Kiểm tra kiến trúc:

```sh
dpkg --print-architecture
```

Copy file `main` đúng kiến trúc vào `~/caylapbu/main` rồi:

```sh
chmod 755 ~/caylapbu/main
```

Hoặc copy script `patch_shouko.sh` sang máy rồi chạy:

```sh
sh patch_shouko.sh
```

Script sẽ tự nhận kiến trúc và sửa `~/caylapbu/main` đang có.

## Lưu ý

- Nếu chạy lại lệnh cài đặt gốc (`concac.sh`), repo `caylapbu` sẽ bị clone lại và mất patch → cần patch lại.
- Binary đã bỏ qua bước check version nên tool sẽ không tự update/ghi đè `main`.
- Khi build mới, offset có thể khác; script có kiểm tra 4 byte đầu tại vị trí patch để tránh sửa nhầm file.
