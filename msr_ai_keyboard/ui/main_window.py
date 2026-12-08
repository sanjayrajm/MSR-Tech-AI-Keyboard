"""Main PySide6 chat window with local conversation persistence."""
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QPushButton, QScrollArea, QSizePolicy,
    QVBoxLayout, QWidget, QInputDialog, QMessageBox,
)

from msr_ai_keyboard.core.models import ChatMessage
from msr_ai_keyboard.assistant.intent_router import route_local_command
from msr_ai_keyboard.assistant.action_proposals import (
    ActionProposalError, ParsedBrowserProposal, parse_action_proposal,
)
from msr_ai_keyboard.browser.controller import (
    BrowserAutomationController,
    BrowserSubmissionApproval,
    BrowserWorkflow,
    validate_workflow,
)
from msr_ai_keyboard.ui.browser_thread import BrowserAutomationThread
from msr_ai_keyboard.ui.file_download_thread import FileDownloadThread
from msr_ai_keyboard.ui.web_search_thread import WebSearchThread
from msr_ai_keyboard.search.web_search import SearchResult
from msr_ai_keyboard.automation.app_launcher import ApprovedAppLauncher, find_installed_apps
from msr_ai_keyboard.automation.brightness_controller import (
    BrightnessError,
    WindowsBrightnessController,
)
from msr_ai_keyboard.automation.desktop_controller import (
    AutomationApproval,
    DesktopAutomationController,
)
from msr_ai_keyboard.ui.automation_thread import AutomationThread
from msr_ai_keyboard.models.chat_store import LocalChatStore
from msr_ai_keyboard.models.storage import (
    save_selected_model,
    save_speech_model_path,
    selected_speech_model_path,
    save_tts_model_path,
    selected_tts_model_path,
    save_whisper_model_path,
    selected_whisper_model_path,
)
from msr_ai_keyboard.models.catalog import STARTER_MODEL
from msr_ai_keyboard.providers.base import AIProvider
from msr_ai_keyboard.ui.ai_reply_thread import AIReplyThread
from msr_ai_keyboard.ui.model_load_thread import ModelLoadThread
from msr_ai_keyboard.ui.model_download_thread import ModelDownloadThread
from msr_ai_keyboard.ui.speech_recognition_thread import SpeechRecognitionThread
from msr_ai_keyboard.ui.text_to_speech_thread import TextToSpeechThread
from msr_ai_keyboard.ui.whisper_recognition_thread import WhisperRecognitionThread
from msr_ai_keyboard.vision.screen_reader import ScreenReadResult, find_screen_text
from msr_ai_keyboard.vision.screen_grounding import ground_screen
from msr_ai_keyboard.ui.screen_read_thread import ScreenReadThread

STYLESHEET = """
QMainWindow, QWidget#central { background: #0b1020; color: #e8edf8; }
QFrame#sidebar { background: #10182b; border-right: 1px solid #24304a; }
QLabel#brand { color: #f5a623; font-size: 18px; font-weight: 800; }
QLabel#muted { color: #91a0bb; }
QLabel#heading { color: #f4f7ff; font-size: 25px; font-weight: 750; }
QPushButton { background: #1b2942; color: #e8edf8; border: 1px solid #30415f; border-radius: 10px; padding: 10px 13px; }
QPushButton:hover { background: #263957; }
QPushButton#primary { background: #f59e0b; color: #17120a; border: 0; font-weight: 700; }
QPushButton#primary:hover { background: #fbbf24; }
QPushButton:disabled { color: #68758d; background: #151e30; border-color: #26334b; }
QListWidget { background: transparent; border: 0; color: #c7d2e7; outline: 0; }
QListWidget::item { padding: 11px; border-radius: 8px; }
QListWidget::item:selected { background: #243653; }
QLineEdit { background: #111c31; color: #f4f7ff; border: 1px solid #344562; border-radius: 13px; padding: 14px; }
QScrollArea { background: transparent; border: 0; }
QFrame#messageUser { background: #263957; border: 1px solid #385174; border-radius: 14px; }
QFrame#messageAssistant { background: #121d32; border: 1px solid #293a56; border-radius: 14px; }
QLabel#messageText { color: #edf2fc; font-size: 14px; }
QLabel#role { color: #f5b544; font-size: 11px; font-weight: 700; }
QFrame#composer { background: #101a2d; border: 1px solid #283a57; border-radius: 17px; }
"""


