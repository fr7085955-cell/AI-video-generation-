"""Provider-backed media production UI; all state is project/session scoped."""
from __future__ import annotations
import time
from urllib.parse import urlparse
import streamlit as st
from src.media_pipeline import generate_procedural_audio, make_thumbnail, render_video, to_srt, write_srt
from src.media_providers import generate_image, generate_speech, get_video_job, media_status, start_video, transcribe
from src.media_workspace import assets_for, project_media_dir, register_asset, resolve_asset, save_upload
from src.project_store import save_project
from src.youtube_upload import exchange_youtube_code, upload_video, youtube_authorization_url, youtube_status

MAX_UPLOAD = 100 * 1024 * 1024


def _status():
    status = media_status(); st.subheader("Provider status")
    for key, label in (("image", "Images"), ("video", "Video"), ("speech", "Voice"), ("transcription", "Transcription"), ("audio_fx", "FFmpeg audio")):
        entry = status[key]; st.write(f"{'🟢' if entry['configured'] else '⚪'} **{label}:** {'configured' if entry['configured'] else 'not configured'} · {entry.get('provider', '')}")
    st.write(f"{'🟢' if youtube_status()['configured'] else '⚪'} **YouTube OAuth:** {'client configured' if youtube_status()['configured'] else 'not configured'}")
    st.caption("Configured means credentials/settings exist; it does not guarantee account access or successful output. Secrets are not displayed.")


def _warn_paid(label, key):
    st.warning(f"{label} may incur provider charges or consume quota. Check current provider pricing first; no reliable cost estimate is available here.")
    return st.checkbox("I understand this may be a paid API call", key=key)


def _save(project):
    try:
        project["id"] = save_project(project)
        st.session_state.project = project
        st.success("Project metadata and media references saved. Ensure the media directory itself is on persistent storage.")
    except Exception as exc: st.error(f"Project save failed: {exc}")


def _download(project, record, label):
    try:
        path = resolve_asset(project, record)
        st.download_button(label, path.read_bytes(), file_name=path.name, key=f"dl_{record['kind']}_{record['path']}", use_container_width=True)
    except (OSError, ValueError) as exc: st.caption(f"Asset unavailable: {exc}")


def _images(project):
    st.header("Images · scene by scene")
    scenes = project.get("scenes", [])
    if not scenes: st.info("Create a story and scene plan in Creator Studio first."); return
    quality = st.selectbox("Image quality", ["low", "medium", "high"])
    for scene in scenes:
        number = int(scene.get("number", 0))
        with st.expander(f"Scene {number}: {scene.get('title', 'Scene')}"):
            st.text_area("Image prompt", value=scene.get("image_prompt", ""), key=f"mi_prompt_{number}", height=100)
            if _warn_paid(f"Image generation for scene {number}", f"mi_cost_{number}") and st.button("Generate / regenerate image", key=f"mi_run_{number}", type="primary", use_container_width=True):
                try:
                    with st.spinner("Generating actual image through provider…"):
                        path = generate_image(st.session_state[f"mi_prompt_{number}"], project_media_dir(project) / f"scene_{number}_{int(time.time())}.png", quality=quality)
                    rec = register_asset(project, path, kind="image", scene_number=number, metadata={"provider": "OpenAI Images API", "quality": quality})
                    st.success("Provider returned image bytes; asset saved."); st.image(path, use_container_width=True); _download(project, rec, "Download image")
                except Exception as exc: st.error(f"Image generation failed; no success recorded: {exc}")
            for rec in assets_for(project, "image", number):
                try: st.image(resolve_asset(project, rec), caption="Saved generated image", use_container_width=True); _download(project, rec, "Download saved image")
                except Exception as exc: st.caption(f"Saved image unavailable: {exc}")


