# Video QA Contact Sheet

Frame-accurate visual QA toolkit for programmatic video pipelines. Builds labeled multi-shot contact sheets (`OK` / `WARN` / `FAIL`) and runs structured scene-logic checks with the **xAI Grok Vision API** before final high-resolution rendering.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

## Why This Exists

When coding agents (Remotion, Three.js, Blender, or **Grok Build** workflows) generate animated videos, traditional automated tests only catch black/frozen frames—not broken physics, floating feet, inverted lighting arcs, or camera clipping. Rendering a single high-signal **contact sheet** per sequence lets both humans and **Grok Vision** inspect every shot in one pass before spending time on 1080p/4K renders.

## Architecture

```mermaid
flowchart LR
    Frames["Rendered key frames (.png)"] --> Sheet["video-qa sheet (Pillow)"]
    Manifest["Shot manifest + rule checks (.json)"] --> Sheet
    Sheet --> Image["Labeled Contact Sheet (.jpg)"]
    Image --> Grok["xAI Grok Vision API (JSON mode)"]
    Grok --> Report["Structured Scene-Logic QA Report (.json)"]
```

## Quickstart

### 1. Install

```bash
pip install -e .
```

### 2. Build a Contact Sheet

```bash
video-qa sheet \
  --frames ./renders/frames \
  --manifest ./examples/sample_manifest.json \
  --out ./renders/contact_sheet.jpg \
  --cols 6 \
  --fps 30
```

Each tile displays:
- Shot index, name, frame number, and timestamp
- Render mode (`3d` / `2d`) and lighting state
- Automated status badge (`OK`, `WARN`, `FAIL`) and issue notes
- Visual placeholder if a frame is missing

### 3. Run Multimodal Scene-Logic QA with xAI Grok Vision

```bash
export XAI_API_KEY="xai-..."
video-qa review \
  --image ./renders/contact_sheet.jpg \
  --context "Stylized 2.5D short, 30fps, warm-to-cool lighting arc" \
  --out ./renders/qa_report.json
```

Returns structured JSON:

```json
{
  "overall_status": "WARN",
  "summary": "Lighting progression is consistent; one mid-shot shows trailing foot hover.",
  "findings": [
    {
      "shot": "action_mid",
      "severity": "WARN",
      "category": "grounding",
      "description": "Trailing foot sits slightly above the ground shadow plane.",
      "suggested_fix": "Clamp lowest foot contact marker to y=0 before export."
    }
  ]
}
```

### 4. Run Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
