"""Small local JSON project store. Store only user-created project data."""
from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

STORE = Path(os.getenv("CREATOR_STUDIO_DATA_DIR", "data/projects"))


def save_project(project: dict) -> str:
    STORE.mkdir(parents=True, exist_ok=True)
    project_id = str(project.get("id") or uuid.uuid4())
    # Normalize identifiers so untrusted imported data cannot escape the store.
    project_id = str(uuid.UUID(project_id))
    payload = dict(project)
    payload["id"] = project_id
    path = STORE / f"{project_id}.json"
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)
    return project_id


def load_projects() -> list[dict]:
    if not STORE.exists():
        return []
    projects = []
    for path in sorted(STORE.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:50]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data["id"] = str(uuid.UUID(str(data.get("id", path.stem))))
                projects.append(data)
        except (OSError, json.JSONDecodeError, ValueError):
            continue
    return projects
