"""Local media pipeline: subtitles, procedural audio, FFmpeg rendering, thumbnail."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


def _ffmpeg() -> str:
    binary = shutil.which("ffmpeg")
    if not binary:
        raise RuntimeError("FFmpeg is not installed or not on PATH.")
    return binary


def to_srt(segments: list[dict[str, Any]]) -> str:
    def stamp(seconds: float) -> str:
        ms = max(0, round(float(seconds) * 1000))
        h, ms = divmod(ms, 3_600_000); m, ms = divmod(ms, 60_000); s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    lines = []
    for i, segment in enumerate(segments, 1):
        start, end = float(segment.get("start", 0)), float(segment.get("end", 0))
        text = str(segment.get("text", "")).strip()
        if start < 0 or end < start or not text:
            raise ValueError("Subtitle segment has invalid timing or empty text.")
        lines.extend([str(i), f"{stamp(start)} --> {stamp(end)}", text, ""])
    return "\n".join(lines)


def write_srt(segments: list[dict[str, Any]], output: str | Path) -> Path:
    path = Path(output); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_srt(segments), encoding="utf-8-sig")
    return path


def generate_procedural_audio(output: str | Path, *, duration: int = 20, kind: str = "music") -> Path:
    """Generate a simple original tone bed/effect with FFmpeg, not AI audio."""
    if not 1 <= duration <= 300:
        raise ValueError("Procedural audio duration must be 1–300 seconds.")
    if kind not in {"music", "effect"}:
        raise ValueError("Audio kind must be music or effect.")
    ffmpeg = _ffmpeg()
    path = Path(output); path.parent.mkdir(parents=True, exist_ok=True)
    frequency = "sine=frequency=220:duration={}:sample_rate=44100".format(duration) if kind == "music" else "sine=frequency=660:duration=1:sample_rate=44100"
    command = [ffmpeg, "-nostdin", "-y", "-f", "lavfi", "-i", frequency, "-af", "volume=0.08,afade=t=in:st=0:d=0.5,afade=t=out:st={}:d=1".format(max(0, duration - 1)), "-codec:a", "libmp3lame", "-b:a", "96k", str(path)]
    _run(command, timeout=90)
    return path


def _run(command: list[str], timeout: int = 600) -> None:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise RuntimeError("FFmpeg task timed out; reduce duration or resolution.") from None
    if result.returncode:
        # Avoid dumping arbitrary full logs into the UI.
        raise RuntimeError("FFmpeg failed: " + (result.stderr or "unknown error")[-1200:])


def render_video(image_paths: list[str | Path], output: str | Path, *, duration_seconds: int,
                 aspect_ratio: str = "16:9", audio_path: str | Path | None = None,
                 srt_path: str | Path | None = None, width: int = 1280, fps: int = 24) -> Path:
    """Render a slideshow video with FFmpeg, optional narration/music and SRT.

    This is real rendering using supplied assets. Scene animation and transitions
    require generated video clips and are not synthesized by this function.
    """
    if not image_paths or len(image_paths) > 50:
        raise ValueError("Provide 1–50 scene images.")
    if not 1 <= int(duration_seconds) <= 1800:
        raise ValueError("Render duration must be 1–1800 seconds.")
    if aspect_ratio not in {"16:9", "9:16", "1:1"}:
        raise ValueError("Aspect ratio must be 16:9, 9:16, or 1:1.")
    paths = [Path(p) for p in image_paths]
    if any(not p.is_file() for p in paths):
        raise ValueError("Every scene image must exist locally.")
    output_path = Path(output); output_path.parent.mkdir(parents=True, exist_ok=True)
    heights = {"16:9": round(width * 9 / 16), "9:16": width * 16 // 9, "1:1": width}
    height = heights[aspect_ratio]
    per_scene = duration_seconds / len(paths)
    cmd = [_ffmpeg(), "-nostdin", "-y"]
    for image in paths:
        cmd += ["-loop", "1", "-t", f"{per_scene:.3f}", "-i", str(image)]
    audio_index = None
    if audio_path:
        if not Path(audio_path).is_file(): raise ValueError("Audio file does not exist.")
        audio_index = len(paths); cmd += ["-i", str(audio_path)]
    filters = []
    for i in range(len(paths)):
        filters.append(f"[{i}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p[v{i}]")
    filters.append("".join(f"[v{i}]" for i in range(len(paths))) + f"concat=n={len(paths)}:v=1:a=0[vout]")
    if srt_path:
        subtitle = Path(srt_path)
        if not subtitle.is_file(): raise ValueError("SRT file does not exist.")
        # Escape filter-path delimiters; paths under app-owned media dir recommended.
        escaped = str(subtitle.resolve()).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        filters[-1] += f";[vout]subtitles='{escaped}'[vsub]"
        video_map = "[vsub]"
    else:
        video_map = "[vout]"
    cmd += ["-filter_complex", ";".join(filters), "-map", video_map]
    if audio_index is not None:
        cmd += ["-map", f"{audio_index}:a:0", "-af", "afade=t=out:st={}:d=1".format(max(0, duration_seconds - 1)), "-shortest"]
    cmd += ["-t", str(duration_seconds), "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output_path)]
    _run(cmd, timeout=max(180, duration_seconds * 4))
    return output_path


def make_thumbnail(image_path: str | Path, output: str | Path, title: str) -> Path:
    """Create a thumbnail from a real supplied/generated image (never a fake preview)."""
    from PIL import Image, ImageDraw, ImageFont
    source = Path(image_path)
    if not source.is_file(): raise ValueError("A real source image is required for thumbnail generation.")
    title = re.sub(r"\s+", " ", title).strip()
    if not title or len(title) > 100: raise ValueError("Thumbnail title must be 1–100 characters.")
    image = Image.open(source).convert("RGB")
    target = (1280, 720)
    ratio = max(target[0] / image.width, target[1] / image.height)
    image = image.resize((round(image.width * ratio), round(image.height * ratio)))
    left, top = (image.width - target[0]) // 2, (image.height - target[1]) // 2
    image = image.crop((left, top, left + target[0], top + target[1]))
    draw = ImageDraw.Draw(image, "RGBA")
    draw.rectangle((0, 510, 1280, 720), fill=(0, 0, 0, 165))
    font = ImageFont.load_default(size=54)
    words, lines, current = title.split(), [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] > 1180 and current:
            lines.append(current); current = word
        else: current = candidate
    if current: lines.append(current)
    for i, line in enumerate(lines[:3]): draw.text((50, 535 + i * 58), line, font=font, fill=(255, 255, 255), stroke_width=2, stroke_fill=(20, 20, 20))
    path = Path(output); path.parent.mkdir(parents=True, exist_ok=True); image.save(path, format="JPEG", quality=92)
    return path
