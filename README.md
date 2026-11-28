# Project ROSE

*A personal desktop AI assistant I'm building for Windows.*

ROSE is my take on a desktop assistant: something useful, responsive, and comfortable to work with, with a proper desktop interface instead of just another chat window.

I'm building it in stages, focusing on getting the foundations right before adding more advanced features. This repository is where I'll keep the project documentation, setup notes, and development progress.

## What I want ROSE to do

- **AI conversation** — connect to an AI model through a provider layer that can be changed later.
- **Voice interaction** — support speech input and spoken responses.
- **Desktop HUD** — a clean, futuristic interface with dark red and blue accents.
- **Windows integration** — make ROSE easy to launch and use on my PC.
- **Useful tools** — gradually add practical desktop and developer workflows.

These are the goals for the project. A feature should only be considered complete once I've implemented and tested it.

## Planned technology

- Python 3.11+
- PyQt6 for the desktop interface
- A replaceable AI provider layer
- Environment variables for API credentials
- Separate modules for assistant logic, voice, and interface

The exact dependencies may change as development continues.

## Project status

**In development.** This repository currently contains the project documentation and setup direction. The runnable application and its dependencies will be added as I build and test them.

## Documentation

- [Instruction Manual](INSTRUCTION_MANUAL.md) — setup direction, configuration, troubleshooting, and development workflow.

## Planned structure

```text
project-rose/
├── README.md
├── INSTRUCTION_MANUAL.md
├── .gitignore
├── .env.example
└── src/
    ├── main.py
    ├── assistant/
    ├── interface/
    ├── voice/
    └── providers/
```

This is the intended structure; folders and files will appear as the implementation takes shape.

## Security

- Keep API keys in environment variables or a local `.env` file.
- Never commit `.env`, tokens, passwords, or private configuration.
- Review actions that modify files, run commands, or affect the system.
- Only connect accounts and services you are authorized to use.

## How I'm approaching development

I'm working on ROSE step by step: establish the core, test it, then build out the interface, voice features, and Windows workflow. I'd rather have a smaller feature that works properly than a long list of unfinished promises.

## License

No license has been selected yet. Until one is added, all rights are reserved by the author.
