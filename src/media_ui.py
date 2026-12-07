"""Streamlit UI for provider-backed media production and local rendering."""
from __future__ import annotations

import os
import time
from pathlib import Path

import streamlit as st

from src.media_pipeline import generate_procedural_audio, make_thumbnail, render_video, to_srt, write_srt
from src.media_providers import (generate_image, generate_speech, get_video_job,
                                 media_status, start_video, transcribe)
from src.media_workspace import assets_for, project_media_dir, register_asset, resolve_asset, save_upload
from src.youtube_upload import upload_video, youtube_status


MAX_UPLOAD = 100 * 1024 * 1024


def _status() -> None:
    status = media_status()
    st.subheader("Provider status")
    for key, label in (("image", "Images"), ("video", "Video"), ("speech", "Voice"), ("transcription", "Transcription"), ("audio_fx", "FFmpeg audio")):
        entry = status[key]
        st.write(f"{'🟢' if entry['configured'] else '⚪'} **{label}:** {'configured' if entry['configured'] else 'not configured'} · {entry.get('provider', '')}")
    oauth = youtube_status()
    st.write(f"{'🟢' if oauth['configured'] else '⚪'} **YouTube OAuth:** {'client file configured' if oauth['configured'] else 'not configured'}")
    st.caption("Provider status shows configuration only, not a guarantee of account access, model availability, or successful generation. Secrets are never displayed.")


def _warn_paid(label: str, key: str) -> bool:
    st.warning(f"{label} may incur provider charges or consume quota. Check current provider pricing and limits before continuing; this app cannot reliably estimate your bill.")
    return st.checkbox("I understand this may be a paid API call", key=key)


def _asset_download(project: dict, record: dict, label: str) -> None:
    try:
        path = resolve_asset(project, record)
        st.download_button(label, path.read_bytes(), file_name=path.name, key=f"dl_{record['kind']}_{record['path']}")
    except (OSError, ValueError) as exc:
        st.caption(f"Asset unavailable: {exc}")


def _run_image_ui(project: dict) -> None:
    st.header("Scene-by-scene image generation")
    st.caption("Calls the configured image API and saves the real returned image. Each generation is a paid/quota-consuming action where the provider charges.")
    scenes = project.get("scenes", [])
    if not scenes:
        st.info("Create a story and scene plan in the main Studio first.")
        return
    quality = st.selectbox("Image quality (provider pricing varies)", ["low", "medium", "high"])
    for scene in scenes:
        number = int(scene.get("number", 0))
        with st.expander(f"Scene {number}: {scene.get('title', 'Scene')}", expanded=False):
            st.text_area("Image prompt", value=scene.get("image_prompt", ""), key=f"img_prompt_{number}", height=110)
            if _warn_paid(f"Image generation for scene {number}", f"img_paid_{number}"):
                if st.button("Generate / regenerate image", key=f"img_gen_{number}", type="primary", use_container_width=True):
                    prompt = st.session_state.get(f"img_prompt_{number}", "").strip()
                    if not prompt:
                        st.error("Add an image prompt before generation.")
                    else:
                        try:
                            with st.spinner("Generating image with the configured provider…"):
                                path = generate_image(prompt, project_media_dir(project) / f"scene_{number}_{int(time.time())}.png", quality=quality)
                            record = register_asset(project, path, kind="image", scene_number=number, metadata={"provider": "OpenAI Images API", "quality": quality})
                            project.setdefault("scenes", [])[number - 1]["image_asset"] = record["path"]
                            st.success("Image generated and saved to this project's media folder.")
                            st.image(str(path), caption=f"Scene {number} generated image", use_container_width=True)
                        except Exception as exc:
                            st.error(f"Image generation did not complete: {exc}")
            for record in assets_for(project, "image", number):
                try:
                    path = resolve_asset(project, record)
                    st.image(str(path), caption=f"Saved image · {record.get('created_at', '')}", use_container_width=True)
                    _asset_download(project, record, "Download image")
                except (ValueError, OSError) as exc:
                    st.caption(f"Saved image is unavailable: {exc}")


