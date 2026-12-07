"""Transparent topic and keyword research helpers; live data is opt-in."""
from __future__ import annotations

import os
import re
import urllib.error
import urllib.parse
import urllib.request
import json


def _youtube_popular(region: str) -> dict:
    key = os.getenv("YOUTUBE_DATA_API_KEY", "").strip()
    if not key:
        return {"source": "unavailable", "message": "Live YouTube results are unavailable: set YOUTUBE_DATA_API_KEY in the deployment environment. The ideas below are brainstorming prompts, not live trends."}
    params = urllib.parse.urlencode({"part": "snippet,statistics", "chart": "mostPopular", "regionCode": region, "maxResults": 10, "key": key})
    request = urllib.request.Request("https://www.googleapis.com/youtube/v3/videos?" + params, headers={"Accept": "application/json", "User-Agent": "AI-Creator-Studio/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
        items = []
        for result in data.get("items", []):
            snippet = result.get("snippet", {})
            video_id = result.get("id", "")
            if video_id:
                items.append({"title": snippet.get("title", "Untitled"), "channel": snippet.get("channelTitle", "Unknown channel"), "description": snippet.get("description", "")[:260], "url": "https://www.youtube.com/watch?v=" + video_id})
        return {"source": "youtube_data_api", "items": items}
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
        return {"source": "unavailable", "message": f"YouTube Data API request failed ({type(exc).__name__}). Check the API key, quota, and network, then try again."}


def research_topics(niche: str, region: str = "US") -> dict:
    """Return real chart entries when configured, plus explicitly labeled prompts."""
    live = _youtube_popular(region)
    clean = niche.strip()
    prompts = [
        f"Beginner's guide to {clean}: answer the question viewers ask first",
        f"{clean}: common mistakes and practical fixes",
        f"A 7-day challenge or experiment related to {clean}",
        f"{clean} myths versus evidence-based advice",
        f"A budget-friendly comparison or setup for {clean}",
    ]
    live["ideas"] = prompts
    return live


def research_keywords(niche: str, audience: str = "") -> dict:
    """Create phrase ideas without inventing search metrics or ranking data."""
    niche = re.sub(r"\s+", " ", niche.strip())
    audience = re.sub(r"\s+", " ", audience.strip())
    if not niche:
        raise ValueError("Niche cannot be empty.")
    primary = [niche, f"{niche} for beginners"]
    secondary = [f"best {niche} tips", f"how to improve {niche}", f"{niche} ideas"]
    long_tail = [f"how to get started with {niche}", f"{niche} tips for {audience or 'beginners'}", f"common {niche} mistakes and how to avoid them"]
    related = [f"{niche} tutorial", f"{niche} guide", f"{niche} step by step"]
    return {"primary": primary, "secondary": secondary, "long_tail": long_tail, "related": related, "tags": list(dict.fromkeys([niche, "how to", "beginner guide", *related])), "intent": "Informational / how-to (heuristic based on phrase patterns; not measured)", "opportunities": ["Answer a specific beginner question", "Use a clear before/after or step-by-step format", "Validate phrasing with YouTube autocomplete or a connected analytics tool"], "metrics_note": "No search volume, competition, ranking, or audience-interest metrics were retrieved."}
