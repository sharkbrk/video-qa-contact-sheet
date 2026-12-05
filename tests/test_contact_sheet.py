"""Unit tests for contact sheet generation and xAI Grok Vision payload assembly."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from video_qa.contact_sheet import build_contact_sheet
from video_qa.grok_vision_qa import build_vision_payload


class VideoQATest(unittest.TestCase):
    def test_build_contact_sheet_and_grok_payload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            frames_dir = root / "frames"
            frames_dir.mkdir()

            Image.new("RGB", (540, 960), "#2a4d69").save(frames_dir / "frame_0015.png")
            Image.new("RGB", (540, 960), "#4b86b4").save(frames_dir / "frame_0120.png")

            manifest = {
                "title": "CI Smoke Test — 3 Shots",
                "shots": [
                    {"name": "shot_a", "frame": 15, "kind": "3d", "light": "warm"},
                    {"name": "shot_b", "frame": 120, "kind": "3d", "light": "night"},
                    {"name": "shot_c", "frame": 240, "kind": "2d", "light": "warm"},
                ],
                "issues": [
                    {"shot": "shot_b", "sev": "WARN", "message": "foot slightly above floor"},
                    {"shot": "shot_c", "sev": "FAIL", "message": "missing rendered frame"},
                ],
            }

            out_img = root / "sheet.jpg"
            saved_path, size = build_contact_sheet(
                frames_dir,
                manifest,
                out_img,
                tile_width=180,
                tile_height=320,
                columns=3,
            )

            self.assertTrue(saved_path.exists())
            self.assertEqual(size[0], 180 * 3)
            self.assertGreater(size[1], 320)

            payload = build_vision_payload(saved_path, model="grok-2-vision-latest", extra_context="unit test")
            self.assertEqual(payload["model"], "grok-2-vision-latest")
            self.assertEqual(payload["response_format"], {"type": "json_object"})
            user_content = payload["messages"][1]["content"]
            self.assertTrue(user_content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,"))


if __name__ == "__main__":
    unittest.main()
