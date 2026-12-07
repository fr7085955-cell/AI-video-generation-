"""AI Creator Studio — Streamlit application entry point."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import streamlit as st

from src.project_store import load_projects, save_project
from src.research import research_topics, research_keywords
from src.story_engine import build_story, write_script, split_into_scenes

st.set_page_config(page_title="AI Creator Studio", page_icon="🎬", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
:root { --ink:#172033; --muted:#667085; --accent:#6757e8; }
.block-container { padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1200px; }
[data-testid="stSidebar"] { border-right: 1px solid rgba(120,120,140,.18); }
.stButton > button[kind="primary"] { border-radius: 12px; font-weight: 650; }
.stDownloadButton > button { border-radius: 10px; }
.stMetric { border:1px solid rgba(120,120,140,.2); padding:14px; border-radius:14px; }
.hero { padding:1.4rem 1.5rem; border-radius:18px; background:linear-gradient(120deg,#f1efff,#edf7ff); margin-bottom:1.2rem; }
.small-note { color:#667085; font-size:.9rem; }
@media (max-width: 640px) { .block-container { padding-left:1rem; padding-right:1rem; } }
</style>
""", unsafe_allow_html=True)

PAGES = ["Dashboard", "Research", "Story studio", "Scenes & export", "Projects"]
if "project" not in st.session_state:
    st.session_state.project = {"id": None, "name": "Untitled project", "created_at": None, "updated_at": None, "niche": "", "idea": "", "story": "", "script": "", "scenes": [], "research": {}, "settings": {}}
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

with st.sidebar:
    st.markdown("## 🎬 AI Creator Studio")
    st.caption("Your practical video-production workspace")
    page = st.radio("Workspace", PAGES, key="page", label_visibility="collapsed")
    st.divider()
    stages = [("Research", bool(st.session_state.project.get("research"))), ("Story", bool(st.session_state.project.get("story"))), ("Script", bool(st.session_state.project.get("script"))), ("Scenes", bool(st.session_state.project.get("scenes")))]
    st.markdown("**Workflow progress**")
    done = sum(ok for _, ok in stages)
    st.progress(done / len(stages), text=f"{done} of {len(stages)} steps complete")
    for label, ok in stages:
        st.write(("✅ " if ok else "○ ") + label)
    st.divider()
    st.caption("Live trend data is only shown when YouTube Data API credentials are configured. Other outputs are clearly labeled as planning suggestions.")

project = st.session_state.project

def touch_project() -> None:
    project["updated_at"] = datetime.now(timezone.utc).isoformat()
    if not project.get("created_at"):
        project["created_at"] = project["updated_at"]
    st.session_state.project = project

def project_download() -> None:
    touch_project()
    st.download_button("Download project JSON", json.dumps(project, ensure_ascii=False, indent=2), "creator-studio-project.json", "application/json", use_container_width=True)

