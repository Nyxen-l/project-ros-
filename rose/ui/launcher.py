"""PyQt6 launcher and settings panel for Project ROSE."""
from __future__ import annotations

import os
import json
from pathlib import Path
import subprocess
import sys
import tomllib


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_launcher_settings(path: str | Path | None = None) -> dict[str, str]:
    """Load non-secret launcher preferences."""
    settings_path = Path(path) if path else project_root() / "launcher_settings.toml"
    if not settings_path.exists():
        return {"provider": "openai", "model": "gpt-4o-mini", "base_url": "http://127.0.0.1:11434"}
    try:
        data = tomllib.loads(settings_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("ai", {}), dict):
            raise ValueError("settings must contain an [ai] table")
        ai = data.get("ai", {})
        provider = ai.get("provider", "openai")
        if provider not in {"openai", "ollama"}:
            raise ValueError("unknown provider")
        model = ai.get("model")
        if not isinstance(model, str) or not model.strip():
            model = "gpt-4o-mini" if provider == "openai" else "qwen2.5:3b"
        base_url = ai.get("base_url", "http://127.0.0.1:11434")
        if not isinstance(base_url, str) or not base_url.strip():
            base_url = "http://127.0.0.1:11434"
        return {"provider": provider, "model": model.strip(), "base_url": base_url.strip()}
    except (OSError, UnicodeError, tomllib.TOMLDecodeError, TypeError, ValueError) as error:
        import logging
        logging.getLogger(__name__).warning("Ignoring invalid launcher settings at %s: %s", settings_path, error)
        return {"provider": "openai", "model": "gpt-4o-mini", "base_url": "http://127.0.0.1:11434"}


def save_launcher_settings(model: str, path: str | Path | None = None, *, provider: str = "openai", base_url: str = "http://127.0.0.1:11434") -> None:
    """Persist harmless preferences; API keys are deliberately never written."""
    clean_model = model.strip()
    clean_provider = provider.strip().lower()
    clean_url = base_url.strip()
    if clean_provider not in {"openai", "ollama"}:
        raise ValueError("Choose OpenAI or Ollama.")
    def has_toml_control_characters(value: str) -> bool:
        return any(ord(char) < 0x20 or ord(char) == 0x7F for char in value)

    if not clean_model or has_toml_control_characters(clean_model):
        raise ValueError("Enter a valid model name without control characters.")
    if clean_provider == "ollama" and (not clean_url or has_toml_control_characters(clean_url)):
        raise ValueError("Enter a valid local AI endpoint without control characters.")
    if not clean_url:
        clean_url = "http://127.0.0.1:11434"
    settings_path = Path(path) if path else project_root() / "launcher_settings.toml"
    escaped_model = clean_model.replace("\\", "\\\\").replace('"', '\\"')
    escaped_url = clean_url.replace("\\", "\\\\").replace('"', '\\"')
    settings_path.write_text(
        "# ROSE launcher preferences. Never put API keys in this file.\n"
        "[ai]\n"
        f'provider = "{clean_provider}"\n'
        f'model = "{escaped_model}"\n'
        f'base_url = "{escaped_url}"\n',
        encoding="utf-8",
    )


