# AI Creator Studio

A mobile-friendly Streamlit production workspace for **Moral Stories Kids**. Existing research, story/script, character-bible, project persistence, and export features remain in the main app. Provider-backed production actions are available from the automatically discovered **Media Production** page.

## Media Production page: exact setup

### 1. Install Python dependencies

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
```

Install FFmpeg separately and ensure `ffmpeg` is on `PATH`. Rendering/audio are local; pip does not install the FFmpeg executable.

### 2. Configure optional provider credentials server-side

Copy `.env.example` as a reference. The application does not automatically load `.env`. Use your shell environment or deployment secret manager; never enter keys into the app or commit them.

```bash
export OPENAI_API_KEY="..."                 # Images, speech, transcription; optionally LLM
export OPENAI_IMAGE_MODEL="gpt-image-1"
export OPENAI_TTS_MODEL="gpt-4o-mini-tts"
export OPENAI_TRANSCRIPTION_MODEL="whisper-1"
export REPLICATE_API_TOKEN="..."             # Async video jobs
export REPLICATE_VIDEO_MODEL="owner/model"    # Verify live model input schema first
export YOUTUBE_CLIENT_SECRETS_FILE="/private/oauth-client.json"
export YOUTUBE_TOKEN_FILE="/private/youtube-token.json"
export CREATOR_STUDIO_MEDIA_DIR="/persistent/private/media"
export CREATOR_STUDIO_DATA_DIR="/persistent/private/projects"
```

For an optional real LLM story provider, additionally set `AI_PROVIDER=openai_compatible`, `OPENAI_BASE_URL=https://api.openai.com/v1`, and `OPENAI_MODEL` to an account-enabled model. Without LLM settings the app uses the explicitly labeled offline story fallback. YouTube chart research separately needs `YOUTUBE_DATA_API_KEY`.

### 3. Start the app

```bash
streamlit run app.py
```

Use the **Media Production** navigation page. Create research/story/scenes in the original app, then open that page. Streamlit shares session state between the main page and multipage pages. Generated files are stored under a UUID-scoped project directory; save project JSON or use the existing project save feature to preserve media references. For deployment, use private persistent storage: hosted local disks can be ephemeral.

## Integrated UI workflow

1. Generate real images scene-by-scene after reviewing prompts and confirming the cost warning.
2. Start video jobs; refresh asynchronous job status. Successful outputs are playable provider URLs. A new job can incur new charges.
3. Generate actual voiceover MP3 from the full script or per-scene narration; listen and download.
4. Upload a source or select saved voice audio, transcribe, edit timed segments, export SRT.
5. Create a procedural FFmpeg tone bed or upload licensed background audio.
6. Render a real MP4 slideshow using a real image for every scene; optionally add an audio file and burn reviewed SRT.
7. Create a 1280×720 thumbnail from an actual saved image.
8. Review video metadata/privacy and check the explicit confirmation box before official OAuth upload.

The UI uses stacked/expandable scene controls, native Streamlit media players, tabs, and responsive components intended for phone browsers.

## Provider costs and limitations

- **OpenAI images, TTS, transcription, and optional LLM:** account/API access and charges depend on the enabled model, quality, duration, and current pricing. Check the provider console. The app warns before paid image, speech, transcription calls but cannot estimate a reliable universal charge.
- **Replicate video:** model availability/schema and pricing vary. Configure an owner/model slug whose current schema accepts `prompt` and `duration`; the app requests at most 10 seconds and warns before starting jobs. Output/processing is asynchronous and must be polled.
- **YouTube OAuth:** requires a Google Cloud OAuth client configured for YouTube Data API v3, local/private client and token files, quota, and potentially Google app verification/testing restrictions. Upload requires explicit confirmation; uploads can consume quota. Do not expose OAuth token files.
- **FFmpeg:** free/open source under its license, but deployment must install a compatible FFmpeg build/codecs (libx264 for current renderer). CPU, storage, and bandwidth still cost resources. Rendering is a slideshow/assembly with hard cuts, not motion generation or a nonlinear timeline editor.
- **Procedural audio:** local tone generation only; not AI music or sound-effects generation. Upload licensed assets for production sound.
- **Urdu:** API voice/transcription language quality and availability vary. Review every output manually. Current provider voice list does not promise Urdu-specific male/female voices.
- **Safety:** voice cloning is not offered. Do not send sensitive child data to AI providers. Use licensed/authorized media.

No API key is required to use the offline story workflow, manually edit scenes, create local thumbnails from supplied images, export SRT from segments, or manage project files. Provider status indicates credentials/configuration, not successful access.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests mock external provider boundaries and do not spend money. Live provider generation, OAuth consent/upload, Replicate model compatibility, and full FFmpeg rendering need real credentials/assets and are not represented as tested by unit tests.
