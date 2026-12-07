"""Rule-based story drafting, script writing, and scene planning.

When configured, story drafts can use a real OpenAI-compatible LLM via the
server-side adapter. Otherwise, a deterministic local fallback is used and
labeled honestly. Neither mode generates images, video, or audio.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

MAX_IDEA_LENGTH = 1200
LANGUAGES = {"English", "Urdu"}


def _clean(value: Any, label: str = "This field", limit: int = MAX_IDEA_LENGTH, required: bool = True) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if required and not text:
        raise ValueError(f"{label} is required.")
    if len(text) > limit:
        raise ValueError(f"{label} must be {limit} characters or fewer.")
    return text


def _language(language: str) -> str:
    if language not in LANGUAGES:
        raise ValueError("Language must be English or Urdu.")
    return language


def _story_title(idea: str, language: str) -> str:
    words = re.findall(r"[\w'-]+", idea, flags=re.UNICODE)
    title = " ".join(words[:7]).strip(" .!?،")
    if language == "Urdu":
        return f"{title} — ایک یادگار کہانی" if title else "ایک یادگار کہانی"
    return title.title() if title else "A Story to Remember"


def _generate_story_offline(idea: str, category: str = "Adventure", language: str = "English",
                            audience: str = "Kids and family", tone: str = "Warm and hopeful",
                            characters: str = "", moral: str = "", duration_minutes: int = 3,
                            character_appearance: str = "") -> dict[str, Any]:
    idea = _clean(idea, "Story premise", MAX_IDEA_LENGTH)
    language = _language(language)
    category, audience, tone = _clean(category, "Category", 80), _clean(audience, "Audience", 80), _clean(tone, "Tone", 80)
    if not isinstance(duration_minutes, int) or not 1 <= duration_minutes <= 30:
        raise ValueError("Duration must be between 1 and 30 minutes.")
    lead = _clean(characters, "Character name", 100, required=False) or ("the young hero" if language == "English" else "نوجوان ہیرو")
    appearance = _clean(character_appearance, "Character appearance", 500, required=False)
    lesson = _clean(moral, "Moral lesson", 300, required=False)
    if language == "Urdu":
        beats = [
            ("Opening hook", f"اس رات جب {idea}، ایک ایسی آواز سنائی دی جس کا کوئی جواب نہیں تھا۔ کیا {lead} ہمت کرکے راز کھول پائے گا/گی؟"),
            ("Introduction", f"{lead} ایک مہربان اور پُرجوش کردار ہے۔ {category} کی اس دنیا میں اس کی سب سے بڑی خواہش یہ ہے کہ وہ کسی کے کام آئے۔"),
            ("Main conflict", f"مگر ایک اچانک مشکل {lead} کے راستے میں آ کھڑی ہوئی: {idea}۔ وقت کم تھا اور آسان راستہ ناکام ہو چکا تھا۔"),
            ("Suspense", f"ہر قدم کے ساتھ راز گہرا ہوتا گیا۔ {lead} کو ایک ایسی نشانی ملی جس نے پہلے سے معلوم باتوں پر سوال اٹھا دیا۔"),
            ("Unexpected twist", f"تب {lead} کو معلوم ہوا کہ جسے وہ رکاوٹ سمجھ رہا/رہی تھا، وہ دراصل مدد کا منتظر تھا۔ اصل مسئلہ بالکل مختلف تھا۔"),
            ("Climax", f"سب سے نازک لمحے میں {lead} نے خوف کے بجائے سمجھ داری اور ہمدردی سے کام لیا۔ ایک چھوٹا سا فیصلہ سب کچھ بدل سکتا تھا۔"),
            ("Emotional ending", f"جب خاموشی چھٹی تو سب محفوظ تھے۔ {lead} نے جانا کہ بہادری صرف خطرے کا سامنا کرنا نہیں، بلکہ دوسروں کو سمجھنا بھی ہے۔"),
            ("Moral lesson", lesson or "سبق: ہمدردی، سچائی اور مل کر کام کرنا مشکل سے مشکل مسئلے کا راستہ دکھا سکتا ہے۔"),
        ]
    else:
        beats = [
            ("Opening hook", f"At the exact moment {idea[0].lower() + idea[1:] if len(idea) > 1 else idea}, {lead} heard a second sound coming from somewhere it could not possibly be. Would {lead} follow it?"),
            ("Introduction", f"Meet {lead}: curious, kind-hearted, and never very good at walking away from a mystery. In this {category.lower()} story, helping others matters more than being right."),
            ("Main conflict", f"Then the trouble arrived: {idea}. The clock was ticking, the obvious solution failed, and everyone expected {lead} to give up."),
            ("Suspense", f"A trail of small clues led {lead} somewhere unexpected. Just as the answer seemed clear, one detail did not fit. Someone was hiding the truth—but why?"),
            ("Unexpected twist", f"The frightening figure was not the cause of the trouble at all. It had been trying to help, and the real danger was the problem nobody had stopped to understand."),
            ("Climax", f"With no time for another plan, {lead} chose compassion over blame. One brave, thoughtful action gave everyone a chance to work together."),
            ("Emotional ending", f"When the danger passed, the silence felt different. {lead} had not just solved a mystery; {lead} had learned to listen before judging, and the others were no longer alone."),
            ("Moral lesson", lesson or "Moral: Kindness and careful listening can reveal a solution that fear and blame hide."),
        ]
    return {"title": _story_title(idea, language), "language": language, "category": category,
            "audience": audience, "tone": tone, "duration_minutes": duration_minutes, "premise": idea,
            "lead_character": lead, "character_appearance": appearance,
            "beats": [{"heading": heading, "text": text} for heading, text in beats],
            "story_text": "\n\n".join(f"## {heading}\n{text}" for heading, text in beats),
            "generation_note": "Offline template fallback; no LLM provider call was made."}


def generate_story(idea: str, category: str = "Adventure", language: str = "English",
                   audience: str = "Kids and family", tone: str = "Warm and hopeful",
                   characters: str = "", moral: str = "", duration_minutes: int = 3,
                   character_appearance: str = "") -> dict[str, Any]:
    """Use configured LLM; fall back locally with explicit provenance on failure."""
    offline = _generate_story_offline(idea, category, language, audience, tone, characters, moral, duration_minutes, character_appearance)
    from src.ai_provider import ProviderError, complete_chat, provider_status
    if not provider_status()["configured"]:
        return offline
    system = (
        "You are a professional children's story writer. Create a genuinely original, vivid, age-appropriate story, not a generic outline. "
        "Use the requested language throughout (Urdu in Urdu script). Include title and clearly labeled sections: Opening Hook, Introduction, Main Conflict, Suspense, Unexpected Twist, Climax, Emotional Ending, Moral Lesson. "
        "Give the hero a specific goal, agency, emotional change, fair clues, and a satisfying resolved ending. Avoid frightening or unsafe detail for children. Return only the story with markdown headings."
    )
    user = (f"Language: {language}\nCategory: {category}\nAudience: {audience}\nTone: {tone}\nTarget runtime: {duration_minutes} minutes\n"
            f"Premise: {idea}\nLead character: {characters or 'invent a memorable child-friendly character'}\n"
            f"Visual appearance reference: {character_appearance or 'create a distinctive consistent appearance'}\nMoral lesson: {moral or 'choose a meaningful lesson that follows naturally from the plot'}")
    try:
        story_text, model = complete_chat(system, user, max_tokens=min(4000, 1000 + duration_minutes * 180))
    except ProviderError as exc:
        offline["generation_note"] = f"Offline template fallback used because the configured LLM was unavailable ({exc}). This draft was not generated by AI."
        return offline
    headings = re.split(r"(?m)^#{1,3}\s+", story_text)
    beats = []
    for section in headings:
        section = section.strip()
        if not section:
            continue
        first, _, body = section.partition("\n")
        heading = re.sub(r"[*#]", "", first).strip().rstrip(":") or "Story"
        beats.append({"heading": heading, "text": body.strip() or first.strip()})
    title = beats[0]["heading"] if beats and len(beats[0]["heading"]) < 100 else offline["title"]
    return {**offline, "title": title, "story_text": story_text, "beats": beats or [{"heading": "Story", "text": story_text}],
            "generation_note": f"Generated by configured LLM provider (model: {model}). Review and edit before publishing."}


def build_story(idea: str, category: str, language: str, audience: str, tone: str,
                characters: str = "", moral: str = "", duration_minutes: int = 3) -> str:
    return generate_story(idea, category, language, audience, tone, characters, moral, duration_minutes)["story_text"]


def write_script(story: str | dict, language: str, duration_minutes: int,
                 characters: str = "", character_appearance: str = "") -> str:
    language = _language(language)
    if not isinstance(duration_minutes, int) or not 1 <= duration_minutes <= 30:
        raise ValueError("Duration must be between 1 and 30 minutes.")
    if isinstance(story, dict):
        beats = story.get("beats", [])
        lead = _clean(characters or story.get("lead_character", ""), "Character name", 100, required=False)
        title = story.get("title", "Story script")
    else:
        text = _clean(story, "Story", 20000)
        beats, lead, title = [{"heading": "Story", "text": text}], _clean(characters, "Character name", 100, required=False), "Story script"
    if not beats:
        raise ValueError("The story needs at least one story beat before a script can be written.")
    if language == "Urdu":
        lines = [f"عنوان: {title}", "", "[وائس اوور ہدایت: گرم، واضح اور بچوں کے لیے موزوں آواز؛ جذباتی وقفوں کا خیال رکھیں۔]", "",
                 "[نریٹر — پُراسرار، دھیمی آواز]", f"کیا ایک چھوٹا سا فیصلہ پوری کہانی بدل سکتا ہے؟ آج {lead or 'ہمارا ہیرو'} ایک ایسے راز کے پیچھے چل پڑا/پڑی جس کا جواب کسی کے پاس نہیں تھا۔", ""]
        for index, beat in enumerate(beats):
            lines.extend([f"[منظر {index + 1} — {beat.get('heading', 'کہانی')}]
[نریٹر — {'جوش اور تجسس' if index < 3 else 'دبے ہوئے سسپنس' if index < 5 else 'پُرامید اور جذباتی'} کے ساتھ]", beat.get("text", "")])
            if index in (2, 4): lines.extend(["[کردار — حیرت اور ہمدردی سے]", "ہم مل کر یہ مشکل حل کریں گے!"])
            lines.append("[وقفہ: 1 سیکنڈ؛ اگلے منظر میں نرم صوتی تبدیلی]")
        lines.extend(["[اختتامی نریٹر — پُرسکون اور گرم جوش]", "[پس منظر: ہلکی، پُرامید، مجاز موسیقی؛ آہستہ ختم کریں۔]", f"[مدت: تقریباً {duration_minutes} منٹ؛ رفتار کے مطابق ترمیم کریں۔]"])
    else:
        lines = [f"TITLE: {title}", "", "[VOICEOVER DIRECTION: Warm, clear, child-appropriate delivery. Leave room for reactions and emotion.]", "",
                 "[NARRATOR — intimate, curious; a short pause]", f"What if one small choice could change everything? {lead or 'Our young hero'} was about to discover that the biggest mystery was not the one everyone feared.", ""]
        for index, beat in enumerate(beats):
            emotion = "bright and curious" if index < 2 else "quiet, building suspense" if index < 5 else "hopeful and heartfelt"
            lines.extend([f"[SCENE {index + 1} — {beat.get('heading', 'STORY').upper()}]", f"[NARRATOR — {emotion}]", beat.get("text", "")])
            if index in (2, 4): lines.extend(["[CHARACTER — gentle, reassuring]", "You don't have to face this alone. Let's solve it together."])
            lines.append("[TRANSITION: Hold for one beat, then a soft dissolve; let the suspense breathe.]")
        lines.extend(["[NARRATOR — soft, warm landing]", "[SOUND: Gentle, licensed-or-original hopeful music; fade out under the final line.]", f"[TARGET RUNTIME: approximately {duration_minutes} minutes; adjust reading pace and pauses.]"])
    return "\n".join(lines).strip() + "\n"


def split_into_scenes(script: str, scene_count: int, visual_style: str, aspect_ratio: str,
                      language: str = "English", duration_minutes: int = 3,
                      character_name: str = "", character_appearance: str = "") -> list[dict]:
    script = _clean(script, "Script", 50000)
    language = _language(language)
    if not isinstance(scene_count, int) or not 3 <= scene_count <= 30:
        raise ValueError("Scene count must be between 3 and 30.")
    if not isinstance(duration_minutes, int) or not 1 <= duration_minutes <= 30:
        raise ValueError("Duration must be between 1 and 30 minutes.")
    visual_style, aspect_ratio = _clean(visual_style, "Visual style", 100), _clean(aspect_ratio, "Aspect ratio", 30)
    character_name = _clean(character_name, "Character name", 100, required=False) or ("the young hero" if language == "English" else "نوجوان ہیرو")
    appearance = _clean(character_appearance, "Character appearance", 500, required=False) or "Use one approved character reference; keep face, proportions, outfit, and colors unchanged."
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", script) if part.strip()]
    chunks = [[] for _ in range(scene_count)]
    for index, paragraph in enumerate(paragraphs): chunks[min(index * scene_count // max(1, len(paragraphs)), scene_count - 1)].append(paragraph)
    duration = max(1, round(duration_minutes * 60 / scene_count))
    labels_en = ["Opening hook", "Meet the hero", "The challenge", "First clue", "Rising suspense", "The twist", "The brave choice", "Climax", "Emotional resolution", "Moral"]
    labels_ur = ["دلچسپ آغاز", "ہیرو سے ملاقات", "مسئلہ", "پہلا سراغ", "بڑھتا سسپنس", "حیران کن موڑ", "بہادر فیصلہ", "عروج", "جذباتی اختتام", "سبق"]
    scenes = []
    for i, chunk in enumerate(chunks):
        narration = "\n".join(chunk).strip() or ("Visual transition; continue the story without adding new plot facts." if language == "English" else "منظر کی تبدیلی؛ کہانی میں نئی غیر مصدقہ تفصیل شامل نہ کریں۔")
        short = narration[:220] + ("…" if len(narration) > 220 else "")
        title = (labels_ur if language == "Urdu" else labels_en)[i] if i < 10 else (f"منظر {i + 1}" if language == "Urdu" else f"Story beat {i + 1}")
        scenes.append({"number": i + 1, "title": title, "duration_seconds": duration,
            "visual_description": f"{visual_style} composition illustrating: {short}",
            "character_actions": f"Show {character_name} reacting to the story beat with readable, age-appropriate gestures; preserve intent and emotion.",
            "camera_angle": "Establishing wide shot, then eye-level medium shot; use a close-up for the emotional reveal.",
            "camera_movement": "Slow push-in during suspense, gentle pan to reveal the clue, then a steady hold on the reaction.",
            "lighting": "Soft cinematic key light, gentle fill, and a consistent warm palette; shift cooler only for suspense beats.",
            "background": "Whimsical, uncluttered storybook environment; preserve location landmarks and prop placement across connected scenes.",
            "narration": narration, "dialogue": "Use the character dialogue from the script; leave a clean pause for the voice performance.",
            "image_prompt": f"{visual_style}, polished cinematic 3D cartoon, {aspect_ratio}. {short} Character: {character_name}; appearance reference: {appearance}. Expressive child-friendly faces, coherent composition, consistent design, no lettering, no logos.",
            "video_prompt": f"Animate this scene: {short} {character_name} moves naturally and expresses the emotion through face and body language. {visual_style}, {aspect_ratio}; slow camera push/pan, clear staging, gentle dissolve from previous scene, maintain the exact character appearance reference: {appearance}.",
            "transition": "Gentle dissolve; use a brief hold before the next reveal.",
            "sound_effects": "Optional soft ambience and original/licensed effects; no sound asset is generated by this planner.",
            "continuity": f"Keep {character_name}'s face, age, body proportions, outfit, colors, and accessories consistent with this character reference: {appearance}"})
    return scenes


def build_production_plan(idea, language, audience, duration_minutes, scene_count, visual_style, aspect_ratio):
    story_data = generate_story(idea, "Adventure", language, audience, "Warm and hopeful", duration_minutes=duration_minutes)
    script = write_script(story_data, language, duration_minutes)
    scenes = split_into_scenes(script, scene_count, visual_style, aspect_ratio, language, duration_minutes, story_data["lead_character"])
    return {"project": "AI Creator Studio — Production Plan", "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "story_brief": {"idea": idea, "language": language, "target_audience": audience, "duration_minutes": duration_minutes, "scene_count": scene_count, "visual_style": visual_style, "aspect_ratio": aspect_ratio, "logline": idea, "structure": "Hook → Setup → Challenge → Discovery → Climax → Resolution"},
            "character_reference": {"status": "Define and approve before media production", "template": "Name; age; appearance; fixed outfit/colors; personality; voice; reference image"},
            "story": story_data["story_text"], "story_data": story_data, "script": script, "scenes": scenes,
            "checklist": ["Review originality and audience suitability", "Check narrative and visual continuity", "Use only authorized media assets", "Proofread narration and subtitles"],
            "limitations": ["No external generative AI providers are connected for image, video, or audio", "No media generation or video rendering is included"]}
