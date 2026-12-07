"""AI Creator Studio — mobile-friendly production planning workspace."""
from __future__ import annotations
import json
from datetime import datetime, timezone
import streamlit as st
from src.exporter import project_to_json, project_to_text
from src.project_store import load_projects, save_project
from src.research import research_topics, research_keywords
from src.story_engine import generate_story, write_script, split_into_scenes
from src.media_ui import render_media_studio

st.set_page_config(page_title="AI Creator Studio", page_icon="🎬", layout="wide", initial_sidebar_state="expanded")
st.markdown("""<style>
.block-container { padding:1.25rem 1.25rem 3rem; max-width:1240px; }
[data-testid="stSidebar"] { border-right:1px solid rgba(120,120,140,.18); }
.hero { padding:1.4rem; border-radius:18px; background:linear-gradient(120deg,#17152b,#29234a); color:white; margin-bottom:1rem; }
.hero p { color:#dedaf8; margin-bottom:0; }
.stButton > button,.stDownloadButton > button { border-radius:11px; min-height:2.7rem; }
.stMetric { border:1px solid rgba(120,120,140,.2); padding:12px; border-radius:14px; }
@media (max-width:640px) { .block-container { padding-left:.8rem; padding-right:.8rem; } h1 { font-size:1.75rem !important; } }
</style>""",unsafe_allow_html=True)
PAGES=["Dashboard","Research","Story studio","Character bible","Scenes & export","Media Production","Projects","Settings"]
DEFAULT_PROJECT={"id":None,"name":"Untitled project","created_at":None,"updated_at":None,"status":"Draft","niche":"Kids Moral Stories","idea":"","story":"","story_data":{},"script":"","scenes":[],"characters":[],"research":{},"settings":{"language":"English","audience":"Kids and family","duration":3},"media_assets":[],"video_jobs":{}}
if "project" not in st.session_state: st.session_state.project=dict(DEFAULT_PROJECT)
if "page" not in st.session_state: st.session_state.page="Dashboard"
if "theme" not in st.session_state: st.session_state.theme="Dark"
project=st.session_state.project

def touch_project():
    now=datetime.now(timezone.utc).isoformat(); project["updated_at"]=now; project.setdefault("created_at",now); st.session_state.project=project

def safe_generate(action,*args,**kwargs):
    try: return action(*args,**kwargs)
    except (ValueError,TypeError) as exc: st.error(f"Please review your inputs: {exc}")
    except Exception as exc: st.error(f"This step could not be completed ({type(exc).__name__}). Existing project data was kept.")
    return None

def downloads(prefix="creator-studio"):
    left,right=st.columns(2)
    with left: st.download_button("Download package (.txt)",project_to_text(project),f"{prefix}-production.txt","text/plain",use_container_width=True)
    with right: st.download_button("Download package (.json)",project_to_json(project),f"{prefix}-production.json","application/json",use_container_width=True)

def workflow_count(p): return sum(bool(p.get(key)) for key in ("research","story","script","scenes"))

with st.sidebar:
    st.markdown("## 🎬 AI Creator Studio"); st.caption("Moral Stories Kids · production workspace")
    st.radio("Workspace",PAGES,key="page",label_visibility="collapsed")
    st.divider(); done=workflow_count(project); st.markdown("**Story workflow**"); st.progress(done/4,text=f"{done}/4 steps")
    for label,key in [("Research","research"),("Story","story"),("Script","script"),("Scenes","scenes")]: st.write(("✅ " if project.get(key) else "○ ")+label)
    st.divider(); st.caption("Media Production has provider-backed generation, local rendering, and YouTube upload tools. Availability depends on server configuration.")
page=st.session_state.page
if page=="Dashboard":
    saved=load_projects(); all_projects=saved+([project] if project.get("idea") and project.get("id") not in {p.get("id") for p in saved} else [])
    st.markdown('<div class="hero"><h1>Stories that stay with them.</h1><p>Plan, write, and produce Urdu or English kids story videos, step by step.</p></div>',unsafe_allow_html=True)
    cols=st.columns(3); cols[0].metric("Total projects",len(all_projects)); cols[1].metric("Completed videos",sum(p.get("status")=="Completed" for p in all_projects)); cols[2].metric("Draft projects",sum(p.get("status","Draft")=="Draft" for p in all_projects))
    st.subheader("Continue production"); st.progress(done/4,text=f"{done} of 4 story steps complete")
    st.page_link("pages/1_Media_Production.py",label="Open Media Production →",icon="🎞️",use_container_width=True)
    st.subheader("AI tools & workflow"); st.caption("LLM story drafts are provider-generated only when configured; offline drafts are labeled. Media tools require providers and assets.")
    cards=st.columns(3); cards[0].markdown("**📚 Story & script**\n\nUrdu/English story beats and dialogue."); cards[1].markdown("**🎞️ Media production**\n\nImages, video jobs, TTS, subtitles and rendering."); cards[2].markdown("**🔍 Research**\n\nOfficial YouTube chart snapshot when configured; brainstorming otherwise.")
    st.subheader("Recent production history")
    for item in sorted(all_projects,key=lambda p:p.get("updated_at") or "",reverse=True)[:5]: st.write(f"**{item.get('name','Untitled')}** · {item.get('status','Draft')} · {len(item.get('scenes',[]))} scenes · {item.get('updated_at') or 'not saved'}")
    downloads()
