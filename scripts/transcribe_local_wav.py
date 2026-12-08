"""Transcribe a WAV file using an already-downloaded local Whisper model."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from msr_ai_keyboard.speech.whisper_engine import (
    WhisperModelError,
    WhisperRuntimeUnavailable,
    transcribe_wav,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", required=True, help="Local WAV file to transcribe.")
    parser.add_argument("--model-dir", required=True, help="Extracted faster-whisper model folder.")
    parser.add_argument("--language", help="Optional language code, e.g. ta, en, hi; omit for auto-detect.")
    parser.add_argument("--cpu-threads", type=int, default=0, help="0 lets the runtime choose.")
    parser.add_argument("--output", help="Optional UTF-8 text output path.")
    args = parser.parse_args()
    try:
        result = transcribe_wav(
            args.audio,
            args.model_dir,
            language=args.language,
            cpu_threads=args.cpu_threads,
        )
    except (WhisperModelError, WhisperRuntimeUnavailable, OSError) as exc:
        parser.exit(1, f"Transcription failed: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.output:
        Path(args.output).expanduser().write_text(result["transcript"], encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
