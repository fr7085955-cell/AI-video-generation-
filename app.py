"""AI Creator Studio — mobile-friendly production planning workspace."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import streamlit as st

from src.exporter import project_to_json, project_to_text
from src.project_store import load_projects, save_project
from src.research import research_topics, research_keywords
from src.story_engine import generate_story, write_script, split_into_scenes

st.set_page_config(page_title="AI Creator Studio", page_icon="🎬", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
.block-container { padding: 1.25rem 1.25rem 3rem; max-width: 1240px; }
[data-testid="stSidebar"] { border-right: 1px solid rgba(120,120,140,.18); }
.hero { padding: 1.4rem; border-radius: 18px; background: linear-gradient(120deg,#17152b,#29234a); color:white; margin-bottom:1rem; }
.hero p { color:#dedaf8; margin-bottom:0; }
.stButton > button, .stDownloadButton > button { border-radius: 11px; min-height: 2.7rem; }
.stMetric { border:1px solid rgba(120,120,140,.2); padding:12px; border-radius:14px; }
section[data-testid="stSidebar"] .stRadio label { padding: .15rem 0; }
@media (max-width: 640px) { .block-container { padding-left:.8rem; padding-right:.8rem; } h1 { font-size:1.75rem !important; } }
</style>
""", unsafe_allow_html=True)

PAGES = ["Dashboard", "Research", "Story studio", "Character bible", "Scenes & export", "Projects", "Settings"]
DEFAULT_PROJECT = {"id": None, "name": "Untitled project", "created_at": None, "updated_at": None,
                   "status": "Draft", "niche": "Kids Moral Stories", "idea": "", "story": "", "story_data": {},
                   "script": "", "scenes": [], "characters": [], "research": {}, "settings": {"language": "English", "audience": "Kids and family", "duration": 3}}
if "project" not in st.session_state:
    st.session_state.project = dict(DEFAULT_PROJECT)
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"
if "theme" not in st.session_state:
    st.session_state.theme = "Dark"

project = st.session_state.project


def touch_project() -> None:
    now = datetime.now(timezone.utc).isoformat()
    project["updated_at"] = now
    project.setdefault("created_at", now)
    st.session_state.project = project


def safe_generate(action, *args, **kwargs):
    try:
        return action(*args, **kwargs)
    except (ValueError, TypeError) as exc:
        st.error(f"Please review your inputs: {exc}")
    except Exception as exc:  # defensive UI boundary; details remain server-side
        st.error(f"This step could not be completed ({type(exc).__name__}). Your existing project is unchanged.")
    return None


def downloads(prefix: str = "creator-studio") -> None:
    left, right = st.columns(2)
    with left:
        st.download_button("Download complete package (.txt)", project_to_text(project), f"{prefix}-production.txt", "text/plain", use_container_width=True)
    with right:
        st.download_button("Download complete package (.json)", project_to_json(project), f"{prefix}-production.json", "application/json", use_container_width=True)


def workflow_count(p: dict) -> int:
    return sum(bool(p.get(key)) for key in ("research", "story", "script", "scenes"))


with st.sidebar:
    st.markdown("## 🎬 AI Creator Studio")
    st.caption("Moral Stories Kids · production workspace")
    st.radio("Workspace", PAGES, key="page", label_visibility="collapsed")
    st.divider()
    done = workflow_count(project)
    st.markdown("**Current workflow**")
    st.progress(done / 4, text=f"{done} / 4 production steps")
    for label, key in [("Research", "research"), ("Story", "story"), ("Script", "script"), ("Scenes", "scenes")]:
        st.write(("✅ " if project.get(key) else "○ ") + label)
    st.divider()
    st.caption("Text planning tools run locally. Image, video, and voice generation require providers not connected in this release.")