elif page=="Research":
    st.title("YouTube research"); st.caption("Chart entries are real only when official API data is available. Keywords are heuristic; no volume/difficulty metrics are fabricated.")
    settings=project.get("settings",{})
    with st.form("research_form"):
        niche=st.text_input("Niche",value=project.get("niche","Kids Moral Stories"),max_chars=120); audience=st.text_input("Audience",value=settings.get("audience","Kids and family"),max_chars=120); language=st.selectbox("Language",["English","Urdu"],index=0 if settings.get("language")=="English" else 1); category=st.selectbox("Category",["Kids moral story","Bedtime story","Fantasy adventure","Emotional story","3D cartoon","Educational"]); region=st.selectbox("Region",["PK","US","GB","IN","CA","AU"]); submitted=st.form_submit_button("Research ideas",type="primary",use_container_width=True)
    if submitted:
        try:
            if not niche.strip(): raise ValueError("Enter a niche.")
            project.update({"niche":niche.strip(),"research":{"topics":research_topics(niche.strip(),region),"keywords":research_keywords(niche.strip(),audience.strip()),"region":region,"language":language,"category":category},"settings":{**settings,"audience":audience.strip(),"language":language}}); touch_project()
        except Exception as exc: st.error(f"Research failed: {exc}")
    result=project.get("research",{})
    if result:
        topics=result.get("topics",{})
        if topics.get("source")=="youtube_data_api":
            st.success("Live YouTube popular-chart snapshot; not a prediction.")
            for item in topics.get("items",[]): st.markdown(f"**{item.get('title')}** · {item.get('channel')} · [{item.get('url')} ]({item.get('url')})")
        else:
            st.info(topics.get("message","Brainstorming only; no live trend data."))
            for item in topics.get("ideas",[]): st.write("- "+item)
        kw=result.get("keywords",{}); st.subheader("Keyword suggestions")
        for group in ("primary","secondary","long_tail","related","tags"):
            if kw.get(group): st.write(f"**{group.replace('_',' ').title()}:** "+" · ".join(kw[group]))
        st.caption(kw.get("metrics_note","Heuristic phrases only; search volume and difficulty unavailable.")); st.write("Search intent: heuristic · Search volume/difficulty: unavailable · Competitor ranking: unavailable")
        downloads()
elif page=="Story studio":
    st.title("Story & script studio"); st.caption("Uses configured real LLM or an explicitly labeled offline template fallback.")
    settings=project.get("settings",{}); character=(project.get("characters") or [{}])[0]
    with st.form("story_form"):
        idea=st.text_area("Story premise",value=project.get("idea",""),max_chars=1200); a,b=st.columns(2)
        with a: category=st.selectbox("Category",["Kids Moral Stories","Urdu Stories","Bedtime Stories","Fantasy Adventure","Emotional Stories","Mystery","3D Cartoon Adventure"]); language=st.selectbox("Language",["English","Urdu"],index=0 if settings.get("language")=="English" else 1); audience=st.selectbox("Audience",["Kids and family","Early readers","General audience"])
        with b: tone=st.selectbox("Tone",["Warm and hopeful","Suspenseful and gentle","Funny","Emotional","Dreamy bedtime"]); duration=st.slider("Duration minutes",1,30,int(settings.get("duration",3))); moral=st.text_input("Moral lesson",max_chars=300)
        lead=st.text_input("Lead character",value=character.get("name",""),max_chars=100); generate=st.form_submit_button("Generate story and script",type="primary",use_container_width=True)
    if generate:
        generated=safe_generate(generate_story,idea.strip(),category,language,audience,tone,lead,moral,duration,character.get("appearance","")) if len(idea.strip())>=8 else None
        if len(idea.strip())<8: st.error("Enter a premise of at least 8 characters.")
        if generated:
            script=safe_generate(write_script,generated,language,duration,lead,character.get("appearance",""))
            if script: project.update({"idea":idea.strip(),"story_data":generated,"story":generated["story_text"],"script":script,"name":generated["title"],"status":"Draft","settings":{**settings,"category":category,"language":language,"audience":audience,"tone":tone,"duration":duration}}); touch_project()
    if project.get("story"):
        st.subheader(project.get("story_data",{}).get("title","Story")); st.caption(project.get("story_data",{}).get("generation_note","")); st.markdown(project["story"]); st.text_area("Editable script",value=project.get("script",""),height=360,key="editable_script")
        if st.button("Save script edits"): project["script"]=st.session_state.editable_script; touch_project(); st.success("Saved")
        st.download_button("Download script",project["script"],"script.txt","text/plain"); downloads()
