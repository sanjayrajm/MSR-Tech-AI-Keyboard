"""Run an opt-in benchmark against a local GGUF model."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from msr_ai_keyboard.runtime.benchmark import BenchmarkError, benchmark_model


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="Path to a local GGUF model.")
    parser.add_argument("--context-size", type=int, default=2048)
    parser.add_argument("--threads", type=int, default=0, help="0 lets llama.cpp choose.")
    parser.add_argument("--gpu-layers", type=int, default=0, help="Default 0 is CPU-only.")
    parser.add_argument("--max-tokens", type=int, default=128)
    parser.add_argument("--prompt", default="Explain what an algorithm is in two short sentences.")
    parser.add_argument("--json-out", help="Optional path to save benchmark results.")
    args = parser.parse_args()
    try:
        result = benchmark_model(
            args.model,
            context_size=args.context_size,
            threads=args.threads,
            gpu_layers=args.gpu_layers,
            max_tokens=args.max_tokens,
            prompt=args.prompt,
        )
    except (BenchmarkError, OSError) as exc:
        parser.exit(1, f"Benchmark failed: {exc}\n")
    report = json.dumps(result, indent=2)
    print(report)
    if args.json_out:
        Path(args.json_out).expanduser().write_text(report, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