def _run_video_ui(project: dict) -> None:
    st.header("Scene-by-scene video jobs")
    st.caption("Starts/polls real Replicate asynchronous predictions. The configured model slug must support this adapter's prompt/duration input schema.")
    scenes = project.get("scenes", [])
    if not scenes:
        st.info("Create a scene plan first.")
        return
    project.setdefault("video_jobs", {})
    for scene in scenes:
        number = int(scene.get("number", 0))
        key = str(number)
        with st.expander(f"Scene {number}: {scene.get('title', 'Scene')}", expanded=False):
            st.text_area("Video prompt", value=scene.get("video_prompt", ""), key=f"vid_prompt_{number}", height=110)
            st.caption("Image-to-video needs a publicly reachable HTTPS reference URL. Local generated images are not automatically uploaded to a hosting service; this UI currently submits text-to-video prompts.")
            if _warn_paid(f"Video generation for scene {number}", f"vid_paid_{number}"):
                if st.button("Start / regenerate video job", key=f"vid_start_{number}", type="primary", use_container_width=True):
                    try:
                        with st.spinner("Submitting video job…"):
                            job = start_video(st.session_state.get(f"vid_prompt_{number}", ""), duration_seconds=min(10, max(1, int(scene.get("duration_seconds", 5)))))
                        job_id = job.get("id")
                        if not job_id:
                            raise RuntimeError("Provider accepted no job identifier; no video is available.")
                        project["video_jobs"][key] = {"id": job_id, "status": job.get("status", "starting"), "provider": "replicate", "cost_note": job.get("cost_note"), "created_at": time.time()}
                        st.success(f"Video job submitted: {job_id}")
                    except Exception as exc:
                        st.error(f"Video job was not started: {exc}")
            job = project.get("video_jobs", {}).get(key)
            if job:
                st.write(f"**Job:** `{job.get('id')}` · **Status:** `{job.get('status', 'unknown')}`")
                if st.button("Refresh job status", key=f"vid_poll_{number}", use_container_width=True):
                    try:
                        with st.spinner("Checking provider job status…"):
                            latest = get_video_job(job["id"])
                        job.update({"status": latest.get("status", "unknown"), "output": latest.get("output"), "error": latest.get("error")})
                        project["video_jobs"][key] = job
                    except Exception as exc:
                        st.error(f"Status refresh failed: {exc}")
                if job.get("status") == "failed":
                    st.error(f"Provider job failed: {job.get('error') or 'No provider error detail available.'} Retry by starting a new job after reviewing cost.")
                output = job.get("output")
                if job.get("status") == "succeeded" and output:
                    urls = output if isinstance(output, list) else [output]
                    url = next((item for item in urls if isinstance(item, str) and item.startswith("https://")), None)
                    if url:
                        st.video(url)
                        st.link_button("Open / download provider video", url, use_container_width=True)
                        job["result_url"] = url
                    else:
                        st.warning("Provider marked the job successful but returned no HTTPS video URL. No clip is shown as generated.")
                elif job.get("status") in {"starting", "processing"}:
                    st.info("Generation is still pending. Refresh status later; do not resubmit unless you intend to start another potentially billable job.")


def _run_voice_ui(project: dict) -> None:
    st.header("Voiceover generation")
    st.caption("OpenAI text-to-speech API creates an actual MP3. Voice/language availability depends on current provider support; preview the result before production use.")
    scripts = []
    if project.get("script"):
        scripts.append("Full script")
    for scene in project.get("scenes", []):
        if scene.get("narration"):
            scripts.append(f"Scene {scene.get('number')} narration")
    if not scripts:
        st.info("Write a script or scene narration first.")
        return
    target = st.selectbox("Text to speak", scripts)
    if target == "Full script":
        default_text = project.get("script", "")
    else:
        num = int(target.split()[1])
        default_text = next((s.get("narration", "") for s in project.get("scenes", []) if s.get("number") == num), "")
    text = st.text_area("Voiceover text (edit before synthesis)", value=default_text, max_chars=12000, key="tts_text")
    voice = st.selectbox("Provider voice", ["alloy", "ash", "ballad", "coral", "echo", "fable", "onyx", "nova", "sage", "shimmer"])
    speed = st.slider("Speech speed", 0.25, 4.0, 1.0, 0.05)
    if _warn_paid("Text-to-speech synthesis", "tts_paid") and st.button("Generate voiceover MP3", type="primary", use_container_width=True):
        if not text.strip():
            st.error("Enter voiceover text first.")
        else:
            try:
                with st.spinner("Synthesizing speech…"):
                    path = generate_speech(text, project_media_dir(project) / f"voice_{int(time.time())}.mp3", voice=voice, speed=speed)
                record = register_asset(project, path, kind="voice", metadata={"provider": "OpenAI Speech API", "voice": voice, "speed": speed, "target": target})
                st.session_state["active_voice_asset"] = record["path"]
                st.audio(path.read_bytes(), format="audio/mp3")
                _asset_download(project, record, "Download voiceover MP3")
                st.success("Audio generated and saved locally.")
            except Exception as exc:
                st.error(f"Voice generation failed: {exc}")
    for record in assets_for(project, "voice"):
        try:
            path = resolve_asset(project, record)
            with st.expander(f"Saved voiceover · {record.get('metadata', {}).get('target', '')} · {record.get('created_at', '')}"):
                st.audio(path.read_bytes(), format="audio/mp3")
                _asset_download(project, record, "Download audio")
        except (ValueError, OSError):
            continue