def _videos(project):
    st.header("Video jobs · asynchronous")
    scenes = project.get("scenes", [])
    if not scenes: st.info("Create scenes first."); return
    project.setdefault("video_jobs", {})
    for scene in scenes:
        number = int(scene.get("number", 0)); key = str(number)
        with st.expander(f"Scene {number}: {scene.get('title', 'Scene')}"):
            st.text_area("Video prompt", value=scene.get("video_prompt", ""), key=f"mv_prompt_{number}", height=100)
            st.caption("Configured Replicate model must accept prompt and duration. Image-to-video references require an HTTPS URL; no local image is silently uploaded.")
            if _warn_paid(f"Video generation for scene {number}", f"mv_cost_{number}") and st.button("Submit video job", key=f"mv_run_{number}", type="primary", use_container_width=True):
                try:
                    with st.spinner("Submitting provider job…"):
                        result = start_video(st.session_state[f"mv_prompt_{number}"], duration_seconds=min(10, max(1, int(scene.get("duration_seconds", 5)))))
                    if not result.get("id"): raise RuntimeError("Provider response has no prediction ID.")
                    project["video_jobs"][key] = {"id": result["id"], "status": result.get("status", "starting"), "created_at": time.time(), "provider": "replicate", "cost_note": result.get("cost_note")}
                    st.session_state.project = project; st.success(f"Job submitted: {result['id']}")
                except Exception as exc: st.error(f"Video job was not submitted: {exc}")
            job = project.get("video_jobs", {}).get(key)
            if not job: continue
            st.write(f"Job `{job.get('id')}` · status **{job.get('status', 'unknown')}**")
            if job.get("status") in {"starting", "processing", "queued"}:
                st.progress(0.35 if job.get("status") == "processing" else 0.1, text="Provider job pending; progress is not reported by this model.")
            if st.button("Refresh job status", key=f"mv_poll_{number}", use_container_width=True):
                try:
                    with st.spinner("Retrieving job status…"):
                        latest = get_video_job(job["id"])
                    job.update({"status": latest.get("status", "unknown"), "output": latest.get("output"), "error": latest.get("error"), "logs": latest.get("logs")})
                    project["video_jobs"][key] = job; st.session_state.project = project
                except Exception as exc: st.error(f"Could not retrieve job status: {exc}")
            if job.get("status") == "failed": st.error(f"Generation failed: {job.get('error') or 'No provider details.'} Submit a new job only after reviewing cost.")
            if job.get("status") == "canceled": st.warning("Provider job was canceled.")
            if job.get("status") == "succeeded":
                output = job.get("output"); candidates = output if isinstance(output, list) else [output]
                url = next((x for x in candidates if isinstance(x, str) and urlparse(x).scheme == "https"), None)
                if url:
                    job["result_url"] = url; st.video(url); st.link_button("Open provider video", url, use_container_width=True)
                    st.caption("Provider output URLs can expire. Use the provider link promptly; local download is not offered for arbitrary URLs.")
                else: st.error("Provider reports success but output does not contain a valid HTTPS video URL; no video preview is available.")


def _voice(project):
    st.header("Voice generation")
    targets = (["Full script"] if project.get("script") else []) + [f"Scene {s.get('number')} narration" for s in project.get("scenes", []) if s.get("narration")]
    if not targets: st.info("Write a script or scene narration first."); return
    target = st.selectbox("Synthesis target", targets)
    default = project.get("script", "") if target == "Full script" else next((s.get("narration", "") for s in project.get("scenes", []) if target == f"Scene {s.get('number')} narration"), "")
    text = st.text_area("Voice text", value=default, max_chars=12000, key="media_tts_text")
    voice = st.selectbox("Provider voice", ["alloy", "ash", "ballad", "coral", "echo", "fable", "onyx", "nova", "sage", "shimmer"])
    speed = st.slider("Speech speed", .25, 4.0, 1.0, .05)
    if _warn_paid("Text-to-speech", "media_tts_cost") and st.button("Generate MP3 voiceover", type="primary", use_container_width=True):
        try:
            with st.spinner("Generating speech audio…"):
                path = generate_speech(text, project_media_dir(project) / f"voice_{int(time.time())}.mp3", voice=voice, speed=speed)
            rec = register_asset(project, path, kind="voice", metadata={"provider": "OpenAI Speech API", "voice": voice, "target": target})
            st.audio(path.read_bytes(), format="audio/mp3"); _download(project, rec, "Download voice MP3"); st.success("Speech asset generated.")
        except Exception as exc: st.error(f"Speech generation failed: {exc}")
    for rec in assets_for(project, "voice"):
        try:
            path = resolve_asset(project, rec)
            with st.expander(f"Saved voice · {rec.get('metadata', {}).get('target', '')}"):
                st.audio(path.read_bytes(), format="audio/mp3"); _download(project, rec, "Download saved voice")
        except Exception: pass


