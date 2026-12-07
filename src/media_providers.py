"""Opt-in server-side media providers. Secrets never leave this module.

Implemented adapters: OpenAI Images, Speech, and Whisper-compatible
transcription; Replicate asynchronous video predictions. Providers remain
unavailable when their server credentials/configuration are absent.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from src.ai_provider import ProviderError


def _key(name: str) -> str:
    return os.getenv(name, "").strip()


def media_status() -> dict[str, dict[str, Any]]:
    return {
        "image": {"provider": "OpenAI Images API", "configured": bool(_key("OPENAI_API_KEY")), "model": os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1")},
        "speech": {"provider": "OpenAI Speech API", "configured": bool(_key("OPENAI_API_KEY")), "model": os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts")},
        "transcription": {"provider": "OpenAI Audio Transcriptions", "configured": bool(_key("OPENAI_API_KEY")), "model": os.getenv("OPENAI_TRANSCRIPTION_MODEL", "whisper-1")},
        "video": {"provider": "Replicate Predictions API", "configured": bool(_key("REPLICATE_API_TOKEN") and _key("REPLICATE_VIDEO_MODEL")), "model": os.getenv("REPLICATE_VIDEO_MODEL", "") or None},
        "audio_fx": {"provider": "FFmpeg procedural tone generator", "configured": bool(_find_ffmpeg()), "model": "procedural, not AI"},
    }


def _find_ffmpeg() -> str | None:
    import shutil
    return shutil.which("ffmpeg")


def _post_json(url: str, payload: dict, key: str, extra_headers: dict | None = None) -> dict:
    request = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "Accept": "application/json", **(extra_headers or {})}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise ProviderError(f"Media provider returned HTTP {exc.code}.") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ProviderError("Media provider network request failed.") from None
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ProviderError("Media provider returned invalid JSON.") from None
    if not isinstance(data, dict):
        raise ProviderError("Media provider response was not an object.")
    return data


def generate_image(prompt: str, output_path: str | Path, *, size: str = "1536x1024", quality: str = "low") -> Path:
    """Generate and persist a real image through OpenAI Images API."""
    if not _key("OPENAI_API_KEY"):
        raise ProviderError("Image generation unavailable: configure OPENAI_API_KEY server-side.")
    prompt = str(prompt).strip()
    if not prompt or len(prompt) > 4000:
        raise ValueError("Image prompt must contain 1–4000 characters.")
    if size not in {"1024x1024", "1536x1024", "1024x1536"}:
        raise ValueError("Unsupported image dimensions.")
    if quality not in {"low", "medium", "high"}:
        raise ValueError("Image quality must be low, medium, or high.")
    data = _post_json("https://api.openai.com/v1/images/generations", {
        "model": os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1"), "prompt": prompt,
        "size": size, "quality": quality, "n": 1,
    }, _key("OPENAI_API_KEY"))
    try:
        import base64
        image = base64.b64decode(data["data"][0]["b64_json"], validate=True)
    except (KeyError, IndexError, TypeError, ValueError):
        raise ProviderError("Image provider response did not contain valid image bytes.") from None
    if not image or len(image) > 25 * 1024 * 1024:
        raise ProviderError("Image provider returned empty or oversized image data.")
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(image)
    return path


def generate_speech(text: str, output_path: str | Path, *, voice: str = "alloy", speed: float = 1.0) -> Path:
    """Generate speech audio from the real OpenAI speech endpoint."""
    if not _key("OPENAI_API_KEY"):
        raise ProviderError("Text-to-speech unavailable: configure OPENAI_API_KEY server-side.")
    text = str(text).strip()
    if not text or len(text) > 12000:
        raise ValueError("Speech text must contain 1–12000 characters per request.")
    if voice not in {"alloy", "ash", "ballad", "coral", "echo", "fable", "onyx", "nova", "sage", "shimmer"}:
        raise ValueError("Unsupported provider voice.")
    if not 0.25 <= float(speed) <= 4.0:
        raise ValueError("Speech speed must be from 0.25 to 4.0.")
    body = json.dumps({"model": os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"), "voice": voice, "input": text, "speed": float(speed), "response_format": "mp3"}).encode()
    request = urllib.request.Request("https://api.openai.com/v1/audio/speech", data=body, headers={"Authorization": f"Bearer {_key('OPENAI_API_KEY')}", "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            audio = response.read(30 * 1024 * 1024 + 1)
    except urllib.error.HTTPError as exc:
        raise ProviderError(f"Speech provider returned HTTP {exc.code}.") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ProviderError("Speech provider network request failed.") from None
    if not audio or len(audio) > 30 * 1024 * 1024:
        raise ProviderError("Speech provider returned empty or oversized audio.")
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(audio)
    return path


def transcribe(audio_path: str | Path, *, language: str | None = None) -> list[dict[str, Any]]:
    """Transcribe an audio file into timed segments using OpenAI transcription."""
    if not _key("OPENAI_API_KEY"):
        raise ProviderError("Transcription unavailable: configure OPENAI_API_KEY server-side.")
    path = Path(audio_path)
    if not path.is_file() or path.stat().st_size > 25 * 1024 * 1024:
        raise ValueError("Choose an existing audio file no larger than 25 MB.")
    boundary = "----CreatorStudioBoundary7MA4YWxkTrZu0gW"
    parts = [f"--{boundary}\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\n{os.getenv('OPENAI_TRANSCRIPTION_MODEL', 'whisper-1')}\r\n"]
    if language in {"en", "ur"}:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"language\"\r\n\r\n{language}\r\n")
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"response_format\"\r\n\r\nverbose_json\r\n")
    head = "".join(parts).encode()
    filename = re.sub(r"[^A-Za-z0-9._-]", "_", path.name)[:100]
    body = head + f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\nContent-Type: application/octet-stream\r\n\r\n".encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    request = urllib.request.Request("https://api.openai.com/v1/audio/transcriptions", data=body, headers={"Authorization": f"Bearer {_key('OPENAI_API_KEY')}", "Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        raise ProviderError(f"Transcription provider returned HTTP {exc.code}.") from None
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        raise ProviderError("Transcription request failed or returned invalid data.") from None
    segments = result.get("segments")
    if not isinstance(segments, list):
        text = result.get("text", "").strip()
        if not text:
            raise ProviderError("Transcription response contained no transcript.")
        segments = [{"start": 0.0, "end": 0.0, "text": text}]
    return [{"start": float(s.get("start", 0)), "end": float(s.get("end", 0)), "text": str(s.get("text", "")).strip()} for s in segments]


def start_video(prompt: str, *, image_url: str | None = None, duration_seconds: int = 5) -> dict[str, Any]:
    """Start a Replicate async prediction; model slug is explicitly configured."""
    token, model = _key("REPLICATE_API_TOKEN"), _key("REPLICATE_VIDEO_MODEL")
    if not token or not model:
        raise ProviderError("Video generation unavailable: configure REPLICATE_API_TOKEN and REPLICATE_VIDEO_MODEL.")
    if not prompt.strip() or len(prompt) > 4000:
        raise ValueError("Video prompt must contain 1–4000 characters.")
    if not 1 <= int(duration_seconds) <= 10:
        raise ValueError("Video duration must be from 1 to 10 seconds (provider cost limit).")
    if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+", model):
        raise ValueError("REPLICATE_VIDEO_MODEL must be a model slug in owner/name form.")
    input_data: dict[str, Any] = {"prompt": prompt.strip(), "duration": int(duration_seconds)}
    if image_url:
        if not image_url.startswith("https://"):
            raise ValueError("Image-to-video reference must be an HTTPS URL.")
        input_data["image"] = image_url
    return _post_json(f"https://api.replicate.com/v1/models/{model}/predictions", {"input": input_data}, token, {"Prefer": "wait=1"}) | {"provider": "replicate", "cost_note": "Provider cost depends on model and output duration; verify current pricing before starting."}


def get_video_job(prediction_id: str) -> dict[str, Any]:
    token = _key("REPLICATE_API_TOKEN")
    if not token:
        raise ProviderError("Video generation unavailable: configure REPLICATE_API_TOKEN.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", prediction_id):
        raise ValueError("Invalid video job identifier.")
    request = urllib.request.Request(f"https://api.replicate.com/v1/predictions/{prediction_id}", headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        raise ProviderError(f"Video status request returned HTTP {exc.code}.") from None
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        raise ProviderError("Could not retrieve video job status.") from None
