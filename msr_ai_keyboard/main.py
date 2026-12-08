"""Application entry point for the standalone local AI desktop app."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="MSR Tech AI Keyboard")
    parser.add_argument(
        "--packaging-smoke-test",
        action="store_true",
        help="Import-check packaged runtime dependencies and exit.",
    )
    parser.add_argument(
        "--require-optional",
        action="store_true",
        help="Fail the packaging smoke test if any optional runtime is unavailable.",
    )
    args = parser.parse_args(argv)

    if args.packaging_smoke_test:
        from msr_ai_keyboard.diagnostics import run_packaging_smoke_test

        code, results = run_packaging_smoke_test(require_optional=args.require_optional)
        report = json.dumps(results, indent=2)
        report_path = os.getenv("MSR_PACKAGING_REPORT", "").strip()
        if report_path:
            try:
                Path(report_path).write_text(report, encoding="utf-8")
            except OSError:
                return 1
        if sys.stdout is not None:
            print(report)
        return code

    if args.require_optional:
        parser.error("--require-optional requires --packaging-smoke-test")

    from PySide6.QtWidgets import QApplication

    from msr_ai_keyboard.core.logging_config import configure_logging
    from msr_ai_keyboard.models.storage import selected_model_path
    from msr_ai_keyboard.providers.local import LocalAIProvider
    from msr_ai_keyboard.runtime.local_engine import LocalModelError, LocalRuntimeUnavailable
    from msr_ai_keyboard.ui.main_window import MainWindow

    logger = configure_logging()
    provider = None
    model_path = os.getenv("MSR_AI_MODEL_PATH", "").strip() or str(selected_model_path() or "")

    if model_path:
        try:
            provider = LocalAIProvider(
                model_path,
                context_size=int(os.getenv("MSR_AI_CONTEXT_SIZE", "4096")),
                threads=int(os.getenv("MSR_AI_THREADS", "0")) or None,
                gpu_layers=int(os.getenv("MSR_AI_GPU_LAYERS", "0")),
            )
            logger.info(
                "Embedded local AI model loaded",
                extra={"event": "local_model_loaded", "provider": "embedded-llama.cpp"},
            )
        except (LocalModelError, LocalRuntimeUnavailable, FileNotFoundError, ValueError):
            logger.exception(
                "Local AI model could not be loaded",
                extra={"event": "local_model_load_failed", "command_status": "failed"},
            )
    else:
        logger.info(
            "No local model selected; starting model setup mode",
            extra={"event": "local_model_not_selected", "provider": "embedded-llama.cpp"},
        )

    app = QApplication(sys.argv if argv is None else [sys.argv[0], *argv])
    app.setApplicationName("MSR Tech AI Keyboard")
    app.setOrganizationName("MSR Tech")
    app.setStyle("Fusion")
    window = MainWindow(ai_provider=provider)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
