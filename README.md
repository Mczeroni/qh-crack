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

## Script làm gì (đầy đủ giống `concac.sh` gốc)

1. Nhận kiến trúc máy (`aarch64`, `arm`, `x86_64`, `i686`).
2. Xoá `~/storage`, chạy `termux-setup-storage` (cấp quyền bộ nhớ).
3. `pkg update` → đổi mirror về group `all` (chạy `termux-change-repo.sh` từ CDN của quanghuynopro, có fallback inline nếu CDN chết) → `pkg upgrade` → cài `git`, `curl`.
4. Kill tiến trình `main`/`agent` cũ, xoá sạch `~/caylapbu` rồi tải lại đầy đủ:
   - `main` đã patch (đúng kiến trúc)
   - `agent` đúng kiến trúc
   - `app.apk`
   - Tự thử 3 mirror: github `/raw/` → `raw.githubusercontent.com` → jsDelivr; kiểm tra magic byte ELF/ZIP trước khi dùng.
5. Cài `app.apk` bằng `pm install -r` và mở app agent `com.quanghuy.rejoin` (nếu có root).
6. Set lại `stty`, chạy `~/caylapbu/main` luôn — không hỏi key.

## File đã patch

Nằm trong `output/store/`:

- `main.aarch64`, `main.arm`, `main.x86_64`, `main.i686`
- `agent.*`, `app.apk`
- `shouko-install.sh`

## Ghi chú

- URL `https://github.com/Mczeroni/qh-crack` là trang HTML, `curl` sẽ trả về HTML nên `. <(...)` sẽ lỗi. Phải dùng `/raw/main/install.sh` như trên.
- Đã sửa 2 hàm trong `main`: hàm check version + hỏi key và hàm `verify_license` chạy nền, để luôn trả về `true`.
- Không có root: script vẫn tải đủ `main`, `agent`, `app.apk` vào `~/caylapbu/`, chỉ bỏ qua bước cài app agent.
- Chưa test thực tế trên Android/Termux; đã kiểm tra syntax script (`bash -n`), magic byte của cả 9 file trên GitHub và byte/disassembly của binary.
