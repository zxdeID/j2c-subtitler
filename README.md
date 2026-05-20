# Translate Flow

Japanese audio/video transcription and subtitle translation desktop tool.

## One-click start

Double-click:

```text
start.bat
```

The script installs missing Node dependencies, builds the frontend, starts the local backend, and opens the Electron desktop app.

## Optional ASR backend

Install at least one ASR backend before running real transcription.

Faster Whisper:

```powershell
pip install -r backend\requirements-faster-whisper.txt
```

OpenAI Whisper:

```powershell
pip install -r backend\requirements-openai-whisper.txt
```

`faster-whisper` is not required. The app can use ordinary `openai-whisper` when `faster-whisper` is not installed.
