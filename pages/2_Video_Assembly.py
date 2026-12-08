"""Scene video preview/download and mixed-media final assembly page."""
from __future__ import annotations

import time
import streamlit as st

from src.media_pipeline import render_video, write_srt
from src.media_providers import get_video_job
from src.media_workspace import assets_for, project_media_dir, register_asset, resolve_asset
from src.project_store import save_project
from src.video_download import download_video_output

st.set_page_config(page_title="Video Assembly · AI Creator Studio", page_icon="🎞️", layout="wide")
st.title("Video assembly & scene review")
st.caption("Review each real generated clip, download Replicate outputs into project storage, then render an ordered mix of video clips and still-image scenes.")
project = st.session_state.get("project")
if not isinstance(project, dict):
    st.info("Open or create a project in the main Creator Studio first.")
    st.stop()
project.setdefault("media_assets", [])
project.setdefault("video_jobs", {})
scenes = project.get("scenes", [])
if not scenes:
    st.info("Create scenes in Creator Studio before assembling a video.")
    st.stop()


def _scene_number(scene):
    return int(scene.get("number", 0))


st.subheader("Scene assets")
for scene in sorted(scenes, key=lambda item: int(item.get("render_order", item.get("number", 0)))):
    number = _scene_number(scene)
    videos = assets_for(project, "video_clip", number)
    images = assets_for(project, "image", number)
    with st.expander(f"Scene {number}: {scene.get('title', 'Scene')} · {scene.get('duration_seconds', 5)} sec", expanded=bool(videos)):
        job = project.get("video_jobs", {}).get(str(number), {})
        if job.get("status") == "succeeded" and not videos:
            if st.button("Refresh Replicate output", key=f"assembly_poll_{number}"):
                try:
                    latest = get_video_job(job["id"])
                    job.update({"status": latest.get("status", "unknown"), "output": latest.get("output"), "error": latest.get("error")})
                    project["video_jobs"][str(number)] = job
                    st.session_state.project = project
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not refresh job: {exc}")
        if job.get("status") == "succeeded" and not videos:
            output = job.get("output")
            candidates = output if isinstance(output, list) else [output]
            output_url = next((value for value in candidates if isinstance(value, str)), None)
            if output_url and st.button("Download generated clip to project", key=f"assembly_download_{number}", type="primary"):
                try:
                    with st.spinner("Validating and saving Replicate MP4 output…"):
                        target = project_media_dir(project) / f"scene_{number}_replicate_{int(time.time())}.mp4"
                        path = download_video_output(output_url, target)
                        record = register_asset(project, path, kind="video_clip", scene_number=number, metadata={"provider": "Replicate", "prediction_id": job.get("id")})
                    job["downloaded_asset"] = record["path"]
                    project["video_jobs"][str(number)] = job
                    st.session_state.project = project
                    st.success("Validated MP4 saved in this project's media directory.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Video download failed; no asset was registered: {exc}")
        if videos:
            for record in videos:
                try:
                    path = resolve_asset(project, record)
                    st.video(path.read_bytes())
                    st.download_button("Download scene video", path.read_bytes(), file_name=path.name, mime="video/mp4", key=f"scene_video_dl_{number}_{record['path']}")
                except Exception as exc:
                    st.warning(f"Scene video unavailable: {exc}")
        elif images:
            try:
                record = images[-1]
                st.image(resolve_asset(project, record), caption="Still-image fallback for this scene", use_container_width=True)
            except Exception as exc:
                st.caption(f"Scene image unavailable: {exc}")
        else:
            st.warning("No downloaded video or generated image is available for this scene.")

st.divider()
st.subheader("Timeline order and scene durations")
rows = [{"scene_number": _scene_number(scene), "order": int(scene.get("render_order", index + 1)), "duration_seconds": max(1, int(scene.get("duration_seconds", 5))), "title": scene.get("title", "Scene")} for index, scene in enumerate(scenes)]
timeline = st.data_editor(rows, key=f"assembly_timeline_{project.get('id', 'unsaved')}", hide_index=True, use_container_width=True, num_rows="fixed", disabled=["scene_number", "title"], column_config={"order": st.column_config.NumberColumn("Order", min_value=1, max_value=50, step=1), "duration_seconds": st.column_config.NumberColumn("Duration (seconds)", min_value=1, max_value=1800, step=1)})
timeline_rows = timeline.to_dict("records") if hasattr(timeline, "to_dict") else list(timeline)
try:
    by_number = {int(row["scene_number"]): row for row in timeline_rows}
    ordered_scenes = sorted(scenes, key=lambda scene: (int(by_number[_scene_number(scene)]["order"]), _scene_number(scene)))
    scene_durations = [int(by_number[_scene_number(scene)]["duration_seconds"]) for scene in ordered_scenes]
    if len(set(int(row["order"]) for row in timeline_rows)) != len(timeline_rows):
        st.warning("Timeline order values should be unique; ties currently resolve by scene number.")
