"""Main PySide6 chat window with local conversation persistence."""
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QPushButton, QScrollArea, QSizePolicy,
    QVBoxLayout, QWidget,
)

from msr_ai_keyboard.core.models import ChatMessage
from msr_ai_keyboard.models.chat_store import LocalChatStore
from msr_ai_keyboard.models.storage import (
    save_selected_model,
    save_speech_model_path,
    selected_speech_model_path,
    save_tts_model_path,
    selected_tts_model_path,
)
from msr_ai_keyboard.models.catalog import STARTER_MODEL
from msr_ai_keyboard.providers.base import AIProvider
from msr_ai_keyboard.ui.ai_reply_thread import AIReplyThread
from msr_ai_keyboard.ui.model_load_thread import ModelLoadThread
from msr_ai_keyboard.ui.model_download_thread import ModelDownloadThread
from msr_ai_keyboard.ui.speech_recognition_thread import SpeechRecognitionThread
from msr_ai_keyboard.ui.text_to_speech_thread import TextToSpeechThread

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
        self._tts_thread: TextToSpeechThread | None = None
        self.tts_model_path = selected_tts_model_path()
        self.speech_model_path = selected_speech_model_path()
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
        content.addLayout(top)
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

        if self.speech_model_path is None:
            folder = QFileDialog.getExistingDirectory(
                self,
                "Select extracted offline Vosk model folder",
                "",
            )
            if not folder:
                self.status_label.setText(
                    "Choose an extracted Vosk model folder to enable offline voice input."
                )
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
        self.status_label.setText("Listening… Speak clearly; click Stop when finished.")
        self._speech_thread.start()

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

    def closeEvent(self, event) -> None:
        if self._speech_thread is not None and self._speech_thread.isRunning():
            self._speech_thread.stop()
            self._speech_thread.wait(1500)
        if self._tts_thread is not None and self._tts_thread.isRunning():
            self._tts_thread.stop()
            self._tts_thread.wait(1500)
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
        self._append_assistant_message(reply)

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