def _subtitles(project):
    st.header("Transcription & editable subtitles")
    upload = st.file_uploader("Upload source audio/video (max 25 MB)", type=["mp3", "wav", "m4a", "mp4", "mov"], key="media_transcribe_file")
    if upload:
        try: project["transcription_source"] = str(save_upload(project, upload.getvalue(), upload.name, max_bytes=25*1024*1024).relative_to(project_media_dir(project)))
        except Exception as exc: st.error(f"Could not save source: {exc}")
    voices = assets_for(project, "voice")
    choices = ["Uploaded source"] + [r["path"] for r in voices]
    source_choice = st.selectbox("Audio source", choices)
    language = st.selectbox("Language hint", ["Auto-detect", "English", "Urdu"])
    if _warn_paid("Speech transcription", "media_asr_cost") and st.button("Transcribe", type="primary", use_container_width=True):
        try:
            if source_choice != "Uploaded source": audio_path = resolve_asset(project, next(r for r in voices if r["path"] == source_choice))
            else:
                relative = project.get("transcription_source")
                if not relative: raise ValueError("Upload source audio/video first.")
                audio_path = resolve_asset(project, {"path": relative})
            with st.spinner("Transcribing and retrieving timed segments…"):
                project["subtitle_segments"] = transcribe(audio_path, language={"English":"en", "Urdu":"ur"}.get(language))
            st.session_state.project = project; st.success(f"Retrieved {len(project['subtitle_segments'])} segments.")
        except Exception as exc: st.error(f"Transcription failed: {exc}")
    if project.get("subtitle_segments"):
        edited = st.data_editor(project["subtitle_segments"], num_rows="dynamic", use_container_width=True, key="media_subtitle_editor")
        project["subtitle_segments"] = edited.to_dict("records") if hasattr(edited, "to_dict") else list(edited)
        try: st.download_button("Download SRT", to_srt(project["subtitle_segments"]).encode("utf-8-sig"), "subtitles.srt", "application/x-subrip", use_container_width=True)
        except Exception as exc: st.error(f"Fix subtitle timing before export: {exc}")


def _audio(project):
    st.header("Background audio")
    st.caption("Procedural tone is a basic local signal, not generated music. Use licensed audio for a finished soundtrack.")
    if st.button("Create procedural tone bed", use_container_width=True):
        try:
            with st.spinner("Creating local FFmpeg tone…"):
                path = generate_procedural_audio(project_media_dir(project) / f"tone_{int(time.time())}.mp3", duration=20, kind="music")
            rec = register_asset(project, path, kind="background_audio", metadata={"origin":"procedural FFmpeg tone", "not_ai":True})
            st.audio(path.read_bytes()); _download(project, rec, "Download tone")
        except Exception as exc: st.error(f"FFmpeg audio unavailable: {exc}")
    upload = st.file_uploader("Upload licensed music / effects", type=["mp3", "wav", "m4a"], key="media_bg_upload")
    if upload:
        try:
            path = save_upload(project, upload.getvalue(), upload.name); rec = register_asset(project, path, kind="background_audio", metadata={"origin":"user upload"}); st.success("Audio saved.")
        except Exception as exc: st.error(f"Audio upload failed: {exc}")
    for rec in assets_for(project, "background_audio"):
        try: st.audio(resolve_asset(project, rec).read_bytes()); _download(project, rec, "Download audio")
        except Exception: pass


