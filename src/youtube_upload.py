"""Explicitly-confirmed YouTube OAuth upload integration."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def youtube_status() -> dict[str, Any]:
    return {"configured": bool(os.getenv("YOUTUBE_CLIENT_SECRETS_FILE") and Path(os.getenv("YOUTUBE_CLIENT_SECRETS_FILE", "")).is_file()),
            "token_file_configured": bool(os.getenv("YOUTUBE_TOKEN_FILE")), "api": "YouTube Data API v3 OAuth 2.0"}


def upload_video(video_path: str | Path, *, title: str, description: str = "", tags: list[str] | None = None,
                 privacy: str = "private", thumbnail_path: str | Path | None = None,
                 user_confirmed: bool = False, progress_callback=None) -> dict[str, Any]:
    """Upload via resumable OAuth; refuses to initiate absent explicit consent.

    OAuth client JSON and refresh token remain on server/local disk. Use a user
    controlled deployment; never provide client secrets via form fields.
    """
    if not user_confirmed:
        raise ValueError("Explicit upload confirmation is required.")
    video = Path(video_path)
    if not video.is_file() or video.stat().st_size > 20 * 1024 * 1024 * 1024:
        raise ValueError("Select an existing video file no larger than 20 GB.")
    if not title.strip() or len(title) > 100:
        raise ValueError("YouTube title must contain 1–100 characters.")
    if privacy not in {"private", "unlisted", "public"}:
        raise ValueError("Privacy must be private, unlisted, or public.")
    client_file = os.getenv("YOUTUBE_CLIENT_SECRETS_FILE", "")
    token_file = os.getenv("YOUTUBE_TOKEN_FILE", "")
    if not client_file or not Path(client_file).is_file() or not token_file:
        raise RuntimeError("YouTube OAuth unavailable: configure client secrets file and token file on the server.")
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError:
        raise RuntimeError("Install google-api-python-client, google-auth-oauthlib, and google-auth.") from None
    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    token_path = Path(token_file)
    creds = Credentials.from_authorized_user_file(str(token_path), scopes) if token_path.exists() else None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(client_file, scopes)
        creds = flow.run_local_server(port=0, open_browser=True)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json(), encoding="utf-8")
        try: token_path.chmod(0o600)
        except OSError: pass
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    request = youtube.videos().insert(part="snippet,status", body={"snippet": {"title": title.strip(), "description": description[:5000], "tags": (tags or [])[:500], "categoryId": "1"}, "status": {"privacyStatus": privacy}}, media_body=MediaFileUpload(str(video), chunksize=8 * 1024 * 1024, resumable=True))
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status and progress_callback:
            progress_callback(float(status.progress()))
    if thumbnail_path:
        thumb = Path(thumbnail_path)
        if not thumb.is_file(): raise ValueError("Thumbnail file does not exist.")
        youtube.thumbnails().set(videoId=response["id"], media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
    return {"video_id": response["id"], "url": f"https://www.youtube.com/watch?v={response['id']}", "privacy": privacy}
