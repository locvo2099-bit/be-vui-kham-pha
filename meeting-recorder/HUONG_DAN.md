# BienBan: Ghi âm, phụ đề dịch và lập ký lục cuộc họp

App Windows ghi âm cuộc họp, chuyển giọng nói thành chữ (tiếng Việt và tiếng Nhật), **hiện phụ đề
dịch trực tiếp Việt ⇄ Nhật**, rồi tóm tắt thành **ký lục cuộc họp** và xuất ra **file Word (.docx)**.
**Hoàn toàn miễn phí**: mọi xử lý chạy trên máy, chỉ dùng claude.ai khi bạn tự bấm "Gửi sang Claude".

## Tính năng
- Ghi **micro + âm thanh hệ thống** cùng lúc, nên ghi được cả họp trực tiếp lẫn Zoom / Teams / Google Meet.
- **Nhập file ghi âm có sẵn**: mp3, m4a, wav, mp4...
- Nhận dạng **tiếng Việt, tiếng Nhật, hoặc tự nhận khi nói lẫn hai thứ tiếng** (Whisper, chạy offline).
- **Phụ đề dịch trực tiếp** trong cuộc họp: cửa sổ nổi luôn nằm trên Zoom / Teams, tự nhận người nói
  tiếng Việt hay tiếng Nhật rồi dịch sang tiếng còn lại. Có thể **đọc to bản dịch** bằng giọng Windows.
- **Lập ký lục bằng Claude miễn phí** qua gói claude.ai bạn đang dùng (nút "Gửi sang Claude").
- Hoặc tóm tắt bằng AI chạy trên máy (Ollama, model Qwen 2.5), gồm tóm tắt, nội dung chính, quyết định,
  việc cần làm (người phụ trách, thời hạn) và vấn đề tồn đọng.
- Nếu máy không có Ollama, app dùng **chế độ tóm tắt nhanh** (không cần AI).
- Sửa ký lục ngay trong app, rồi xuất Word theo mẫu biên bản (có phần ký tên và phụ lục bản ghi lời nói).
  Ký lục xuất được bằng tiếng Việt, 日本語, hoặc **song ngữ**, kèm phụ lục phụ đề dịch trực tiếp.
- **Tự kiểm tra cấu hình máy** (RAM, GPU) và chọn model phù hợp.

## Cài đặt tự động lên ổ D (khuyên dùng)
1. Tải **BienBan-Windows** (mục Artifacts trong GitHub Actions), giải nén ra một thư mục bất kỳ.
2. Bấm đúp **`CaiDat_O_D.bat`** và chờ (cần mạng, khoảng 10 GB, mất 15-40 phút tuỳ tốc độ mạng).
   File này tự làm hết:
   - Chép app vào `D:\BienBan\App`.
   - Tải và cài Ollama vào `D:\BienBan\Ollama`; model AI lưu ở `D:\BienBan\ollama-models`.
   - Kiểm tra cấu hình máy, tải model nhận dạng giọng nói và model phụ đề vào `D:\BienBan\models`.
   - Tải model AI dịch và tóm tắt (qwen2.5).
   - Tạo biểu tượng BienBan trên Desktop. Cuộc họp được lưu ở `D:\BienBan\CuocHop`.
3. Nếu mạng bị ngắt giữa chừng, chạy lại file, phần đã tải xong sẽ không phải tải lại.
4. Muốn cài lên ổ khác: mở PowerShell trong thư mục đó và chạy `.\CaiDat_O_D.ps1 -Drive E:`.

## Cài đặt thủ công (làm 1 lần, cần mạng)
1. Tải thư mục `BienBan` (file zip `BienBan-Windows` trong mục Actions của GitHub), giải nén rồi chạy `BienBan.exe`.
2. Vào tab **Kiểm tra máy & Cài đặt** để xem máy được đánh giá Mạnh, Khá hay Yếu và model được đề xuất.
3. Bấm **1. Tải & cài Ollama**, cài xong thì mở lại app.
4. Bấm **2. Tải model AI** (qwen2.5:7b khoảng 4.7 GB; qwen2.5:1.5b khoảng 1 GB).
5. Bấm **3. Tải model nhận dạng giọng nói** (large-v3-turbo khoảng 1.6 GB).
6. Bấm **4. Tải model phụ đề trực tiếp** (small khoảng 0.5 GB).
7. Bấm **🔤 Thử dịch** để thử vài câu họp thật, xem chất lượng dịch có ổn không.

