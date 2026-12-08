"""Check local vision GGUF assets and llama.cpp multimodal API without loading them."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from msr_ai_keyboard.vision.vision_readiness import inspect_vision_assets


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="Path to the local vision language GGUF.")
    parser.add_argument("--mmproj", required=True, help="Path to its matching mmproj GGUF.")
    parser.add_argument("--json-out", help="Optional JSON report path.")
    args = parser.parse_args()

    report = inspect_vision_assets(args.model, args.mmproj)
    rendered = json.dumps(report.to_dict(), indent=2, ensure_ascii=False)
    print(rendered)
    if args.json_out:
        Path(args.json_out).expanduser().write_text(rendered, encoding="utf-8")
    return 0 if report.ready_for_manual_validation else 2


if __name__ == "__main__":
    raise SystemExit(main())