if page == "Dashboard":
    st.markdown('<div class="hero"><h1>Make your next video happen.</h1><p>Research an idea, develop an original story, write a script, and turn it into a scene plan — all in one mobile-friendly workspace.</p></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("Current project", project.get("name") or "Untitled")
    c2.metric("Scenes planned", len(project.get("scenes", [])))
    c3.metric("Workflow", f"{done}/4 steps")
    st.subheader("Continue creating")
    a, b = st.columns(2)
    with a:
        if st.button("🔎 Research a topic", type="primary", use_container_width=True): st.session_state.page = "Research"; st.rerun()
    with b:
        if st.button("✍️ Open story studio", use_container_width=True): st.session_state.page = "Story studio"; st.rerun()
    st.info("This release provides real YouTube chart results only when an API key is configured. Story and keyword outputs are transparent, locally generated planning aids — not claims of live analytics or a connected generative AI model.")
    st.subheader("Your workflow")
    st.write("1. Research a niche and collect candidate topics.  2. Create an original story brief.  3. Turn it into a narration script.  4. Generate and edit a scene-by-scene production plan.")
    project_download()

elif page == "Research":
    st.title("Topic & keyword research")
    st.caption("Live topics use the official YouTube Data API when configured. Without it, you can still brainstorm; no live trends or search-volume figures are fabricated.")
    with st.form("research_form"):
        niche = st.text_input("YouTube niche", value=project.get("niche", ""), placeholder="e.g. beginner home gardening")
        audience = st.text_input("Target audience", value=project.get("settings", {}).get("audience", ""), placeholder="e.g. apartment beginners")
        region = st.selectbox("YouTube region", ["US", "GB", "PK", "IN", "CA", "AU"], index=0)
        submitted = st.form_submit_button("Research topics and keywords", type="primary", use_container_width=True)
    if submitted:
        if not niche.strip(): st.error("Enter a niche to start research.")
        else:
            with st.spinner("Checking available data and preparing suggestions…"):
                research = research_topics(niche.strip(), region)
                keywords = research_keywords(niche.strip(), audience.strip())
            project["niche"] = niche.strip()
            project["settings"]["audience"] = audience.strip()
            project["research"] = {"topics": research, "keywords": keywords, "region": region}
            project["updated_at"] = datetime.now(timezone.utc).isoformat()
            st.session_state.project = project
    result = project.get("research") or {}
    if result:
        topics = result.get("topics", {})
        if topics.get("source") == "youtube_data_api":
            st.success("Live chart results retrieved from YouTube Data API. Popularity is based on the returned chart ordering, not a forecast.")
            for item in topics.get("items", []):
                st.markdown(f"**{item['title']}**  ·  {item['channel']}  ·  [{item['url']}]({item['url']})")
                st.caption(item.get("description", ""))
        else:
            st.warning(topics.get("message", "Live trend data is unavailable. These are brainstorming prompts, not trend findings."))
            for idea in topics.get("ideas", []): st.markdown(f"- {idea}")
        st.subheader("Keyword ideas")
        st.caption("These phrases are generated from your niche and audience. Search volume, ranking difficulty, and competition are not available without a connected analytics provider.")
        kw = result.get("keywords", {})
        for group in ("primary", "secondary", "long_tail", "related", "tags"):
            vals = kw.get(group, [])
            if vals: st.markdown(f"**{group.replace('_',' ').title()}:** " + " · ".join(vals))
        st.markdown("**Search intent:** " + kw.get("intent", "Not assessed"))
        st.markdown("**Opportunity prompts:** " + " · ".join(kw.get("opportunities", [])))
        project_download()

elif page == "Story studio":
    st.title("Story & script studio")
    st.caption("Creates a structured, locally generated draft from your inputs. It does not call an AI model; edit and fact-check before publishing.")
    settings = project.get("settings", {})
    with st.form("story_form"):
        idea = st.text_area("Video idea or premise", value=project.get("idea", ""), placeholder="A curious young inventor finds a mysterious seed…", height=90)
        cols = st.columns(2)
        with cols[0]:
            category = st.selectbox("Story category", ["Adventure", "Mystery", "Fantasy", "Family", "Children's moral story", "Educational", "Emotional drama", "Short-form explainer"], index=0)
            language = st.selectbox("Language", ["English", "Urdu"], index=0 if settings.get("language", "English") == "English" else 1)
            audience = st.selectbox("Audience", ["General audience", "Kids and family", "Teens", "Adults"], index=0)
        with cols[1]:
            tone = st.selectbox("Tone", ["Warm and hopeful", "Suspenseful", "Funny", "Inspiring", "Calm and educational"])
            duration = st.slider("Target duration (minutes)", 1, 30, int(settings.get("duration", 3)))
            character = st.text_input("Main character(s)", placeholder="e.g. Mira, a young inventor")
        moral = st.text_input("Moral or key takeaway (optional)", placeholder="e.g. patience helps us solve difficult problems")
        generate = st.form_submit_button("Generate story and script", type="primary", use_container_width=True)
    if generate:
        if len(idea.strip()) < 8: st.error("Please provide a premise of at least 8 characters.")
        else:
            story = build_story(idea.strip(), category, language, audience, tone, character.strip(), moral.strip(), duration)
            script = write_script(story, language, duration)
            project.update({"idea": idea.strip(), "story": story, "script": script, "settings": {"category": category, "language": language, "audience": audience, "tone": tone, "duration": duration, "character": character.strip(), "moral": moral.strip()}})
            project["name"] = (idea.strip()[:55] + ("…" if len(idea.strip()) > 55 else ""))
            touch_project()
            st.session_state.project = project
    if project.get("story"):
        st.subheader("Story draft")
        st.markdown(project["story"])
        st.subheader("Narration script")
        st.text_area("Editable script", value=project["script"], height=300, key="editable_script")
        if st.button("Save script edits", use_container_width=True):
            project["script"] = st.session_state.editable_script
            touch_project(); st.session_state.project = project; st.success("Script edits saved to the current project.")
        st.download_button("Download script (.txt)", project["script"], "video-script.txt", "text/plain")
        project_download()

elif page == "Scenes & export":
    st.title("Scenes & production plan")
    st.caption("Generate editable production notes from the current script. Visual prompts are text only; image and video generation providers are not connected in this release.")
    if not project.get("script"):
        st.info("Create a story and script in Story studio first.")
    else:
        count = st.slider("Number of scenes", 3, 30, min(10, max(3, len(project.get("scenes", [])) or 8)))
        style = st.selectbox("Visual style", ["Cinematic 3D cartoon", "2D animation", "Realistic cinematic", "Storybook illustration"])
        aspect = st.selectbox("Aspect ratio", ["16:9 YouTube", "9:16 Shorts", "1:1 Square"])
        if st.button("Create scene plan", type="primary", use_container_width=True):
            project["scenes"] = split_into_scenes(project["script"], count, style, aspect, project.get("settings", {}).get("language", "English"))
            project["settings"]["visual_style"] = style; project["settings"]["aspect_ratio"] = aspect
            touch_project(); st.session_state.project = project
        if project.get("scenes"):
            for idx, scene in enumerate(project["scenes"]):
                with st.expander(f"Scene {scene['number']}: {scene['title']} · {scene['duration_seconds']} sec", expanded=False):
                    for key in ("visual_description", "character_actions", "camera_angle", "camera_movement", "lighting", "background", "narration", "dialogue", "image_prompt", "video_prompt", "sound_effects", "continuity"):
                        scene[key] = st.text_area(key.replace("_", " ").title(), value=scene.get(key, ""), key=f"scene_{idx}_{key}", height=75 if key in ("image_prompt", "video_prompt", "continuity") else 50)
            if st.button("Save scene edits", type="primary", use_container_width=True):
                touch_project(); st.session_state.project = project; st.success("Scene edits saved to this project.")
            st.download_button("Download scene plan (.md)", "\n\n".join("## Scene %s: %s\n\n%s" % (s["number"], s["title"], "\n".join(f"- **{k.replace('_',' ').title()}:** {v}" for k,v in s.items() if k not in ("number","title","duration_seconds"))) for s in project["scenes"]), "scene-plan.md", "text/markdown")
            project_download()
            st.info("MP4 rendering and image/video generation are not included yet. No media-generation action is shown as complete without a configured provider.")

elif page == "Projects":
    st.title("Projects & saved work")
    st.write("Projects are stored in the app's local data directory when the host permits persistent storage. On ephemeral hosting, download the JSON backup and import it after returning.")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Save current project", type="primary", use_container_width=True):
            try:
                saved_id = save_project(project)
                project["id"] = saved_id; st.session_state.project = project
                st.success("Project saved on this host.")
            except OSError as exc: st.error(f"Could not save project locally: {exc}")
    with c2: project_download()
    upload = st.file_uploader("Restore a project JSON backup", type=["json"])
    if upload:
        try:
            restored = json.loads(upload.getvalue().decode("utf-8"))
            if not isinstance(restored, dict) or not isinstance(restored.get("scenes", []), list): raise ValueError("File does not look like a Creator Studio project.")
            st.session_state.project = restored; st.success("Project restored in this session."); st.rerun()
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc: st.error(f"Could not restore project: {exc}")
    saved = load_projects()
    if saved:
        st.subheader("Saved on this host")
        for item in saved:
            col1, col2 = st.columns([4,1])
            col1.write(f"**{item.get('name','Untitled')}** · updated {item.get('updated_at','unknown')}")
            if col2.button("Open", key=f"open_{item['id']}"):
                st.session_state.project = item; st.success("Project opened."); st.rerun()
    else: st.caption("No saved projects found yet.")
