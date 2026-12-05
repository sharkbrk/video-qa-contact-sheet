"""CLI entrypoint for video-qa-contact-sheet."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .contact_sheet import build_contact_sheet, load_manifest
from .grok_vision_qa import review_contact_sheet


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="video-qa",
        description="Generate labeled video contact sheets and run xAI Grok Vision scene-logic QA.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_sheet = sub.add_parser("sheet", help="Build a labeled contact sheet from frames + manifest JSON.")
    p_sheet.add_argument("--frames", required=True, help="Directory with rendered frame images.")
    p_sheet.add_argument("--manifest", required=True, help="Path to shot manifest JSON.")
    p_sheet.add_argument("--out", required=True, help="Output contact sheet path (.jpg or .png).")
    p_sheet.add_argument("--cols", type=int, default=6, help="Columns per row (default: 6).")
    p_sheet.add_argument("--fps", type=float, default=30.0, help="Timeline FPS (default: 30).")

    p_review = sub.add_parser("review", help="Run xAI Grok Vision scene-logic QA on a contact sheet.")
    p_review.add_argument("--image", required=True, help="Path to contact sheet image.")
    p_review.add_argument("--model", default=None, help="Override xAI vision model.")
    p_review.add_argument("--context", default="", help="Optional scene/story context.")
    p_review.add_argument("--out", default=None, help="Optional path to save JSON report.")

    args = parser.parse_args(argv)

    if args.command == "sheet":
        manifest = load_manifest(args.manifest)
        out_path, size = build_contact_sheet(
            args.frames,
            manifest,
            args.out,
            columns=args.cols,
            fps=args.fps,
        )
        print(f"Contact sheet saved: {out_path} ({size[0]}x{size[1]})")
        return 0

    if args.command == "review":
        report = review_contact_sheet(args.image, model=args.model, extra_context=args.context)
        formatted = json.dumps(report, indent=2)
        if args.out:
            Path(args.out).write_text(formatted + "\n", encoding="utf-8")
            print(f"QA report saved: {args.out}")
        else:
            print(formatted)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
