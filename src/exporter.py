"""Text and JSON export helpers for complete Creator Studio projects."""
from __future__ import annotations

import json
from typing import Any


def project_to_text(project: dict[str, Any]) -> str:
    """Serialize the full story/script/character/scene package as plain text."""
    settings = project.get("settings", {})
    lines = [
        f"AI Creator Studio — {project.get('name', 'Production package')}",
        "=" * 68,
        f"Premise: {project.get('idea', '')}",
        f"Language: {settings.get('language', '')}",
        f"Category: {settings.get('category', '')}",
        f"Audience: {settings.get('audience', '')}",
        "",
        "STORY", "-----", project.get("story", ""),
        "", "VOICEOVER SCRIPT", "----------------", project.get("script", ""),
        "", "CHARACTERS", "----------",
    ]
    for character in project.get("characters", []):
        lines.append("\n".join(f"{key.replace('_', ' ').title()}: {value}" for key, value in character.items()))
    if not project.get("characters"):
        lines.append("No character references saved.")
    lines.extend(["", "SCENES & PROMPTS", "----------------"])
    for scene in project.get("scenes", []):
        lines.extend([f"\nScene {scene.get('number', '')}: {scene.get('title', '')} ({scene.get('duration_seconds', '')} sec)"])
        for key, value in scene.items():
            if key not in {"number", "title", "duration_seconds"}:
                lines.append(f"{key.replace('_', ' ').title()}: {value}")
    lines.extend(["", "PROVIDER STATUS", "---------------", "Stories, scripts, and prompts are locally drafted text. No image, video, or audio generation provider is connected."])
    return "\n".join(lines).rstrip() + "\n"


def project_to_json(project: dict[str, Any]) -> str:
    return json.dumps(project, ensure_ascii=False, indent=2)


def to_markdown(plan: dict) -> str:
    brief = plan.get("story_brief", {})
    lines = ["# AI Creator Studio — Production Plan", "", f"**Idea:** {brief.get('idea', '')}",
             f"**Language:** {brief.get('language', '')}", f"**Audience:** {brief.get('target_audience', '')}",
             f"**Duration:** {brief.get('duration_minutes', '')} minutes", f"**Visual style:** {brief.get('visual_style', '')}",
             f"**Aspect ratio:** {brief.get('aspect_ratio', '')}", "", "## Story", plan.get("story", ""), "", "## Script", plan.get("script", ""), "", "## Scenes"]
    for scene in plan.get("scenes", []):
        lines.extend(["", f"### Scene {scene.get('number')}: {scene.get('title')} ({scene.get('duration_seconds')} sec)"])
        lines.extend(f"- **{key.replace('_', ' ').title()}:** {value}" for key, value in scene.items() if key not in ("number", "title", "duration_seconds"))
    lines.extend(["", "## Checklist"] + [f"- [ ] {item}" for item in plan.get("checklist", [])])
    lines.extend(["", "> Planning text only: no media generation provider is connected."])
    return "\n".join(lines) + "\n"