elif page=="Character bible":
    st.title("Character design bible"); chars=project.setdefault("characters",[]); selected=st.selectbox("Character",["New character"]+[c.get("name","Unnamed") for c in chars]); current=next((c for c in chars if c.get("name")==selected),{})
    with st.form("character_form"):
        name=st.text_input("Name",current.get("name",""),max_chars=100); age=st.text_input("Age",current.get("age",""),max_chars=50); appearance=st.text_area("Appearance",current.get("appearance",""),max_chars=500); outfit=st.text_input("Outfit/colors",current.get("outfit",""),max_chars=250); personality=st.text_input("Personality",current.get("personality",""),max_chars=250); voice=st.text_input("Voice direction",current.get("voice",""),max_chars=250); save=st.form_submit_button("Save character",type="primary",use_container_width=True)
    if save:
        if not name.strip() or not appearance.strip(): st.error("Name and appearance are required.")
        else: project["characters"]=[c for c in chars if c.get("name")!=name.strip()]+[{"name":name.strip(),"age":age,"appearance":appearance,"outfit":outfit,"personality":personality,"voice":voice}]; touch_project(); st.success("Character saved")
    for c in chars: st.write(f"**{c.get('name')}** · {c.get('age','')} · {c.get('appearance','')}")
elif page=="Scenes & export":
    st.title("Scene planning & export"); st.caption("Prompts are planning text; actual assets are created in Media Production.")
    if not project.get("script"): st.info("Write a script first.")
    else:
        settings=project.get("settings",{}); form=st.form("scene_form")
        with form: count=st.slider("Scene count",3,30,min(10,max(3,len(project.get("scenes",[])) or 8))); style=st.selectbox("Visual style",["Cinematic 3D cartoon","2D animation","Storybook illustration","Realistic cinematic"]); aspect=st.selectbox("Aspect ratio",["16:9 YouTube","9:16 Shorts","1:1 Square"]); make=st.form_submit_button("Generate scene plan",type="primary",use_container_width=True)
        if make:
            first=(project.get("characters") or [{}])[0]; scenes=safe_generate(split_into_scenes,project["script"],count,style,aspect,settings.get("language","English"),settings.get("duration",3),first.get("name",""),first.get("appearance",""))
            if scenes: project["scenes"]=scenes; project["settings"].update({"visual_style":style,"aspect_ratio":aspect}); touch_project()
        for i,scene in enumerate(project.get("scenes",[])):
            with st.expander(f"Scene {scene.get('number')}: {scene.get('title')} · {scene.get('duration_seconds')} sec"):
                for key in ("visual_description","character_actions","camera_angle","camera_movement","lighting","background","narration","dialogue","transition","image_prompt","video_prompt","sound_effects","continuity"): scene[key]=st.text_area(key.replace("_"," ").title(),value=scene.get(key,""),key=f"scene_{i}_{key}",height=75)
        if project.get("scenes"):
            if st.button("Save scene edits"): touch_project(); st.success("Saved")
            st.page_link("pages/1_Media_Production.py",label="Continue to Media Production →",icon="🎞️",use_container_width=True); downloads()
elif page=="Media Production": render_media_studio()
elif page=="Projects":
    st.title("Projects & saved work"); st.caption("Project JSON stores metadata and relative asset references. Generated media files also require the media directory to persist.")
    left,right=st.columns(2)
    with left:
        if st.button("Save current project",type="primary",use_container_width=True):
            try: project["id"]=save_project(project); touch_project(); st.success("Project metadata saved")
            except Exception as exc: st.error(f"Save failed: {exc}")
    with right: st.download_button("Download backup JSON",project_to_json(project),"creator-studio-project.json","application/json",use_container_width=True)
    upload=st.file_uploader("Restore project JSON",type=["json"])
    if upload:
        try:
            data=json.loads(upload.getvalue().decode("utf-8"))
            if not isinstance(data,dict) or not isinstance(data.get("scenes",[]),list): raise ValueError("Invalid project format")
            st.session_state.project={**DEFAULT_PROJECT,**data}; st.success("Project restored"); st.rerun()
        except Exception as exc: st.error(f"Restore failed: {exc}")
    for saved in load_projects():
        col,button=st.columns([4,1]); col.write(f"**{saved.get('name','Untitled')}** · {saved.get('status','Draft')} · {saved.get('updated_at','')}")
        if button.button("Open",key=f"open_{saved.get('id')}"): st.session_state.project={**DEFAULT_PROJECT,**saved}; st.rerun()
elif page=="Settings":
    st.title("Studio settings"); st.radio("Interface preference",["Dark","Light"],horizontal=True,key="theme"); st.text_input("YouTube channel",value="Moral Stories Kids",disabled=True); st.text_input("Primary niche",value=project.get("niche","Kids Moral Stories"),key="niche_setting")
    if st.button("Save settings"): project["niche"]=st.session_state.niche_setting; project.setdefault("settings",{})["theme"]=st.session_state.theme; touch_project(); st.success("Settings saved")
    st.info("Provider status is available in Media Production. Keys and OAuth files are server-side only. Persistent projects require persistent project AND media storage."); downloads()
