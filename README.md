# AI Creator Studio

A mobile-friendly Streamlit workspace for **Moral Stories Kids** to plan Urdu and English children's story videos. It preserves the existing research, story, scene-planning, project save/restore, and export workflows while adding a structured character bible and complete production-package exports.

## What works today

- Dashboard metrics for total projects, completed videos, and drafts, plus workflow progress, quick actions, recent projects, and production history.
- Research brainstorming for kids' moral stories, Urdu/English stories, bedtime stories, fantasy/adventure, emotional stories, and 3D cartoon concepts.
- Optional real YouTube popular-chart results when `YOUTUBE_DATA_API_KEY` is configured. Without it, results are clearly labeled brainstorming ideas.
- Keyword phrase suggestions and heuristic search intent. **Search volume, keyword difficulty, competitor rankings, and audience-interest measurements are unavailable** unless a reliable analytics provider is separately integrated; this app does not invent them.
- Structured English and Urdu story drafts containing a title, hook, introduction, conflict, suspense, twist, climax, emotional ending, and moral.
- Editable voiceover scripts with narrator direction, character dialogue cues, emotional delivery, pauses, transitions, and sound suggestions.
- A character bible with name, age, appearance, outfit/colors, personality, and voice direction, reused in visual prompts for consistency.
- Scene-by-scene production notes with duration, action, camera, lighting, background, narration/dialogue, continuity, image prompts, and video prompts.
- Local JSON save/restore (where persistent storage is available), TXT and JSON complete-package downloads, and editable scene/script fields.
- No paid API key is required to use story, script, character, scene, or export features.

## Important provider limitations

This version uses a deterministic local drafting engine. It does **not** call an LLM and cannot guarantee literary originality, factual accuracy, or non-repetition. Image/video prompts are text only. Image generation, video rendering, voiceover audio/TTS, subtitles, YouTube upload, competitor research, keyword volume/difficulty, and audience analytics are not connected. Dashboard "Completed videos" is a project status users can set; it does not mean a video was rendered or uploaded.

## Run locally

Requires Python 3.10+ (Python 3.11 recommended).

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit. Run the tests:

```bash
python -m unittest discover -s tests -v
```

## Optional YouTube chart data

1. Enable YouTube Data API v3 for a Google Cloud project and create a restricted API key.
2. Set `YOUTUBE_DATA_API_KEY` in your shell or hosting secret manager; never commit the key.
3. Restart the app and use **Research**. The app shows official popular-chart results when the API call works; chart order is not a forecast and YouTube API quotas apply.

No API key is needed for all local story production features. `.env.example` is a reference; the application does not load it automatically.

## Deploy with Streamlit Community Cloud

1. Push the repository branch to GitHub.
2. In Streamlit Community Cloud, create an app from the repository and select `app.py` as the entry point.
3. Add `YOUTUBE_DATA_API_KEY` under app secrets only if optional YouTube chart data is desired.
4. Install dependencies from `requirements.txt` and deploy.
5. Use TXT/JSON exports for backups: the app host filesystem may be ephemeral. If your host offers persistent storage, set `CREATOR_STUDIO_DATA_DIR` to its mounted path.

Mobile layout uses Streamlit's responsive components and compact CSS. Validate on your target phone/browser before production use.

## Project layout

```text
app.py                     Streamlit dashboard and workflows
src/story_engine.py        Local story, script, and scene drafting
src/research.py            Transparent keyword ideas and optional YouTube chart lookup
src/project_store.py       Local JSON project persistence
src/exporter.py            Complete TXT, JSON, and Markdown exports
tests/test_core.py         Core logic tests
.streamlit/config.toml     Streamlit server configuration
.env.example               Optional environment-variable reference
```

## Responsible use and security

- Keep API keys in environment variables or deployment secrets, never in source control or browser code.
- Treat imported JSON as user-provided data; do not include sensitive personal information.
- Only use properly licensed images, video, music, and sound. Voice cloning requires explicit speaker authorization and is not included.
- Review stories, scripts, child-appropriate content, language quality, and any factual claims before publication.
