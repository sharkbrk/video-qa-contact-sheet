"""Build labeled multi-shot contact sheets from rendered video frames and QA reports."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

STATUS_COLORS = {
    "OK": "#7ddc7d",
    "WARN": "#ffd23c",
    "FAIL": "#ff5a5a",
}


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _wrap_text(text: str, max_chars: int = 38) -> list[str]:
    if not text:
        return []
    lines: list[str] = []
    current = ""
    for token in text.split(", "):
        if current and len(current) + len(token) + 2 > max_chars:
            lines.append(current)
            current = token
        else:
            current = f"{current}, {token}" if current else token
    if current:
        lines.append(current)
    return lines


def build_contact_sheet(
    frames_dir: str | Path,
    manifest: dict[str, Any],
    output_path: str | Path,
    *,
    tile_width: int = 300,
    tile_height: int = 533,
    columns: int = 6,
    label_height: int = 112,
    fps: float = 30.0,
) -> tuple[Path, tuple[int, int]]:
    """Render a labeled contact sheet image for frame-by-frame visual QA."""
    frames_dir = Path(frames_dir)
    output_path = Path(output_path)
    shots = manifest.get("shots", [])
    issues = manifest.get("issues", [])
    title = manifest.get("title", "Video QA Contact Sheet")

    if not shots:
        raise ValueError("Manifest must contain at least one shot in 'shots'.")

    cols = max(1, min(columns, len(shots)))
    rows = (len(shots) + cols - 1) // cols
    header_height = 68
    sheet_w = cols * tile_width
    sheet_h = header_height + rows * (tile_height + label_height)

    sheet = Image.new("RGB", (sheet_w, sheet_h), "#16161c")
    draw = ImageDraw.Draw(sheet)

    font_title = _load_font(20)
    font_head = _load_font(16)
    font_meta = _load_font(12)

    draw.text((14, 20), title, fill="#ffffff", font=font_title)

    for idx, shot in enumerate(shots):
        x = (idx % cols) * tile_width
        y = header_height + (idx // cols) * (tile_height + label_height)

        frame_num = int(shot.get("frame", 0))
        filename = shot.get("file") or f"frame_{frame_num:04d}.png"
        frame_path = frames_dir / filename

        if frame_path.exists():
            with Image.open(frame_path) as img:
                tile = img.convert("RGB").resize((tile_width, tile_height), Image.LANCZOS)
                sheet.paste(tile, (x, y))
        else:
            draw.rectangle([x, y, x + tile_width - 1, y + tile_height - 1], fill="#3a1216")
            draw.text((x + 12, y + 12), f"MISSING: {filename}", fill="#ff8a8a", font=font_head)

        shot_name = str(shot.get("name", f"shot_{idx + 1:02d}"))
        shot_issues = [it for it in issues if it.get("shot") == shot_name]
        if any(it.get("sev") == "FAIL" for it in shot_issues):
            status = "FAIL"
        elif shot_issues:
            status = "WARN"
        else:
            status = "OK"

        color = STATUS_COLORS[status]
        ty = y + tile_height + 6
        timestamp = frame_num / fps if fps > 0 else 0.0

        draw.text((x + 8, ty), f"{idx + 1:02d} {shot_name}  f{frame_num} ({timestamp:.2f}s)", fill="#ffffff", font=font_head)

        kind = shot.get("kind", "3d")
        light = shot.get("light", "neutral")
        draw.text((x + 8, ty + 22), f"{kind} · light: {light}", fill="#c5d0ff", font=font_meta)
        draw.text((x + 8, ty + 40), f"status: {status} ({len(shot_issues)} issue(s))", fill=color, font=font_meta)

        notes = shot.get("notes", "")
        if not notes and shot_issues:
            notes = ", ".join(str(it.get("message", "")) for it in shot_issues[:2])
        line_y = ty + 58
        for line in _wrap_text(notes)[:2]:
            draw.text((x + 8, line_y), line, fill="#a4a9b6", font=font_meta)
            line_y += 16

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, quality=90)
    return output_path, sheet.size


def load_manifest(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)
