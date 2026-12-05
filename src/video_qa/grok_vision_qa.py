"""Multimodal scene-logic QA reviewer powered by xAI Grok Vision API."""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SCENE_LOGIC_SYSTEM_PROMPT = """You are a senior 2.5D/3D animation QA supervisor inspecting a multi-shot video contact sheet.
Check every visible shot for physical and visual coherence:
1. Object orientation & physics (projectiles point along motion, propellers spin on motor axis, vehicles move consistently).
2. Ground contact (feet/wheels rest on the ground plane without floating or clipping).
3. Camera & geometry intersections (no camera clipping through trees, walls, or props).
4. Lighting arc & readability (consistent light direction, readable silhouettes, no clipped highlights).

Return ONLY valid JSON with this schema:
{
  "overall_status": "PASS | WARN | FAIL",
  "summary": "Short 1-2 sentence technical overview.",
  "findings": [
    {
      "shot": "shot_name_or_index",
      "severity": "WARN | FAIL",
      "category": "physics | grounding | clipping | lighting | framing",
      "description": "Concrete visual defect observed.",
      "suggested_fix": "Actionable fix before final render."
    }
  ]
}"""


def encode_image_data_url(image_path: str | Path) -> str:
    path = Path(image_path)
    ext = path.suffix.lower().lstrip(".")
    mime = "image/png" if ext == "png" else "image/jpeg"
    raw = path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_vision_payload(
    image_path: str | Path,
    *,
    model: str | None = None,
    extra_context: str = "",
) -> dict[str, Any]:
    """Construct an OpenAI-compatible xAI Grok Vision chat completion payload."""
    chosen_model = model or os.environ.get("XAI_VISION_MODEL", "grok-2-vision-latest")
    data_url = encode_image_data_url(image_path)
    user_text = "Inspect this labeled video contact sheet and report any scene-logic or visual QA defects."
    if extra_context:
        user_text = f"{user_text}\nContext: {extra_context}"

    return {
        "model": chosen_model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SCENE_LOGIC_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_text},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            },
        ],
    }


def review_contact_sheet(
    image_path: str | Path,
    *,
    api_key: str | None = None,
    model: str | None = None,
    extra_context: str = "",
    endpoint: str | None = None,
) -> dict[str, Any]:
    """Send a contact sheet image to xAI Grok Vision API and parse the structured QA report."""
    key = api_key or os.environ.get("XAI_API_KEY")
    if not key:
        raise RuntimeError("Missing XAI_API_KEY environment variable.")

    url = endpoint or os.environ.get("XAI_BASE_URL", "https://api.x.ai/v1/chat/completions")
    payload = build_vision_payload(image_path, model=model, extra_context=extra_context)
    body = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Grok Vision API error ({exc.code}): {detail}") from exc

    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
    if not content:
        raise RuntimeError("Empty response returned by Grok Vision API.")
    return json.loads(content)
