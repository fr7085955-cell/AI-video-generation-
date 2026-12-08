# AI Creator Studio

Streamlit workspace for planning, writing, and producing Urdu or English story videos. It combines story/script planning, character and scene prompts, optional provider-backed media generation, project-scoped asset storage, local FFmpeg assembly, and optional explicitly confirmed YouTube uploads. A capability is shown as available only when the required configuration is present; credentials do not guarantee provider access or successful output.

## Run and test

Python 3.10+ is recommended. FFmpeg is an external system dependency (including FFmpeg's `libass` support for burned-in subtitles). Install Python dependencies and start the app:

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
# Install FFmpeg separately; verify with: ffmpeg -version
streamlit run app.py
python -m unittest discover -s tests -v
```

Streamlit discovers the multipage tools under `pages/`. Use **Media Production** to generate scene images, submit/poll Replicate jobs, create speech, transcribe audio, edit subtitles, and manage assets. Use **Video Assembly** to download finished Replicate clips into the project, preview/download each clip, set scene order and durations, combine video clips with image-slideshow fallbacks, synchronize an optional audio track, and render/download a final MP4. The video assembly page shares project state with the main app.

## Optional server-side provider configuration

The app does not load `.env` automatically. Set values in the server environment or Streamlit's protected deployment secrets. Never paste secrets into UI fields or commit secret files.

```text
OPENAI_API_KEY                 images, speech, transcription; optionally LLM
AI_PROVIDER                    openai_compatible (optional LLM)
OPENAI_BASE_URL                HTTPS OpenAI-compatible endpoint
OPENAI_MODEL                   LLM model
OPENAI_IMAGE_MODEL             image model
OPENAI_TTS_MODEL               speech model
OPENAI_TRANSCRIPTION_MODEL     transcription model
REPLICATE_API_TOKEN            asynchronous video jobs
REPLICATE_VIDEO_MODEL          owner/model; model must accept prompt and duration
YOUTUBE_DATA_API_KEY           optional official chart research
YOUTUBE_OAUTH_CLIENT_JSON      raw Google OAuth client JSON or {"web": {...}} wrapper
YOUTUBE_OAUTH_REDIRECT_URI     public HTTPS Streamlit URL registered at Google
YOUTUBE_TOKEN_FILE             optional private local token JSON (local deployments)
CREATOR_STUDIO_DATA_DIR        project metadata directory
CREATOR_STUDIO_MEDIA_DIR       generated/uploaded media root
```

For YouTube OAuth, enable YouTube Data API v3, create a Web application OAuth client, register the exact HTTPS app URL as an authorized redirect URI, and configure the client JSON and redirect URI as protected server secrets. Both Google's direct client object and the normal `web`/`installed` wrapper are accepted. OAuth tokens remain in the current Streamlit session when using web OAuth; do not export or commit tokens. Upload requires a separate explicit confirmation and may publish publicly depending on the selected privacy setting.

## What works and what does not

- Story and script drafting can use a configured OpenAI-compatible LLM; otherwise deterministic offline templates are clearly labeled and are not represented as AI-generated. Research fallback keywords are heuristics, not search-volume or competition measurements.
- Image generation, speech synthesis, transcription, and Replicate video generation call the configured external providers. Provider models, supported languages, schemas, availability, pricing, and quotas vary. Urdu text is passed to the configured speech provider and Urdu transcription requests use the `ur` language hint; review pronunciation, recognition, and subtitle timing manually. Actual Urdu quality depends on the selected provider/model and is not guaranteed by this app.
- Replicate output download accepts HTTPS URLs on `replicate.delivery` and its subdomains only, validates MP4 content and size, and stores the result in the current project's media folder. Provider-generated output can expire before download. This does not upload local images to Replicate; model inputs must match the configured provider schema.
- Video Assembly uses an actual downloaded scene video when one exists, otherwise it uses the latest scene still as a static slideshow segment. Clips are trimmed to scene duration; shorter clips hold their final frame. Scene order and durations are editable. Rendering is a deterministic FFmpeg concatenation with hard cuts, not a nonlinear editor; it does not synthesize motion for still images or create cinematic transitions.
- A selected audio track is synchronized from the beginning of the timeline and padded with silence or trimmed to match the video duration. Background tracks can be looped. Subtitle SRT is editable and can be burned in; subtitle transcription is provider-generated only when configured. Install suitable fonts for Urdu glyphs and shaping support in the FFmpeg/libass runtime and inspect the rendered result.
- Background tone generation is procedural, not AI-composed music. Use licensed or original audio and media.
- Thumbnails are locally composed title overlays on a real supplied/generated image, not generated artwork.
- YouTube upload uses the official API and OAuth. API quota, account eligibility, OAuth consent-screen status, and public visibility are governed by Google/YouTube settings.

## Persistence and deployment

Project JSON stores metadata and relative asset references. Generated and downloaded files are stored under `CREATOR_STUDIO_MEDIA_DIR/<project UUID>`. Mount both `CREATOR_STUDIO_DATA_DIR` and `CREATOR_STUDIO_MEDIA_DIR` on persistent, private storage if data must survive restarts. The included Streamlit configuration is a basic server config, not a production security boundary. Protect the app, restrict secret access, use HTTPS for OAuth callbacks, set resource limits, and back up media separately. This app is a single-user workspace and does not provide multi-user authorization or tenant isolation.

The devcontainer installs Python requirements but FFmpeg must also be installed in the environment. No automatic deployment or YouTube upload occurs.

## Costs and required accounts

- OpenAI API key: image, speech, transcription, and optional LLM calls can incur charges.
- Replicate token and a compatible configured model: video calls and model output download; runtime and pricing depend on model.
- Google OAuth client and YouTube Data API: upload access and quota; OAuth verification/testing limits may apply.
- FFmpeg and Pillow: local software dependencies. Rendering consumes CPU, disk, and bandwidth.

Check current provider dashboards and model documentation for costs, quotas, and language support. No reliable cost estimate is generated by this app. Offline story templates, project editing, local thumbnail composition, and subtitle formatting do not require provider API keys.
