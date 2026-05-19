# Japanese Media Transcription And Translation Tool Design

## Goal

Build a Windows-friendly desktop tool for Japanese audio and video transcription and subtitle translation. Users should be able to complete the whole workflow in a Chinese GUI: add one or more media files, configure recognition and translation, run queued tasks, preview subtitles, and save outputs without using the command line.

The first version focuses on a reliable end-to-end workflow. Advanced ASR pipelines such as VAD slicing, forced alignment, ensemble transcription, and specialized JAV tuning are left as extension points.

## Approved Technical Direction

Use Electron + React for the desktop application and Python FastAPI for the local backend service.

Electron owns:

- Application startup and shutdown.
- Launching and monitoring the Python backend process.
- Native file selection dialogs.
- One-click Windows startup through a batch script.

React owns:

- The all-Chinese user interface.
- Task queue display and controls.
- Recognition, translation, and prompt settings.
- Subtitle preview and save actions.

Python FastAPI owns:

- Media probing and audio extraction through ffmpeg.
- Japanese ASR through faster-whisper.
- SRT parsing, serialization, and timestamp preservation.
- Translation provider integration.
- Task queue execution and progress events.
- Local configuration and per-task cache files.

## Project Layout

```text
desktop/
  main/
    electron main process and backend process management
frontend/
  React UI, Chinese labels, settings forms, task list, subtitle preview
backend/
  app/
    api/          FastAPI routes and WebSocket events
    asr/          faster-whisper adapter
    media/        ffmpeg probing and extraction
    subtitles/    SRT and later ASS handling
    translation/  provider abstraction and implementations
    tasks/        queue, cancellation, persistence
    config/       settings load/save
scripts/
  start.bat
data/
  config.json
  tasks/
  outputs/
```

The exact file names can change during implementation, but these boundaries should remain clear.

## User Workflow

1. The user double-clicks `scripts/start.bat`.
2. Electron starts, launches the Python backend, and opens the Chinese GUI.
3. The app runs a dependency check for Python packages, ffmpeg availability, model configuration, and translation settings.
4. The user adds one or more Japanese audio or video files.
5. The files appear in a task queue.
6. The user confirms recognition and translation settings.
7. The queue runs sequentially by default.
8. For each task, the backend extracts audio, runs faster-whisper, writes the Japanese SRT, translates subtitle text while preserving timestamps, and writes the translated SRT.
9. The GUI shows progress, logs, and a bilingual subtitle preview.
10. The user saves or opens the generated subtitle files from the GUI.

## Batch Task Support

The first version must support adding multiple tasks at once.

- The file picker allows selecting multiple media files.
- Each selected file becomes an independent task.
- The queue shows statuses: waiting, transcribing, translating, completed, failed, and cancelled.
- Tasks run one at a time by default to avoid GPU and memory contention.
- Each task has isolated output paths, logs, and translation cache.
- Users can cancel or retry one task without affecting other queued tasks.
- Users can clear completed tasks from the queue.
- Future versions may add configurable concurrency, but version one keeps concurrency fixed at one.

Output names are derived from the source file:

- `source-name.ja.srt`
- `source-name.zh-Hans.srt`

## Recognition Design

The initial ASR backend uses faster-whisper.

Required settings:

- Model name or local model path.
- Device: auto, CPU, or CUDA.
- Compute type: auto, int8, float16, or float32.
- Source language defaults to Japanese.
- Output format starts with SRT.

The ASR adapter returns structured subtitle segments:

```json
{
  "index": 1,
  "start": "00:00:01,200",
  "end": "00:00:04,000",
  "text": "Japanese subtitle text"
}
```

The implementation should hide faster-whisper details behind an adapter so later versions can add whisper.cpp, Qwen ASR, anime-whisper, VAD slicing, or forced alignment.

## Translation Design

Translation operates on parsed subtitle segments, not raw SRT strings.

Rules:

- Only the `text` field is translated.
- `index`, `start`, and `end` are copied from the original subtitle without modification.
- The serializer writes the translated SRT with the original timeline.
- The target language defaults to Simplified Chinese.

Supported first-version providers:

