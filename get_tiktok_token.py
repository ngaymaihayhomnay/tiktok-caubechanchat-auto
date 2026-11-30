"""Công cụ chạy 1 lần trên máy cá nhân để lấy TIKTOK_REFRESH_TOKEN
qua OAuth 2.0 (Authorization Code) của TikTok for Developers.
"""

import urllib.parse
import requests

CLIENT_KEY = input("Nhập TIKTOK_CLIENT_KEY: ").strip()
CLIENT_SECRET = input("Nhập TIKTOK_CLIENT_SECRET: ").strip()
REDIRECT_URI = input("Nhập Redirect URI đã đăng ký (vd: https://example.com/callback): ").strip()

params = urllib.parse.urlencode({
    "client_key": CLIENT_KEY,
    "scope": "user.info.basic,video.upload,video.publish",
    "response_type": "code",
    "redirect_uri": REDIRECT_URI,
    "state": "caubechanchat",
})
auth_url = f"https://www.tiktok.com/v2/auth/authorize/?{params}"
print("\n1. Mở đường dẫn sau trên trình duyệt và đăng nhập tài khoản TikTok của bạn:")
print(auth_url)

code = input("\n2. Sau khi chuyển hướng, dán giá trị tham số 'code=' từ URL vào đây: ").strip()

resp = requests.post(
    "https://open.tiktokapis.com/v2/oauth/token/",
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    data={
        "client_key": CLIENT_KEY,
        "client_secret": CLIENT_SECRET,
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": REDIRECT_URI,
    },
    timeout=30,
)
resp.raise_for_status()
data = resp.json()
print("\nKết quả token (lưu refresh_token vào GitHub Secret TIKTOK_REFRESH_TOKEN):")
print(data)
