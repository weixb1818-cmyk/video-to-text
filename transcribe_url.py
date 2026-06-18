#!/usr/bin/env python3
"""Download audio from a video URL and transcribe it with faster-whisper (CPU).

Language is auto-detected by default (Mandarin zh / English en / Cantonese yue).
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import yt_dlp
from faster_whisper import WhisperModel


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Download audio from a video URL and transcribe with faster-whisper."
    )
    p.add_argument("url", help="Video page or direct media URL")
    p.add_argument("output", type=Path, help="Path to write the transcript text")
    p.add_argument("--model", default="small", help="Whisper model name, default: small")
    p.add_argument(
        "--language",
        default=None,
        help="Language hint (zh/en/yue). Omit to auto-detect.",
    )
    return p.parse_args()


def format_timestamp(seconds: float) -> str:
    total = int(round(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def download_audio(url: str, outdir: Path) -> Path:
    opts = {
        "format": "bestaudio/best",
        "outtmpl": str(outdir / "audio.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])
    files = [f for f in outdir.glob("audio.*") if f.suffix != ".part"]
    if not files:
        raise SystemExit("Download failed: no audio file produced")
    return files[0]


def main() -> None:
    args = parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)

    model = WhisperModel(
        args.model, device="cpu", compute_type="int8", cpu_threads=2, num_workers=1
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = download_audio(args.url, Path(tmpdir))

        segments, info = model.transcribe(
            str(audio_path),
            language=args.language,
            beam_size=1,
            vad_filter=True,
        )

        with args.output.open("w", encoding="utf-8", buffering=1) as f:
            f.write(f"# source: {args.url}\n")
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
    try:
        main()
    except yt_dlp.utils.DownloadError as exc:
        print(f"yt-dlp download failed: {exc}", file=sys.stderr)
        raise