page = st.session_state.page
if page == "Dashboard":
    saved_projects = load_projects()
    all_projects = saved_projects + ([project] if project.get("idea") and project.get("id") not in {p.get("id") for p in saved_projects} else [])
    total = len(all_projects)
    complete = sum(p.get("status") == "Completed" for p in all_projects)
    drafts = sum(p.get("status", "Draft") == "Draft" for p in all_projects)
    st.markdown('<div class="hero"><h1>Stories that stay with them.</h1><p>Plan, write, and prepare your next Urdu or English kids story video — one clear step at a time.</p></div>', unsafe_allow_html=True)
    metrics = st.columns(3)
    metrics[0].metric("Total projects", total)
    metrics[1].metric("Completed videos", complete)
    metrics[2].metric("Draft projects", drafts)
    st.subheader("Continue production")
    st.progress(done / 4, text=f"{done} of 4 steps complete for {project.get('name', 'Current project')}")
    quick = st.columns(3)
    for col, label, destination in [(quick[0], "🔎 Research topic", "Research"), (quick[1], "✍️ Write a story", "Story studio"), (quick[2], "🎭 Character bible", "Character bible")]:
        if col.button(label, use_container_width=True):
            st.session_state.page = destination
            st.rerun()
    st.subheader("AI tools & workflow")
    st.caption("Available tools are local, editable planning utilities—not connected generative AI services.")
    tool_cols = st.columns(3)
    tool_cols[0].markdown("**📚 Story & script**\n\nStructured story beats, dialogue cues, and voiceover direction.")
    tool_cols[1].markdown("**🎞️ Scene planner**\n\nPer-scene visual, camera, lighting, and prompt notes.")
    tool_cols[2].markdown("**🔍 Research**\n\nOptional official YouTube chart results; no fabricated metrics.")
    st.subheader("Recent projects & production history")
    recent = sorted(all_projects, key=lambda p: p.get("updated_at") or "", reverse=True)[:5]
    if recent:
        for p in recent:
            st.write(f"**{p.get('name', 'Untitled')}** · {p.get('status', 'Draft')} · {len(p.get('scenes', []))} scenes · {p.get('updated_at') or 'not saved yet'}")
    else:
        st.info("Your project history will appear here. Start with a story brief or save a project.")
    st.info("Live trend, keyword volume, and difficulty claims are not made unless a connected source actually supplies those fields.")
    downloads()

elif page == "Research":
    st.title("YouTube research")
    st.caption("Research helpers for Moral Stories Kids. Search volume and keyword difficulty are shown only when a reliable provider is connected; none is currently integrated.")
    settings = project.get("settings", {})
    with st.form("research_form"):
        niche = st.text_input("Niche", value=project.get("niche", "Kids Moral Stories"), max_chars=120)
        audience = st.text_input("Audience", value=settings.get("audience", "Kids and family"), max_chars=120)
        language = st.selectbox("Language", ["English", "Urdu"], index=0 if settings.get("language") == "English" else 1)
        category = st.selectbox("Video category", ["Kids moral story", "Bedtime story", "Fantasy adventure", "Emotional story", "3D cartoon", "Educational"])
        region = st.selectbox("YouTube region", ["PK", "US", "GB", "IN", "CA", "AU"])
        submitted = st.form_submit_button("Research ideas", type="primary", use_container_width=True)
    if submitted:
        if not niche.strip():
            st.error("Enter a niche to research.")
        else:
            try:
                topics = research_topics(niche.strip(), region)
                keywords = research_keywords(niche.strip(), audience.strip())
                project.update({"niche": niche.strip(), "research": {"topics": topics, "keywords": keywords, "region": region, "language": language, "category": category}, "settings": {**settings, "audience": audience.strip(), "language": language}})
                touch_project()
            except Exception as exc:
                st.error(f"Research could not be completed ({type(exc).__name__}). Your previous research has been kept.")
    result = project.get("research", {})
    if result:
        topics = result.get("topics", {})
        if topics.get("source") == "youtube_data_api":
            st.success("Live popular-chart response from YouTube Data API. This is a chart snapshot, not predictive trend analysis.")
            for item in topics.get("items", []):
                st.markdown(f"**{item.get('title', 'Untitled')}** · {item.get('channel', 'Unknown')} · [{item.get('url', '')}]({item.get('url', '')})")
        else:
            st.warning(topics.get("message", "No live chart data available; the following are brainstorming prompts, not trend findings."))
            for item in topics.get("ideas", []): st.markdown(f"- {item}")
        kw = result.get("keywords", {})
        st.subheader("Keyword and audience-interest ideas")
        st.caption(kw.get("metrics_note", "Phrase suggestions are heuristic, not measured audience demand."))
        for group in ("primary", "secondary", "long_tail", "related", "tags"):
            values = kw.get(group, [])
            if values: st.markdown(f"**{group.replace('_', ' ').title()}:** " + " · ".join(values))
        st.markdown(f"**Search intent (heuristic):** {kw.get('intent', 'Unavailable')}")
        st.markdown("**Difficulty:** Unavailable — no reliable keyword metrics provider connected.")
        st.markdown("**Search volume:** Unavailable — no reliable keyword metrics provider connected.")
        st.markdown("**Competitor research:** Add a channel/video research provider before presenting rankings or performance claims.")
        downloads()

