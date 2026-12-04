import os
from pathlib import Path

import httpx

VOICE_ID = "21m00Tcm4TlvDq8ikWAM"
MODEL_ID = "eleven_multilingual_v2"
URL = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"


def _client() -> httpx.Client:
    return httpx.Client(timeout=300)


def narrate(script: str, out: Path) -> Path:
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set")
    with _client() as client:
        response = client.post(
            URL,
            headers={"xi-api-key": key, "Accept": "audio/mpeg"},
            json={"text": script, "model_id": MODEL_ID},
        )
    response.raise_for_status()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(response.content)
    return out
