#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
from vosk import KaldiRecognizer, Model


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Transcribe a media file with Vosk.")
    parser.add_argument("input", type=Path, help="Path to the local media file")
    parser.add_argument("output", type=Path, help="Path to write the transcript text")
    parser.add_argument("model_dir", type=Path, help="Path to a Vosk model directory")
    return parser.parse_args()


def extract_audio(input_path: Path, wav_path: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(input_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-f",
        "wav",
        str(wav_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> None:
    args = parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = args.output.with_suffix(".wav")

    extract_audio(args.input, tmp_wav)

    model = Model(str(args.model_dir))
    with wave.open(str(tmp_wav), "rb") as wf, args.output.open("w", encoding="utf-8", buffering=1) as out:
        if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getframerate() != 16000:
            raise SystemExit("Unexpected WAV format after extraction")

        rec = KaldiRecognizer(model, wf.getframerate())
        rec.SetWords(True)

        out.write(f"# source: {args.input}\n")
        out.write(f"# model: {args.model_dir}\n\n")

        segment_index = 0
        while True:
            data = wf.readframes(4000)
            if len(data) == 0:
                break
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                text = result.get("text", "").strip()
                if text:
                    segment_index += 1
                    out.write(f"[{segment_index}] {text}\n")
                    out.flush()

        final = json.loads(rec.FinalResult())
        text = final.get("text", "").strip()
        if text:
            segment_index += 1
            out.write(f"[{segment_index}] {text}\n")
            out.flush()

    tmp_wav.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print(f"ffmpeg failed with exit code {exc.returncode}", file=sys.stderr)
        raise
