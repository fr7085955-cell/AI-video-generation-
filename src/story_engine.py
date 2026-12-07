"""Rule-based original draft generation and scene breakdown utilities.

This module does not call an LLM. Generated text is a configurable template draft,
not a claim of model-generated or fact-checked content.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone


def _clean(value: str, limit: int = 1200) -> str:
    value = re.sub(r"\s+", " ", str(value or "")).strip()
    if not value:
        raise ValueError("This field is required.")
    if len(value) > limit:
        raise ValueError(f"Input must be {limit} characters or fewer.")
    return value


def build_story(idea: str, category: str, language: str, audience: str, tone: str, characters: str = "", moral: str = "", duration_minutes: int = 3) -> str:
    idea = _clean(idea)
    if duration_minutes < 1 or duration_minutes > 30:
        raise ValueError("Duration must be between 1 and 30 minutes.")
    character = re.sub(r"\s+", " ", characters).strip() or ("the main character" if language == "English" else "مرکزی کردار")
    lesson = re.sub(r"\s+", " ", moral).strip()
    if language == "Urdu":
        parts = [f"### کہانی کا خاکہ — {category}\n**سامعین:** {audience} · **انداز:** {tone} · **دورانیہ:** تقریباً {duration_minutes} منٹ",
                 f"**بنیادی خیال:** {idea}", f"**کردار:** {character}",
                 f"**آغاز:** {character} کی معمول کی دنیا میں ایک غیر متوقع سوال یا واقعہ سامنے آتا ہے: {idea}",
                 f"**مسئلہ:** مقصد حاصل کرنے کی کوشش میں ایک رکاوٹ پیدا ہوتی ہے۔ کردار کو پہلے سے مختلف راستہ چننا پڑتا ہے۔",
                 f"**کوشش اور دریافت:** پہلی کوشش مکمل کامیاب نہیں ہوتی، لیکن ایک نئی بات سامنے آتی ہے جو مسئلے کو سمجھنے میں مدد دیتی ہے۔",
                 f"**عروج:** اہم لمحے میں {character} ہمت اور سمجھ داری سے فیصلہ کرتا/کرتی ہے۔",
                 f"**اختتام:** مسئلہ حل ہوتا ہے اور کردار کے تجربے سے تبدیلی ظاہر ہوتی ہے۔{(' سبق: ' + lesson) if lesson else ''}",
                 "**اصل تخلیق کا نوٹ:** یہ آپ کے دیے گئے خیال سے بنایا گیا نیا خاکہ ہے؛ اشاعت سے پہلے اسے اپنی آواز اور تفصیلات سے بہتر بنائیں۔"]
    else:
        parts = [f"### Story outline — {category}\n**Audience:** {audience} · **Tone:** {tone} · **Target length:** about {duration_minutes} minutes",
                 f"**Premise:** {idea}", f"**Lead character:** {character}",
                 f"**Opening hook:** What if {idea[0].lower() + idea[1:] if len(idea) > 1 else idea}? {character} is about to discover that the first answer is not the whole story.",
                 f"**Setup:** Introduce {character}, what matters to them, and the world in which the idea unfolds.",
                 "**Rising tension:** A setback complicates the goal. The easy solution fails, forcing a more thoughtful second attempt.",
                 "**Discovery:** A new clue or perspective changes how the central problem is understood.",
                 f"**Climax:** {character} makes a consequential choice, faces the biggest obstacle, and acts on what they have learned.",
                 f"**Resolution:** Show the outcome and a satisfying emotional change.{(' Lesson: ' + lesson) if lesson else ''}",
                 "**Originality note:** This is a structured draft based on your input, not a model-generated or fact-checked story. Add specific details and review it before publishing."]
    return "\n\n".join(parts)


def write_script(story: str, language: str, duration_minutes: int) -> str:
    story = _clean(story, 20000)
    if language == "Urdu":
        return (f"[ابتدائی ہُک]\nکیا آپ نے کبھی سوچا ہے کہ ایک چھوٹا سا فیصلہ پوری کہانی بدل سکتا ہے؟ آج کی کہانی میں ہم دیکھیں گے۔\n\n"
                f"[تعارف]\n{story}\n\n[مرکزی کہانی]\nاس خیال کو منظر بہ منظر آگے بڑھائیں۔ ہر موڑ پر کردار کے مقصد، رکاوٹ اور احساس کو واضح رکھیں۔\n\n"
                f"[عروج اور اختتام]\nجب سب سے مشکل لمحہ آئے، کردار کا فیصلہ دکھائیں اور اس کے نتیجے کو مکمل کریں۔\n\n[دعوتِ عمل]\nاگر یہ کہانی آپ کو پسند آئی تو ویڈیو کو پسند کریں، چینل سبسکرائب کریں، اور تبصرے میں بتائیں کہ آپ نے کیا سیکھا۔\n\n[پروڈکشن نوٹ: یہ قابلِ تدوین اسکرپٹ ٹیمپلیٹ ہے؛ دورانیہ تقریباً {duration_minutes} منٹ کے مطابق اپنی رفتار سے ایڈٹ کریں۔]")
    return (f"[OPENING HOOK — first 5–10 seconds]\nWhat if one small decision could change everything? Stay with us to find out.\n\n"
            f"[INTRODUCTION]\nWelcome back. Today, we're exploring a story about a goal, an unexpected obstacle, and the choice that changes the outcome.\n\n"
            f"[MAIN STORY — develop at a natural pace]\n{story}\n\n[EMOTIONAL BEAT]\nPause on what the character could lose. Let the audience understand why this moment matters before revealing the next step.\n\n"
            f"[CLIMAX AND RESOLUTION]\nBring the central challenge to its turning point, show the character's decision, and give the ending room to land.\n\n"
            f"[CALL TO ACTION]\nIf you enjoyed this story, like the video, subscribe for more, and share your takeaway in the comments.\n\n[EDITING NOTE: Template draft; adapt pacing and detail to approximately {duration_minutes} minutes and fact-check any factual claims.] ")


def split_into_scenes(script: str, scene_count: int, visual_style: str, aspect_ratio: str, language: str = "English") -> list[dict]:
    script = _clean(script, 50000)
    if not 3 <= scene_count <= 30:
        raise ValueError("Scene count must be between 3 and 30.")
    sentences = [x.strip() for x in re.split(r"(?<=[.!?؟])\s+|\n+", script) if x.strip()]
    if not sentences:
        sentences = [script]
    chunks = [[] for _ in range(scene_count)]
    for i, sentence in enumerate(sentences):
        chunks[min(i * scene_count // len(sentences), scene_count - 1)].append(sentence)
    duration = max(1, round(180 / scene_count))
    scenes = []
    for i, chunk in enumerate(chunks):
        narration = " ".join(chunk).strip() or "Visual transition; carry the story forward with a clear action."
        short = narration[:180] + ("…" if len(narration) > 180 else "")
        title = ["Opening hook", "Introduce the world", "The challenge", "First attempt", "A new clue", "Rising stakes", "Important choice", "Climax", "Resolution", "Closing" ][i] if i < 10 else f"Story beat {i+1}"
        scenes.append({"number": i+1, "title": title, "duration_seconds": duration, "visual_description": f"{visual_style} composition illustrating: {short}", "character_actions": "Show the character's intention and a readable reaction; keep design consistent.", "camera_angle": "Medium shot, moving to a close-up for emotional emphasis.", "camera_movement": "Slow, deliberate push-in; avoid abrupt movement.", "lighting": "Motivated soft lighting; preserve consistent palette across adjacent scenes.", "background": "Establish a clear location and retain key props between connected shots.", "narration": narration, "dialogue": "Add dialogue only where it advances character or story.", "image_prompt": f"{visual_style}, {aspect_ratio}; {short}; coherent composition, consistent character appearance, no logos or embedded text.", "video_prompt": f"Animate the action implied by: {short}. {visual_style}; {aspect_ratio}; natural movement, stable character design, deliberate camera motion, preserve continuity.", "sound_effects": "Add subtle, licensed or self-created ambience appropriate to the action; do not imply an audio asset is generated.", "continuity": "Keep character face, body proportions, outfit colors, location, lighting palette, and props consistent with adjacent scenes."})
    return scenes


def build_production_plan(idea, language, audience, duration_minutes, scene_count, visual_style, aspect_ratio):
    """Backwards-compatible entry point for the original starter app."""
    story = build_story(idea, "Adventure", language, audience, "Warm and hopeful", duration_minutes=duration_minutes)
    script = write_script(story, language, duration_minutes)
    scenes = split_into_scenes(script, scene_count, visual_style, aspect_ratio, language)
    return {"project": "AI Creator Studio — Production Plan", "created_at_utc": datetime.now(timezone.utc).isoformat(), "story_brief": {"idea": idea, "language": language, "target_audience": audience, "duration_minutes": duration_minutes, "scene_count": scene_count, "visual_style": visual_style, "aspect_ratio": aspect_ratio, "logline": idea, "structure": "Hook → Setup → Challenge → Discovery → Climax → Resolution"}, "character_reference": {"status": "Define and approve before media production", "template": "Name; age; appearance; fixed outfit/colors; personality; voice; reference image"}, "story": story, "script": script, "scenes": scenes, "checklist": ["Review originality and audience suitability", "Check narrative and visual continuity", "Use only authorized media assets", "Proofread narration and subtitles"], "limitations": ["No external generative AI providers are connected", "No media generation or video rendering is included"]}
