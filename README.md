# AI Video Generator — Starter MVP

A mobile-friendly, cloud-deployable starter for planning YouTube videos. This first version creates a structured story outline, scene-by-scene production plan, and downloadable Markdown/JSON files.

## Current implementation
- Story brief form (idea, language, audience, duration, scene count, visual style)
- Structured story outline and scene plan
- Character reference description for consistency
- Image/video prompt drafts for each scene
- Markdown and JSON export

## Not implemented yet
Live trend research, YouTube keyword data, AI image/video generation, 3D rendering, voice cloning, automatic voice generation, subtitle transcription, music licensing checks, full timeline editing, thumbnail rendering, and YouTube upload are future integrations. This project does not pretend those providers are active.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy from a phone
1. Upload the contents of this project folder to your GitHub repository.
2. In a cloud host that supports Streamlit, connect the repository.
3. Set the app entry point to `app.py`.
4. Install dependencies from `requirements.txt`.

## Security
- Never commit API keys, passwords, or private voice recordings.
- Keep secrets in the cloud host's Secrets/Environment Variables settings.
- Only clone voices with the speaker's explicit permission.
- Use music, images, and video assets that you own or are licensed to use.