def _render(project):
    st.header("FFmpeg assembly and final preview")
    st.caption("Produces an MP4 slideshow from real still images, optionally with one audio track and burned-in SRT. It does not animate stills or provide a nonlinear timeline editor.")
    scenes = sorted(project.get("scenes", []), key=lambda s:int(s.get("number",0)))
    if not scenes: st.info("Create scenes first."); return
    images=[]; missing=[]
    for scene in scenes:
        found=assets_for(project,"image",int(scene.get("number",0)))
        if not found: missing.append(scene.get("number")); continue
        try: images.append(resolve_asset(project, found[-1]))
        except Exception: missing.append(scene.get("number"))
    if missing: st.warning("A real generated/uploaded image is required for every scene. Missing: " + ", ".join(map(str,missing))); return
    aspect=st.selectbox("Aspect ratio",["16:9","9:16","1:1"])
    seconds=max(1,sum(int(s.get("duration_seconds",5)) for s in scenes))
    duration=st.number_input("Duration seconds",min_value=1,max_value=1800,value=min(seconds,1800))
    audio=assets_for(project,"voice")+assets_for(project,"background_audio")
    choice=st.selectbox("Audio track",["No audio"]+[f"{r['kind']}: {r['path']}" for r in audio])
    burn=bool(project.get("subtitle_segments")) and st.checkbox("Burn reviewed subtitles")
    if st.button("Render final MP4",type="primary",use_container_width=True):
        try:
            ap=None
            if choice!="No audio":
                target=choice.split(": ",1)[1]; ap=resolve_asset(project,next(r for r in audio if r["path"]==target))
            sp=write_srt(project["subtitle_segments"],project_media_dir(project)/"subtitles.srt") if burn else None
            progress=st.progress(0,text="FFmpeg rendering…")
            with st.spinner("Rendering locally. Runtime depends on CPU and video duration…"):
                out=render_video(images,project_media_dir(project)/f"final_{int(time.time())}.mp4",duration_seconds=int(duration),aspect_ratio=aspect,audio_path=ap,srt_path=sp)
            progress.progress(1,text="Render complete")
            rec=register_asset(project,out,kind="rendered_video",metadata={"aspect_ratio":aspect,"duration_seconds":int(duration)})
            project["final_video"]=rec["path"]; st.session_state.project=project
            st.success("MP4 render completed."); st.video(out.read_bytes()); _download(project,rec,"Download final MP4")
        except Exception as exc: st.error(f"Render failed; no successful output recorded: {exc}")
    for rec in assets_for(project,"rendered_video"):
        try:
            path=resolve_asset(project,rec)
            with st.expander(f"Rendered video · {rec.get('created_at','')}"):
                st.video(path.read_bytes()); _download(project,rec,"Download MP4")
        except Exception as exc: st.warning(f"Render unavailable: {exc}")


def _thumbnail(project):
    st.header("Thumbnail")
    images=assets_for(project,"image")
    if not images: st.info("Generate or upload a real image first."); return
    source=st.selectbox("Source image",[r["path"] for r in images]); title=st.text_input("Overlay title",value=project.get("name","Moral Stories Kids"),max_chars=100)
    if st.button("Create 1280×720 thumbnail",use_container_width=True):
        try:
            src=resolve_asset(project,next(r for r in images if r["path"]==source))
            out=make_thumbnail(src,project_media_dir(project)/f"thumbnail_{int(time.time())}.jpg",title)
            rec=register_asset(project,out,kind="thumbnail",metadata={"source":source,"dimensions":"1280x720"}); st.image(out,use_container_width=True); _download(project,rec,"Download thumbnail")
        except Exception as exc: st.error(f"Thumbnail failed: {exc}")
    for rec in assets_for(project,"thumbnail"):
        try: st.image(resolve_asset(project,rec),use_container_width=True); _download(project,rec,"Download saved thumbnail")
        except Exception: pass


