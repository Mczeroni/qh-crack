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
   - `run.sh` (launcher chạy bằng root, đủ env Termux)
   - Tự thử 3 mirror: github `/raw/` → `raw.githubusercontent.com` → jsDelivr; kiểm tra magic byte ELF/ZIP trước khi dùng.
5. Cài `app.apk` bằng `pm install -r` và mở app agent `com.quanghuy.rejoin` (nếu có root).
6. Chạy `~/caylapbu/run.sh` → `su -c` với `PATH`, `TERM`, `TMPDIR`, `LD_LIBRARY_PATH`, `HOME`, `cd /storage/emulated/0/Download` rồi exec `~/caylapbu/main` — không hỏi key.

## Chạy lại / chạy file khác

```sh
bash ~/caylapbu/run.sh                                  # main đã cài
bash ~/caylapbu/run.sh /storage/emulated/0/Download/main # file khác
```

Lệnh root tương đương (nếu không muốn dùng `run.sh`):

```sh
su -c "export PATH=/data/data/com.termux/files/usr/bin:\$PATH && export TERM=xterm-256color && export TMPDIR=/data/data/com.termux/files/usr/tmp && export LD_LIBRARY_PATH=/data/data/com.termux/files/usr/lib && export HOME=/data/data/com.termux/files/home && cd /storage/emulated/0/Download && /data/data/com.termux/files/home/caylapbu/main"
```

## File đã patch

Nằm trong `output/store/`:

- `main.aarch64`, `main.arm`, `main.x86_64`, `main.i686`
- `agent.*`, `app.apk`
- `run.sh`, `shouko-install.sh`

## Ghi chú

- URL `https://github.com/Mczeroni/qh-crack` là trang HTML, `curl` sẽ trả về HTML nên `. <(...)` sẽ lỗi. Phải dùng `/raw/main/install.sh` như trên.
- Đã sửa 2 hàm trong `main`: hàm check version + hỏi key và hàm `verify_license` chạy nền, để luôn trả về `true`.
- `main.x86_64` còn được bỏ qua thêm guard tự kiểm tra toàn vẹn file (`/proc/self/exe`, `0x401984` → `xor eax,eax; ret`). Trước đó guard này phát hiện binary bị patch nên `exit_group(111)` im lặng ngay lúc khởi động.
- `run.sh` tự tìm `su` (`/system/bin/su`, `/system/xbin/su`, `/sbin/su`, KernelSU, Magisk, APatch); không có root thì chạy trực tiếp không root.
- Đã test thực tế trên Android 10 x86_64 (LDPlayer, Termux, root): `--self-test` trả JSON, chạy thường hiện menu `Shouko Menu` và chờ nhập lựa chọn. Các ABI khác (`aarch64`, `arm`, `i686`) mới chỉ kiểm tra tĩnh.
