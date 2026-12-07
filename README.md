# AI Creator Studio

A mobile-friendly Streamlit workspace for **Moral Stories Kids** to plan Urdu and English children's story videos. Existing research, story, scene-planning, character-bible, project save/restore, and export workflows remain available.

## Real provider integrations

### LLM story generation (optional)

A server-side OpenAI-compatible Chat Completions adapter is included for story drafting. No SDK or paid key is required to run the app: without configuration it uses the local deterministic template fallback, explicitly labeled as offline. When configured, generation sends the story brief to the provider and labels the returned draft with the model used. Provider outages fall back with an explicit notice; never treat fallback output as AI-generated.

Configure secrets as host environment variables (or in Streamlit secrets, exported to process environment by your deployment):

```bash
AI_PROVIDER=openai_compatible
OPENAI_API_KEY=your-server-side-secret
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

Compatible providers may use their documented HTTPS base URL. Remote plain HTTP is rejected to avoid sending credentials in cleartext. The API key is never included in the UI or exports. LLM calls can incur provider charges. Confirm provider pricing, quotas, data-retention terms, and child-data requirements before enabling it. This adapter does not provide a reliable cost estimate.

### Optional YouTube chart results

Enable YouTube Data API v3 and set `YOUTUBE_DATA_API_KEY` in server secrets. Returned popular chart items are real API data, not predictions. Without a configured key, only clearly labeled brainstorming prompts are shown.

## Current features

- Dashboard metrics, production progress, recent projects, workflow quick actions, and settings.
- Kids moral story research ideas and heuristic keyword phrases. Search volume, difficulty, competitor ranks, and audience interest are **unavailable** without an analytics provider; no metrics are invented.
- English/Urdu story drafts with hook, setup, conflict, suspense, twist, climax, emotional ending, and moral. Configured LLM generation with honest offline fallback.
- Scriptwriting, character references, and per-scene camera, lighting, image/video prompt and continuity planning.
- Local JSON save/restore and complete TXT/JSON downloads.

## Not integrated (shown honestly as unavailable)

No image generation, text/image-to-video provider, TTS/audio generation, speech transcription, synchronized subtitles, FFmpeg timeline/render pipeline, YouTube OAuth/upload, thumbnail image generation, or competitor/keyword analytics provider is connected. Scene image/video prompts are text only, not generated media or previews. A "completed" project status is user workflow metadata, not evidence that a video was rendered or uploaded. Voice cloning is not included; any future integration must require explicit consent.

These provider-dependent systems are separate integrations with distinct API credentials, cost/consent/security requirements, asynchronous job state, and deployment needs. No paid provider is represented as available until actually configured and tested.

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

Run automated tests:

```bash
python -m unittest discover -s tests -v
```

## Deploy (Streamlit Community Cloud)

1. Push the feature branch to GitHub and create an app from it; choose `app.py`.
2. Add optional provider settings only in the deployment secret manager. Never commit `.env` or API keys.
3. Install dependencies from `requirements.txt` and deploy.
4. Use TXT/JSON exports for backups because the host filesystem may be ephemeral; configure `CREATOR_STUDIO_DATA_DIR` to persistent storage if available.
5. Test Urdu text rendering and the responsive layout on the target mobile device.

## Security and responsible use

- LLM/API calls are made server-side. Restrict key permissions and rotate exposed keys immediately.
- LLM providers can retain prompts; do not send private or identifiable children's data. Review provider data policies.
- Keep imported project JSON and exports free of sensitive personal information.
- Review story quality, child-appropriate content, language, licenses, and factual claims before publication.
- Future voice cloning must require explicit speaker consent. Do not upload without a clear user confirmation step.
