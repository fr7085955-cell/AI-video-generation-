# AI Creator Studio

Streamlit workspace for Moral Stories Kids. The main sidebar now includes **Media Production** alongside research, story/script, characters, scenes, projects, and settings. Media generation and rendering operate on real provider/local assets; prompts are not treated as media.

## Run and test

Python 3.10+ recommended. Install Python requirements, install FFmpeg separately for audio/render, and start:

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows: .venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
python -m unittest discover -s tests -v
```

Streamlit's multipage navigation discovers `pages/1_Media_Production.py`; the main sidebar also links to it and has a Media Production route. Android uses a single-column workflow selector rather than a wide tab strip.

## Optional server-side provider configuration

The app does not load `.env` automatically. Set values in server environment or Streamlit's protected deployment secrets. Never paste secrets into UI fields or commit secret files.

```text
OPENAI_API_KEY                 images, speech, transcription; optionally LLM
AI_PROVIDER                    openai_compatible (optional LLM)
OPENAI_BASE_URL                HTTPS OpenAI-compatible endpoint
OPENAI_MODEL                   LLM model
OPENAI_IMAGE_MODEL             image model
OPENAI_TTS_MODEL               speech model
OPENAI_TRANSCRIPTION_MODEL     transcription model
REPLICATE_API_TOKEN            async video jobs
REPLICATE_VIDEO_MODEL          owner/model; must accept prompt and duration
YOUTUBE_DATA_API_KEY           optional official chart research
YOUTUBE_OAUTH_CLIENT_JSON      OAuth web-client JSON stored as a server secret
YOUTUBE_OAUTH_REDIRECT_URI     public HTTPS Streamlit app URL, registered at Google
YOUTUBE_TOKEN_FILE             optional private local token JSON (local deployments)
CREATOR_STUDIO_DATA_DIR        project metadata directory
CREATOR_STUDIO_MEDIA_DIR       generated/uploaded media root
```

For YouTube OAuth, enable YouTube Data API v3, create a Web application OAuth client, register the exact HTTPS app URL as an authorized redirect URI, configure `YOUTUBE_OAUTH_CLIENT_JSON` and `YOUTUBE_OAUTH_REDIRECT_URI`, and authorize from Media Production. Tokens from web OAuth are held in Streamlit session state, not exposed to the UI. Reauthorization may be required after session reset. Do not rely on local browser callback servers in hosted deployments.

## Workflow and honest provider behavior

Research → Story → Script → Characters → Scenes → **Media Production**: generate images per scene; submit/poll Replicate jobs; generate MP3 voice; transcribe and edit subtitle segments; create a simple FFmpeg procedural tone or upload licensed audio; render a slideshow MP4 from real images; make a thumbnail from a real image; preview/download final MP4; optionally upload via OAuth after explicit confirmation.

- LLM offline templates are not AI. Image, TTS, transcription, and video are real provider calls only when credentials are set and calls succeed.
- Replicate is asynchronous. Status polling is user-driven. Video URL output may be provider-hosted and expire; model schema and price vary.
- Audio tone generation is procedural, not AI-composed music. FFmpeg assembly is a still-image slideshow with hard cuts, not motion generation or a nonlinear editor.
- Subtitles require real transcription for ASR; manual SRT formatting is local. Review Urdu recognition/timing.
- Thumbnail is locally composed text on a real image, not generated artwork.
- YouTube upload uses official OAuth and requires a separate explicit confirmation; uploads can consume quota and public uploads publish immediately.

## Persistence and deployment constraints

Project JSON stores metadata, job status, and **relative** media asset references. Generated files are stored under `CREATOR_STUDIO_MEDIA_DIR/<project UUID>`. For restart-safe persistence, mount both `CREATOR_STUDIO_DATA_DIR` and `CREATOR_STUDIO_MEDIA_DIR` on durable private storage with backup and appropriate access controls. Streamlit Community Cloud's local filesystem is generally not a durable media store; assets can disappear on restart/redeploy. Use a private persistent volume/object store for production and adapt asset storage before multi-user use. Project save button writes metadata; media asset files themselves remain on the media volume.

## Costs and required accounts

- OpenAI API key: Images, speech, transcription, optional LLM. Paid usage/account eligibility depends on model, image quality, and audio length; check current provider dashboard. No reliable cost estimate is presented.
- Replicate token + selected model: video. Model access, schema, runtime and pricing vary; check model page. UI warns before request and restricts duration to 10 seconds.
- Google Cloud OAuth client: YouTube upload. API project/quota and OAuth verification/testing restrictions may apply.
- YouTube Data API key: optional chart snapshots. No search volume, difficulty, competitor rank or interest metric is fabricated.
- FFmpeg and Pillow: local/free software dependencies (FFmpeg must be installed separately); rendering still consumes CPU, disk and bandwidth.

No keys are needed for offline story templates, project editing, local thumbnail composition from supplied images, and subtitle formatting. Provider availability does not guarantee successful generation.

## Security and production limitations

Never store tokens in source control or project exports. Use restricted secret access, rotate leaked credentials, and avoid sending identifying child data to external APIs. Current app is single-user/local JSON-oriented; it does not include user auth, a secure multi-tenant token vault, object storage, background workers, automatic job polling, provider cost accounting, video URL archival, or a full editing timeline. Configure model schema carefully. Live paid calls/OAuth and end-to-end rendering require deployment-specific credentials/assets and are not proven by mocked unit tests.
