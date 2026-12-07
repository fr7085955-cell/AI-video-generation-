"""Helpers for safe media asset persistence in project-scoped folders."""
from __future__ import annotations

import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def project_media_dir(project: dict[str, Any]) -> Path:
    project_id = project.get("id")
    try:
        project_id = str(uuid.UUID(str(project_id))) if project_id else str(uuid.uuid4())
    except (ValueError, TypeError, AttributeError):
        project_id = str(uuid.uuid4())
    project["id"] = project_id
    root = Path(os.getenv("CREATOR_STUDIO_MEDIA_DIR", "data/media")).expanduser().resolve()
    folder = (root / project_id).resolve()
    if root not in folder.parents:
        raise ValueError("Invalid project media path.")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def save_upload(project: dict[str, Any], data: bytes, filename: str, *, max_bytes: int = 100 * 1024 * 1024) -> Path:
    if not data or len(data) > max_bytes:
        raise ValueError(f"Uploaded file must be non-empty and no larger than {max_bytes // (1024 * 1024)} MB.")
    suffix = Path(filename).suffix.lower()
    if suffix not in {".mp3", ".wav", ".m4a", ".mp4", ".mov", ".png", ".jpg", ".jpeg", ".srt"}:
        raise ValueError("Unsupported media file extension.")
    safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", Path(filename).stem)[:50] or "upload"
    path = project_media_dir(project) / f"{safe_name}_{uuid.uuid4().hex[:8]}{suffix}"
    path.write_bytes(data)
    return path


def register_asset(project: dict[str, Any], path: str | Path, *, kind: str, scene_number: int | None = None, metadata: dict | None = None) -> dict:
    folder = project_media_dir(project)
    asset = Path(path).resolve()
    if folder not in asset.parents or not asset.is_file():
        raise ValueError("Asset must be an existing file inside this project's media directory.")
    record = {"kind": kind, "path": str(asset.relative_to(folder)), "scene_number": scene_number,
              "created_at": datetime.now(timezone.utc).isoformat(), "metadata": metadata or {}}
    project.setdefault("media_assets", []).append(record)
    project["updated_at"] = record["created_at"]
    return record


def resolve_asset(project: dict[str, Any], record: dict) -> Path:
    relative = Path(str(record.get("path", "")))
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Invalid saved media asset path.")
    folder = project_media_dir(project)
    path = (folder / relative).resolve()
    if folder not in path.parents or not path.is_file():
        raise ValueError("Saved media asset is missing or outside the project folder.")
    return path


def assets_for(project: dict[str, Any], kind: str, scene_number: int | None = None) -> list[dict]:
    items = [item for item in project.get("media_assets", []) if item.get("kind") == kind]
    if scene_number is not None:
        items = [item for item in items if item.get("scene_number") == scene_number]
    return items
