# BienBan: Ghi âm và lập ký lục cuộc họp (offline)

App Windows ghi âm cuộc họp, chuyển giọng nói thành chữ (tiếng Việt và tiếng Nhật), rồi tự tóm tắt
thành **ký lục cuộc họp** và xuất ra **file Word (.docx)**. Mọi xử lý đều chạy trên máy, không gửi
dữ liệu ra Internet.

## Tính năng
- Ghi **micro + âm thanh hệ thống** cùng lúc, nên ghi được cả họp trực tiếp lẫn Zoom / Teams / Google Meet.
- **Nhập file ghi âm có sẵn**: mp3, m4a, wav, mp4...
- Nhận dạng **tiếng Việt, tiếng Nhật, hoặc tự nhận khi nói lẫn hai thứ tiếng** (Whisper, chạy offline).
- Tóm tắt bằng AI chạy trên máy (Ollama, model Qwen 2.5), gồm tóm tắt, nội dung chính, quyết định,
  việc cần làm (người phụ trách, thời hạn) và vấn đề tồn đọng.
- Nếu máy không có Ollama, app dùng **chế độ tóm tắt nhanh** (không cần AI).
- Sửa ký lục ngay trong app, rồi xuất Word theo mẫu biên bản (có phần ký tên và phụ lục bản ghi lời nói).
  Ký lục xuất được bằng tiếng Việt hoặc 日本語.
- **Tự kiểm tra cấu hình máy** (RAM, GPU) và chọn model phù hợp.

## Cài đặt (làm 1 lần, cần mạng)
1. Tải thư mục `BienBan` (file zip `BienBan-Windows` trong mục Actions của GitHub), giải nén rồi chạy `BienBan.exe`.
2. Vào tab **Kiểm tra máy & Cài đặt** để xem máy được đánh giá Mạnh, Khá hay Yếu và model được đề xuất.
3. Bấm **1. Tải & cài Ollama**, cài xong thì mở lại app.
4. Bấm **2. Tải model AI** (qwen2.5:7b khoảng 4.7 GB; qwen2.5:3b khoảng 2 GB).
5. Bấm **3. Tải model nhận dạng giọng nói** (large-v3-turbo khoảng 1.6 GB).

Sau các bước này, app chạy **hoàn toàn offline**.

| Cấu hình máy | Nhận dạng giọng nói | AI tóm tắt |
|---|---|---|
| Có GPU NVIDIA từ 4 GB VRAM | large-v3-turbo (GPU), rất nhanh | qwen2.5:7b |
| RAM từ 16 GB | large-v3-turbo (CPU) | qwen2.5:7b |
| RAM 8 GB | small (CPU) | qwen2.5:3b |
| RAM dưới 8 GB | base (CPU) | qwen2.5:1.5b hoặc chế độ nhanh |

## Sử dụng
1. Tab **Ghi âm**: nhập tên cuộc họp, chọn micro, tick "Ghi cả âm thanh hệ thống" nếu họp online,
   rồi bấm **Bắt đầu ghi âm**.
2. Họp xong, bấm **Kết thúc & lập ký lục**. App tự chuyển giọng nói thành chữ, sau đó tóm tắt.
3. Tab **Ký lục cuộc họp**: điền địa điểm, chủ trì, thư ký, thành phần; sửa nội dung nếu cần.
4. Bấm **Xuất file Word (.docx)**.

Mỗi cuộc họp được lưu trong `Documents\BienBan\<ngày giờ> <tên cuộc họp>\` (file ghi âm, bản ghi, ký lục).

**Mẹo:** Ô "Từ khoá / tên riêng" trong Cài đặt nhận tên người, tên dự án, thuật ngữ (ví dụ:
`Nam, Tanaka, dự án Sakura, KPI`), giúp nhận dạng đúng hơn.

## Chạy từ mã nguồn / tự build
- Chạy từ mã nguồn: cài Python 3.12, rồi chạy `chay_tu_ma_nguon.bat`.
- Tự build exe: chạy `build_exe.bat`, kết quả nằm ở `dist\BienBan\BienBan.exe`.
- Xem cấu hình máy: chạy `kiem_tra_may.bat`.

## Lưu ý
- Ký lục do AI lập **cần người kiểm tra lại** trước khi ban hành.
- Hãy thông báo cho người tham dự trước khi ghi âm cuộc họp.
