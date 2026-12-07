# AI Creator Studio — media production integrations

## Repository inspection and current boundary

The existing Streamlit app already has dashboard, research, Urdu/English story/script drafting, character bible, scene prompt planning, local JSON persistence, and project exports. Its prior media functions were prompts only; image/video/audio generation, subtitles, rendering, thumbnails, and YouTube OAuth upload were missing. The existing app entry point and workflows remain in place. New media modules are isolated and can be consumed from Streamlit without exposing keys in browser code.

## Real integrations added

- **Images:** OpenAI Images API adapter returns actual provider image bytes to a local media path. Includes prompt, dimensions and quality validation. Provider cost varies; check current account pricing before each paid generation.
- **Video:** Replicate async Predictions adapter starts jobs and retrieves status by prediction ID. Set an available video model slug on the server. Provider outputs/costs vary by model; the adapter limits requested duration to 1–10 seconds and does not claim a clip exists until the provider returns it.
- **Speech:** OpenAI Speech endpoint creates actual MP3 speech. Text length, voice and speed are bounded. Voice cloning is not supported.
- **Subtitles:** OpenAI audio transcription returns timed segments where supported; `to_srt`/`write_srt` export SRT. Subtitle editing is via project data/manual editing; transcription alone cannot guarantee perfect Urdu timing/recognition.
- **Sound:** FFmpeg can generate simple original procedural sine-tone beds/effects locally. This is not AI-composed music, orchestration, or a sound-effects library. It is an optional low-complexity placeholder production asset.
- **Rendering:** FFmpeg renders supplied still images into real landscape, portrait, or square MP4, optionally muxing a supplied audio track and SRT captions. This is a slideshow/assembly renderer with hard cuts, not an animation or nonlinear editor. It requires external FFmpeg and its codecs (including libx264); the binary is not installed by pip.
- **Thumbnail:** Pillow creates a 1280x720 thumbnail using a real user/provider image and title text. It never substitutes a fake generated preview.
- **YouTube:** OAuth upload uses the official YouTube Data API client and resumable upload, private/unlisted/public selection, optional thumbnail, server-held OAuth client/token files, and a mandatory `user_confirmed=True` guard. OAuth browser flow may require a local/user-controlled deployment. Upload is not wired to run automatically.

## Provider configuration and costs

Set secrets only in server environment or the host's secret store, never in the browser or Git. `.env.example` lists supported names. OpenAI key enables whichever OpenAI adapters/model access your account permits. Replicate needs `REPLICATE_API_TOKEN` and `REPLICATE_VIDEO_MODEL` as `owner/model`. Google OAuth requires `YOUTUBE_CLIENT_SECRETS_FILE` (downloaded OAuth client JSON) and `YOUTUBE_TOKEN_FILE` (private writable path). YouTube chart research uses `YOUTUBE_DATA_API_KEY` separately.

There is no reliable universal cost estimate: prices, account eligibility, model availability, and quotas change. Each paid generation/upload should be initiated explicitly by a user. Verify provider console pricing and quotas before use. Local subtitle formatting, thumbnail composition, and FFmpeg rendering do not invoke paid APIs; compute/storage/network still have costs.

Install and run:

```bash
python -m pip install -r requirements.txt
# Install FFmpeg separately and ensure `ffmpeg` is on PATH for audio/rendering.
streamlit run app.py
```

Run tests without provider credentials or paid calls:

```bash
python -m unittest discover -s tests -v
```

## Still not complete / not wired into the main app

The adapters are functional at module level and covered with mocked tests, but a full guided UI for provider configuration, job polling/retry, scene-by-scene image/video actions, TTS/subtitle editing, render timeline, cost approvals, and OAuth upload confirmation has not yet been integrated into the existing Streamlit screens. Replicate model input/output schemas vary and must be checked for the chosen configured model. No real external credentials were available in this environment, so live provider calls, OAuth consent, uploads, and end-to-end rendering with real assets were not verified. There is no background job queue or multi-user secure token vault. These limitations are intentional and should not be represented as finished end-to-end production automation.

## Security

- Keep API keys and OAuth files outside the repository. Restrict filesystem permissions and rotate any exposed credentials.
- Avoid sending identifiable child data to providers; review data-retention and regional-processing terms.
- Review media licensing and provider usage policies. YouTube upload requires deliberate user confirmation.
- Use private storage for generated assets and backups. Never serve arbitrary remote URLs or trust imported project paths without validation.