def _run_subtitles_ui(project: dict) -> None:
    st.header("Transcription & subtitles")
    st.caption("Transcription uses the configured speech-to-text API. Review recognition and timing, especially for Urdu, before publishing.")
    source = st.file_uploader("Upload an audio/video source (maximum 25 MB)", type=["mp3", "wav", "m4a", "mp4", "mov"], key="transcribe_upload")
    if source:
        if source.size > 25 * 1024 * 1024:
            st.error("Transcription upload exceeds the provider's 25 MB limit.")
        else:
            try:
                project["transcription_source"] = str(save_upload(project, source.getvalue(), source.name, max_bytes=25 * 1024 * 1024).relative_to(project_media_dir(project)))
            except Exception as exc:
                st.error(f"Could not save uploaded source: {exc}")
    audio_records = assets_for(project, "voice")
    if audio_records:
        labels = [r["path"] for r in audio_records]
        selected = st.selectbox("Or transcribe saved voiceover", ["Uploaded source"] + labels)
    else:
        selected = "Uploaded source"
    language = st.selectbox("Speech language hint", ["Auto-detect", "English", "Urdu"])
    if _warn_paid("Speech transcription", "transcribe_paid") and st.button("Transcribe audio", type="primary", use_container_width=True):
        try:
            if selected != "Uploaded source":
                record = next(r for r in audio_records if r["path"] == selected)
                audio_path = resolve_asset(project, record)
            else:
                relative = project.get("transcription_source")
                if not relative:
                    raise ValueError("Upload a source file first.")
                from src.media_workspace import resolve_asset as resolve
                audio_path = resolve(project, {"path": relative})
            with st.spinner("Transcribing audio and preparing timed segments…"):
                segments = transcribe(audio_path, language={"English": "en", "Urdu": "ur"}.get(language))
            project["subtitle_segments"] = segments
            st.success(f"Transcript received: {len(segments)} segments. Review/edit below.")
        except Exception as exc:
            st.error(f"Transcription failed: {exc}")
    if project.get("subtitle_segments"):
        edited = st.data_editor(project["subtitle_segments"], num_rows="dynamic", use_container_width=True, key="subtitle_editor", column_config={"start": st.column_config.NumberColumn("Start seconds", min_value=0.0, step=0.1), "end": st.column_config.NumberColumn("End seconds", min_value=0.0, step=0.1), "text": st.column_config.TextColumn("Subtitle text")})
        project["subtitle_segments"] = edited.to_dict("records") if hasattr(edited, "to_dict") else list(edited)
        try:
            srt = to_srt(project["subtitle_segments"])
            st.download_button("Download edited subtitles (.srt)", srt.encode("utf-8-sig"), "subtitles.srt", "application/x-subrip", use_container_width=True)
        except (ValueError, TypeError) as exc:
            st.error(f"Subtitle timing needs correction: {exc}")


def _run_audio_ui(project: dict) -> None:
    st.header("Background audio & sound")
    st.caption("Create a simple local procedural tone with FFmpeg or upload audio you own/license. The procedural output is not AI-composed music or a sound library.")
    if st.button("Create procedural gentle tone bed (20 sec)", use_container_width=True):
        try:
            with st.spinner("Creating local audio asset with FFmpeg…"):
                path = generate_procedural_audio(project_media_dir(project) / f"tone_bed_{int(time.time())}.mp3", duration=20, kind="music")
            record = register_asset(project, path, kind="background_audio", metadata={"origin": "procedural FFmpeg tone", "not_ai": True})
            st.audio(path.read_bytes(), format="audio/mp3")
            st.success("Procedural tone bed created. It is not a musical composition.")
        except Exception as exc:
            st.error(f"Audio generation unavailable: {exc}")
    upload = st.file_uploader("Upload licensed background music / sound effect", type=["mp3", "wav", "m4a"], key="bg_upload")
    if upload:
        try:
            path = save_upload(project, upload.getvalue(), upload.name)
            record = register_asset(project, path, kind="background_audio", metadata={"origin": "user upload"})
            st.success("Audio asset stored in project media folder.")
        except Exception as exc:
            st.error(f"Audio upload failed: {exc}")
    for record in assets_for(project, "background_audio"):
        try:
            path = resolve_asset(project, record)
            with st.expander(f"Audio asset · {record.get('metadata', {}).get('origin', '')}"):
                st.audio(path.read_bytes())
                _asset_download(project, record, "Download audio asset")
        except (OSError, ValueError):
            continue