except (KeyError, TypeError, ValueError):
    st.error("Timeline order and duration values must be valid whole numbers.")
    ordered_scenes, scene_durations = scenes, [max(1, int(scene.get("duration_seconds", 5))) for scene in scenes]

if st.button("Save timeline to project", key="assembly_save_timeline"):
    for index, scene in enumerate(ordered_scenes):
        row = by_number[_scene_number(scene)]
        scene["render_order"] = int(row["order"])
        scene["duration_seconds"] = int(row["duration_seconds"])
    st.session_state.project = project
    try:
        project["id"] = save_project(project)
        st.success("Timeline saved with the project.")
    except Exception as exc:
        st.error(f"Timeline updated in this session but metadata could not be saved: {exc}")

available_audio = assets_for(project, "voice") + assets_for(project, "background_audio")
audio_options = ["No audio"] + [f"{record['kind']}: {record['path']}" for record in available_audio]
audio_choice = st.selectbox("Audio track", audio_options, key="assembly_audio_choice")
loop_music = False
if audio_choice != "No audio":
    selected_record = next(record for record in available_audio if f"{record['kind']}: {record['path']}" == audio_choice)
    loop_music = selected_record.get("kind") == "background_audio" and st.checkbox("Loop background audio to cover the full timeline", value=True)
subtitles_available = bool(project.get("subtitle_segments"))
burn_subtitles = subtitles_available and st.checkbox("Burn reviewed subtitles into the video")
aspect = st.selectbox("Output aspect ratio", ["16:9", "9:16", "1:1"], key="assembly_aspect")
if st.button("Render final MP4", type="primary", use_container_width=True):
    try:
        ordered_scenes = sorted(scenes, key=lambda scene: (int(by_number[_scene_number(scene)]["order"]), _scene_number(scene)))
        scene_durations = [int(by_number[_scene_number(scene)]["duration_seconds"]) for scene in ordered_scenes]
        paths, kinds = [], []
        missing = []
        for scene in ordered_scenes:
            number = _scene_number(scene)
            video_assets = assets_for(project, "video_clip", number)
            image_assets = assets_for(project, "image", number)
            candidate = video_assets[-1] if video_assets else image_assets[-1] if image_assets else None
            if candidate is None:
                missing.append(str(number))
                continue
            paths.append(resolve_asset(project, candidate))
            kinds.append("video" if candidate.get("kind") == "video_clip" else "image")
        if missing:
            raise ValueError("Every scene needs a real generated video clip or image. Missing scenes: " + ", ".join(missing))
        audio_path = None
        if audio_choice != "No audio":
            audio_path = resolve_asset(project, selected_record)
        srt_path = write_srt(project["subtitle_segments"], project_media_dir(project) / "subtitles.srt") if burn_subtitles else None
        total = sum(scene_durations)
        with st.spinner("FFmpeg is assembling the scene timeline; runtime depends on duration and CPU…"):
            result = render_video(paths, project_media_dir(project) / f"final_{int(time.time())}.mp4", duration_seconds=total, aspect_ratio=aspect, audio_path=audio_path, srt_path=srt_path, media_types=kinds, scene_durations=scene_durations, loop_audio=loop_music)
        record = register_asset(project, result, kind="rendered_video", metadata={"aspect_ratio": aspect, "duration_seconds": total, "scene_order": [_scene_number(scene) for scene in ordered_scenes], "scene_media_types": kinds})
        project["final_video"] = record["path"]
        st.session_state.project = project
        st.success(f"MP4 assembled ({total} seconds; {len(paths)} scenes).")
        st.video(result.read_bytes())
        st.download_button("Download final MP4", result.read_bytes(), file_name=result.name, mime="video/mp4", key=f"assembly_final_{record['path']}")
    except Exception as exc:
        st.error(f"Render failed; no successful output was recorded: {exc}")

for record in assets_for(project, "rendered_video"):
    try:
        path = resolve_asset(project, record)
        with st.expander(f"Previous final render · {record.get('created_at', '')}"):
            st.video(path.read_bytes())
            st.download_button("Download MP4", path.read_bytes(), file_name=path.name, mime="video/mp4", key=f"previous_render_{record['path']}")
    except Exception as exc:
        st.caption(f"Previous render unavailable: {exc}")

st.session_state.project = project
