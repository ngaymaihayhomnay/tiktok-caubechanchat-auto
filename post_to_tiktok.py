"""Tự động đọc hàng đợi Google Sheets, tải 5 ảnh JPEG từ Google Drive,
đẩy lên GitHub Pages (miễn phí) để tạo URL đã xác minh và đăng lên TikTok
qua TikTok Content Posting API (Photo Mode / Carousel).
"""

import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import gspread
import requests
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.readonly",
]

TIKTOK_TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
TIKTOK_PHOTO_INIT_URL = "https://open.tiktokapis.com/v2/post/publish/content/init/"
TIKTOK_STATUS_URL = "https://open.tiktokapis.com/v2/post/publish/status/fetch/"


def get_google_clients():
    sa_json = os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]
    info = json.loads(sa_json)
    creds = Credentials.from_service_account_info(info, scopes=SCOPES)
    gc = gspread.authorize(creds)
    drive = build("drive", "v3", credentials=creds)
    return gc, drive


def refresh_tiktok_access_token() -> str:
    resp = requests.post(
        TIKTOK_TOKEN_URL,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "client_key": os.environ["TIKTOK_CLIENT_KEY"],
            "client_secret": os.environ["TIKTOK_CLIENT_SECRET"],
            "grant_type": "refresh_token",
            "refresh_token": os.environ["TIKTOK_REFRESH_TOKEN"],
        },
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    if "access_token" not in data:
        raise RuntimeError(f"Không làm mới được TikTok access token: {data}")
    return data["access_token"]


def download_drive_file(drive_service, file_id: str, dest: Path) -> None:
    request = drive_service.files().get_media(fileId=file_id)
    with io.FileIO(dest, "wb") as fh:
        downloader = MediaIoBaseDownload(fh, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()


def publish_media_to_github_pages(post_id: str, local_files: list[Path]) -> list[str]:
    """Commit ảnh JPEG vào thư mục docs/media/<post_id>/ để GitHub Pages phục vụ
    dưới URL HTTPS đã xác minh với TikTok Content Posting API.
    """
    base_url = os.environ["GITHUB_PAGES_BASE_URL"].rstrip("/")
    rel_dir = Path("docs") / "media" / post_id
    rel_dir.mkdir(parents=True, exist_ok=True)

    urls = []
    for src in local_files:
        dst = rel_dir / src.name
        dst.write_bytes(src.read_bytes())
        urls.append(f"{base_url}/media/{post_id}/{src.name}")

    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(["git", "config", "user.email", "github-actions[bot]@users.noreply.github.com"], check=True)
    subprocess.run(["git", "add", str(rel_dir)], check=True)
    diff = subprocess.run(["git", "diff", "--cached", "--quiet"])
    if diff.returncode != 0:
        subprocess.run(["git", "commit", "-m", f"chore(media): publish {post_id}"], check=True)
        subprocess.run(["git", "push"], check=True)

    # Chờ GitHub Pages triển khai xong và kiểm tra HTTP 200 cho ảnh đầu tiên
    print(f"Đang chờ GitHub Pages phục vụ {urls[0]} ...")
    for _ in range(24):
        try:
            r = requests.head(urls[0], timeout=10, allow_redirects=True)
            if r.status_code == 200:
                print("GitHub Pages đã sẵn sàng.")
                return urls
        except requests.RequestException:
            pass
        time.sleep(5)
    raise TimeoutError(f"Quá thời gian chờ GitHub Pages phục vụ {urls[0]}")


def post_photo_carousel(access_token: str, title: str, caption: str, photo_urls: list[str]) -> str:
    """Gửi yêu cầu đăng Photo Mode Carousel qua TikTok Content Posting API.
    - TIKTOK_POST_MODE = 'MEDIA_UPLOAD' (mặc định): đẩy vào Hộp thư nháp (Inbox) của app TikTok,
      miễn phí và không cần chờ TikTok kiểm duyệt Direct Post công khai.
    - TIKTOK_POST_MODE = 'DIRECT_POST': đăng trực tiếp sau khi ứng dụng đã qua kiểm duyệt TikTok.
    """
    post_mode = os.environ.get("TIKTOK_POST_MODE", "MEDIA_UPLOAD").strip().upper()
    privacy_level = os.environ.get("TIKTOK_PRIVACY_LEVEL", "SELF_ONLY").strip().upper()

    post_info = {
        "title": title[:90],
        "description": caption[:4000],
    }
    if post_mode == "DIRECT_POST":
        post_info.update(
            {
                "privacy_level": privacy_level,
                "disable_comment": False,
                "auto_add_music": True,
            }
        )

    payload = {
        "media_type": "PHOTO",
        "post_mode": post_mode,
        "post_info": post_info,
        "source_info": {
            "source": "PULL_FROM_URL",
            "photo_cover_index": 0,
            "photo_images": photo_urls,
        },
    }

    resp = requests.post(
        TIKTOK_PHOTO_INIT_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json; charset=UTF-8",
        },
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    body = resp.json()
    err = body.get("error", {})
    if err.get("code") not in (None, "ok"):
        raise RuntimeError(f"TikTok API trả về lỗi: {body}")
    return body["data"]["publish_id"]


def poll_publish_status(access_token: str, publish_id: str) -> str:
    for _ in range(18):
        resp = requests.post(
            TIKTOK_STATUS_URL,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
            },
            json={"publish_id": publish_id},
            timeout=20,
        )
        resp.raise_for_status()
        status = resp.json().get("data", {}).get("status", "UNKNOWN")
        print(f"Trạng thái TikTok ({publish_id}): {status}")
        if status in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX", "FAILED"):
            return status
        time.sleep(5)
    return "PROCESSING_TIMEOUT"


