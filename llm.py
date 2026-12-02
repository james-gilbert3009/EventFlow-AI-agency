"""The ONLY file that talks to an LLM. Default: Google Gemini (free tier via AI Studio).
Env: LLM_API_KEY (required), LLM_MODEL (optional). To switch provider, edit complete() only."""
import os
import requests

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def complete(system, messages, temperature=0.4, max_tokens=2048):
    """messages: list of {"role": "user"|"assistant", "content": str}. Returns reply text."""
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    model = os.environ.get("LLM_MODEL", "gemini-3.5-flash-lite")  # check AI Studio for current model names
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
        ],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
    }
    r = requests.post(URL.format(model=model), json=body, timeout=90,
                      headers={"x-goog-api-key": os.environ["LLM_API_KEY"], "Content-Type": "application/json"})
    if r.status_code != 200:
        raise RuntimeError(f"LLM HTTP {r.status_code}: {r.text[:200]}")
    data = r.json()
    try:
        return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]).strip()
    except (KeyError, IndexError):
        raise RuntimeError(f"Empty LLM response: {str(data)[:200]}")
