"""Application entry point."""
import sys

from PySide6.QtWidgets import QApplication

from msr_ai_keyboard.core.logging_config import configure_logging
from msr_ai_keyboard.providers.gemini import GeminiProvider, ProviderConfigurationError
from msr_ai_keyboard.ui.main_window import MainWindow


def main() -> int:
    logger = configure_logging()
    try:
        provider = GeminiProvider.from_environment()
        logger.info(
            "Gemini provider configured",
            extra={"event": "ai_provider_configured", "provider": "gemini"},
        )
    except ProviderConfigurationError:
        provider = None
        logger.info(
            "Gemini is not configured; starting in local preview mode",
            extra={"event": "ai_provider_not_configured", "provider": "gemini"},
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
