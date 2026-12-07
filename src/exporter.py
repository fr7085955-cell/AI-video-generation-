"""Markdown export helpers."""

def to_markdown(plan: dict) -> str:
    brief = plan.get("story_brief", {})
    lines = ["# AI Creator Studio — Production Plan", "", f"**Idea:** {brief.get('idea','')}", f"**Language:** {brief.get('language','')}", f"**Audience:** {brief.get('target_audience','')}", f"**Duration:** {brief.get('duration_minutes','')} minutes", f"**Visual style:** {brief.get('visual_style','')}", f"**Aspect ratio:** {brief.get('aspect_ratio','')}", "", "## Story structure", brief.get("structure", ""), "", "## Story", plan.get("story", ""), "", "## Script", plan.get("script", ""), "", "## Scenes"]
    for scene in plan.get("scenes", []):
        lines.extend(["", f"### Scene {scene.get('number')}: {scene.get('title')} ({scene.get('duration_seconds')} sec)"])
        lines.extend(f"- **{key.replace('_',' ').title()}:** {value}" for key, value in scene.items() if key not in ("number", "title", "duration_seconds"))
    lines.extend(["", "## Checklist"] + [f"- [ ] {item}" for item in plan.get("checklist", [])])
    return "\n".join(lines) + "\n"
