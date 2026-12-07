from datetime import datetime

def build_production_plan(idea, language, audience, duration_minutes, scene_count, visual_style, aspect_ratio):
    total_seconds = duration_minutes * 60
    base = total_seconds // scene_count
    remainder = total_seconds % scene_count

    beats = [
        ("Opening hook", "Show a surprising image or question that makes viewers curious."),
        ("Introduce the hero", "Introduce the main character, their goal, and their everyday world."),
        ("The problem appears", "Reveal the challenge that makes the story move forward."),
        ("First attempt", "The hero tries a simple solution, but it does not fully work."),
        ("Rising tension", "Add a new obstacle, clue, or emotional complication."),
        ("Important discovery", "Reveal information that changes the hero's understanding."),
        ("Brave decision", "The hero makes a meaningful choice and takes action."),
        ("Climax", "Show the most dramatic moment and resolve the central problem."),
        ("Emotional resolution", "Show how the characters or situation have changed."),
        ("Moral and closing", "Deliver a clear lesson and a satisfying final image.")
    ]

    scenes = []
    for i in range(scene_count):
        title, beat = beats[i] if i < len(beats) else (f"Story development {i+1}", "Advance the story logically and visually.")
        sec = base + (1 if i < remainder else 0)
        scenes.append({
            "number": i + 1,
            "title": title,
            "duration_seconds": sec,
            "action": f"{beat} Story idea: {idea}",
            "narration_direction": f"Use clear, expressive {language} narration suited to {audience.lower()}; keep the delivery natural and easy to understand.",
            "image_prompt": f"{visual_style}; {idea}; scene {i+1}: {beat} Consistent main character design, expressive body language, detailed environment, cinematic composition, no text or watermark, {aspect_ratio}.",
            "video_prompt": f"Animate this scene in {visual_style}. {beat} Smooth natural movement, coherent action, consistent character face/clothing/proportions, deliberate camera movement, stable lighting, {aspect_ratio}.",
            "continuity_note": "Reuse the approved character reference image, outfit colors, age, facial features, and proportions. Match the previous scene's location, time, and props unless the script explains a change."
        })

    return {
        "project": "AI Video Generator — Production Plan",
        "created_at_utc": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "story_brief": {
            "idea": idea,
            "language": language,
            "target_audience": audience,
            "duration_minutes": duration_minutes,
            "scene_count": scene_count,
            "visual_style": visual_style,
            "aspect_ratio": aspect_ratio,
            "logline": f"A story built around this central idea: {idea}",
            "structure": "Hook → Setup → Problem → Attempts → Discovery → Decision → Climax → Resolution → Lesson"
        },
        "character_reference": {
            "status": "Not yet defined — approve a fixed character design before generating images or clips.",
            "template": "Name; approximate age; face shape; eye and hair details; skin/fur/material details; body proportions; fixed outfit and colors; accessories; voice description; personality; prohibited changes.",
            "consistency_rules": [
                "Create one approved reference image per recurring character.",
                "Reuse the exact character description and reference image in every scene prompt.",
                "Do not change clothing, colors, age, facial features, or proportions between scenes.",
                "Record intentional changes in the story continuity notes."
            ]
        },
        "scenes": scenes,
        "checklist": [
            "Review the story for originality, logic, and age suitability.",
            "Approve character reference designs before image generation.",
            "Check every scene for visual and narrative continuity.",
            "Use only licensed or self-created images, video, music, and sound effects.",
            "Review narration pronunciation and subtitle timing.",
            "Watch the final export from beginning to end before publishing."
        ],
        "limitations": [
            "This version creates a production plan; it does not call external AI image, video, or voice APIs.",
            "Live trend and keyword research require connected data providers or manual research.",
            "Video rendering and YouTube upload are not included in this starter release."
        ]
    }