elif page == "Story studio":
    st.title("Story & script studio")
    st.caption("A local, structured drafting tool. It is not an LLM; personalize, review, and edit drafts before publishing.")
    settings = project.get("settings", {})
    character = (project.get("characters") or [{}])[0]
    with st.form("story_form"):
        idea = st.text_area("Story premise", value=project.get("idea", ""), max_chars=1200, placeholder="A shy fox discovers a lantern that glows whenever someone tells the truth.")
        a, b = st.columns(2)
        with a:
            category = st.selectbox("Category", ["Kids Moral Stories", "Urdu Stories", "Bedtime Stories", "Fantasy Adventure", "Emotional Stories", "Mystery", "3D Cartoon Adventure"])
            language = st.selectbox("Language", ["English", "Urdu"], index=0 if settings.get("language", "English") == "English" else 1)
            audience = st.selectbox("Audience", ["Kids and family", "Early readers", "General audience"])
        with b:
            tone = st.selectbox("Tone", ["Warm and hopeful", "Suspenseful and gentle", "Funny", "Emotional", "Dreamy bedtime"])
            duration = st.slider("Target duration (minutes)", 1, 30, int(settings.get("duration", 3)))
            moral = st.text_input("Moral lesson", max_chars=300, placeholder="Kindness begins when we listen")
        lead = st.text_input("Lead character", value=character.get("name", ""), max_chars=100, placeholder="Mina the fox")
        generate = st.form_submit_button("Draft story & narration script", type="primary", use_container_width=True)
    if generate:
        if len(idea.strip()) < 8:
            st.error("Please enter a story premise with at least 8 characters.")
        else:
            generated = safe_generate(generate_story, idea.strip(), category, language, audience, tone, lead,
                                      moral, duration, character.get("appearance", ""))
            if generated:
                script = safe_generate(write_script, generated, language, duration, lead, character.get("appearance", ""))
                if script:
                    project.update({"idea": idea.strip(), "story_data": generated, "story": generated["story_text"], "script": script,
                                    "name": generated["title"], "status": "Draft",
                                    "settings": {**settings, "category": category, "language": language, "audience": audience, "tone": tone, "duration": duration}})
                    touch_project()
    if project.get("story"):
        story_data = project.get("story_data", {})
        st.subheader(story_data.get("title", "Story draft"))
        if story_data.get("generation_note"): st.caption(story_data["generation_note"])
        st.markdown(project["story"])
        st.subheader("Editable narration and dialogue script")
        st.text_area("Script draft", value=project["script"], height=400, key="editable_script")
        if st.button("Save script edits", use_container_width=True):
            project["script"] = st.session_state.get("editable_script", project["script"])
            touch_project()
            st.success("Script edits saved to the current project.")
        st.download_button("Download script (.txt)", project["script"], "youtube-voiceover-script.txt", "text/plain")
        downloads()

elif page == "Character bible":
    st.title("Character design bible")
    st.caption("Create stable, reusable character references for scene prompts. These descriptions do not generate character images.")
    characters = project.setdefault("characters", [])
    choices = [c.get("name", "Unnamed character") for c in characters]
    selected = st.selectbox("Character to edit", ["New character"] + choices)
    current = next((c for c in characters if c.get("name") == selected), {}) if selected != "New character" else {}
    with st.form("character_form"):
        name = st.text_input("Character name", value=current.get("name", ""), max_chars=100)
        age = st.text_input("Age / age range", value=current.get("age", ""), max_chars=50, placeholder="e.g. 9 years old")
        appearance = st.text_area("Appearance", value=current.get("appearance", ""), max_chars=500, placeholder="Fur/skin, face, hair, eye color, height, distinctive features")
        outfit = st.text_input("Signature outfit and colors", value=current.get("outfit", ""), max_chars=250)
        personality = st.text_input("Personality and expression", value=current.get("personality", ""), max_chars=250)
        voice = st.text_input("Dialogue / voice direction", value=current.get("voice", ""), max_chars=250)
        save = st.form_submit_button("Save character reference", type="primary", use_container_width=True)
    if save:
        if not name.strip():
            st.error("Character name is required.")
        elif not appearance.strip():
            st.error("Add an appearance description to support visual continuity.")
        else:
            reference = {"name": name.strip(), "age": age.strip(), "appearance": appearance.strip(), "outfit": outfit.strip(), "personality": personality.strip(), "voice": voice.strip()}
            project["characters"] = [c for c in characters if c.get("name") != name.strip()] + [reference]
            touch_project()
            st.success("Character reference saved to the project.")
    if characters:
        st.subheader("Saved character references")
        for c in characters:
            with st.expander(f"{c.get('name')} · {c.get('age', 'age not specified')}"):
                st.write(c.get("appearance", ""))
                st.write(f"**Outfit:** {c.get('outfit', 'Not specified')}")
                st.write(f"**Personality:** {c.get('personality', 'Not specified')}")
                st.write(f"**Voice direction:** {c.get('voice', 'Not specified')}")