def _run_render_ui(project: dict) -> None:
    st.header("FFmpeg video assembly")
    st.caption("Renders actual supplied scene images into an MP4 slideshow and can mux an audio track and burn edited subtitles. This is not generated animation or a nonlinear editor.")
    scenes = sorted(project.get("scenes", []), key=lambda s: int(s.get("number", 0)))
    if not scenes:
        st.info("Create scenes first.")
        return
    images = []
    missing = []
    for scene in scenes:
        number = int(scene.get("number", 0))
        available = assets_for(project, "image", number)
        if not available:
            missing.append(number)
        else:
            try: images.append(resolve_asset(project, available[-1]))
            except (OSError, ValueError): missing.append(number)
    if missing:
        st.warning("Render requires a real saved image for every scene. Missing scene image(s): " + ", ".join(map(str, missing)))
        return
    aspect = st.selectbox("Output aspect ratio", ["16:9", "9:16", "1:1"])
    default_duration = max(1, sum(int(s.get("duration_seconds", 5)) for s in scenes))
    duration = st.number_input("Output duration in seconds", min_value=1, max_value=1800, value=min(1800, default_duration))
    voices = assets_for(project, "voice")
    backgrounds = assets_for(project, "background_audio")
    audio_choices = ["No audio"] + [f"Voice: {a['path']}" for a in voices] + [f"Background: {a['path']}" for a in backgrounds]
    audio_choice = st.selectbox("Audio track", audio_choices)
    subtitles_enabled = bool(project.get("subtitle_segments")) and st.checkbox("Burn reviewed subtitles into video", value=False)
    if st.button("Render MP4", type="primary", use_container_width=True):
        try:
            audio_path = None
            if audio_choice != "No audio":
                selected_path = audio_choice.split(": ", 1)[1]
                record = next(a for a in voices + backgrounds if a["path"] == selected_path)
                audio_path = resolve_asset(project, record)
            srt_path = None
            if subtitles_enabled:
                srt_path = write_srt(project["subtitle_segments"], project_media_dir(project) / "subtitles.srt")
            with st.spinner("Rendering with FFmpeg. This can take several minutes on a phone or small host…"):
                out = render_video(images, project_media_dir(project) / f"final_{int(time.time())}.mp4", duration_seconds=int(duration), aspect_ratio=aspect, audio_path=audio_path, srt_path=srt_path)
            record = register_asset(project, out, kind="rendered_video", metadata={"aspect_ratio": aspect, "duration_seconds": int(duration)})
            project["final_video"] = record["path"]
            st.success("MP4 render completed and saved to this project's media folder.")
            st.video(out.read_bytes())
            _asset_download(project, record, "Download rendered MP4")
        except Exception as exc:
            st.error(f"Render failed; no successful video is recorded: {exc}")
    final = assets_for(project, "rendered_video")
    if final:
        st.subheader("Rendered videos")
        for record in final:
            try:
                path = resolve_asset(project, record)
                st.video(path.read_bytes())
                _asset_download(project, record, "Download final MP4")
            except (OSError, ValueError) as exc:
                st.warning(f"Saved render unavailable: {exc}")


def _run_thumbnail_ui(project: dict) -> None:
    st.header("Thumbnail")
    st.caption("Composes a thumbnail from an actual saved scene image; the overlay is locally rendered text, not an AI-created image.")
    images = assets_for(project, "image")
    if not images:
        st.info("Generate or upload a real image before creating a thumbnail.")
        return
    image_labels = [r["path"] for r in images]
    selected = st.selectbox("Thumbnail source image", image_labels)
    title = st.text_input("Thumbnail title text", value=project.get("name", "Moral Stories Kids"), max_chars=100)
    if st.button("Create 1280 × 720 thumbnail", use_container_width=True):
        try:
            record = next(r for r in images if r["path"] == selected)
            source = resolve_asset(project, record)
            output = make_thumbnail(source, project_media_dir(project) / f"thumbnail_{int(time.time())}.jpg", title)
            created = register_asset(project, output, kind="thumbnail", metadata={"source": selected, "dimensions": "1280x720"})
            st.image(str(output), caption="Thumbnail made from selected source image", use_container_width=True)
            _asset_download(project, created, "Download thumbnail JPG")
        except Exception as exc:
            st.error(f"Thumbnail creation failed: {exc}")
    for record in assets_for(project, "thumbnail"):
        try:
            path = resolve_asset(project, record)
            st.image(str(path), caption="Saved thumbnail", use_container_width=True)
            _asset_download(project, record, "Download saved thumbnail")
        except (OSError, ValueError):
            continue