- Ollama or another OpenAI-compatible local endpoint.
- OpenAI-compatible cloud endpoint.
- DeepSeek through its OpenAI-compatible API shape where possible.

Provider settings:

- Provider type.
- Base URL.
- API key when needed.
- Model name.
- Temperature.
- Batch size.
- Request timeout.

The translator batches segments and asks the model to return a JSON array with the same item count. The backend validates the response. If the response cannot be parsed or the count does not match, the backend retries and can fall back to smaller batches or single-segment translation.

## Prompt And NSFW Policy

The GUI includes a system prompt editor.

The default prompt should request faithful, complete subtitle translation into Simplified Chinese, preserving meaning, tone, speaker intent, line order, and subtitle timing. It should not ask the model to bypass provider safety systems.

The product supports translating adult or explicit content by allowing users to use their own local model or provider settings and by avoiding unnecessary censorship inside the application. Cloud providers may still reject requests according to their own policies. When that happens, the GUI should show a clear error and suggest using a local provider for content that the cloud model refuses.

## GUI Design

All visible UI text is Chinese.

Main views:

- Task view: add files, queue list, start, cancel, retry, clear completed, progress, and task logs.
- Recognition settings: model, device, compute type, language, output format, dependency status.
- Translation settings: provider, base URL, API key, model, target language, batch size, timeout.
- Prompt settings: editable system prompt with reset-to-default.
- Subtitle preview: original Japanese and translated Chinese aligned by timestamp, with save/open actions.

The first screen should be the usable task workspace, not a marketing page.

## Task State And Persistence

Task data should be stored under `data/tasks/`.

Each task records:

- Source file path.
- Output directory.
- Current status.
- Progress percentage and stage label.
- Error message when failed.
- Japanese SRT path.
- Translated SRT path.
- Translation cache path.

Translation cache stores completed segment translations so an interrupted translation can resume without repeating finished work.

ASR cancellation is treated as cancelling the active process or job. Translation cancellation saves completed batches before stopping.

## Dependency Strategy

The first version uses a lightweight setup model.

- The app checks for ffmpeg and required Python packages.
- Missing dependencies are surfaced in the GUI.
- Model download or model path configuration is initiated from the GUI.
- The initial `start.bat` supports source-mode one-click startup.
- Packaged `.exe` support through electron-builder can be added after the development startup path is stable.

## Error Handling

Errors should be actionable and shown in Chinese.

Examples:

- ffmpeg not found.
- ASR model missing.
- CUDA unavailable, falling back to CPU or asking the user to change settings.
- Translation provider request failed.
- Translation response format invalid.
- Output directory not writable.

Backend logs can include technical details, but the GUI should summarize them in user-friendly language.

## Testing Strategy

Backend tests should cover:

- SRT parsing and serialization.
- Timestamp preservation during translation.
- Translation batch validation.
- Fallback from bad batch response to smaller batches.
- Configuration load/save.
- Task state transitions.

Frontend tests should cover:

- Queue rendering.
- Multiple file selection result handling.
- Settings form validation.
- Progress and error state rendering.

Integration tests should use mock ASR and mock translation providers so tests do not require large model downloads. Manual acceptance can use a short media file once the app is runnable.

## Out Of Scope For Version One

- Full WhisperJAV parity.
- Forced alignment.
- VAD-based scene splitting.
- Ensemble ASR.
- ASS styling beyond a later extension point.
- Configurable parallel ASR jobs.
- Packaged installer or standalone `.exe` before source-mode startup works reliably.

## Acceptance Criteria

- A user can launch the app by double-clicking a Windows batch script.
- The GUI is fully Chinese.
- The user can add multiple media files at once.
- Tasks are queued and processed sequentially.
- A Japanese SRT is generated for each media file.
- A Simplified Chinese translated SRT is generated for each media file.
- Translated subtitles preserve the original SRT indexes and timestamps.
- Translation settings support local and OpenAI-compatible providers.
- The system prompt is editable in the GUI.
- The subtitle preview shows original and translated text aligned by timestamp.
- The user can save or open generated subtitle files from the GUI.
