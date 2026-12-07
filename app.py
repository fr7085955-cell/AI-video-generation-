import json
import streamlit as st
from src.story_engine import build_production_plan
from src.exporter import to_markdown

st.set_page_config(page_title="AI Video Generator", page_icon="🎬", layout="wide")
st.title("🎬 AI Video Generator — Production Planner")
st.caption("Starter MVP: turns a video idea into a story outline and scene-by-scene production plan.")

with st.form("brief"):
    idea = st.text_area("Video idea", placeholder="Example: A young boy discovers an abandoned airplane and helps restore it.", height=110)
    c1, c2 = st.columns(2)
    with c1:
        language = st.selectbox("Language", ["Urdu", "English"])
        audience = st.selectbox("Target audience", ["Kids and family", "General audience", "Teens"])
        duration = st.number_input("Target duration (minutes)", min_value=1, max_value=30, value=2)
    with c2:
        scene_count = st.number_input("Number of scenes", min_value=3, max_value=30, value=10)
        style = st.selectbox("Visual style", ["Cinematic 3D cartoon", "2D animation", "Realistic cinematic", "Storybook illustration"])
        aspect = st.selectbox("Aspect ratio", ["16:9 YouTube", "9:16 Shorts"])
    submitted = st.form_submit_button("Generate production plan", type="primary")

if submitted:
    if not idea.strip():
        st.error("Please enter a video idea first.")
    else:
        plan = build_production_plan(
            idea=idea.strip(), language=language, audience=audience,
            duration_minutes=int(duration), scene_count=int(scene_count),
            visual_style=style, aspect_ratio=aspect
        )
        st.session_state["plan"] = plan

if "plan" in st.session_state:
    plan = st.session_state["plan"]
    st.success("Production plan created. Review it before production.")
    st.subheader("Story brief")
    st.write(plan["story_brief"])
    st.subheader("Main character consistency")
    st.write(plan["character_reference"])
    st.subheader("Scene-by-scene plan")
    for scene in plan["scenes"]:
        with st.expander(f'Scene {scene["number"]}: {scene["title"]} ({scene["duration_seconds"]} sec)', expanded=False):
            st.write("**Action:**", scene["action"])
            st.write("**Narration direction:**", scene["narration_direction"])
            st.write("**Image prompt:**", scene["image_prompt"])
            st.write("**Video prompt:**", scene["video_prompt"])
            st.write("**Continuity note:**", scene["continuity_note"])
    st.subheader("Production checklist")
    for item in plan["checklist"]:
        st.write(f"- {item}")
    md = to_markdown(plan)
    st.download_button("Download Markdown plan", md, file_name="production_plan.md", mime="text/markdown")
    st.download_button("Download JSON plan", json.dumps(plan, ensure_ascii=False, indent=2), file_name="production_plan.json", mime="application/json")
    st.info("This MVP creates planning assets only. Actual AI media generation and editing require separate provider integrations.")
