"""Secure server-side OpenAI-compatible LLM adapter.

The API key is read only from the server environment and is never returned in
provider status or application output. No SDK or paid dependency is required.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

DEFAULT_BASE_URL = "https://api.openai.com/v1"


class ProviderError(RuntimeError):
    """Safe-to-display provider error that never includes credentials."""


def provider_status() -> dict[str, Any]:
    provider = os.getenv("AI_PROVIDER", "offline").strip().lower()
    configured = provider == "openai_compatible" and bool(os.getenv("OPENAI_API_KEY", "").strip())
    return {
        "provider": provider if provider in {"offline", "openai_compatible"} else "unsupported",
        "configured": configured,
        "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() if configured else None,
        "mode": "real_llm" if configured else "offline_templates",
    }


def _base_url() -> str:
    base = os.getenv("OPENAI_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/")
    # Prevent accidentally sending a credential over plaintext to a remote host.
    if not base.startswith("https://") and not base.startswith("http://localhost") and not base.startswith("http://127.0.0.1"):
        raise ProviderError("Provider URL must use HTTPS (HTTP is allowed only for localhost).")
    if any(ch in base for ch in "\r\n"):
        raise ProviderError("Provider URL is invalid.")
    return base


def complete_chat(system_prompt: str, user_prompt: str, *, max_tokens: int = 1800) -> tuple[str, str]:
    """Call a configured OpenAI-compatible chat-completions provider."""
    status = provider_status()
    if status["provider"] != "openai_compatible":
        raise ProviderError("AI_PROVIDER must be set to 'openai_compatible'.")
    if not status["configured"]:
        raise ProviderError("OPENAI_API_KEY is not configured on the server.")
    key = os.environ["OPENAI_API_KEY"].strip()
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    if not model or len(model) > 120:
        raise ProviderError("OPENAI_MODEL is invalid.")
    body = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        "temperature": 0.85,
        "max_tokens": max(128, min(int(max_tokens), 4000)),
    }).encode("utf-8")
    request = urllib.request.Request(
        _base_url() + "/chat/completions", data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # Do not echo provider response bodies; some proxies include request metadata.
        raise ProviderError(f"LLM provider returned HTTP {exc.code}.") from None
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ProviderError("Could not reach the LLM provider. Check network and provider settings.") from None
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ProviderError("LLM provider returned an invalid response.") from None
    try:
        text = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise ProviderError("LLM provider response did not contain generated text.") from None
    if not isinstance(text, str) or not text.strip():
        raise ProviderError("LLM provider returned empty text.")
    return text.strip(), model