def main():
    sheet_id = os.environ["GOOGLE_SHEET_ID"]
    gc, drive = get_google_clients()
    ws = gc.open_by_key(sheet_id).worksheet("Posts")
    rows = ws.get_all_records()

    target_row_idx = None
    target_row = None
    for idx, row in enumerate(rows, start=2):
        if str(row.get("status", "")).strip().upper() == "READY":
            target_row_idx = idx
            target_row = row
            break

    if not target_row:
        print("Không có bài nào ở trạng thái READY.")
        return

    post_id = str(target_row["post_id"]).strip()
    title = str(target_row["title"]).strip()
    caption = str(target_row["caption"]).strip()
    image_ids = [
        str(target_row.get(f"image_{i}_id", "")).strip()
        for i in range(1, 6)
        if str(target_row.get(f"image_{i}_id", "")).strip()
    ]
    if len(image_ids) < 2:
        raise ValueError(f"Bài {post_id} cần ít nhất 2 ảnh JPEG.")

    tmp_dir = Path("tmp_media") / post_id
    tmp_dir.mkdir(parents=True, exist_ok=True)
    local_files = []
    for idx, fid in enumerate(image_ids, start=1):
        out_path = tmp_dir / f"{idx:02d}.jpg"
        download_drive_file(drive, fid, out_path)
        local_files.append(out_path)

    photo_urls = publish_media_to_github_pages(post_id, local_files)
    access_token = refresh_tiktok_access_token()
    publish_id = post_photo_carousel(access_token, title, caption, photo_urls)
    final_status = poll_publish_status(access_token, publish_id)

    sheet_status = (
        "PUBLISHED"
        if final_status == "PUBLISH_COMPLETE"
        else "POSTED_TO_INBOX"
        if final_status == "SEND_TO_USER_INBOX"
        else "ERROR"
    )
    # Cột L = status (12), cột M = publish_id (13)
    ws.update_cell(target_row_idx, 12, sheet_status)
    ws.update_cell(target_row_idx, 13, publish_id)
    print(f"Hoàn tất bài {post_id}: status={sheet_status}, publish_id={publish_id}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        sys.exit(1)
