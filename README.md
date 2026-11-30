# Hệ thống tự động đăng TikTok miễn phí (Google Drive/Sheets + GitHub Actions + TikTok API)

Bộ mã này tự động đọc bảng Google Sheets `Lịch đăng TikTok - cậu bé chân 'chất'`, tải 5 ảnh JPEG 1080×1920 từ Google Drive, xuất bản ảnh lên GitHub Pages (miễn phí) và gọi **TikTok Content Posting API** để đăng dạng ảnh vuốt (Photo Mode) vào **08:15 sáng và 14:15 chiều** hàng ngày (ngay sau khi lịch tạo bài hoàn tất lúc ~8:00 và ~14:00).

## Bước 1: Tạo kho lưu trữ GitHub & bật GitHub Pages (miễn phí)
1. Tạo một repository **Public** mới trên GitHub (ví dụ: `tiktok-caubechanchat`) và tải toàn bộ các tệp trong gói này lên nhánh `main`.
2. Vào **Settings → Pages → Build and deployment**: chọn `Deploy from a branch`, nhánh `main`, thư mục `/docs` rồi bấm **Save**.
3. Ghi lại địa chỉ GitHub Pages của bạn, có dạng: `https://<tên-github>.github.io/tiktok-caubechanchat`.

## Bước 2: Đăng ký ứng dụng miễn phí trên TikTok for Developers
1. Truy cập [TikTok for Developers](https://developers.tiktok.com/doc/content-posting-api-get-started), tạo ứng dụng mới và thêm 2 sản phẩm: **Login Kit** và **Content Posting API**.
2. Trong mục **URL properties** của Content Posting API, thêm và xác minh tiền tố URL GitHub Pages của bạn (tải tệp xác minh của TikTok đặt vào thư mục `docs/` rồi push lên GitHub).
3. Chạy tệp `get_tiktok_token.py` một lần trên máy tính cá nhân để lấy `TIKTOK_REFRESH_TOKEN`.

> **Lưu ý về chế độ đăng:** Khi ứng dụng chưa gửi TikTok kiểm duyệt Direct Post công khai, đặt `TIKTOK_POST_MODE=MEDIA_UPLOAD`. Bài ảnh + caption sẽ tự động đổ thẳng vào **Hộp thư nháp (Inbox)** trên app TikTok của bạn (tối đa 5 bài/24 giờ); bạn chỉ cần bấm 1 nút Đăng. Sau khi gửi duyệt thành công, đổi thành `TIKTOK_POST_MODE=DIRECT_POST` và `TIKTOK_PRIVACY_LEVEL=PUBLIC_TO_EVERYONE` để đăng công khai 100% không cần chạm tay.

## Bước 3: Tạo Google Service Account (miễn phí)
1. Vào [Google Cloud Console](https://console.cloud.google.com/), tạo 1 project mới và bật **Google Drive API** cùng **Google Sheets API**.
2. Vào **IAM & Admin → Service Accounts**, tạo 1 Service Account, tạo khóa dạng **JSON** và tải về.
3. Mở thư mục Google Drive `TikTok - cậu bé chân 'chất'` và bảng `Lịch đăng TikTok - cậu bé chân 'chất'`, bấm **Chia sẻ (Share)** cho địa chỉ email của Service Account với quyền **Người chỉnh sửa (Editor)**.

## Bước 4: Thêm GitHub Secrets và chạy thử
Vào **Settings → Secrets and variables → Actions → New repository secret** trên GitHub và thêm các khóa sau:
- `GOOGLE_SERVICE_ACCOUNT_JSON`: toàn bộ nội dung tệp JSON của Service Account.
- `GOOGLE_SHEET_ID`: `1JAX06K-hWBCY0KL8GkQ3Q7gyXPl9TjKoictGB2aSEWk`
- `GITHUB_PAGES_BASE_URL`: `https://<tên-github>.github.io/tiktok-caubechanchat`
- `TIKTOK_CLIENT_KEY`: Client Key từ TikTok for Developers.
- `TIKTOK_CLIENT_SECRET`: Client Secret từ TikTok for Developers.
- `TIKTOK_REFRESH_TOKEN`: Refresh Token lấy từ Bước 2.
- `TIKTOK_POST_MODE`: `MEDIA_UPLOAD` (hoặc `DIRECT_POST` sau khi đã duyệt app).
- `TIKTOK_PRIVACY_LEVEL`: `SELF_ONLY` (hoặc `PUBLIC_TO_EVERYONE` sau khi đã duyệt app).

Cuối cùng, vào tab **Actions → Auto Post TikTok Photo Carousel → Run workflow** để chạy thử ngay bài Vật lý 1 đầu tiên (`VL1-001`)!