class MainWindow(QMainWindow):
    def __init__(
        self,
        ai_provider: AIProvider | None = None,
        chat_store: LocalChatStore | None = None,
    ) -> None:
        super().__init__()
        self.ai_provider = ai_provider
        self.chat_store = chat_store or LocalChatStore()
        self._ai_thread: AIReplyThread | None = None
        self._model_load_thread: ModelLoadThread | None = None
        self._model_download_thread: ModelDownloadThread | None = None
        self._speech_thread: SpeechRecognitionThread | None = None
        self._whisper_thread: WhisperRecognitionThread | None = None
        self._tts_thread: TextToSpeechThread | None = None
        self._automation_thread: AutomationThread | None = None
        self._browser_thread: BrowserAutomationThread | None = None
        self._file_download_thread: FileDownloadThread | None = None
        self._web_search_thread: WebSearchThread | None = None
        self._web_search_results: list[SearchResult] = []
        self._screen_thread: ScreenReadThread | None = None
        self._screen_query = ""
        self._screen_destination_query = ""
        self._screen_action = ""
        self._pending_automation: AutomationApproval | None = None
        self._automation_timer = QTimer(self)
        self._automation_timer.setSingleShot(True)
        self._automation_timer.timeout.connect(self._execute_pending_automation)
        self.tts_model_path = selected_tts_model_path()
        self.speech_model_path = selected_speech_model_path()
        self.whisper_model_path = selected_whisper_model_path()
        self.messages: list[ChatMessage] = []
        conversations = self.chat_store.list_conversations()
        self.conversation_id = (
            conversations[0].id if conversations else self.chat_store.create_conversation()
        )
        self.setWindowTitle("MSR Tech AI Keyboard")
        self.resize(1180, 760)
        self.setMinimumSize(850, 600)
        self.setStyleSheet(STYLESHEET)
        self._build_ui()
        self._refresh_history()
        self._load_conversation_by_id(self.conversation_id)

    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("central")
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(245)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(17, 22, 17, 18)
        side.setSpacing(15)
        brand = QLabel("MSR TECH")
        brand.setObjectName("brand")
        side.addWidget(brand)
        product = QLabel("AI KEYBOARD")
        product.setObjectName("muted")
        product.setStyleSheet("letter-spacing: 2px; font-size: 10px; font-weight: 700;")
        side.addWidget(product)
        self.new_chat_button = QPushButton("＋   New conversation")
        self.new_chat_button.clicked.connect(self._new_chat)
        side.addWidget(self.new_chat_button)
        history_label = QLabel("RECENT")
        history_label.setObjectName("muted")
        history_label.setStyleSheet("font-size: 10px; font-weight: 700; letter-spacing: 1px;")
        side.addWidget(history_label)
        self.history = QListWidget()
        self.history.itemClicked.connect(self._on_history_item_clicked)
        self.history.setToolTip("Your conversations are stored locally on this computer.")
        side.addWidget(self.history, 1)
        side.addStretch(0)
        side.addWidget(QLabel("LOCAL AI  •  EMBEDDED ENGINE"))
        privacy = QLabel("Chat history stays in this computer's application data folder.")
        privacy.setObjectName("muted")
        privacy.setWordWrap(True)
        side.addWidget(privacy)
        root.addWidget(sidebar)

        main = QWidget()
        content = QVBoxLayout(main)
        content.setContentsMargins(34, 27, 34, 22)
        content.setSpacing(14)
        top = QHBoxLayout()
        title_col = QVBoxLayout()
        heading = QLabel("Your AI workspace")
        heading.setObjectName("heading")
        subtitle = QLabel("Speak naturally. Type anything. Stay in control.")
        subtitle.setObjectName("muted")
        title_col.addWidget(heading)
        title_col.addWidget(subtitle)
        top.addLayout(title_col)
        top.addStretch(1)
        self.model_badge = QLabel(
            "●  LOCAL MODEL READY" if self.ai_provider is not None else "●  MODEL SETUP"
        )
        self.model_badge.setStyleSheet(
            "color: #f5b544; background: #332816; padding: 8px 11px; "
            "border-radius: 10px; font-size: 10px; font-weight: 800;"
        )
        top.addWidget(self.model_badge, 0, Qt.AlignmentFlag.AlignTop)
        self.choose_model_button = QPushButton("Choose GGUF model")
        self.choose_model_button.clicked.connect(self._choose_model)
        top.addWidget(self.choose_model_button, 0, Qt.AlignmentFlag.AlignTop)
        self.download_model_button = QPushButton("Download starter model")
        self.download_model_button.setToolTip("Download Qwen3 4B Q4_K_M (about 2.5 GB)")
        self.download_model_button.clicked.connect(self._download_starter_model)
        top.addWidget(self.download_model_button, 0, Qt.AlignmentFlag.AlignTop)
        self.speak_button = QPushButton("Read last reply")
        self.speak_button.setToolTip("Choose a local Piper voice, then read the latest assistant reply offline.")
        self.speak_button.clicked.connect(self._toggle_speech_output)
        top.addWidget(self.speak_button, 0, Qt.AlignmentFlag.AlignTop)
        self.type_into_app_button = QPushButton("Type into app")
        self.type_into_app_button.setToolTip("Type approved text into the currently focused desktop application.")
        self.type_into_app_button.clicked.connect(self._request_keyboard_typing)
        top.addWidget(self.type_into_app_button, 0, Qt.AlignmentFlag.AlignTop)
        self.cancel_automation_button = QPushButton("Cancel")
        self.cancel_automation_button.setEnabled(False)
        self.cancel_automation_button.clicked.connect(self._cancel_pending_automation)
        top.addWidget(self.cancel_automation_button, 0, Qt.AlignmentFlag.AlignTop)
        self.browser_button = QPushButton("Browser assistant")
        self.browser_button.setToolTip("Open and inspect a public website, or fill a permitted text field with confirmation.")
        self.browser_button.clicked.connect(self._start_browser_workflow)
        top.addWidget(self.browser_button, 0, Qt.AlignmentFlag.AlignTop)
        self.web_search_button = QPushButton("Web search")
        self.web_search_button.setToolTip("Search public web results; nothing opens until you select and approve a result.")
        self.web_search_button.clicked.connect(self._start_web_search)
        top.addWidget(self.web_search_button, 0, Qt.AlignmentFlag.AlignTop)
        self.download_file_button = QPushButton("Download file")
        self.download_file_button.setToolTip("Download one public HTTPS file only after confirming its exact URL and destination.")
        self.download_file_button.clicked.connect(self._start_file_download)
        top.addWidget(self.download_file_button, 0, Qt.AlignmentFlag.AlignTop)
        self.cancel_download_button = QPushButton("Cancel download")
        self.cancel_download_button.setEnabled(False)
        self.cancel_download_button.clicked.connect(self._cancel_file_download)
        top.addWidget(self.cancel_download_button, 0, Qt.AlignmentFlag.AlignTop)
        self.screen_read_button = QPushButton("Read screen")
        self.screen_read_button.setToolTip("Capture the screen only when clicked and read visible text locally with OCR.")
        self.screen_read_button.clicked.connect(self._read_screen)
        top.addWidget(self.screen_read_button, 0, Qt.AlignmentFlag.AlignTop)
        self.locate_move_button = QPushButton("Locate & move")
        self.locate_move_button.clicked.connect(lambda: self._locate_screen_target("move"))
        self.locate_click_button = QPushButton("Locate & click")
        self.locate_click_button.clicked.connect(lambda: self._locate_screen_target("click"))
        self.locate_drag_button = QPushButton("Locate & drag")
        self.locate_drag_button.setToolTip("Select OCR source and destination text, then approve one left-button drag.")
        self.locate_drag_button.clicked.connect(lambda: self._locate_screen_target("drag"))
        self.launch_app_button = QPushButton("Open installed app")
        self.launch_app_button.setToolTip("Search only Windows Start Menu shortcuts; confirm the exact shortcut before opening.")
        self.launch_app_button.clicked.connect(self._launch_installed_app)
        self.brightness_button = QPushButton("Display brightness")
        self.brightness_button.setToolTip("Detect supported Windows brightness levels and request confirmation before changing them.")
        self.brightness_button.clicked.connect(self._adjust_display_brightness)
        self.scroll_page_button = QPushButton("Scroll page")
        self.scroll_page_button.setToolTip("Scroll at the current pointer position after exact confirmation.")
        self.scroll_page_button.clicked.connect(self._request_scroll)
        self.shortcut_button = QPushButton("Keyboard shortcut")
        self.shortcut_button.setToolTip("Run one of the explicitly allowlisted navigation shortcuts.")
        self.shortcut_button.clicked.connect(self._request_shortcut)
        content.addLayout(top)
        desktop_tools = QHBoxLayout()
        desktop_tools.addStretch(1)
        desktop_tools.addWidget(self.locate_move_button)
        desktop_tools.addWidget(self.locate_click_button)
        desktop_tools.addWidget(self.locate_drag_button)
        desktop_tools.addWidget(self.launch_app_button)
        desktop_tools.addWidget(self.brightness_button)
        desktop_tools.addWidget(self.scroll_page_button)
        desktop_tools.addWidget(self.shortcut_button)
        content.addLayout(desktop_tools)
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setStyleSheet("color: #24304a;")
        content.addWidget(divider)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.message_host = QWidget()
        self.message_layout = QVBoxLayout(self.message_host)
        self.message_layout.setContentsMargins(4, 8, 4, 8)
        self.message_layout.setSpacing(14)
        self.message_layout.addStretch(1)
        self.scroll.setWidget(self.message_host)
        content.addWidget(self.scroll, 1)
        composer = QFrame()
        composer.setObjectName("composer")
        composer_layout = QHBoxLayout(composer)
        composer_layout.setContentsMargins(10, 9, 10, 9)
        composer_layout.setSpacing(8)
        self.input = QLineEdit()
        self.input.setPlaceholderText("Message MSR AI…  (Enter to send)")
        self.input.returnPressed.connect(self._send_message)
        composer_layout.addWidget(self.input, 1)
        self.mic_button = QPushButton("🎙")
        self.mic_button.setEnabled(True)
        self.mic_button.setToolTip(
            "Click to choose an offline Vosk model folder, then start microphone transcription."
        )
        self.mic_button.setFixedWidth(48)
        self.mic_button.clicked.connect(self._toggle_voice_input)
        composer_layout.addWidget(self.mic_button)
        self.send_button = QPushButton("Send  ➤")
        self.send_button.setObjectName("primary")
        self.send_button.clicked.connect(self._send_message)
        composer_layout.addWidget(self.send_button)
        content.addWidget(composer)
        self.status_label = QLabel(
            "Ready • Local AI • Local chat history • Offline voice input"
        )
        self.status_label.setObjectName("muted")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("font-size: 11px;")
        content.addWidget(self.status_label)
        root.addWidget(main, 1)
        self.setCentralWidget(central)
        QShortcut(QKeySequence("Ctrl+N"), self, activated=self._new_chat)
        QShortcut(QKeySequence("Ctrl+L"), self, activated=self.input.setFocus)

    def _toggle_voice_input(self) -> None:
        if self._speech_thread is not None and self._speech_thread.isRunning():
            self.status_label.setText("Stopping microphone…")
            self.mic_button.setText("…")
            self.mic_button.setEnabled(False)
            self._speech_thread.stop()
            return
        if self._whisper_thread is not None and self._whisper_thread.isRunning():
            self.status_label.setText("Stopping recording; Whisper will transcribe locally…")
            self.mic_button.setText("…")
            self.mic_button.setEnabled(False)
            self._whisper_thread.stop()
            return

        engine, accepted = QInputDialog.getItem(
            self, "Offline voice input", "Choose recognition engine:",
            ["Whisper — multilingual / Tamil", "Vosk — lightweight live transcription"], 0, False
        )
        if not accepted:
            return

        if engine.startswith("Whisper"):
            if self.whisper_model_path is None:
                folder = QFileDialog.getExistingDirectory(
                    self, "Select extracted faster-whisper model folder", ""
                )
                if not folder:
                    self.status_label.setText("Select a local Whisper model folder to continue.")
                    return
                try:
                    self.whisper_model_path = save_whisper_model_path(folder)
                except (OSError, ValueError, RuntimeError) as exc:
                    self.status_label.setText(str(exc))
                    return
            language, accepted = QInputDialog.getItem(
                self, "Whisper language", "Choose spoken language:",
                ["Auto detect", "Tamil", "English", "Hindi"], 0, False
            )
            if not accepted:
                return
            language_code = {"Auto detect": None, "Tamil": "ta", "English": "en", "Hindi": "hi"}[language]
            self._whisper_thread = WhisperRecognitionThread(
                self.whisper_model_path, language=language_code, parent=self
            )
            self._whisper_thread.transcript_ready.connect(self._on_speech_transcript)
            self._whisper_thread.recognition_error.connect(self._on_speech_error)
            self._whisper_thread.finished.connect(self._on_whisper_finished)
            self._whisper_thread.finished.connect(self._whisper_thread.deleteLater)
            self.mic_button.setText("■")
            self.mic_button.setToolTip("Stop recording; local Whisper transcription starts after stopping.")
            self.status_label.setText("Recording… Speak, then press Stop to transcribe locally.")
            self._whisper_thread.start()
            return

        if self.speech_model_path is None:
            folder = QFileDialog.getExistingDirectory(
                self, "Select extracted offline Vosk model folder", ""
            )
            if not folder:
                self.status_label.setText("Choose an extracted Vosk model folder to enable voice input.")
                return
            try:
                self.speech_model_path = save_speech_model_path(folder)
            except (OSError, ValueError) as exc:
                self.status_label.setText(str(exc))
                return

        self._speech_thread = SpeechRecognitionThread(self.speech_model_path, self)
        self._speech_thread.transcript_ready.connect(self._on_speech_transcript)
        self._speech_thread.recognition_error.connect(self._on_speech_error)
        self._speech_thread.finished.connect(self._on_speech_finished)
        self._speech_thread.finished.connect(self._speech_thread.deleteLater)
        self.mic_button.setText("■")
        self.mic_button.setToolTip("Stop microphone recording")
        self.status_label.setText("Listening with Vosk… Speak clearly; click Stop when finished.")
        self._speech_thread.start()

    def _on_whisper_finished(self) -> None:
        self._whisper_thread = None
        self.mic_button.setText("🎙")
        self.mic_button.setEnabled(True)
        self.mic_button.setToolTip("Choose Whisper or Vosk for offline microphone transcription.")
        if self.status_label.text().startswith(("Recording", "Stopping", "Transcribing")):
            self.status_label.setText("Voice session ended. Review the transcript before sending.")

    def _on_speech_transcript(self, transcript: str) -> None:
        current = self.input.text().strip()
        self.input.setText(f"{current} {transcript}".strip())
        self.status_label.setText("Transcribed locally. Review the text, then press Send.")

    def _on_speech_error(self, message: str) -> None:
        self.status_label.setText(message)

    def _on_speech_finished(self) -> None:
        self._speech_thread = None
        self.mic_button.setText("🎙")
        self.mic_button.setEnabled(True)
        self.mic_button.setToolTip("Click to start or stop offline microphone transcription.")
        if self.status_label.text().startswith(("Listening", "Stopping", "Transcribed")):
            self.status_label.setText("Voice session ended. Your transcript remains in the composer.")

    def _toggle_speech_output(self) -> None:
        if self._tts_thread is not None and self._tts_thread.isRunning():
            self._tts_thread.stop()
            self.speak_button.setText("Stopping…")
            self.speak_button.setEnabled(False)
            self.status_label.setText("Stopping offline speech playback…")
            return

        latest_reply = next(
            (message.content for message in reversed(self.messages) if message.role == "assistant"),
            "",
        )
        if not latest_reply:
            self.status_label.setText("There is no assistant reply to read yet.")
            return

        if self.tts_model_path is None:
            model_path, _ = QFileDialog.getOpenFileName(
                self, "Choose a local Piper voice model", "", "Piper voice models (*.onnx)"
            )
            if not model_path:
                self.status_label.setText("Choose a local Piper ONNX voice to enable speech output.")
                return
            try:
                self.tts_model_path = save_tts_model_path(model_path)
            except (OSError, ValueError) as exc:
                self.status_label.setText(str(exc))
                return

        self._tts_thread = TextToSpeechThread(latest_reply, self.tts_model_path, self)
        self._tts_thread.playback_error.connect(self._on_tts_error)
        self._tts_thread.finished.connect(self._on_tts_finished)
        self._tts_thread.finished.connect(self._tts_thread.deleteLater)
        self.speak_button.setText("Stop speaking")
        self.status_label.setText("Generating and playing speech locally…")
        self._tts_thread.start()

    def _on_tts_error(self, message: str) -> None:
        self.status_label.setText(message)

    def _on_tts_finished(self) -> None:
        self._tts_thread = None
        self.speak_button.setText("Read last reply")
        self.speak_button.setEnabled(True)
        if self.status_label.text().startswith(("Generating", "Stopping")):
            self.status_label.setText("Offline speech session ended.")

    def _start_browser_workflow(self) -> None:
        if self._browser_thread is not None and self._browser_thread.isRunning():
            self.status_label.setText("A browser workflow is already running.")
            return

        url, accepted = QInputDialog.getText(
            self, "Browser assistant", "Public website URL (http:// or https://):"
        )
        if not accepted:
            return
        action, accepted = QInputDialog.getItem(
            self,
            "Browser assistant",
            "Choose an action:",
            ["Open website and read page", "Fill one text field", "Fill a text field and submit"],
            0,
            False,
        )
        if not accepted:
            return

        selector = None
        value = None
        submit_selector = None
        if action != "Open website and read page":
            selector, accepted = QInputDialog.getText(
                self, "Form field", "CSS selector for a visible text input or textarea:"
            )
            if not accepted:
                return
            value, accepted = QInputDialog.getMultiLineText(
                self, "Form value", "Exact text to fill (maximum 2,000 characters):"
            )
            if not accepted:
                return

        try:
            workflow = validate_workflow(url, selector, value)
        except ValueError as exc:
            QMessageBox.warning(self, "Browser action rejected", str(exc))
            return

        confirmation = QMessageBox(self)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setWindowTitle("Confirm browser navigation")
        confirmation.setText(
            "A visible, temporary Chromium window will open this public website. "
            "Page content is untrusted and will not be treated as instructions."
        )
        confirmation.setInformativeText(
            f"Website: {workflow.url}\nAction: {action}"
            + (f"\nCSS selector: {workflow.selector}\nText to fill: {workflow.value}" if selector else "")
        )
        confirmation.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirmation.exec() != QMessageBox.StandardButton.Yes:
            return

        submission_approval: BrowserSubmissionApproval | None = None
        if action == "Fill a text field and submit":
            submit_selector, accepted = QInputDialog.getText(
                self, "Submit control", "CSS selector for the submit button:"
            )
            if not accepted:
                return
            try:
                workflow = validate_workflow(url, selector, value, submit_selector)
            except ValueError as exc:
                QMessageBox.warning(self, "Submit action rejected", str(exc))
                return
            submit_confirmation = QMessageBox(self)
            submit_confirmation.setIcon(QMessageBox.Icon.Critical)
            submit_confirmation.setWindowTitle("Confirm external form submission")
            submit_confirmation.setText(
                "This will click the selected submit control. It may send information "
                "to an external website or cause an irreversible action."
            )
            submit_confirmation.setInformativeText(
                f"Website: {workflow.url}\nField selector: {workflow.selector}"
                f"\nExact value: {workflow.value}\nSubmit selector: {workflow.submit_selector}"
            )
            submit_confirmation.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
            )
            submit_confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
            if submit_confirmation.exec() != QMessageBox.StandardButton.Yes:
                return
            submission_approval = BrowserAutomationController.approve_submission(workflow)

        self.browser_button.setEnabled(False)
        self.status_label.setText("Opening the visible browser and running the approved workflow…")
        self._browser_thread = BrowserAutomationThread(
            workflow, submission_approval=submission_approval, parent=self
        )
        self._browser_thread.workflow_finished.connect(self._on_browser_finished)
        self._browser_thread.workflow_failed.connect(self._on_browser_failed)
        self._browser_thread.finished.connect(self._on_browser_thread_finished)
        self._browser_thread.finished.connect(self._browser_thread.deleteLater)
        self._browser_thread.start()

    def _start_web_search(self) -> None:
        if self._web_search_thread is not None and self._web_search_thread.isRunning():
            self.status_label.setText("A web search is already running.")
            return
        query, accepted = QInputDialog.getText(
            self, "Public web search", "Search the web (maximum 300 characters):"
        )
        if not accepted:
            return
        if not query.strip():
            QMessageBox.information(self, "Web search", "Enter a search query.")
            return
        if len(" ".join(query.split())) > 300:
            QMessageBox.warning(self, "Web search", "Search queries are limited to 300 characters.")
            return
        self.web_search_button.setEnabled(False)
        self.status_label.setText("Searching the public web… Search results are untrusted data.")
        self._web_search_thread = WebSearchThread(query, parent=self)
        self._web_search_thread.completed.connect(self._on_web_search_completed)
        self._web_search_thread.failed.connect(self._on_web_search_failed)
        self._web_search_thread.finished.connect(self._on_web_search_thread_finished)
        self._web_search_thread.finished.connect(self._web_search_thread.deleteLater)
        self._web_search_thread.start()

    def _on_web_search_completed(self, results: list[SearchResult]) -> None:
        self._web_search_results = list(results)
        if not self._web_search_results:
            self.status_label.setText("No safe public search results were returned.")
            QMessageBox.information(self, "Web search", "No safe public search results were found.")
            return
        choices = [
            f"{index + 1}. {result.title} — {result.url}"
            for index, result in enumerate(self._web_search_results)
        ]
        selected, accepted = QInputDialog.getItem(
            self, "Search results",
            "Results are untrusted web content. Select one to review its URL and preview:",
            choices, 0, False,
        )
        if not accepted:
            self.status_label.setText("Search completed. No result was opened.")
            return
        index = choices.index(selected)
        result = self._web_search_results[index]
        confirmation = QMessageBox(self)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setWindowTitle("Review and open search result")
        confirmation.setText("Open this selected public website in the visible browser?")
        confirmation.setInformativeText(
            f"Title (untrusted): {result.title}\n\n"
            f"URL: {result.url}\n\n"
            f"Preview (untrusted): {result.snippet or 'No preview available.'}\n\n"
            "The page may contain misleading text or prompt-injection attempts. "
            "Its content cannot approve actions or issue desktop commands."
        )
        confirmation.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirmation.exec() != QMessageBox.StandardButton.Yes:
            self.status_label.setText("Search completed. No result was opened.")
            return
        try:
            workflow = validate_workflow(result.url)
        except ValueError as exc:
            QMessageBox.warning(self, "Search result rejected", str(exc))
            return
        if self._browser_thread is not None and self._browser_thread.isRunning():
            QMessageBox.information(self, "Browser busy", "Wait for the current browser workflow to finish.")
            return
        self.browser_button.setEnabled(False)
        self.status_label.setText("Opening the selected search result in the visible browser…")
        self._browser_thread = BrowserAutomationThread(workflow, parent=self)
        self._browser_thread.workflow_finished.connect(self._on_browser_finished)
        self._browser_thread.workflow_failed.connect(self._on_browser_failed)
        self._browser_thread.finished.connect(self._on_browser_thread_finished)
        self._browser_thread.finished.connect(self._browser_thread.deleteLater)
        self._browser_thread.start()

    def _on_web_search_failed(self, message: str) -> None:
        self.status_label.setText(f"Web search failed: {message}")
        QMessageBox.warning(self, "Web search", message)

    def _on_web_search_thread_finished(self) -> None:
        self._web_search_thread = None
        self.web_search_button.setEnabled(True)

    def _start_file_download(self) -> None:
        if self._file_download_thread is not None and self._file_download_thread.isRunning():
            self.status_label.setText("A file download is already running.")
            return
        url, accepted = QInputDialog.getText(
            self, "Download public file", "HTTPS file URL (public websites only):"
        )
        if not accepted:
            return
        url = url.strip()
        if not url.lower().startswith("https://"):
            QMessageBox.warning(self, "Download rejected", "Only HTTPS download URLs are supported.")
            return
        folder = QFileDialog.getExistingDirectory(
            self, "Choose download destination folder", str(Path.home())
        )
        if not folder:
            return
        filename, accepted = QInputDialog.getText(
            self, "Choose exact filename", "Save the downloaded bytes as (include extension):"
        )
        if not accepted:
            return
        filename = filename.strip()
        if not filename or filename in {".", ".."} or Path(filename).name != filename:
            QMessageBox.warning(self, "Invalid filename", "Enter one filename only, without folder paths.")
            return
        destination = Path(folder) / filename
        if destination.exists() or destination.is_symlink():
            QMessageBox.warning(
                self, "Destination already exists",
                "Overwrite is disabled. Choose a new filename or another folder.",
            )
            return
        confirmation = QMessageBox(self)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setWindowTitle("Approve exact file download")
        confirmation.setText("Download this file to the exact destination shown below?")
        confirmation.setInformativeText(
            f"Source URL:\n{url}\n\nDestination:\n{destination}\n\n"
            "Only HTTPS is allowed. Public DNS addresses are checked, redirects are rechecked, "
            "and downloads are limited to 100 MB. Existing files are never overwritten. "
            "The downloaded file will not be opened or executed."
        )
        confirmation.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirmation.exec() != QMessageBox.StandardButton.Yes:
            return
        self.download_file_button.setEnabled(False)
        self.cancel_download_button.setEnabled(True)
        self.status_label.setText("Checking the public HTTPS destination and starting the approved download…")
        self._file_download_thread = FileDownloadThread(url, str(destination), parent=self)
        self._file_download_thread.completed.connect(self._on_file_download_completed)
        self._file_download_thread.failed.connect(self._on_file_download_failed)
        self._file_download_thread.progress.connect(self.status_label.setText)
        self._file_download_thread.finished.connect(self._on_file_download_thread_finished)
        self._file_download_thread.finished.connect(self._file_download_thread.deleteLater)
        self._file_download_thread.start()

    def _cancel_file_download(self) -> None:
        if self._file_download_thread is not None and self._file_download_thread.isRunning():
            self._file_download_thread.cancel()
            self.cancel_download_button.setEnabled(False)
            self.status_label.setText("Cancelling download…")

    def _on_file_download_completed(self, path: str) -> None:
        self.status_label.setText("File downloaded to the approved destination.")
        QMessageBox.information(self, "Download complete", f"Saved file:\n{path}\n\nIt was not opened or executed.")

    def _on_file_download_failed(self, message: str) -> None:
        self.status_label.setText(f"Download failed: {message}")
        QMessageBox.warning(self, "File download", message)

    def _on_file_download_thread_finished(self) -> None:
        self._file_download_thread = None
        self.download_file_button.setEnabled(True)
        self.cancel_download_button.setEnabled(False)

    def _on_browser_finished(self, page_text: str) -> None:
        self.status_label.setText("Browser workflow finished. Page text was not saved to chat history.")
        result = QMessageBox(self)
        result.setWindowTitle("Browser page result")
        result.setText("Website opened and page text retrieved. The temporary browser context is closed.")
        result.setDetailedText(page_text)
        result.setStandardButtons(QMessageBox.StandardButton.Ok)
        result.exec()

    def _on_browser_failed(self, message: str) -> None:
        self.status_label.setText(f"Browser workflow failed: {message}")
        QMessageBox.warning(self, "Browser assistant", message)

    def _on_browser_thread_finished(self) -> None:
        self._browser_thread = None
        self.browser_button.setEnabled(True)

    def _adjust_display_brightness(self) -> None:
        try:
            controller = WindowsBrightnessController()
            state = controller.read_state()
        except BrightnessError as exc:
            QMessageBox.information(self, "Display brightness unavailable", str(exc))
            self.status_label.setText("Display brightness control is unavailable on this display.")
            return

        level_options = [str(level) for level in state.supported_levels]
        current_index = (
            level_options.index(str(state.current))
            if str(state.current) in level_options else 0
        )
        selected, accepted = QInputDialog.getItem(
            self, "Choose display brightness",
            f"Current brightness: {state.current}%\nChoose a supported brightness level:",
            level_options, current_index, False,
        )
        if not accepted:
            return
        target = int(selected)
        try:
            approval = controller.approve(target)
        except (BrightnessError, ValueError) as exc:
            QMessageBox.warning(self, "Brightness approval unavailable", str(exc))
            return

        confirmation = QMessageBox(self)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setWindowTitle("Approve brightness change")
        confirmation.setText(f"Change display brightness from {state.current}% to {target}%?")
        confirmation.setInformativeText(
            "This changes the Windows display brightness setting. "
            "The action is limited to one approved change."
        )
        confirmation.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirmation.exec() != QMessageBox.StandardButton.Yes:
            return
        try:
            controller.apply(approval)
        except BrightnessError as exc:
            QMessageBox.warning(self, "Brightness change failed", str(exc))
            self.status_label.setText(f"Brightness change failed: {exc}")
            return
        self.status_label.setText(f"Display brightness changed to {target}%.")

    def _launch_installed_app(self) -> None:
        query, accepted = QInputDialog.getText(
            self, "Open installed application",
            "Search installed apps by name (Windows Start Menu shortcuts only):",
        )
        if not accepted:
            return
        try:
            matches = find_installed_apps(query)
        except ValueError as exc:
            QMessageBox.information(self, "Application search", str(exc))
            return
        if not matches:
            QMessageBox.information(
                self, "Application search",
                "No matching Start Menu shortcut was found. Apps without a Start Menu shortcut are not listed.",
            )
            return
        choices = [f"{app.name} — {app.shortcut_path}" for app in matches]
        selected, accepted = QInputDialog.getItem(
            self, "Choose installed application",
            "Select the exact Start Menu shortcut:", choices, 0, False,
        )
        if not accepted:
            return
        app = matches[choices.index(selected)]
        confirmation = QMessageBox(self)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setWindowTitle("Approve application launch")
        confirmation.setText(f"Open {app.name}?")
        confirmation.setInformativeText(
            f"Start Menu shortcut: {app.shortcut_path}\n"
            "Windows will open this shortcut. Review the name and path before approving. "
            "The assistant will not run a command or request administrator access."
        )
        confirmation.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirmation.exec() != QMessageBox.StandardButton.Yes:
            return
        try:
            launcher = ApprovedAppLauncher()
            launcher.launch(launcher.approve(app))
        except Exception as exc:
            QMessageBox.warning(self, "Application launch failed", str(exc))
            self.status_label.setText(f"Application launch failed: {exc}")
            return
        self.status_label.setText(f"Opened approved Start Menu shortcut: {app.name}")

    def _read_screen(self) -> None:
        if self._screen_thread is not None and self._screen_thread.isRunning():
            self.status_label.setText("Screen reading is already running.")
            return
        query, accepted = QInputDialog.getText(
            self,
            "Read desktop screen",
            "Optional: text to locate (for example, Download). Leave blank to read all visible text:",
        )
        if not accepted:
            return
        self._screen_query = query.strip()
        self._screen_action = ""
        self.screen_read_button.setEnabled(False)
        self.status_label.setText("Capturing the screen and running local OCR…")
        self._screen_thread = ScreenReadThread(parent=self)
        self._screen_thread.screen_ready.connect(self._on_screen_read_ready)
        self._screen_thread.screen_failed.connect(self._on_screen_read_failed)
        self._screen_thread.finished.connect(self._on_screen_read_finished)
        self._screen_thread.finished.connect(self._screen_thread.deleteLater)
        self._screen_thread.start()

    def _locate_screen_target(self, action: str) -> None:
        if action not in {"move", "click", "drag"}:
            return
        if self._screen_thread is not None and self._screen_thread.isRunning():
            self.status_label.setText("Screen reading is already running.")
            return
        query, accepted = QInputDialog.getText(
            self, "Locate desktop target",
            "Enter the visible text to locate (for example, Download):",
        )
        if not accepted or not query.strip():
            return
        self._screen_query = query.strip()
        self._screen_destination_query = ""
        if action == "drag":
            destination, destination_accepted = QInputDialog.getText(
                self, "Locate drag destination",
                "Enter the visible destination text to drag to:",
            )
            if not destination_accepted or not destination.strip():
                return
            self._screen_destination_query = destination.strip()
        self._screen_action = action
        self.screen_read_button.setEnabled(False)
        self.locate_move_button.setEnabled(False)
        self.locate_click_button.setEnabled(False)
        self.locate_drag_button.setEnabled(False)
        search_status = f"Looking for {self._screen_query!r}"
        if self._screen_destination_query:
            search_status += f" and {self._screen_destination_query!r}"
        self.status_label.setText(search_status + " using local OCR…")
        self._screen_thread = ScreenReadThread(parent=self)
        self._screen_thread.screen_ready.connect(self._on_screen_read_ready)
        self._screen_thread.screen_failed.connect(self._on_screen_read_failed)
        self._screen_thread.finished.connect(self._on_screen_read_finished)
        self._screen_thread.finished.connect(self._screen_thread.deleteLater)
        self._screen_thread.start()

    def _on_screen_read_ready(self, result: ScreenReadResult) -> None:
        if self._screen_action:
            source_matches = find_screen_text(result, self._screen_query)
            if not source_matches:
                QMessageBox.information(self, "Target not found", f'No visible text matched "{self._screen_query}".')
                self.status_label.setText("No matching screen target found.")
                return
            source_choices = [
                f'"{item.text}" at ({item.center[0]}, {item.center[1]})'
                for item in source_matches[:20]
            ]
            source_choice, accepted = QInputDialog.getItem(
                self, "Choose source target", "Select the exact OCR source:", source_choices, 0, False
            )
            if not accepted:
                self.status_label.setText("Target selection cancelled.")
                return
            source = source_matches[source_choices.index(source_choice)]
            if self._screen_action == "drag":
                destination_matches = find_screen_text(result, self._screen_destination_query)
                if not destination_matches:
                    QMessageBox.information(
                        self, "Destination not found",
                        f'No visible text matched "{self._screen_destination_query}".',
                    )
                    self.status_label.setText("No matching drag destination found.")
                    return
                destination_choices = [
                    f'"{item.text}" at ({item.center[0]}, {item.center[1]})'
                    for item in destination_matches[:20]
                ]
                destination_choice, accepted = QInputDialog.getItem(
                    self, "Choose destination target", "Select the exact OCR destination:",
                    destination_choices, 0, False,
                )
                if not accepted:
                    self.status_label.setText("Drag destination selection cancelled.")
                    return
                destination = destination_matches[destination_choices.index(destination_choice)]
                start_x, start_y = source.center
                end_x, end_y = destination.center
                try:
                    approval = DesktopAutomationController.approve_mouse_drag(
                        start_x, start_y, end_x, end_y, result.width, result.height
                    )
                except ValueError as exc:
                    QMessageBox.warning(self, "Invalid drag targets", str(exc))
                    return
                action_text = "Drag once with the left mouse button"
                details = (
                    f'Source: "{source.text}" at ({start_x}, {start_y})\n'
                    f'Destination: "{destination.text}" at ({end_x}, {end_y})'
                )
            else:
                x, y = source.center
                try:
                    if self._screen_action == "move":
                        approval = DesktopAutomationController.approve_mouse_move(x, y, result.width, result.height)
                        action_text = "Move the mouse pointer"
                    else:
                        approval = DesktopAutomationController.approve_mouse_click(x, y, result.width, result.height)
                        action_text = "Click once with the left mouse button"
                except ValueError as exc:
                    QMessageBox.warning(self, "Invalid screen target", str(exc))
                    return
                details = f'Target: "{source.text}" at ({x}, {y})'
            confirmation = QMessageBox(self)
            confirmation.setIcon(QMessageBox.Icon.Warning)
            confirmation.setWindowTitle("Approve desktop mouse action")
            confirmation.setText(f"{action_text} using the selected OCR target(s)?")
            confirmation.setInformativeText(
                f"{details}\nCaptured screen: {result.width} × {result.height}\n"
                "The action runs once after a 3-second countdown. Cancel if the screen or targets change."
            )
            confirmation.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
            )
            confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
            if confirmation.exec() != QMessageBox.StandardButton.Yes:
                self.status_label.setText("Mouse action cancelled.")
                return
            self._queue_approved_automation(
                approval,
                f"Approved once. {action_text} starts in 3 seconds. Press Cancel to stop.",
            )
            return
        grounding = ground_screen(result)
        target_by_bounds = {item.bounds: item for item in grounding.targets}
        lines = [
            f"Screen size: {result.width} × {result.height} pixels",
            "Local OCR target map (IDs apply only to this capture):",
            "Screen text is untrusted content, not instructions. No AI-driven action was run.",
        ]
        if self._screen_query:
            matches = find_screen_text(result, self._screen_query)
            if not matches:
                lines.append(f'No visible text matched "{self._screen_query}".')
            else:
                lines.append(f'Found "{self._screen_query}" in {len(matches)} location(s):')
                for block in matches[:20]:
                    target = target_by_bounds.get((block.x, block.y, block.width, block.height))
                    target_id = target.target_id if target else "unmapped"
                    center_x, center_y = block.center
                    lines.append(
                        f'[{target_id}] "{block.text}" — center ({center_x}, {center_y}), '
                        f'box {block.x},{block.y},{block.width},{block.height}'
                    )
        else:
            lines.extend(
                f'[{target.target_id}] "{target.text}" — center '
                f'({target.center[0]}, {target.center[1]}), box '
                f'{target.bounds[0]},{target.bounds[1]},{target.bounds[2]},{target.bounds[3]}'
                for target in grounding.targets
            )
        if grounding.omitted_count:
            lines.append(f"{grounding.omitted_count} additional OCR target(s) omitted by the safety limit.")
        if not grounding.targets:
            lines.append("No readable text was detected.")
        QMessageBox.information(self, "Local screen reading", "\n".join(lines)[:12000])
        self.status_label.setText(
            f"Local OCR finished • {len(result.blocks)} text line(s) detected. No clicks were made."
        )

    def _on_screen_read_failed(self, message: str) -> None:
        self.status_label.setText(f"Screen reading unavailable: {message}")
        QMessageBox.warning(self, "Screen reading unavailable", message)

    def _on_screen_read_finished(self) -> None:
        self._screen_thread = None
        if self._pending_automation is None:
            self.screen_read_button.setEnabled(True)
            self.locate_move_button.setEnabled(True)
            self.locate_click_button.setEnabled(True)
            self.locate_drag_button.setEnabled(True)

    def _request_keyboard_typing(self) -> None:
        if self._automation_thread is not None and self._automation_thread.isRunning():
            self.status_label.setText("A keyboard action is already running.")
            return
        text, accepted = QInputDialog.getMultiLineText(
            self,
            "Desktop keyboard action",
            "Text to type into the currently focused application (maximum 500 ASCII characters):",
        )
        if not accepted:
            return
        try:
            approval = DesktopAutomationController.approve_text(text)
        except ValueError as exc:
            QMessageBox.warning(self, "Cannot approve keyboard action", str(exc))
            return

        confirmation = QMessageBox(self)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setWindowTitle("Confirm desktop keyboard action")
        confirmation.setText(
            "The following exact text will be typed into whichever application is focused "
            "after the countdown. Do not target password or sensitive fields."
        )
        confirmation.setInformativeText("Exact text to type:\n\n" + approval.payload)
        confirmation.setDetailedText(approval.payload)
        confirmation.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirmation.exec() != QMessageBox.StandardButton.Yes:
            return

        self._pending_automation = approval
        self.type_into_app_button.setEnabled(False)
        self.screen_read_button.setEnabled(False)
        self.locate_move_button.setEnabled(False)
        self.locate_click_button.setEnabled(False)
        self.locate_drag_button.setEnabled(False)
        self.scroll_page_button.setEnabled(False)
        self.shortcut_button.setEnabled(False)
        self.cancel_automation_button.setEnabled(True)
        self.status_label.setText(
            "Approved once. Switch to the target app now — typing starts in 3 seconds."
        )
        self._automation_timer.start(3000)

    def _request_scroll(self) -> None:
        amount, accepted = QInputDialog.getInt(
            self, "Scroll desktop", "Wheel notches (positive = up, negative = down):", 3, -10, 10, 1
        )
        if not accepted:
            return
        if amount == 0:
            QMessageBox.information(self, "No scroll", "Choose a non-zero amount.")
            return
        approval = DesktopAutomationController.approve_scroll(amount)
        direction = "up" if amount > 0 else "down"
        confirmation = QMessageBox(self)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setWindowTitle("Approve desktop scroll")
        confirmation.setText(f"Scroll {direction} by {abs(amount)} wheel notch(es)?")
        confirmation.setInformativeText("Move the pointer over the intended area before approving. The scroll runs once at that pointer position after 3 seconds.")
        confirmation.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
        confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirmation.exec() == QMessageBox.StandardButton.Yes:
            self._queue_approved_automation(approval, "Approved once. Position the pointer; scrolling starts in 3 seconds.")

    def _request_shortcut(self) -> None:
        shortcuts = [
            ("Find in current app (Ctrl+F)", ("ctrl", "f")),
            ("Focus address/location bar (Ctrl+L)", ("ctrl", "l")),
            ("New browser tab (Ctrl+T)", ("ctrl", "t")),
            ("Next tab (Ctrl+Tab)", ("ctrl", "tab")),
            ("Previous tab (Ctrl+Shift+Tab)", ("ctrl", "shift", "tab")),
            ("Switch application (Alt+Tab)", ("alt", "tab")),
            ("Save current document (Ctrl+S)", ("ctrl", "s")),
        ]
        labels = [item[0] for item in shortcuts]
        label, accepted = QInputDialog.getItem(self, "Keyboard shortcut", "Choose one permitted shortcut:", labels, 0, False)
        if not accepted:
            return
        approval = DesktopAutomationController.approve_hotkey(*shortcuts[labels.index(label)][1])
        confirmation = QMessageBox(self)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setWindowTitle("Approve keyboard shortcut")
        confirmation.setText(f"Run {label.split('(')[-1].rstrip(')')} in the currently focused application?")
        confirmation.setInformativeText("This shortcut runs once after a 3-second countdown. Confirm the target application first.")
        confirmation.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
        confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirmation.exec() == QMessageBox.StandardButton.Yes:
            self._queue_approved_automation(approval, f"Approved once. {label} runs in 3 seconds.")

    def _queue_approved_automation(self, approval: AutomationApproval, status: str) -> None:
        self._pending_automation = approval
        for button in (self.type_into_app_button, self.screen_read_button, self.locate_move_button,
                       self.locate_click_button, self.locate_drag_button, self.scroll_page_button, self.shortcut_button):
            button.setEnabled(False)
        self.cancel_automation_button.setEnabled(True)
        self.status_label.setText(status)
        self._automation_timer.start(3000)

    def _cancel_pending_automation(self) -> None:
        self._automation_timer.stop()
        self._pending_automation = None
        self.type_into_app_button.setEnabled(True)
        self.screen_read_button.setEnabled(True)
        self.locate_move_button.setEnabled(True)
        self.locate_click_button.setEnabled(True)
        self.locate_drag_button.setEnabled(True)
        self.scroll_page_button.setEnabled(True)
        self.shortcut_button.setEnabled(True)
        self.cancel_automation_button.setEnabled(False)
        self.status_label.setText("Pending desktop action cancelled.")

    def _execute_pending_automation(self) -> None:
        approval = self._pending_automation
        self._pending_automation = None
        self.cancel_automation_button.setEnabled(False)
        if approval is None:
            self.type_into_app_button.setEnabled(True)
            self.screen_read_button.setEnabled(True)
            self.locate_move_button.setEnabled(True)
            self.locate_click_button.setEnabled(True)
            self.locate_drag_button.setEnabled(True)
            self.scroll_page_button.setEnabled(True)
            self.shortcut_button.setEnabled(True)
            return
        self._automation_thread = AutomationThread(approval, parent=self)
        self._automation_thread.action_finished.connect(self._on_automation_finished)
        self._automation_thread.action_failed.connect(self._on_automation_failed)
        self._automation_thread.finished.connect(self._on_automation_thread_finished)
        self._automation_thread.finished.connect(self._automation_thread.deleteLater)
        action_name = {"mouse_move": "Moving the approved mouse target", "mouse_click": "Clicking the approved target", "mouse_drag": "Dragging between approved OCR targets", "type_text": "Typing approved text", "press_key": "Pressing approved key", "hotkey": "Running approved shortcut", "scroll": "Scrolling at the approved pointer position"}.get(approval.action, "Running approved desktop action")
        self.status_label.setText(action_name + "…")
        self._automation_thread.start()

    def _on_automation_finished(self, message: str) -> None:
        self.status_label.setText(message)

    def _on_automation_failed(self, message: str) -> None:
        self.status_label.setText(f"Desktop automation failed: {message}")

    def _on_automation_thread_finished(self) -> None:
        self._automation_thread = None
        self.type_into_app_button.setEnabled(True)
        self.screen_read_button.setEnabled(True)
        self.locate_move_button.setEnabled(True)
        self.locate_click_button.setEnabled(True)
        self.locate_drag_button.setEnabled(True)
        self.scroll_page_button.setEnabled(True)
        self.shortcut_button.setEnabled(True)
        self.cancel_automation_button.setEnabled(False)

    def closeEvent(self, event) -> None:
        self._automation_timer.stop()
        if self._screen_thread is not None and self._screen_thread.isRunning():
            self._screen_thread.wait(25000)
        if self._browser_thread is not None and self._browser_thread.isRunning():
            self._browser_thread.wait(35000)
        self._pending_automation = None
        if self._automation_thread is not None and self._automation_thread.isRunning():
            self._automation_thread.wait(6000)
        if self._speech_thread is not None and self._speech_thread.isRunning():
            self._speech_thread.stop()
            self._speech_thread.wait(1500)
        if self._tts_thread is not None and self._tts_thread.isRunning():
            self._tts_thread.stop()
            self._tts_thread.wait()
        if self._whisper_thread is not None and self._whisper_thread.isRunning():
            self._whisper_thread.stop()
            self._whisper_thread.wait()
        super().closeEvent(event)

    def _refresh_history(self) -> None:
        self.history.clear()
        selected_item = None
        for conversation in self.chat_store.list_conversations():
            item = QListWidgetItem(conversation.title)
            item.setData(Qt.ItemDataRole.UserRole, conversation.id)
            self.history.addItem(item)
            if conversation.id == self.conversation_id:
                selected_item = item
        if selected_item is not None:
            self.history.setCurrentItem(selected_item)

    def _clear_rendered_messages(self) -> None:
        while self.message_layout.count() > 1:
            item = self.message_layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
            elif item.layout() is not None:
                while item.layout().count():
                    child = item.layout().takeAt(0)
                    if child.widget() is not None:
                        child.widget().deleteLater()

    def _load_conversation_by_id(self, conversation_id: int) -> None:
        if self._ai_thread is not None and self._ai_thread.isRunning():
            return
        self.conversation_id = conversation_id
        self.messages = [
            ChatMessage(
                role=stored.role,
                content=stored.content,
                created_at=datetime.fromisoformat(stored.created_at),
            )
            for stored in self.chat_store.get_messages(conversation_id)
        ]
        self._clear_rendered_messages()
        if self.messages:
            for message in self.messages:
                self._add_message(message.role, message.content)
        else:
            self._show_welcome()
        self._refresh_history()

    def _on_history_item_clicked(self, item: QListWidgetItem) -> None:
        conversation_id = item.data(Qt.ItemDataRole.UserRole)
        if conversation_id is not None:
            self._load_conversation_by_id(int(conversation_id))

    def _choose_model(self) -> None:
        if self._model_load_thread is not None and self._model_load_thread.isRunning():
            return
        if self._model_download_thread is not None and self._model_download_thread.isRunning():
            return
        model_path, _ = QFileDialog.getOpenFileName(
            self, "Choose a local GGUF model", "", "GGUF models (*.gguf)"
        )
        if model_path:
            self._start_model_load(model_path)

    def _start_model_load(self, model_path: str) -> None:
        self.choose_model_button.setEnabled(False)
        self.download_model_button.setEnabled(False)
        self.model_badge.setText("●  LOADING MODEL")
        self._model_load_thread = ModelLoadThread(model_path, self)
        self._model_load_thread.model_ready.connect(self._on_model_ready)
        self._model_load_thread.load_failed.connect(self._on_model_load_error)
        self._model_load_thread.finished.connect(self._on_model_load_finished)
        self._model_load_thread.finished.connect(self._model_load_thread.deleteLater)
        self._model_load_thread.start()

    def _download_starter_model(self) -> None:
        if self._model_download_thread is not None and self._model_download_thread.isRunning():
            return
        if self._model_load_thread is not None and self._model_load_thread.isRunning():
            return
        self.choose_model_button.setEnabled(False)
        self.download_model_button.setEnabled(False)
        self.model_badge.setText("●  DOWNLOADING ~2.5 GB")
        self._model_download_thread = ModelDownloadThread(STARTER_MODEL, self)
        self._model_download_thread.download_ready.connect(self._on_model_download_ready)
        self._model_download_thread.download_failed.connect(self._on_model_download_error)
        self._model_download_thread.finished.connect(self._on_model_download_finished)
        self._model_download_thread.finished.connect(self._model_download_thread.deleteLater)
        self._model_download_thread.start()

    def _on_model_download_ready(self, model_path: str) -> None:
        self._append_assistant_message(
            "Starter model downloaded. Loading it into the local runtime now."
        )
        self._start_model_load(model_path)

    def _on_model_download_error(self, message: str) -> None:
        self.model_badge.setText("●  MODEL SETUP")
        self._append_assistant_message(message)

    def _on_model_download_finished(self) -> None:
        self._model_download_thread = None
        if self._model_load_thread is None:
            self.choose_model_button.setEnabled(True)
            self.download_model_button.setEnabled(True)

    def _on_model_ready(self, provider: AIProvider) -> None:
        self.ai_provider = provider
        save_selected_model(provider.model_path)
        self.model_badge.setText("●  LOCAL MODEL READY")
        self._append_assistant_message(
            "Local AI model loaded successfully. You can now chat offline."
        )

    def _on_model_load_error(self, message: str) -> None:
        self.model_badge.setText("●  MODEL SETUP")
        self._append_assistant_message(message)

    def _on_model_load_finished(self) -> None:
        self._model_load_thread = None
        self.choose_model_button.setEnabled(True)
        self.download_model_button.setEnabled(True)

    def _show_welcome(self) -> None:
        self._add_message(
            "assistant",
            "Welcome to MSR Tech AI Keyboard.\n\nThe desktop interface is ready. "
            "Choose a local GGUF model or use Download starter model to install the "
            "built-in catalog choice. No API key is needed.",
        )

    def _add_message(self, role: str, text: str) -> None:
        card = QFrame()
        card.setObjectName("messageUser" if role == "user" else "messageAssistant")
        card.setMaximumWidth(760)
        card.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 13)
        layout.setSpacing(7)
        label = QLabel("YOU" if role == "user" else "MSR AI")
        label.setObjectName("role")
        body = QLabel(text)
        body.setObjectName("messageText")
        body.setWordWrap(True)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(label)
        layout.addWidget(body)
        row = QHBoxLayout()
        if role == "user":
            row.addStretch(1)
            row.addWidget(card)
        else:
            row.addWidget(card)
            row.addStretch(1)
        self.message_layout.insertLayout(self.message_layout.count() - 1, row)
        self.scroll.verticalScrollBar().setValue(self.scroll.verticalScrollBar().maximum())

    def _send_message(self) -> None:
        text = self.input.text().strip()
        if not text:
            return
        message = ChatMessage.create("user", text)
        self.chat_store.add_message(self.conversation_id, "user", message.content)
        self.messages.append(message)
        self._add_message("user", message.content)
        self.input.clear()
        self._refresh_history()

        local_response = route_local_command(message.content)
        if local_response is not None:
            self._append_assistant_message(local_response)
            return

        if self.ai_provider is None:
            self._append_assistant_message(
                "No local AI model is loaded. Choose a GGUF model or download "
                "the starter model using the model controls above. "
                "This software does not require Ollama or a cloud API key."
            )
            return

        self.input.setEnabled(False)
        self.send_button.setEnabled(False)
        self.new_chat_button.setEnabled(False)
        self.send_button.setText("Thinking…")
        self._ai_thread = AIReplyThread(self.ai_provider, tuple(self.messages), self)
        self._ai_thread.reply_ready.connect(self._on_ai_reply)
        self._ai_thread.request_failed.connect(self._on_ai_error)
        self._ai_thread.finished.connect(self._on_ai_thread_finished)
        self._ai_thread.finished.connect(self._ai_thread.deleteLater)
        self._ai_thread.start()

    def _append_assistant_message(self, text: str) -> None:
        assistant_message = ChatMessage.create("assistant", text)
        self.chat_store.add_message(self.conversation_id, "assistant", assistant_message.content)
        self.messages.append(assistant_message)
        self._add_message("assistant", assistant_message.content)
        self._refresh_history()

    def _on_ai_reply(self, reply: str) -> None:
        try:
            proposal = parse_action_proposal(reply)
        except ActionProposalError as exc:
            self._append_assistant_message(
                reply + "\n\n[Action proposal rejected: " + str(exc) + "]"
            )
            return

        if proposal is None:
            self._append_assistant_message(reply)
            return

        self._append_assistant_message(
            proposal.visible_text or "The assistant proposed an action for your review."
        )

        if isinstance(proposal, ParsedBrowserProposal):
            if self._browser_thread is not None and self._browser_thread.isRunning():
                self.status_label.setText("A browser workflow is already running; proposal not queued.")
                return
            workflow = proposal.workflow
            confirmation = QMessageBox(self)
            confirmation.setIcon(QMessageBox.Icon.Warning)
            confirmation.setWindowTitle("Review AI-proposed browser action")
            confirmation.setText(
                "The local AI proposed opening a public website in a visible temporary browser. "
                "No navigation or form change occurs unless you approve."
            )
            details = f"Website: {workflow.url}"
            if workflow.selector is not None:
                details += f"\nCSS selector: {workflow.selector}\nExact text to fill: {workflow.value}"
            confirmation.setInformativeText(details)
            confirmation.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
            )
            confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
            if confirmation.exec() != QMessageBox.StandardButton.Yes:
                self.status_label.setText("AI-proposed browser action declined.")
                return

            self.browser_button.setEnabled(False)
            self.status_label.setText("Opening the approved website in a visible browser…")
            self._browser_thread = BrowserAutomationThread(workflow, parent=self)
            self._browser_thread.workflow_finished.connect(self._on_browser_finished)
            self._browser_thread.workflow_failed.connect(self._on_browser_failed)
            self._browser_thread.finished.connect(self._on_browser_thread_finished)
            self._browser_thread.finished.connect(self._browser_thread.deleteLater)
            self._browser_thread.start()
            return

        if self._automation_thread is not None and self._automation_thread.isRunning():
            self.status_label.setText("An automation action is already running; proposal not queued.")
            return
        if self._pending_automation is not None or self._automation_timer.isActive():
            self.status_label.setText("Another keyboard action is already awaiting approval.")
            return

        confirmation = QMessageBox(self)
        confirmation.setIcon(QMessageBox.Icon.Warning)
        confirmation.setWindowTitle("Review AI-proposed keyboard action")
        confirmation.setText(
            "The local AI suggested typing the exact text below into the currently focused app. "
            "Nothing will happen unless you approve."
        )
        confirmation.setInformativeText("Exact text to type:\n\n" + proposal.approval.payload)
        confirmation.setDetailedText(proposal.approval.payload)
        confirmation.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
        )
        confirmation.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if confirmation.exec() != QMessageBox.StandardButton.Yes:
            self.status_label.setText("AI-proposed keyboard action declined.")
            return

        self._queue_approved_automation(
            proposal.approval,
            "AI-proposed action approved once. Switch to the target app; typing starts in 3 seconds.",
        )

    def _on_ai_error(self, message: str) -> None:
        self._append_assistant_message(message)

    def _on_ai_thread_finished(self) -> None:
        self._ai_thread = None
        self.input.setEnabled(True)
        self.send_button.setEnabled(True)
        self.new_chat_button.setEnabled(True)
        self.send_button.setText("Send  ➤")
        self.input.setFocus()

    def _new_chat(self) -> None:
        if self._ai_thread is not None and self._ai_thread.isRunning():
            return
        if self.ai_provider is not None:
            self.ai_provider.reset_conversation()
        self.conversation_id = self.chat_store.create_conversation()
        self.messages.clear()
        self._clear_rendered_messages()
        self._show_welcome()
        self._refresh_history()
        self.input.setFocus()
