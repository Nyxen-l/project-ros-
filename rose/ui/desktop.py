"""PyQt6 desktop HUD connecting chat requests to ROSE's character."""
from __future__ import annotations
from collections.abc import Sequence
import os

from rose.ui.transcript import render_message_html

from rose.core.assistant import AssistantSession
from rose.core.conversation_store import ConversationStore, ConversationStoreError
from rose.core.events import AssistantEvent, AssistantEventType, EventBus
from rose.core.providers import ProviderError
from rose.providers.factory import create_provider
from rose.ui.launcher import load_launcher_settings
from rose.character.character_controller import CharacterController
from rose.character.character_states import CharacterState
from rose.character.config import load_character_config
from rose.character.qt_widget import QT_AVAILABLE, RoseCharacterWidget

SYSTEM_PROMPT = (
    "You are ROSE, a helpful and careful desktop AI assistant. "
    "Be clear, warm, and concise. Do not claim to perform computer actions."
)

class _UnavailableProvider:
    def complete(self, messages):
        raise ProviderError("The selected AI provider is not configured.")

def launch_desktop(argv: Sequence[str] | None = None) -> int:
    """Launch the optional PyQt6 chat-and-character HUD."""
    if not QT_AVAILABLE:
        raise RuntimeError(
            'The ROSE desktop HUD needs PyQt6. Install it with '
            'python -m pip install -e ".[desktop]".'
        )
    from PyQt6.QtCore import QThread, QTimer, Qt, pyqtSignal
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import (
        QApplication, QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
        QPushButton, QTextBrowser, QVBoxLayout, QWidget,
    )

    class ChatWorker(QThread):
        succeeded = pyqtSignal(str)
        failed = pyqtSignal(str)
        def __init__(self, session: AssistantSession, prompt: str):
            super().__init__()
            self.session, self.prompt = session, prompt
        def run(self):
            try:
                self.succeeded.emit(self.session.send(self.prompt).content)
            except ProviderError:
                self.failed.emit("I couldn't reach the selected AI provider. Check its configuration and connection.")
            except Exception:
                self.failed.emit("Something went wrong while processing that request.")

    class RoseWindow(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("ROSE — Desktop Assistant")
            self.resize(1120, 760)
            self.setMinimumSize(900, 620)
            self.bus = EventBus()
            self.character = CharacterController(self.bus)
            self.config = load_character_config()
            self.worker = None
            self.farewell_started = False
            try:
                settings = load_launcher_settings()
                provider_name = os.environ.get("ROSE_PROVIDER", settings["provider"])
                is_ollama = provider_name.strip().lower() == "ollama"
                model = os.environ.get("ROSE_MODEL") or (
                    os.environ.get("OLLAMA_MODEL") if is_ollama else None
                ) or settings["model"]
                base_url = os.environ.get("ROSE_BASE_URL") or (
                    os.environ.get("OLLAMA_BASE_URL") if is_ollama else None
                ) or settings["base_url"]
                provider = create_provider(provider_name, model=model, base_url=base_url)
                self.provider_ready = True
            except Exception as error:
                import logging
                logging.getLogger(__name__).warning(
                    "ROSE provider configuration is unavailable: %s", error
                )
                provider = _UnavailableProvider()
                self.provider_ready = False
            self.session = AssistantSession(provider, system_prompt=SYSTEM_PROMPT, event_bus=self.bus)
            self.store = ConversationStore()
            try:
                self.session.restore_history(self.store.load())
            except ConversationStoreError as error:
                import logging
                logging.getLogger(__name__).warning("Saved conversation was not loaded: %s", error)

            root = QWidget()
            root.setObjectName("root")
            outer = QVBoxLayout(root)
            outer.setContentsMargins(22, 18, 22, 18)
            outer.setSpacing(14)
            header = QHBoxLayout()
            brand = QLabel("ROSE")
            brand.setObjectName("brand")
            subtitle = QLabel("PERSONAL AI  /  DESKTOP HUD")
            subtitle.setObjectName("muted")
            header.addWidget(brand)
            header.addWidget(subtitle)
            header.addStretch(1)
            self.connection = QLabel("AI PROVIDER READY" if self.provider_ready else "AI PROVIDER NEEDS CONFIGURATION")
            self.connection.setObjectName("status")
            header.addWidget(self.connection)
            outer.addLayout(header)

            content = QHBoxLayout()
            content.setSpacing(16)
            chat_panel = QFrame()
            chat_panel.setObjectName("panel")
            chat_layout = QVBoxLayout(chat_panel)
            chat_layout.setContentsMargins(18, 18, 18, 18)
            chat_layout.setSpacing(12)
            conversation_header = QHBoxLayout()
            title = QLabel("Conversation")
            title.setObjectName("sectionTitle")
            self.new_conversation_button = QPushButton("New conversation")
            self.new_conversation_button.setObjectName("secondary")
            self.new_conversation_button.clicked.connect(self.new_conversation)
            conversation_header.addWidget(title)
            conversation_header.addStretch(1)
            conversation_header.addWidget(self.new_conversation_button)
            self.transcript = QTextBrowser()
            self.transcript.setObjectName("transcript")
            self.transcript.setOpenExternalLinks(False)
            if self.session.history:
                for message in self.session.history:
                    speaker = "YOU" if message.role == "user" else "ROSE"
                    css_class = "user" if message.role == "user" else "rose"
                    self.transcript.append(render_message_html(speaker, message.content, css_class))
            else:
                self.transcript.append(render_message_html("ROSE", "Systems online. I am ready when you are.", "rose"))
            self.input = QLineEdit()
            self.input.setObjectName("input")
            self.input.setPlaceholderText("Message ROSE…")
            self.send_button = QPushButton("Send")
            self.send_button.setObjectName("send")
            self.send_button.clicked.connect(self.send_message)
            self.input.returnPressed.connect(self.send_message)
            input_row = QHBoxLayout()
            input_row.addWidget(self.input, 1)
            input_row.addWidget(self.send_button)
            chat_layout.addLayout(conversation_header)
            chat_layout.addWidget(self.transcript, 1)
            chat_layout.addLayout(input_row)
            content.addWidget(chat_panel, 3)

            character_panel = QFrame()
            character_panel.setObjectName("characterPanel")
            character_layout = QVBoxLayout(character_panel)
            character_layout.setContentsMargins(10, 12, 10, 12)
            character_title = QLabel("YOUR ROSE")
            character_title.setObjectName("sectionTitle")
            character_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.character_view = RoseCharacterWidget(self.character, self.config)
            self.character_view.setVisible(self.config.enabled)
            placement = {
                "top-left": Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                "top-right": Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop,
                "bottom-left": Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom,
                "bottom-right": Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom,
            }
            self.character_status = QLabel("INITIALIZING")
            self.character_status.setObjectName("characterStatus")
            self.character_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
            character_layout.addWidget(character_title)
            character_layout.addWidget(self.character_view, 1, placement[self.config.position])
            character_layout.addWidget(self.character_status)
            content.addWidget(character_panel, 2)
            outer.addLayout(content, 1)
            outer.addWidget(QLabel("DARK CRIMSON  /  ELECTRIC BLUE  •  EVENT-DRIVEN CHARACTER"))
            self.setCentralWidget(root)
            self.setStyleSheet("""
                QWidget#root { background:#090c17; color:#e7edf7; font-family:'Segoe UI'; }
                QFrame#panel, QFrame#characterPanel { background:#101626; border:1px solid #26334b; border-radius:16px; }
                QLabel#brand { color:#f05b78; font-size:26px; font-weight:800; letter-spacing:4px; }
                QLabel#muted { color:#8291a9; font-size:10px; letter-spacing:2px; }
                QLabel#sectionTitle { color:#dce7f7; font-size:15px; font-weight:700; }
                QLabel#status { color:#66c8d8; background:#142a39; border:1px solid #285064; border-radius:10px; padding:7px 10px; font-size:10px; }
                QLabel#characterStatus { color:#8da5bd; font-size:10px; letter-spacing:2px; }
                QTextBrowser#transcript { background:#0b1120; border:1px solid #202d43; border-radius:10px; padding:12px; color:#dbe4f2; font-size:13px; }
                QLineEdit#input { background:#0b1120; border:1px solid #34415b; border-radius:9px; padding:12px; color:#f5f7fb; }
                QPushButton#send { background:#a92d50; border:0; border-radius:9px; padding:11px 20px; color:white; font-weight:700; }
                QPushButton#send:hover { background:#c23d63; }
                QPushButton#secondary { background:#17243a; border:1px solid #28758a; border-radius:8px; padding:8px 12px; color:#9bdbea; }
                QPushButton#secondary:hover { background:#20334c; }
                QPushButton#secondary:disabled { color:#65758b; background:#121a29; }
                QPushButton#send:disabled { background:#394257; color:#8994a8; }
            """)
            self.state_timer = QTimer(self)
            self.state_timer.timeout.connect(self.refresh_character_status)
            self.state_timer.start(100)
            self.bus.publish(AssistantEvent(AssistantEventType.APP_STARTED))
            QTimer.singleShot(1400, lambda: self.bus.publish(AssistantEvent(AssistantEventType.WAKE_REQUESTED)))

        def append_message(self, speaker, content, css_class):
            self.transcript.append(render_message_html(speaker, content, css_class))
            bar = self.transcript.verticalScrollBar()
            bar.setValue(bar.maximum())

        def new_conversation(self):
            if self.worker is not None:
                return
            self.session.reset()
            try:
                self.store.clear()
            except ConversationStoreError as error:
                import logging
                logging.getLogger(__name__).warning("Saved conversation was not cleared: %s", error)
            self.transcript.clear()
            self.transcript.append(render_message_html(
                "ROSE", "New conversation started. I am ready when you are.", "rose"
            ))
            self.input.clear()
            self.bus.publish(AssistantEvent(AssistantEventType.USER_INTERRUPTED))

        def send_message(self):
            prompt = self.input.text().strip()
            if not prompt or self.worker is not None:
                return
            self.append_message("YOU", prompt, "user")
            self.input.clear()
            self.send_button.setEnabled(False)
            self.new_conversation_button.setEnabled(False)
            self.input.setEnabled(False)
            worker = ChatWorker(self.session, prompt)
            self.worker = worker
            worker.succeeded.connect(self.on_response)
            worker.failed.connect(self.on_failure)
            worker.finished.connect(self.worker_finished)
            worker.start()

        def on_response(self, text):
            self.append_message("ROSE", text, "rose")
            try:
                self.store.save(self.session.history)
            except ConversationStoreError:
                self.append_message("ERROR", "ROSE couldn't save this conversation locally.", "error")

        def on_failure(self, text):
            self.append_message("ERROR", text, "error")

        def worker_finished(self):
            if self.worker is not None:
                self.worker.deleteLater()
            self.worker = None
            self.send_button.setEnabled(True)
            self.new_conversation_button.setEnabled(True)
            self.input.setEnabled(True)
            self.input.setFocus()

        def refresh_character_status(self):
            if not self.config.enabled:
                self.character_status.setText("CHARACTER DISABLED")
                return
            state = self.character.state
            self.character_status.setText(state.value.upper())
            color = "#ff8291" if state is CharacterState.ERROR else "#65d5e8" if state is CharacterState.LISTENING else "#8da5bd"
            self.character_status.setStyleSheet(f"color:{color};")

        def closeEvent(self, event):
            if not self.farewell_started:
                self.farewell_started = True
                self.bus.publish(AssistantEvent(AssistantEventType.APP_STOPPING))
                event.ignore()
                QTimer.singleShot(650, self.close)
                return
            if self.worker is not None and self.worker.isRunning():
                event.ignore()
                self.worker.finished.connect(self.close)
                return
            self.character.close()
            event.accept()

    app = QApplication.instance() or QApplication([] if argv is None else list(argv))
    app.setApplicationName("Project ROSE")
    app.setFont(QFont("Segoe UI", 10))
    window = RoseWindow()
    window.show()
    return app.exec()