def _youtube(project):
    st.header("Optional YouTube upload")
    st.caption("Cloud-friendly OAuth uses an HTTPS redirect back to this app. Token remains in this Streamlit session; it is not shown or exported.")
    status=youtube_status()
    if not status["configured"]: st.warning("OAuth client is not configured. Set client JSON and redirect URI in server secrets.")
    if "youtube_oauth_state" not in st.session_state: st.session_state.youtube_oauth_state=__import__('secrets').token_urlsafe(24)
    params=st.query_params
    if params.get("code"):
        try:
            token=exchange_youtube_code(params.get("code"),params.get("state",""),st.session_state.get("youtube_oauth_state",""))
            st.session_state.youtube_credentials=token; st.session_state.youtube_oauth_state=__import__('secrets').token_urlsafe(24)
            st.query_params.clear(); st.success("YouTube account authorized for this session.")
        except Exception as exc: st.error(f"OAuth callback failed: {exc}")
    if not st.session_state.get("youtube_credentials") and status["configured"] and status.get("web_oauth_configured"):
        try: st.link_button("Authorize YouTube upload",youtube_authorization_url(st.session_state.youtube_oauth_state),use_container_width=True)
        except Exception as exc: st.error(f"Could not start OAuth: {exc}")
    elif st.session_state.get("youtube_credentials"): st.success("YouTube authorization active in this browser session.")
    videos=assets_for(project,"rendered_video")
    if not videos: st.info("Render a video first."); return
    selection=st.selectbox("Rendered video",[r["path"] for r in videos]); video=resolve_asset(project,next(r for r in videos if r["path"]==selection))
    title=st.text_input("Title",project.get("name",""),max_chars=100); description=st.text_area("Description",max_chars=5000); tags=st.text_input("Tags (comma separated)"); privacy=st.selectbox("Privacy",["private","unlisted","public"])
    thumbs=assets_for(project,"thumbnail"); thumbnail=None
    if thumbs:
        selected=st.selectbox("Thumbnail",["None"]+[r["path"] for r in thumbs])
        if selected!="None": thumbnail=resolve_asset(project,next(r for r in thumbs if r["path"]==selected))
    st.warning("Uploads use YouTube quota and may publish publicly. Check channel, rights, metadata, and privacy before proceeding.")
    confirm=st.checkbox("I explicitly confirm uploading this video with the selected metadata and privacy.",key="youtube_upload_confirm")
    if st.button("Upload video",disabled=not confirm or not st.session_state.get("youtube_credentials"),type="primary",use_container_width=True):
        progress=st.progress(0,text="Upload starting…")
        try:
            with st.spinner("Resumable upload to YouTube…"):
                result=upload_video(video,title=title,description=description,tags=[x.strip() for x in tags.split(",") if x.strip()],privacy=privacy,thumbnail_path=thumbnail,user_confirmed=confirm,progress_callback=lambda v:progress.progress(min(1.,v),text=f"Uploading {v:.0%}"),credentials_info=st.session_state.youtube_credentials)
            project["youtube_upload"]=result; st.success("Upload complete: "+result["url"]); st.link_button("Open video",result["url"])
        except Exception as exc: st.error(f"YouTube upload failed: {exc}")


def render_media_studio():
    st.title("Media production studio")
    st.caption("Workflow: Images → Video → Voice → Subtitles → Audio → Editing → Thumbnail → Optional YouTube Upload")
    project=st.session_state.get("project")
    if not isinstance(project,dict):
        project={"id":None,"name":"Untitled project","status":"Draft","story":"","script":"","scenes":[],"characters":[],"settings":{}}
    project.setdefault("media_assets",[]); project.setdefault("video_jobs",{})
    st.session_state.project=project
    _status()
    st.caption("Generated assets and metadata are saved to project-scoped local folders. For restart-safe persistence, configure both project and media directories on a persistent private volume.")
    workflow=st.selectbox("Production step",["Images","Video jobs","Voiceover","Subtitles","Background audio","FFmpeg editing","Thumbnail","YouTube upload"],key="media_workflow_step")
    handlers={"Images":_images,"Video jobs":_videos,"Voiceover":_voice,"Subtitles":_subtitles,"Background audio":_audio,"FFmpeg editing":_render,"Thumbnail":_thumbnail,"YouTube upload":_youtube}
    handlers[workflow](project)
    st.divider()
    if st.button("Save project and media references",type="primary",use_container_width=True): _save(project)
    st.session_state.project=project
