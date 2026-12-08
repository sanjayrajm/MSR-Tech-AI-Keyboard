"""Application entry point for the standalone local AI desktop app."""
import os
import sys

from PySide6.QtWidgets import QApplication

from msr_ai_keyboard.core.logging_config import configure_logging
from msr_ai_keyboard.providers.local import LocalAIProvider
from msr_ai_keyboard.models.storage import selected_model_path
from msr_ai_keyboard.runtime.local_engine import LocalModelError, LocalRuntimeUnavailable
from msr_ai_keyboard.ui.main_window import MainWindow


def main() -> int:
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

    app = QApplication(sys.argv)
    app.setApplicationName("MSR Tech AI Keyboard")
    app.setOrganizationName("MSR Tech")
    app.setStyle("Fusion")
    window = MainWindow(ai_provider=provider)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
