"""PyQt6 launcher and settings panel for Project ROSE."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tomllib


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_launcher_settings(path: str | Path | None = None) -> dict[str, str]:
    """Load non-secret API/local AI preferences."""
    settings_path = Path(path) if path else project_root() / "launcher_settings.toml"
    defaults = {
        "brain_provider": "api",
        "model": "gpt-4o-mini",
        "local_model": "qwen2.5:3b",
        "local_base_url": "http://127.0.0.1:11434",
    }
    if not settings_path.exists():
        return defaults
    data = tomllib.loads(settings_path.read_text(encoding="utf-8"))
    ai = data.get("ai", {})
    for key in defaults:
        value = ai.get(key, defaults[key])
        if isinstance(value, str) and value.strip():
            defaults[key] = value.strip()
    if defaults["brain_provider"] not in ("api", "local"):
        defaults["brain_provider"] = "api"
    return defaults


def save_launcher_settings(
    model: str,
    path: str | Path | None = None,
    *,
    brain_provider: str = "api",
    local_model: str = "qwen2.5:3b",
    local_base_url: str = "http://127.0.0.1:11434",
) -> None:
    """Persist provider preferences; credentials are deliberately never written."""
    values = {
        "model": model,
        "local_model": local_model,
        "local_base_url": local_base_url,
    }
    if brain_provider not in ("api", "local"):
        raise ValueError("Choose API Brain or Local AI.")
    for key, value in values.items():
        if not isinstance(value, str) or not value.strip() or any(char in value for char in "\r\n"):
            raise ValueError(f"Enter a valid {key.replace('_', ' ')}.")
    settings_path = Path(path) if path else project_root() / "launcher_settings.toml"
    lines = ["# ROSE preferences. Never put API keys in this file.", "[ai]",
             f'brain_provider = "{brain_provider}"']
    for key, value in values.items():
        escaped = value.strip().replace("\\", "\\\\").replace('"', '\\"')
        lines.append(f'{key} = "{escaped}"')
    settings_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def launch_launcher() -> int:
    """Show the ROSE launcher. PyQt6 remains an optional dependency."""
    try:
        from PyQt6.QtCore import QTimer, QUrl, Qt
        from PyQt6.QtGui import QFont, QDesktopServices
        from PyQt6.QtWidgets import (
            QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout,
            QFrame, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox,
            QPushButton, QTabWidget, QVBoxLayout, QWidget, QListWidget, QListWidgetItem,
        )
    except ImportError as error:
        raise RuntimeError(
            'The ROSE launcher needs PyQt6. Install it with '
            'python -m pip install -e ".[desktop]".'
        ) from error

    from rose.character.config import load_character_config
    from rose.connectors.config import load_connector_configs, save_connector_configs, validate_connector

    class LauncherWindow(QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("ROSE — Launcher")
            self.setMinimumSize(650, 560)
            self.resize(760, 620)
            self.root_dir = project_root()
            self.process: subprocess.Popen | None = None
            self.character_config = load_character_config(self.root_dir / "character_config.toml")
            self.launcher_config = load_launcher_settings()
            self.connector_items = load_connector_configs(self.root_dir / "connectors.json")

            root = QWidget()
            root.setObjectName("root")
            layout = QVBoxLayout(root)
            layout.setContentsMargins(28, 24, 28, 24)
            layout.setSpacing(18)

            header = QHBoxLayout()
            brand = QLabel("ROSE")
            brand.setObjectName("brand")
            tagline = QLabel("PERSONAL AI  /  CONTROL CENTER")
            tagline.setObjectName("muted")
            header.addWidget(brand)
            header.addWidget(tagline)
            header.addStretch(1)
            layout.addLayout(header)

            hero = QFrame()
            hero.setObjectName("hero")
            hero_layout = QVBoxLayout(hero)
            hero_title = QLabel("Your assistant is ready.")
            hero_title.setObjectName("heroTitle")
            hero_copy = QLabel("Launch the desktop HUD or customize how ROSE looks and starts.")
            hero_copy.setObjectName("muted")
            hero_layout.addWidget(hero_title)
            hero_layout.addWidget(hero_copy)
            layout.addWidget(hero)

            self.tabs = QTabWidget()
            self.tabs.setObjectName("tabs")
            general = QWidget()
            general_form = QFormLayout(general)
            general_form.setContentsMargins(18, 18, 18, 18)
            self.brain_provider = QComboBox()
            self.brain_provider.addItem("API Brain — OpenAI", "api")
            self.brain_provider.addItem("Local AI — Ollama", "local")
            selected_brain = self.launcher_config["brain_provider"]
            self.brain_provider.setCurrentIndex(
                max(0, self.brain_provider.findData(selected_brain))
            )
            self.model = QLineEdit(self.launcher_config["model"])
            self.model.setPlaceholderText("gpt-4o-mini")
            self.api_key = QLineEdit()
            self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
            self.api_key.setPlaceholderText("Paste API key for this launch only")
            self.api_status = QLabel(
                "API key detected in environment" if os.environ.get("OPENAI_API_KEY")
                else "API key required for API Brain"
            )
            self.api_status.setObjectName("muted")
            self.local_model = QLineEdit(self.launcher_config["local_model"])
            self.local_model.setPlaceholderText("qwen2.5:3b")
            self.local_url = QLineEdit(self.launcher_config["local_base_url"])
            self.local_url.setPlaceholderText("http://127.0.0.1:11434")
            general_form.addRow("Brain provider", self.brain_provider)
            general_form.addRow("API model", self.model)
            general_form.addRow("API key (not saved)", self.api_key)
            general_form.addRow("API credential status", self.api_status)
            general_form.addRow("Local model (Ollama)", self.local_model)
            general_form.addRow("Local Ollama URL", self.local_url)
            self.brain_provider.currentIndexChanged.connect(self.update_brain_fields)
            self.update_brain_fields()

            character = QWidget()
            character_form = QFormLayout(character)
            character_form.setContentsMargins(18, 18, 18, 18)
            self.character_enabled = QCheckBox("Show animated ROSE character")
            self.character_enabled.setChecked(self.character_config.enabled)
            self.quality = QComboBox()
            self.quality.addItems(["low", "medium", "high"])
            self.quality.setCurrentText(self.character_config.quality)
            self.size = QDoubleSpinBox()
            self.size.setRange(0.25, 3.0)
            self.size.setSingleStep(0.05)
            self.size.setValue(self.character_config.size)
            self.position = QComboBox()
            self.position.addItems(["bottom-right", "bottom-left", "top-right", "top-left"])
            self.position.setCurrentText(self.character_config.position)
            self.voice_sync = QCheckBox("Enable mouth sync when real TTS audio is connected")
            self.voice_sync.setChecked(self.character_config.voice_sync)
            self.intensity = QDoubleSpinBox()
            self.intensity.setRange(0.0, 2.0)
            self.intensity.setSingleStep(0.1)
            self.intensity.setValue(self.character_config.animation_intensity)
            character_form.addRow(self.character_enabled)
            character_form.addRow("Animation quality", self.quality)
            character_form.addRow("Character scale", self.size)
            character_form.addRow("HUD position", self.position)
            character_form.addRow("Voice sync", self.voice_sync)
            character_form.addRow("Animation intensity", self.intensity)

            connectors = QWidget()
            connectors_layout = QVBoxLayout(connectors)
            connectors_layout.setContentsMargins(18, 18, 18, 18)
            connector_note = QLabel(
                "Configure MCP servers here. ROSE will not start a server or run its tools just because it is listed."
            )
            connector_note.setWordWrap(True)
            connector_note.setObjectName("muted")
            self.connector_list = QListWidget()
            self.connector_list.setMinimumHeight(120)
            self.connector_list.itemChanged.connect(self.connector_item_changed)
            connectors_layout.addWidget(connector_note)
            connectors_layout.addWidget(self.connector_list, 1)

            connector_form = QFormLayout()
            self.connector_name = QLineEdit()
            self.connector_name.setPlaceholderText("e.g. Local Filesystem")
            self.connector_transport = QComboBox()
            self.connector_transport.addItems(["stdio", "http"])
            self.connector_command = QLineEdit()
            self.connector_command.setPlaceholderText("e.g. npx")
            self.connector_args = QLineEdit()
            self.connector_args.setPlaceholderText("Space-separated arguments")
            self.connector_url = QLineEdit()
            self.connector_url.setPlaceholderText("https://server.example/mcp")
            connector_form.addRow("Connector name", self.connector_name)
            connector_form.addRow("Transport", self.connector_transport)
            connector_form.addRow("Local executable", self.connector_command)
            connector_form.addRow("Local arguments", self.connector_args)
            connector_form.addRow("Remote HTTPS URL", self.connector_url)
            connectors_layout.addLayout(connector_form)
            connector_actions = QHBoxLayout()
            add_connector_button = QPushButton("Add connector")
            add_connector_button.clicked.connect(self.add_connector)
            remove_connector_button = QPushButton("Remove selected")
            remove_connector_button.clicked.connect(self.remove_connector)
            connector_actions.addWidget(add_connector_button)
            connector_actions.addWidget(remove_connector_button)
            connectors_layout.addLayout(connector_actions)
            self.refresh_connector_list()

            self.tabs.addTab(general, "General & AI")
            self.tabs.addTab(character, "Character")
            self.tabs.addTab(connectors, "Connectors")
            layout.addWidget(self.tabs, 1)

            actions = QHBoxLayout()
            self.status = QLabel("CONFIGURATION READY")
            self.status.setObjectName("status")
            actions.addWidget(self.status, 1)
            folder_button = QPushButton("Open config folder")
            folder_button.clicked.connect(
                lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.root_dir)))
            )
            save_button = QPushButton("Save settings")
            save_button.setObjectName("secondary")
            save_button.clicked.connect(self.save_settings)
            launch_button = QPushButton("LAUNCH ROSE  →")
            launch_button.setObjectName("launch")
            launch_button.clicked.connect(self.launch_rose)
            actions.addWidget(folder_button)
            actions.addWidget(save_button)
            actions.addWidget(launch_button)
            layout.addLayout(actions)

            self.setCentralWidget(root)
            self.setStyleSheet("""
                QWidget#root { background:#090c17; color:#e7edf7; font-family:'Segoe UI'; }
                QLabel#brand { color:#f05b78; font-size:32px; font-weight:900; letter-spacing:5px; }
                QLabel#muted { color:#8795ad; font-size:11px; }
                QFrame#hero { background:#111a2b; border:1px solid #293852; border-left:3px solid #bd345b; border-radius:13px; padding:12px; }
                QLabel#heroTitle { color:#f4f6fb; font-size:21px; font-weight:700; }
                QTabWidget::pane { border:1px solid #293852; border-radius:10px; background:#101626; }
                QTabBar::tab { background:#111a2b; color:#9baac0; padding:11px 18px; margin-right:4px; }
                QTabBar::tab:selected { color:#fff; background:#273047; border-bottom:2px solid #c43b62; }
                QLineEdit, QComboBox, QDoubleSpinBox { background:#0b1120; color:#edf2fa; border:1px solid #34415b; border-radius:7px; padding:8px; min-height:20px; }
                QCheckBox { spacing:9px; color:#dce5f2; }
                QPushButton { background:#202b40; color:#e7edf7; border:1px solid #35445e; border-radius:8px; padding:10px 13px; }
                QPushButton:hover { background:#2b3b55; }
                QPushButton#secondary { border-color:#28758a; }
                QPushButton#launch { background:#a92d50; border:0; color:white; font-weight:800; padding:11px 18px; }
                QPushButton#launch:hover { background:#c23d63; }
                QLabel#status { color:#67c9d9; font-size:10px; letter-spacing:1px; }
                QListWidget { background:#0b1120; color:#dce5f2; border:1px solid #34415b; border-radius:8px; padding:6px; }
            """)
            self.poller = QTimer(self)
            self.poller.timeout.connect(self.refresh_process_status)
            self.poller.start(1000)

        def update_brain_fields(self):
            use_api = self.brain_provider.currentData() == "api"
            self.model.setEnabled(use_api)
            self.api_key.setEnabled(use_api)
            self.local_model.setEnabled(not use_api)
            self.local_url.setEnabled(not use_api)
            self.api_status.setText(
                "API key detected in environment" if os.environ.get("OPENAI_API_KEY")
                else "API key required for API Brain"
            )

        def refresh_connector_list(self):
            self.connector_list.blockSignals(True)
            self.connector_list.clear()
            for connector in self.connector_items:
                transport = connector["transport"].upper()
                target = connector.get("command", "") if connector["transport"] == "stdio" else connector.get("url", "")
                item = QListWidgetItem(f'{connector["name"]}  •  {transport}  •  {target}')
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(
                    Qt.CheckState.Checked if connector.get("enabled", True)
                    else Qt.CheckState.Unchecked
                )
                item.setData(256, connector["name"])
                self.connector_list.addItem(item)
            self.connector_list.blockSignals(False)

        def connector_item_changed(self, item):
            name = item.data(256)
            for connector in self.connector_items:
                if connector["name"] == name:
                    connector["enabled"] = item.checkState() == Qt.CheckState.Checked
                    break

        def add_connector(self):
            try:
                if self.connector_transport.currentText() == "stdio":
                    connector = validate_connector({
                        "name": self.connector_name.text(),
                        "transport": "stdio",
                        "command": self.connector_command.text(),
                        "args": self.connector_args.text().split(),
                        "enabled": True,
                    })
                else:
                    connector = validate_connector({
                        "name": self.connector_name.text(),
                        "transport": "http",
                        "url": self.connector_url.text(),
                        "enabled": True,
                    })
                if any(x["name"].casefold() == connector["name"].casefold()
                       for x in self.connector_items):
                    raise ValueError("A connector with that name already exists.")
            except ValueError as error:
                QMessageBox.warning(self, "Invalid connector", str(error))
                return
            self.connector_items.append(connector)
            self.refresh_connector_list()
            self.status.setText("CONNECTOR ADDED — SAVE SETTINGS")

        def remove_connector(self):
            row = self.connector_list.currentRow()
            if row < 0:
                return
            self.connector_items.pop(row)
            self.refresh_connector_list()
            self.status.setText("CONNECTOR REMOVED — SAVE SETTINGS")

        def save_settings(self) -> bool:
            try:
                save_launcher_settings(
                    self.model.text(),
                    brain_provider=self.brain_provider.currentData(),
                    local_model=self.local_model.text(),
                    local_base_url=self.local_url.text(),
                )
                config = (
                    f"enabled = {str(self.character_enabled.isChecked()).lower()}\n"
                    f'quality = "{self.quality.currentText()}"\n'
                    f"size = {self.size.value():.2f}\n"
                    f'position = "{self.position.currentText()}"\n'
                    f"voice_sync = {str(self.voice_sync.isChecked()).lower()}\n"
                    f"animation_intensity = {self.intensity.value():.2f}\n"
                )
                (self.root_dir / "character_config.toml").write_text(config, encoding="utf-8")
                save_connector_configs(self.connector_items, self.root_dir / "connectors.json")
            except (OSError, ValueError) as error:
                QMessageBox.critical(self, "Could not save settings", str(error))
                return False
            self.status.setText("SETTINGS SAVED")
            self.api_status.setText(
                "API key entered for next launch" if self.api_key.text().strip()
                else ("API key detected in environment" if os.environ.get("OPENAI_API_KEY")
                      else "No API key detected — chat will need one")
            )
            return True

        def launch_rose(self):
            if self.process is not None and self.process.poll() is None:
                self.status.setText("ROSE IS ALREADY RUNNING")
                return
            if not self.save_settings():
                return
            env = os.environ.copy()
            env["ROSE_BRAIN_PROVIDER"] = self.brain_provider.currentData()
            env["OPENAI_MODEL"] = self.model.text().strip()
            env["OLLAMA_MODEL"] = self.local_model.text().strip()
            env["OLLAMA_BASE_URL"] = self.local_url.text().strip()
            entered_key = self.api_key.text().strip()
            if env["ROSE_BRAIN_PROVIDER"] == "api":
                if entered_key:
                    env["OPENAI_API_KEY"] = entered_key
            else:
                # Local mode must not inherit or pass an online API credential.
                env.pop("OPENAI_API_KEY", None)
            self.api_key.clear()
            try:
                self.process = subprocess.Popen(
                    [sys.executable, "-m", "rose", "--desktop"],
                    cwd=self.root_dir,
                    env=env,
                )
                self.status.setText("ROSE DESKTOP STARTED")
            except OSError as error:
                QMessageBox.critical(self, "Launch failed", str(error))
                self.status.setText("LAUNCH FAILED")

        def refresh_process_status(self):
            if self.process is not None and self.process.poll() is not None:
                self.status.setText(f"ROSE CLOSED  •  EXIT {self.process.returncode}")
                self.process = None

    app = QApplication.instance() or QApplication([])
    app.setApplicationName("Project ROSE Launcher")
    app.setFont(QFont("Segoe UI", 10))
    window = LauncherWindow()
    window.show()
    return app.exec()
