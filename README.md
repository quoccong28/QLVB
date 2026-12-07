# AI DOCUMENT MANAGEMENT 360 V4.0 Enterprise — Trường học

Bản nền tảng chạy được (MVP), không phải bản Enterprise đã nghiệm thu. Một trường, bốn vai trò: admin, leader, clerk, staff. Admin và lãnh đạo/văn thư có quyền xem toàn bộ sổ; staff chỉ xem văn bản tạo bởi hoặc giao cho mình. Cờ hạn chế chỉ chặn AI và thông báo ngoài hệ thống, không phải phân loại bí mật nhà nước. Không đưa văn bản mật hoặc dữ liệu học sinh thật vào bản này.

## Cài đặt Docker (khuyến nghị)
1. Cài Docker Engine/Desktop và Compose. Mở terminal tại thư mục dự án.
2. `cp .env.example .env`. Tạo hai chuỗi ngẫu nhiên độc lập bằng `python -c "import secrets; print(secrets.token_hex(32))"` cho DB_PASSWORD và APP_SECRET. Đổi ADMIN_EMAIL và ADMIN_PASSWORD (ít nhất 14 ký tự). Không commit .env.
3. `docker compose up -d --build` rồi `docker compose logs -f web` để kiểm tra khởi động.
4. Mở http://localhost:8000. Đăng nhập bằng thông tin admin đã đặt. Tài khoản admin chỉ được khởi tạo nếu bảng users rỗng; đổi .env không đổi mật khẩu đã lưu.
5. Tạo tài khoản lãnh đạo, văn thư và nhân viên. Trong danh sách tài khoản, lấy ID của nhân viên. Tạo văn bản, chọn Xử lý và nhập assign + ID. Nhân viên đăng nhập và submit; lãnh đạo review; admin khác người review approve; văn thư archive. return dùng để trả lại. Nút gửi nhắc việc có lựa chọn Calendar.

## Chạy thử không Docker (SQLite, không dùng dữ liệu thật)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export APP_SECRET=$(python -c 'import secrets; print(secrets.token_hex(32))')
export ADMIN_EMAIL=admin@example.org
export ADMIN_PASSWORD='replace-with-long-local-password'
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Trên Windows PowerShell dùng `.venv\Scripts\Activate.ps1` và `$env:...` thay cho export. PDF cần font DejaVu Sans được cài trên máy; cấu hình PDF_FONT nếu đường dẫn khác. API thử nghiệm tại `/docs`.

## Tích hợp Google và AI
- Tạo dự án Google Cloud, bật Gmail API và Calendar API. Thiết lập OAuth consent và OAuth client phù hợp. Qua quy trình ủy quyền OAuth chính thức, tài khoản gửi thư/lịch cấp offline access với scope `https://www.googleapis.com/auth/gmail.send` và `https://www.googleapis.com/auth/calendar.events`. Điền client ID, client secret, refresh token vào .env. Không dùng mật khẩu Gmail. Đảm bảo chính sách Workspace cho phép. Khởi tạo lại container web sau khi đổi môi trường: `docker compose up -d --force-recreate web`. Dùng tài khoản thử để kiểm tra. Gửi hiện là thao tác chủ động; không tự đọc hộp thư, không tạo lịch tự động theo lịch trình. Gửi lại có thể sinh bản trùng; nếu email thành công nhưng lịch lỗi, cần kiểm tra trước khi thử lại.
- AI: chọn model mà tài khoản API có quyền sử dụng, đặt OPENAI_MODEL và OPENAI_API_KEY, chỉ bật ALLOW_EXTERNAL_AI=yes khi có phê duyệt gửi dữ liệu ra bên ngoài. Chức năng tóm tắt nội dung nhập dạng text; không OCR, không đọc file đính kèm. Kết quả AI cần người kiểm tra, không tự phê duyệt.

## KPI và báo cáo
KPI đúng hạn = số văn bản hoàn thành trước hoặc đúng hạn / số văn bản hoàn thành có hạn × 100. Nếu không có mẫu số, hiển thị —. Chỉ số tính trên văn bản mà người dùng được xem. Chưa phải bộ KPI theo từng vị trí việc làm. Dashboard có tổng, hoàn thành, đang xử lý, quá hạn. Excel/PDF xuất sổ theo phạm vi quyền, không theo ô tìm kiếm. PDF là danh sách tóm tắt, có thể cắt trích yếu dài. Ngày hiện tại dùng ngày máy chủ; cần cấu hình múi giờ và chuẩn hóa trước nghiệm thu.

## Sao lưu và phục hồi
Từ thư mục dự án: `./scripts/backup.sh`. Đặt cron trên máy chủ (ví dụ 02:00 mỗi ngày): `0 2 * * * cd /duong/dan/document360 && ./scripts/backup.sh`. Lưu bản sao mã hóa ngoài máy chủ và kiểm thử phục hồi trên môi trường riêng. Phục hồi là thao tác thay thế dữ liệu: sau khi sao lưu hiện trạng và kiểm tra tệp, chạy `./scripts/restore.sh backups/FILE.dump --confirm-replace`. Nếu phục hồi lỗi web sẽ vẫn dừng. Script không sao lưu .env hoặc tệp ngoài DB. Chưa có tệp đính kèm trong MVP.

## GitHub
Repository QLVB đang công khai. Khuyến nghị chuyển sang PRIVATE, không chứa dữ liệu thật hoặc khóa. Workflow CI đã kèm theo. GitHub Pages không chạy được backend Python/PostgreSQL: cần máy chủ hoặc dịch vụ container riêng.

## Kiểm thử
`python -m pytest -q` — bài kiểm thử tích hợp sử dụng SQLite, chạy luồng tạo người dùng, xác thực, phân quyền, vòng đời văn bản, chặn AI cho văn bản hạn chế, KPI, xuất Excel/PDF, quyền nhật ký. `node --check` có thể kiểm cú pháp JS sau khi trích phần script từ HTML. Chưa kiểm thử PostgreSQL/Docker, Google OAuth, AI thực, tải đồng thời hoặc trình duyệt thực tế.

## Điều kiện trước khi đưa vào vận hành Enterprise
- HTTPS/reverse proxy, giới hạn đăng nhập, MFA/SSO, quản lý thu hồi phiên, đặt lại mật khẩu, khóa tài khoản, chính sách mật khẩu; kiểm thử bảo mật độc lập.
- Phân quyền chi tiết theo đơn vị/hồ sơ, kiểm soát văn bản hạn chế, nhật ký bất biến và thời hạn lưu, quy trình cấp/thu hồi quyền. Thêm migration, ràng buộc DB và xử lý lỗi nghiệp vụ; phân trang, bộ lọc và truy vấn tổng hợp thay vì tải cả sổ.
- Bổ sung quản lý tệp đính kèm, quét mã độc, phiên bản, OCR, chữ ký số, sổ cấp số, hồ sơ lưu trữ theo nghiệp vụ, sửa văn bản có lịch sử; nhập Gmail, thông báo theo lịch và chống trùng, KPI theo vị trí, báo cáo đa chiều.
- Tách các tác vụ dài sang worker, giám sát vận hành, kiểm thử tải thực với PostgreSQL, diễn tập phục hồi, xác định RPO/RTO. Chưa xác nhận hỗ trợ 1.000–5.000 người dùng.
- Đối chiếu quy định hiện hành về văn thư, lưu trữ và bảo vệ dữ liệu với đơn vị chuyên môn; chưa xác nhận tuân thủ pháp lý.