def _run_youtube_ui(project: dict) -> None:
    st.header("YouTube upload")
    st.caption("Official YouTube Data API OAuth upload. Upload is not automatic and requires explicit confirmation below.")
    status = youtube_status()
    st.write("OAuth client configuration: " + ("ready" if status["configured"] else "not configured"))
    videos = assets_for(project, "rendered_video")
    uploaded = st.file_uploader("Or select an existing final MP4 (maximum 20 GB)", type=["mp4"], key="youtube_video_upload")
    video_path = None
    if uploaded:
        try:
            video_path = save_upload(project, uploaded.getvalue(), uploaded.name, max_bytes=20 * 1024 * 1024 * 1024)
        except Exception as exc:
            st.error(f"Could not store video upload: {exc}")
    elif videos:
        selected = st.selectbox("Rendered video", [v["path"] for v in videos])
        try:
            record = next(v for v in videos if v["path"] == selected)
            video_path = resolve_asset(project, record)
        except (ValueError, OSError) as exc:
            st.error(str(exc))
    title = st.text_input("YouTube title", value=project.get("name", ""), max_chars=100)
    description = st.text_area("Description", max_chars=5000)
    tags = st.text_input("Tags (comma separated)")
    privacy = st.selectbox("Privacy", ["private", "unlisted", "public"])
    thumbs = assets_for(project, "thumbnail")
    thumbnail_path = None
    if thumbs:
        thumb_choice = st.selectbox("Thumbnail", ["No custom thumbnail"] + [t["path"] for t in thumbs])
        if thumb_choice != "No custom thumbnail":
            thumbnail_path = resolve_asset(project, next(t for t in thumbs if t["path"] == thumb_choice))
    st.warning("Uploading uses your authorized YouTube account and may publish content publicly. Verify title, description, privacy, rights, and target channel. YouTube quota applies.")
    confirm = st.checkbox("I explicitly confirm uploading this video to my YouTube channel with the selected metadata and privacy setting", key="youtube_explicit_confirm")
    if st.button("Upload to YouTube", type="primary", disabled=not confirm, use_container_width=True):
        if video_path is None:
            st.error("Choose a real MP4 file before upload.")
        else:
            progress = st.progress(0, text="Waiting for upload progress…")
            try:
                with st.spinner("Uploading video via resumable OAuth request…"):
                    result = upload_video(video_path, title=title, description=description, tags=[t.strip() for t in tags.split(",") if t.strip()], privacy=privacy, thumbnail_path=thumbnail_path, user_confirmed=confirm, progress_callback=lambda value: progress.progress(min(1.0, value), text=f"Upload progress: {value:.0%}"))
                project["youtube_upload"] = result
                st.success("Upload complete: " + result["url"])
                st.link_button("Open uploaded YouTube video", result["url"])
            except Exception as exc:
                st.error(f"YouTube upload failed: {exc}")


def render_media_studio() -> None:
    """Render integrated media studio for active Streamlit project."""
    st.title("Media production studio")
    st.caption("Connect real providers, generate scene assets, edit subtitles, assemble a video, and optionally upload after explicit confirmation.")
    if "project" not in st.session_state:
        st.session_state.project = {"id": None, "name": "Untitled project", "status": "Draft", "story": "", "script": "", "scenes": [], "characters": [], "settings": {}}
    project = st.session_state.project
    project.setdefault("media_assets", [])
    project.setdefault("video_jobs", {})
    _status()
    st.divider()
    tabs = st.tabs(["1 · Images", "2 · Video", "3 · Voice", "4 · Subtitles", "5 · Audio", "6 · Render", "7 · Thumbnail", "8 · Upload"])
    with tabs[0]: _run_image_ui(project)
    with tabs[1]: _run_video_ui(project)
    with tabs[2]: _run_voice_ui(project)
    with tabs[3]: _run_subtitles_ui(project)
    with tabs[4]: _run_audio_ui(project)
    with tabs[5]: _run_render_ui(project)
    with tabs[6]: _run_thumbnail_ui(project)
    with tabs[7]: _run_youtube_ui(project)
    project["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st.session_state.project = project
    st.caption("Generated assets are saved under CREATOR_STUDIO_MEDIA_DIR using project-scoped folders. Save the project in Projects or download its JSON backup to preserve references.")
