"""Explicitly-confirmed YouTube OAuth upload integration, including web OAuth."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def _normalize_client_config(data: Any) -> dict:
    """Return the inner OAuth client from either Google JSON representation.

    Google downloads normally wrap the credentials under ``web`` (or
    ``installed``); deployments also commonly store the inner client object
    directly. Flow.from_client_config expects an outer ``web`` wrapper, which
    callers add after this function returns.
    """
    if not isinstance(data, dict):
        raise RuntimeError("YouTube OAuth client JSON must be an object.")
    if isinstance(data.get("web"), dict):
        config = data["web"]
    elif isinstance(data.get("installed"), dict):
        config = data["installed"]
    else:
        config = data
    required = ("client_id", "client_secret", "auth_uri", "token_uri")
    if any(not isinstance(config.get(key), str) or not config[key].strip() for key in required):
        raise RuntimeError("YouTube OAuth client JSON must contain client_id, client_secret, auth_uri, and token_uri.")
    if not config["auth_uri"].startswith("https://") or not config["token_uri"].startswith("https://"):
        raise RuntimeError("YouTube OAuth authorization and token endpoints must use HTTPS.")
    return config


def _client_config() -> dict:
    raw = os.getenv("YOUTUBE_OAUTH_CLIENT_JSON", "").strip()
    if raw:
        try:
            return _normalize_client_config(json.loads(raw))
        except json.JSONDecodeError:
            raise RuntimeError("YOUTUBE_OAUTH_CLIENT_JSON is not valid JSON.") from None
    path = os.getenv("YOUTUBE_CLIENT_SECRETS_FILE", "")
    if path and Path(path).is_file():
        try:
            return _normalize_client_config(json.loads(Path(path).read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            raise RuntimeError("YouTube OAuth client file is not valid JSON.") from None
    raise RuntimeError("Configure a YouTube OAuth client JSON in YOUTUBE_OAUTH_CLIENT_JSON or YOUTUBE_CLIENT_SECRETS_FILE.")


def youtube_status() -> dict[str, Any]:
    try:
        _client_config()
        client_ready = True
    except (RuntimeError, ValueError, OSError):
        client_ready = False
    return {"configured": client_ready, "token_file_configured": bool(os.getenv("YOUTUBE_TOKEN_FILE")),
            "web_oauth_configured": bool(os.getenv("YOUTUBE_OAUTH_REDIRECT_URI")), "api": "YouTube Data API v3 OAuth 2.0"}


def youtube_authorization_url(state: str) -> str:
    """Create a web authorization URL suitable for Streamlit Cloud redirects."""
    redirect_uri = os.getenv("YOUTUBE_OAUTH_REDIRECT_URI", "").strip()
    if not redirect_uri.startswith("https://"):
        raise RuntimeError("Set YOUTUBE_OAUTH_REDIRECT_URI to the public HTTPS app URL and allow it in Google OAuth settings.")
    try:
        from google_auth_oauthlib.flow import Flow
    except ImportError:
        raise RuntimeError("Install google-auth-oauthlib to start YouTube OAuth.") from None
    flow = Flow.from_client_config({"web": _client_config()}, scopes=["https://www.googleapis.com/auth/youtube.upload"], state=state)
    flow.redirect_uri = redirect_uri
    url, _ = flow.authorization_url(access_type="offline", include_granted_scopes="true", prompt="consent")
    return url


def exchange_youtube_code(code: str, state: str, expected_state: str) -> dict:
    """Exchange a validated web OAuth callback code; return user token JSON."""
    if not code or len(code) > 4096 or not state or state != expected_state:
        raise ValueError("Invalid or expired OAuth state/code. Restart authorization.")
    redirect_uri = os.getenv("YOUTUBE_OAUTH_REDIRECT_URI", "").strip()
    if not redirect_uri.startswith("https://"):
        raise RuntimeError("YOUTUBE_OAUTH_REDIRECT_URI must be configured as public HTTPS.")
    try:
        from google_auth_oauthlib.flow import Flow
    except ImportError:
        raise RuntimeError("Install google-auth-oauthlib to complete YouTube OAuth.") from None
    flow = Flow.from_client_config({"web": _client_config()}, scopes=["https://www.googleapis.com/auth/youtube.upload"], state=state)
    flow.redirect_uri = redirect_uri
    flow.fetch_token(code=code)
    return json.loads(flow.credentials.to_json())


def upload_video(video_path: str | Path, *, title: str, description: str = "", tags: list[str] | None = None,
                 privacy: str = "private", thumbnail_path: str | Path | None = None,
                 user_confirmed: bool = False, progress_callback=None, credentials_info: dict | None = None) -> dict[str, Any]:
    """Upload via resumable OAuth; refuses to initiate absent explicit consent.

    Streamlit Cloud can use credentials_info created by web OAuth and kept in
    Streamlit session state. Local deployments may use a private token file.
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
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError:
        raise RuntimeError("Install google-api-python-client and google-auth.") from None
    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    token_file = os.getenv("YOUTUBE_TOKEN_FILE", "")
    if credentials_info:
        creds = Credentials.from_authorized_user_info(credentials_info, scopes)
    elif token_file and Path(token_file).is_file():
        creds = Credentials.from_authorized_user_file(token_file, scopes)
    else:
        raise RuntimeError("Authorize this session using the YouTube web OAuth button first, or configure a private token file.")
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    request = youtube.videos().insert(part="snippet,status", body={"snippet": {"title": title.strip(), "description": description[:5000], "tags": (tags or [])[:500], "categoryId": "1"}, "status": {"privacyStatus": privacy}}, media_body=MediaFileUpload(str(video), mimetype="video/*", chunksize=8 * 1024 * 1024, resumable=True))
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status and progress_callback:
            progress_callback(float(status.progress()))
    if thumbnail_path:
        thumb = Path(thumbnail_path)
        if not thumb.is_file():
            raise ValueError("Thumbnail file does not exist.")
        youtube.thumbnails().set(videoId=response["id"], media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
    return {"video_id": response["id"], "url": f"https://www.youtube.com/watch?v={response['id']}", "privacy": privacy}