def launch_launcher() -> int:
    """Show the ROSE launcher. PyQt6 remains an optional dependency."""
    try:
        from PyQt6.QtCore import QProcess, QTimer, QUrl, Qt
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
            self.connector_check_process = QProcess(self)
            self.connector_check_output = []
            self.connector_check_process.readyReadStandardOutput.connect(self.read_connector_check_output)
            self.connector_check_process.readyReadStandardError.connect(self.read_connector_check_output)
            self.connector_check_process.finished.connect(self.connector_check_finished)
            self.connector_check_process.errorOccurred.connect(self.connector_check_error)
            self.ollama_check_process = QProcess(self)
            self.ollama_check_output = []
            self.ollama_check_process.readyReadStandardOutput.connect(self.read_ollama_check_output)
            self.ollama_check_process.readyReadStandardError.connect(self.read_ollama_check_output)
            self.ollama_check_process.finished.connect(self.ollama_check_finished)
            self.ollama_check_process.errorOccurred.connect(self.ollama_check_error)
            local_character_config = self.root_dir / "character_config.local.toml"
            legacy_character_config = self.root_dir / "character_config.toml"
            self.character_config = load_character_config(
                local_character_config if local_character_config.exists() else legacy_character_config
            )
            self.launcher_config = load_launcher_settings()
            try:
                self.connector_items = load_connector_configs(self.root_dir / "connectors.json")
            except ValueError as error:
                import logging
                logging.getLogger(__name__).warning("Connector settings were ignored: %s", error)
                self.connector_items = []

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
            self.provider = QComboBox()
            self.provider.addItem("OpenAI API", "openai")
            self.provider.addItem("Ollama — Local AI", "ollama")
            self.provider.setCurrentIndex(max(0, self.provider.findData(self.launcher_config["provider"])))
            self.model = QLineEdit(self.launcher_config["model"])
            self.base_url = QLineEdit(self.launcher_config["base_url"])
            self.base_url.setPlaceholderText("http://127.0.0.1:11434")
            self.model.setPlaceholderText("gpt-4o-mini")
            self.api_key = QLineEdit()
            self.api_key.setEchoMode(QLineEdit.EchoMode.Password)
            self.api_key.setPlaceholderText("Paste key for this launch only")
            self.api_status = QLabel(
                "API key detected in environment" if os.environ.get("OPENAI_API_KEY")
                else "No API key detected — chat will need one"
            )
            self.api_status.setObjectName("muted")
            general_form.addRow("AI provider", self.provider)
            general_form.addRow("Model name", self.model)
            general_form.addRow("Local endpoint", self.base_url)
            general_form.addRow("API key (not saved)", self.api_key)
            general_form.addRow("Credential status", self.api_status)
            self.provider.currentIndexChanged.connect(self.update_provider_fields)
            self.update_provider_fields()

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
                "Add local MCP servers or remote HTTPS MCP endpoints. Connector tools are not automatically approved or executed."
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
            self.connector_args.setPlaceholderText('JSON array, e.g. ["-y", "server", "C:\\\\Folder"]')
            self.connector_url = QLineEdit()
            self.connector_url.setPlaceholderText("https://server.example/mcp")
            self.connector_headers_env = QLineEdit()
            self.connector_headers_env.setPlaceholderText('{"Authorization": "ROSE_DOCS_TOKEN"}')
            connector_form.addRow("Connector name", self.connector_name)
            connector_form.addRow("Transport", self.connector_transport)
            connector_form.addRow("Local executable", self.connector_command)
            connector_form.addRow("Local arguments", self.connector_args)
            connector_form.addRow("Remote HTTPS URL", self.connector_url)
            connector_form.addRow("Auth header → env var JSON", self.connector_headers_env)
            connectors_layout.addLayout(connector_form)
            connector_actions = QHBoxLayout()
            add_connector_button = QPushButton("Add connector")
            add_connector_button.clicked.connect(self.add_connector)
            remove_connector_button = QPushButton("Remove selected")
            remove_connector_button.clicked.connect(self.remove_connector)
            check_connectors_button = QPushButton("Test enabled connectors")
            check_connectors_button.clicked.connect(self.check_connectors)
            connector_actions.addWidget(add_connector_button)
            connector_actions.addWidget(remove_connector_button)
            connector_actions.addWidget(check_connectors_button)
            connectors_layout.addLayout(connector_actions)
            self.refresh_connector_list()

            self.tabs.addTab(general, "General & AI")
            self.tabs.addTab(connectors, "Connectors")
            self.tabs.addTab(character, "Character")
            layout.addWidget(self.tabs, 1)

            actions = QHBoxLayout()
            self.status = QLabel("CONFIGURATION READY")
            self.status.setObjectName("status")
            actions.addWidget(self.status, 1)
            test_ollama_button = QPushButton("Test Ollama")
            test_ollama_button.clicked.connect(self.check_ollama)
            actions.addWidget(test_ollama_button)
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
            """)
            self.poller = QTimer(self)
            self.poller.timeout.connect(self.refresh_process_status)
            self.poller.start(1000)

        def update_provider_fields(self):
            is_local = self.provider.currentData() == "ollama"
            self.base_url.setVisible(is_local)
            self.api_key.setVisible(not is_local)
            self.api_status.setVisible(not is_local)
            if is_local:
                self.api_key.clear()
                if not self.model.text().strip() or self.model.text().strip() == "gpt-4o-mini":
                    self.model.setText("qwen2.5:3b")
                self.model.setPlaceholderText("qwen2.5:3b")
            else:
                if not self.model.text().strip() or self.model.text().strip() == "qwen2.5:3b":
                    self.model.setText("gpt-4o-mini")
                self.model.setPlaceholderText("gpt-4o-mini")

        def refresh_connector_list(self):
            self.connector_list.blockSignals(True)
            self.connector_list.clear()
            for connector in self.connector_items:
                target = connector.get("command", "") if connector["transport"] == "stdio" else connector.get("url", "")
                item = QListWidgetItem(f'{connector["name"]}  •  {connector["transport"].upper()}  •  {target}')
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
                    raw_args = self.connector_args.text().strip()
                    args = json.loads(raw_args) if raw_args else []
                    if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
                        raise ValueError("Local MCP arguments must be a JSON array of strings.")
                    connector = validate_connector({
                        "name": self.connector_name.text(),
                        "transport": "stdio",
                        "command": self.connector_command.text(),
                        "args": args,
                        "enabled": True,
                    })
                else:
                    raw_headers = self.connector_headers_env.text().strip()
                    headers_env = json.loads(raw_headers) if raw_headers else {}
                    if not isinstance(headers_env, dict):
                        raise ValueError("Remote MCP auth mapping must be a JSON object.")
                    connector = validate_connector({
                        "name": self.connector_name.text(),
                        "transport": "http",
                        "url": self.connector_url.text(),
                        "headers_env": headers_env,
                        "enabled": True,
                    })
                if any(item["name"].casefold() == connector["name"].casefold()
                       for item in self.connector_items):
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

        def check_connectors(self):
            if self.connector_check_process.state() != QProcess.ProcessState.NotRunning:
                self.status.setText("CONNECTOR CHECK ALREADY RUNNING")
                return
            if not self.save_settings():
                return
            self.connector_check_output.clear()
            self.connector_check_process.setWorkingDirectory(str(self.root_dir))
            self.connector_check_process.start(
                sys.executable, ["-m", "rose", "--connectors-check"]
            )
            self.status.setText("CHECKING ENABLED CONNECTORS...")

        def read_connector_check_output(self):
            output = bytes(self.connector_check_process.readAllStandardOutput()).decode(
                "utf-8", errors="replace"
            )
            errors = bytes(self.connector_check_process.readAllStandardError()).decode(
                "utf-8", errors="replace"
            )
            if output:
                self.connector_check_output.append(output)
            if errors:
                self.connector_check_output.append(errors)

        def connector_check_error(self, process_error):
            if process_error == QProcess.ProcessError.FailedToStart:
                self.status.setText("CONNECTOR CHECK COULD NOT START")
                QMessageBox.warning(
                    self, "Connector check", "ROSE could not start the connector check process."
                )

        def connector_check_finished(self, exit_code, exit_status):
            self.read_connector_check_output()
            details = "".join(self.connector_check_output).strip()
            if exit_code == 0:
                self.status.setText("CONNECTOR CHECK COMPLETE")
                QMessageBox.information(self, "Connector check", details or "No enabled connectors are configured.")
            else:
                self.status.setText("CONNECTOR CHECK NEEDS ATTENTION")
                QMessageBox.warning(self, "Connector check", details or "The connector check could not complete.")

        def check_ollama(self):
            if self.ollama_check_process.state() != QProcess.ProcessState.NotRunning:
                self.status.setText("OLLAMA CHECK ALREADY RUNNING")
                return
            if not self.save_settings():
                return
            self.ollama_check_output.clear()
            self.ollama_check_process.setWorkingDirectory(str(self.root_dir))
            self.ollama_check_process.start(
                sys.executable, ["-m", "rose", "--ollama-check"]
            )
            self.status.setText("CHECKING LOCAL OLLAMA SERVICE...")

        def read_ollama_check_output(self):
            output = bytes(self.ollama_check_process.readAllStandardOutput()).decode(
                "utf-8", errors="replace"
            )
            errors = bytes(self.ollama_check_process.readAllStandardError()).decode(
                "utf-8", errors="replace"
            )
            if output:
                self.ollama_check_output.append(output)
            if errors:
                self.ollama_check_output.append(errors)

        def ollama_check_finished(self, exit_code, exit_status):
            self.read_ollama_check_output()
            details = "".join(self.ollama_check_output).strip()
            if exit_code == 0:
                self.status.setText("OLLAMA CHECK COMPLETE")
                QMessageBox.information(self, "Ollama check", details or "Ollama is reachable.")
            else:
                self.status.setText("OLLAMA CHECK NEEDS ATTENTION")
                QMessageBox.warning(self, "Ollama check", details or "Ollama could not be reached.")

        def ollama_check_error(self, process_error):
            if process_error == QProcess.ProcessError.FailedToStart:
                self.status.setText("OLLAMA CHECK COULD NOT START")
                QMessageBox.warning(
                    self, "Ollama check", "ROSE could not start the Ollama check process."
                )

        def save_settings(self) -> bool:
            try:
                save_launcher_settings(
                    self.model.text(), provider=self.provider.currentData(),
                    base_url=self.base_url.text(),
                )
                config = (
                    f"enabled = {str(self.character_enabled.isChecked()).lower()}\n"
                    f'quality = "{self.quality.currentText()}"\n'
                    f"size = {self.size.value():.2f}\n"
                    f'position = "{self.position.currentText()}"\n'
                    f"voice_sync = {str(self.voice_sync.isChecked()).lower()}\n"
                    f"animation_intensity = {self.intensity.value():.2f}\n"
                )
                (self.root_dir / "character_config.local.toml").write_text(config, encoding="utf-8")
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
            env["ROSE_PROVIDER"] = self.provider.currentData()
            env["ROSE_MODEL"] = self.model.text().strip()
            env["ROSE_BASE_URL"] = self.base_url.text().strip()
            env["OPENAI_MODEL"] = self.model.text().strip()
            entered_key = self.api_key.text().strip()
            if self.provider.currentData() == "ollama":
                env.pop("OPENAI_API_KEY", None)
            elif entered_key:
                env["OPENAI_API_KEY"] = entered_key
            try:
                self.process = subprocess.Popen(
                    [sys.executable, "-m", "rose", "--desktop"],
                    cwd=self.root_dir,
                    env=env,
                )
                self.api_key.clear()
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
