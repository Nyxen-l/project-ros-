# Project ROSE — Instruction Manual

This is the setup and development guide for my Project ROSE desktop assistant. ROSE is still under development, so some instructions describe the planned workflow rather than features that are already available in a released application.

## 1. About ROSE

Project ROSE is my personal Windows desktop AI assistant project. My goal is to bring AI conversation, voice interaction, and a desktop HUD together in one application.

The visual direction is a dark interface with red and blue accents. I want the assistant to be useful and conversational, but also careful with actions that could affect files, settings, or the computer.

## 2. Requirements

The planned baseline is:

- Windows 10 or Windows 11
- Python 3.11 or newer (64-bit recommended)
- Internet access for cloud AI providers
- A valid API key for the provider being used
- A microphone and speakers or headphones for voice features

Additional packages may be required as voice and interface components are implemented.

## 3. First-time setup

When the application source and dependency file are available, use this general workflow:

1. Install Python 3.11 or newer.
2. Clone or download this repository.
3. Open PowerShell in the project folder.
4. Create a virtual environment:

   ```powershell
   py -3.11 -m venv .venv
   ```

5. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

6. When `requirements.txt` is added, install the dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

7. Copy `.env.example` to `.env` when the application supports environment configuration.
8. Add your own provider key to the local `.env` file.
9. Follow the launch command documented for the current working build.

If PowerShell blocks activation, this command changes the execution policy only for the current PowerShell process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then try activating the environment again.

**Important:** The current repository is documentation-first. Do not expect the application to launch until its source code and dependencies have been added.

## 4. AI provider and API keys

ROSE is intended to use a replaceable AI provider layer. The exact environment variable names will be finalized alongside the provider implementation.

General rules:

- Create API keys through the provider's official dashboard.
- Store keys locally in environment variables or a local `.env` file.
- Keep `.env` out of Git and never paste a real key into source code.
- If a key is accidentally exposed, revoke it and generate a replacement.
- Check provider pricing and usage limits before using a paid API.

## 5. Running and testing

Once a runnable build is available:

1. Activate the virtual environment.
2. Confirm that the required environment variables are set.
3. Launch ROSE using the command documented for that build.
4. Test text conversation before enabling voice.
5. Test microphone input and speaker output separately.
6. Check the application logs when something fails.
7. When reporting a bug, include the OS, Python version, steps to reproduce, and the relevant error message. Remove API keys and personal information from logs first.

## 6. Planned components

| Component | Purpose |
|---|---|
| Assistant core | Coordinates conversation and application logic |
| Providers | Connects to an AI service through a replaceable interface |
| Voice | Handles speech input and spoken output |
| Interface | Displays the desktop HUD and settings |
| Launcher | Starts the application on Windows |

This table describes the intended design. A component is not implemented just because it appears here.

## 7. Safety and permissions

I want ROSE to be clear about what it is doing. Sensitive actions should require confirmation instead of happening silently.

Examples include:

- deleting or overwriting files
- changing important system settings
- installing software
- running commands with elevated permissions
- sending messages or publishing content
- accessing private account information

Do not give ROSE passwords, recovery codes, or other secrets in chat.

## 8. Troubleshooting

### Python command not found

Install Python and enable the option to add it to PATH, or use the Windows Python launcher (`py`).

### Dependency installation fails

Check the Python version and internet connection. If a package host is unavailable, retry later and keep the full error message before changing package versions.

### AI provider request fails

Check the provider key, account limits, configured model, and network connection. Never share the API key in an issue or screenshot.

### Voice is delayed or unavailable

Test text mode first. Check microphone permissions and selected audio devices. Close unnecessary applications if the PC is low on available memory.

## 9. Development roadmap

1. Set up the Python project and application entry point.
2. Build the assistant core and provider interface.
3. Create the first version of the desktop HUD.
4. Add speech input and spoken responses.
5. Add settings, logs, and a Windows launcher.
6. Test the features and document a stable release.

## 10. Keeping this manual current

I'll update this guide as the implementation changes. If a command or feature is not present in the current code, treat it as planned rather than available.

---

**Project:** Project ROSE  
**Maintainer:** Nyxen  
**Status:** In development
