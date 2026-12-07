# AI Creator Studio

A mobile-friendly Streamlit workspace for planning YouTube content. The existing project was audited before changes; the useful Streamlit direction and production-planning concept have been retained while repairing its package structure and clarifying which capabilities are real.

## Repository audit

- **Architecture:** Python + Streamlit is appropriate for this lightweight creator-planning MVP and works in mobile browsers.
- **Broken import:** the original `app.py` imported `src.story_engine` and `src.exporter`, but those modules were at repository root and no `src/` package existed. The app could fail at startup. This update adds a real `src` package and reusable modules.
- **Existing UI scope:** the original app generated a basic plan but lacked topic/keyword research, story/script workflow, editable scene planning, project recovery, tests, and deployment guidance.
- **Dependencies:** Streamlit was the only runtime dependency. We keep it as the only required dependency; YouTube calls use Python's standard library.
- **Configuration:** the original devcontainer command was difficult to verify and disabled browser protections. The updated configuration uses standard Streamlit settings and does not disable security protections.
- **Binary archive:** `AI-Video-Generator-Starter-MVP.zip` is retained as a legacy artifact; it is not required to run the app. Review/remove it separately if it is no longer needed.
- **Scope honesty:** this is not yet a full AI media-generation or editing SaaS. No image, video, audio, LLM, account, or payment provider is represented as connected.

## Implemented now (Phase 1 + practical Phase 2 foundation)

- Responsive Streamlit dashboard, sidebar workflow status, and mobile-friendly controls.
- Topic brainstorming, with actual YouTube popular-chart results only when `YOUTUBE_DATA_API_KEY` is configured. API errors and missing credentials are explicit.
- Niche keyword phrase suggestions without made-up search volume, competition, or rankings.
- English and Urdu structured story drafts, script templates, and editable scene breakdowns.
- Scene image/video prompts, camera, lighting, sound and continuity notes. These are text plans, not generated media.
- JSON project backup/restore and local project persistence when the hosting filesystem is persistent.
- Markdown/script exports and core unit tests.

Story and script generation in this release is deterministic template-based drafting, not an LLM. Do not treat it as factual or publish without review.

## Run locally

Requires Python 3.10+ (3.11 recommended).

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the URL printed by Streamlit. To run tests:

```bash
python -m unittest discover -s tests -v
```

## Optional live YouTube chart data

1. Enable YouTube Data API v3 for a Google Cloud project and create an API key with appropriate restrictions.
2. Set `YOUTUBE_DATA_API_KEY` in your shell or host's secret manager. Do not commit credentials.
3. Restart the app and run topic research. The research panel will show chart items with links when the API call succeeds. This is a popular chart snapshot, not predictive trend analysis; API quotas apply.

Copy `.env.example` as a reference only. The app does not load `.env` automatically, and `.env` must remain untracked.

## Deployment

For Streamlit Community Cloud, select this repository, set the app entry point to `app.py`, and configure `YOUTUBE_DATA_API_KEY` under app secrets if using live chart data. Use the root `requirements.txt` for dependencies. The repository includes `.streamlit/config.toml` for a headless server.

The local JSON store is `data/projects` by default. Hosted filesystems may be ephemeral; configure `CREATOR_STUDIO_DATA_DIR` to a persistent mounted volume where available. Always use project JSON download/restore for backups. Android browser support follows Streamlit's responsive web UI; test on the target device and deployment before production use.

## Current limitations and roadmap

Not implemented: connected generative AI, keyword/search-volume analytics, images, text-to-video, TTS, voice cloning, transcription/subtitles, music licensing catalog, FFmpeg timeline editor, YouTube upload, user accounts, billing, and production-grade multi-user persistence. Provider integrations, consent flows, billing, and media processing should be separate phases with security review and provider-specific tests.

## Security and responsible use

- Keep API keys in environment variables or the deployment secret manager; never in frontend code or Git.
- Treat imported project JSON as untrusted input. Avoid uploading sensitive personal data.
- Use only authorized/licensed images, audio, and video. Voice cloning must require explicit speaker authorization.
- YouTube API key requests are made server-side; never expose keys in generated exports.

## Project layout

```text
app.py                     Streamlit entry point
src/story_engine.py        Story, script, scene planning
src/research.py            Transparent keyword ideas and optional YouTube API client
src/project_store.py       Local JSON project persistence
src/exporter.py            Markdown export helpers
tests/test_core.py         Core logic tests
.streamlit/config.toml     Streamlit server configuration
.env.example               Environment variable reference
```
