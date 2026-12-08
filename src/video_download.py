"""Helpers for safely downloading Replicate-hosted video outputs."""
from __future__ import annotations

import os
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


MAX_VIDEO_BYTES = 250 * 1024 * 1024
_ALLOWED_HOST = "replicate.delivery"


def _validate_output_url(url: str) -> str:
    """Accept only HTTPS Replicate delivery URLs, including its subdomains."""
    try:
        parsed = urllib.parse.urlsplit(str(url))
        host = (parsed.hostname or "").lower().rstrip(".")
        port = parsed.port
    except (TypeError, ValueError):
        raise ValueError("Replicate output URL is invalid.") from None
    if (parsed.scheme != "https" or not host or parsed.username or parsed.password
            or (port not in (None, 443))
            or not (host == _ALLOWED_HOST or host.endswith("." + _ALLOWED_HOST))):
        raise ValueError("Video output must use an HTTPS Replicate delivery URL.")
    return url


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_output_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_video_output(url: str, output_path: str | Path, *, max_bytes: int = MAX_VIDEO_BYTES) -> Path:
    """Download an MP4 from Replicate with bounded size, host and content checks.

    The API bearer token is intentionally never sent to the output URL. Writes
    atomically so a failed/truncated download cannot be registered as an asset.
    """
    _validate_output_url(url)
    if not 1 <= int(max_bytes) <= MAX_VIDEO_BYTES:
        raise ValueError(f"Video download limit must be from 1 to {MAX_VIDEO_BYTES} bytes.")
    request = urllib.request.Request(url, headers={"Accept": "video/mp4, application/octet-stream"})
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        with opener.open(request, timeout=60) as response:
            _validate_output_url(response.geturl())
            content_type = response.headers.get_content_type().lower()
            if content_type not in {"video/mp4", "application/octet-stream", "binary/octet-stream"}:
                raise ValueError("Replicate output did not return an MP4-compatible content type.")
            length = response.headers.get("Content-Length")
            if length:
                try:
                    if int(length) > max_bytes:
                        raise ValueError("Replicate video exceeds the download size limit.")
                except ValueError as exc:
                    if "size limit" in str(exc):
                        raise
                    raise ValueError("Replicate video returned an invalid content length.") from None
            with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".video-", suffix=".tmp", delete=False) as handle:
                temp_name = handle.name
                total = 0
                prefix = b""
                while True:
                    chunk = response.read(min(1024 * 1024, max_bytes + 1 - total))
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValueError("Replicate video exceeds the download size limit.")
                    if len(prefix) < 12:
                        prefix += chunk[:12 - len(prefix)]
                    handle.write(chunk)
            if total < 12 or prefix[4:8] != b"ftyp":
                raise ValueError("Replicate output is not a valid MP4 video.")
        os.replace(temp_name, destination)
        temp_name = None
        return destination
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Replicate video download returned HTTP {exc.code}.") from None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError("Replicate video download failed due to a network or storage error.") from exc
    finally:
        if temp_name:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
