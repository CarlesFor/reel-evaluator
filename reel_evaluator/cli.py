from __future__ import annotations

import argparse
import json
from pathlib import Path

from .analyzer import analyze_video
from .report import render_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="reel-evaluator",
        description="Analiza la viralidad potencial de un video corto.",
    )
    parser.add_argument("video", type=Path, help="Archivo .mp4 a analizar")
    parser.add_argument("--caption", default="", help="Caption opcional del post")
    parser.add_argument(
        "--frame-interval",
        type=float,
        default=1.0,
        help="Segundos entre frames analizados visualmente",
    )
    parser.add_argument(
        "--whisper-model",
        default="base",
        help="Modelo Whisper a usar si no se pasa --transcript",
    )
    parser.add_argument(
        "--transcript",
        type=Path,
        help="Archivo .txt con transcripcion ya hecha para evitar Whisper",
    )
    parser.add_argument("--json", action="store_true", help="Devuelve JSON en vez de informe texto")
    parser.add_argument(
        "--no-ai",
        action="store_true",
        help="Desactiva GPT y devuelve solo el analisis tecnico local.",
    )
    parser.add_argument(
        "--ai-model",
        default="gpt-5.4",
        help="Modelo de OpenAI para el analisis GPT.",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()

    transcript = None
    if args.transcript:
        transcript = args.transcript.read_text(encoding="utf-8").strip()

    result = analyze_video(
        video_path=args.video,
        caption=args.caption,
        frame_interval=args.frame_interval,
        whisper_model=args.whisper_model,
        transcript_override=transcript,
        use_ai=not args.no_ai,
        ai_model=args.ai_model,
    )

    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(render_report(result))
    return 0