elif page == "Scenes & export":
    st.title("Scene-by-scene production")
    st.caption("Scene details and image/video prompts are text planning assets only; no image, video, or audio is generated here.")
    if not project.get("script"):
        st.info("Draft a story and script first.")
    else:
        settings = project.get("settings", {})
        first_character = (project.get("characters") or [{}])[0]
        with st.form("scene_form"):
            count = st.slider("Number of scenes", 3, 30, min(10, max(3, len(project.get("scenes", [])) or 8)))
            style = st.selectbox("Visual style", ["Cinematic 3D cartoon", "2D animation", "Storybook illustration", "Realistic cinematic"])
            aspect = st.selectbox("Aspect ratio", ["16:9 YouTube", "9:16 Shorts", "1:1 Square"])
            make_scenes = st.form_submit_button("Generate scene breakdown", type="primary", use_container_width=True)
        if make_scenes:
            scenes = safe_generate(split_into_scenes, project["script"], count, style, aspect,
                                   settings.get("language", "English"), settings.get("duration", 3),
                                   first_character.get("name", ""), first_character.get("appearance", ""))
            if scenes:
                project["scenes"] = scenes
                project["settings"].update({"visual_style": style, "aspect_ratio": aspect})
                touch_project()
        for index, scene in enumerate(project.get("scenes", [])):
            with st.expander(f"Scene {scene.get('number')}: {scene.get('title')} · {scene.get('duration_seconds')} sec"):
                for key in ("visual_description", "character_actions", "camera_angle", "camera_movement", "lighting", "background", "narration", "dialogue", "transition", "image_prompt", "video_prompt", "sound_effects", "continuity"):
                    scene[key] = st.text_area(key.replace("_", " ").title(), value=scene.get(key, ""), key=f"scene_{index}_{key}", height=100 if key in ("image_prompt", "video_prompt", "narration", "continuity") else 65)
        if project.get("scenes"):
            if st.button("Save scene edits", type="primary", use_container_width=True):
                touch_project()
                st.success("Scene edits saved.")
            if st.button("Mark video complete", use_container_width=True):
                project["status"] = "Completed"
                touch_project()
                st.success("Project marked complete. This records workflow status; it does not render or upload a video.")
            downloads()
            st.info("Video rendering, image generation, voice synthesis, and YouTube upload are not connected.")

elif page == "Projects":
    st.title("Projects & production history")
    st.write("Save a project locally where the host supports persistence, or download JSON to back it up. Hosted filesystems may be temporary.")
    left, right = st.columns(2)
    with left:
        if st.button("Save current project", type="primary", use_container_width=True):
            try:
                project["id"] = save_project(project)
                touch_project()
                st.success("Project saved on this host.")
            except (OSError, ValueError, TypeError) as exc:
                st.error(f"Could not save project: {exc}")
    with right:
        st.download_button("Download project backup (.json)", project_to_json(project), "creator-studio-project.json", "application/json", use_container_width=True)
    upload = st.file_uploader("Restore project backup", type=["json"])
    if upload:
        try:
            data = json.loads(upload.getvalue().decode("utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("scenes", []), list) or not isinstance(data.get("characters", []), list):
                raise ValueError("The file does not match the Creator Studio project format.")
            st.session_state.project = {**DEFAULT_PROJECT, **data}
            st.success("Project restored in this session.")
            st.rerun()
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            st.error(f"Could not restore project: {exc}")
    saved = load_projects()
    if saved:
        st.subheader("Saved projects")
        for saved_project in saved:
            col, button = st.columns([4, 1])
            col.write(f"**{saved_project.get('name', 'Untitled')}** · {saved_project.get('status', 'Draft')} · updated {saved_project.get('updated_at', 'unknown')}")
            if button.button("Open", key=f"open_{saved_project.get('id')}"):
                st.session_state.project = {**DEFAULT_PROJECT, **saved_project}
                st.rerun()
    else:
        st.caption("No saved projects found yet.")

elif page == "Settings":
    st.title("Studio settings")
    st.caption("Settings are lightweight and do not require paid API credentials.")
    theme = st.radio("Interface preference", ["Dark", "Light"], horizontal=True, key="theme")
    st.text_input("YouTube channel", value="Moral Stories Kids", disabled=True)
    st.text_input("Primary niche", value=project.get("niche", "Kids Moral Stories"), key="niche_setting")
    if st.button("Save studio settings", type="primary"):
        project["niche"] = st.session_state.niche_setting
        project.setdefault("settings", {})["theme"] = theme
        touch_project()
        st.success("Settings saved.")
    st.markdown("**Provider connections**")
    st.info("No LLM, image, video, TTS, analytics, or competitor-ranking provider is connected. YouTube chart data is optional and available only if YOUTUBE_DATA_API_KEY is configured.")
    st.markdown("**Data & privacy**")
    st.write("Projects are stored as local JSON on the configured host. Use project exports for backups and avoid including sensitive personal information.")
    downloads()
