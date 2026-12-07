def to_markdown(plan):
    brief = plan["story_brief"]
    lines = [
        "# AI Video Production Plan",
        "",
        f"**Idea:** {brief['idea']}",
        f"**Language:** {brief['language']}",
        f"**Audience:** {brief['target_audience']}",
        f"**Duration:** {brief['duration_minutes']} minutes",
        f"**Visual style:** {brief['visual_style']}",
        f"**Aspect ratio:** {brief['aspect_ratio']}",
        "",
        "## Story structure",
        brief["structure"],
        "",
        "## Character reference",
        plan["character_reference"]["template"],
        "",
        "## Scenes"
    ]
    for s in plan["scenes"]:
        lines += [
            "",
            f"### Scene {s['number']}: {s['title']} ({s['duration_seconds']} sec)",
            f"- **Action:** {s['action']}",
            f"- **Narration:** {s['narration_direction']}",
            f"- **Image prompt:** {s['image_prompt']}",
            f"- **Video prompt:** {s['video_prompt']}",
            f"- **Continuity:** {s['continuity_note']}"
        ]
    lines += ["", "## Quality checklist"] + [f"- [ ] {x}" for x in plan["checklist"]]
    lines += ["", "## Current limitations"] + [f"- {x}" for x in plan["limitations"]]
    return "\n".join(lines) + "\n"
