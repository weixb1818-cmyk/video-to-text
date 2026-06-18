#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from faster_whisper import WhisperModel


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Transcribe an audio/video file with faster-whisper.")
    parser.add_argument("input", type=Path, help="Path to the local media file")
    parser.add_argument("output", type=Path, help="Path to write the transcript text")
    parser.add_argument("--model", default="small", help="Whisper model name, default: small")
    parser.add_argument("--language", default="zh", help="Language hint, default: zh")
    return parser.parse_args()


def format_timestamp(seconds: float) -> str:
    total = int(round(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def main() -> None:
    args = parse_args()
    model = WhisperModel(args.model, device="cpu", compute_type="int8", cpu_threads=2, num_workers=1)

    segments, info = model.transcribe(
        str(args.input),
        language=args.language,
        beam_size=1,
        vad_filter=True,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", buffering=1) as f:
        f.write(f"# source: {args.input}\n")
        f.write(f"# model: {args.model}\n")
        f.write(f"# detected_language: {info.language}\n")
        f.write(f"# language_probability: {info.language_probability:.4f}\n\n")
        for segment in segments:
            start = format_timestamp(segment.start)
            end = format_timestamp(segment.end)
            text = segment.text.strip()
            if text:
                f.write(f"[{start} - {end}] {text}\n")
                f.flush()


if __name__ == "__main__":
    main()