Sau các bước này, app chạy **hoàn toàn offline**.

| Cấu hình máy | Nhận dạng giọng nói | AI tóm tắt & dịch | Phụ đề trực tiếp |
|---|---|---|---|
| Có GPU NVIDIA từ 4 GB VRAM | large-v3-turbo (GPU), rất nhanh | qwen2.5:7b | large-v3-turbo |
| RAM từ 16 GB | large-v3-turbo (CPU) | qwen2.5:7b | small |
| RAM 8 GB | small (CPU) | qwen2.5:7b (chậm) | small |
| RAM dưới 8 GB | base (CPU) | qwen2.5:1.5b, nên dùng Claude | base |

Các model AI trên máy đều có giấy phép Apache 2.0, **dùng trong công ty được**.

## Sử dụng
1. Tab **Ghi âm**: nhập tên cuộc họp, chọn micro, tick "Ghi cả âm thanh hệ thống" nếu họp online,
   rồi bấm **Bắt đầu ghi âm**.
   Muốn có phụ đề dịch, tick **Bật phụ đề dịch trực tiếp**. Cửa sổ phụ đề hiện ở cuối màn hình, kéo đi
   đâu cũng được, chỉnh cỡ chữ bằng nút A+ / A−. Phụ đề hiện sau khi người nói dừng câu khoảng 1–5 giây.
2. Họp xong, bấm **Kết thúc & lập ký lục**. App tự chuyển giọng nói thành chữ (bằng model lớn, chính xác
   hơn phụ đề), sau đó tóm tắt.
3. Tab **Ký lục cuộc họp**: điền địa điểm, chủ trì, thư ký, thành phần.
4. **Dùng Claude (khuyên dùng, miễn phí):** chọn ngôn ngữ ký lục, bấm **📋 1. Gửi sang Claude**. App tự
   copy và mở claude.ai, bạn bấm **Ctrl+V** rồi **Enter**. Claude trả lời xong, bấm nút **Copy** dưới
   câu trả lời, quay lại app bấm **📥 2. Dán kết quả từ Claude**, rồi **Áp dụng**.
5. Sửa nội dung nếu cần, rồi bấm **Xuất file Word (.docx)**.

Mỗi cuộc họp được lưu trong `Documents\BienBan\<ngày giờ> <tên cuộc họp>\` (file ghi âm, bản ghi, ký lục).

**Mẹo:** Ô "Từ khoá / tên riêng" trong Cài đặt nhận tên người, tên dự án, thuật ngữ (ví dụ:
`Nam, Tanaka, dự án Sakura, KPI`), giúp nhận dạng đúng hơn.

## Chạy từ mã nguồn / tự build
- Chạy từ mã nguồn: cài Python 3.12, rồi chạy `chay_tu_ma_nguon.bat`.
- Tự build exe: chạy `build_exe.bat`, kết quả nằm ở `dist\BienBan\BienBan.exe`.
- Xem cấu hình máy: chạy `kiem_tra_may.bat`.

## Lưu ý
- Ký lục do AI lập **cần người kiểm tra lại** trước khi ban hành.
- Phụ đề dịch trực tiếp dùng để theo dõi trong họp, chưa thay được phiên dịch viên. Văn bản chính thức nên
  để Claude lập lại.
- Đọc to bản dịch cần giọng đọc tiếng Nhật / tiếng Việt của Windows: Settings → Time & language →
  Speech → Add voices. Nên đeo tai nghe để giọng đọc không bị ghi ngược vào cuộc họp.
- Khi gửi sang claude.ai, nội dung cuộc họp (dạng chữ) được gửi lên Claude. Với cuộc họp mật, chỉ dùng
  AI trên máy.
- Hãy thông báo cho người tham dự trước khi ghi âm cuộc họp.
