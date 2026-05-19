# Japanese Media Transcription Translation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first runnable Electron + React + Python FastAPI skeleton for Japanese media transcription and subtitle translation, with tested subtitle, translation, configuration, and queue primitives.

**Architecture:** The backend exposes local APIs and owns durable task/config/subtitle/translation behavior. The frontend is an all-Chinese React workspace launched by Electron. Electron starts the backend process and serves the UI through Vite during source-mode startup.

**Tech Stack:** Python 3, unittest, FastAPI-compatible backend modules, Electron, React, Vite, TypeScript, Windows batch startup.

---

## File Structure

- `backend/app/subtitles/srt.py`: parse and serialize SRT segments.
- `backend/app/translation/service.py`: translate segment text while preserving indexes and timestamps.
- `backend/app/translation/providers.py`: local fake provider and OpenAI-compatible provider shape.
- `backend/app/config/settings.py`: load and save application settings.
- `backend/app/tasks/queue.py`: in-memory sequential task queue with durable task model hooks.
- `backend/app/main.py`: FastAPI app factory and core endpoints.
- `backend/tests/`: pytest tests for backend behavior.
- `frontend/src/`: React Chinese UI.
- `desktop/main/main.js`: Electron main process and backend process launch.
- `package.json`, `frontend/package.json`, `backend/requirements.txt`, `scripts/start.bat`: startup and dependency metadata.

## Task 1: Backend Package And SRT Core

**Files:**
- Create: `backend/app/subtitles/srt.py`
- Create: `backend/tests/test_srt.py`
- Create: `backend/app/__init__.py`
- Create: `backend/app/subtitles/__init__.py`

- [ ] **Step 1: Write the failing SRT tests**

```python
from backend.app.subtitles.srt import SubtitleSegment, parse_srt, serialize_srt

def test_parse_srt_reads_index_timestamps_and_multiline_text():
    content = "1\n00:00:01,200 --> 00:00:04,000\nこんにちは\n世界\n\n"
    assert parse_srt(content) == [
        SubtitleSegment(index=1, start="00:00:01,200", end="00:00:04,000", text="こんにちは\n世界")
    ]

def test_serialize_srt_writes_standard_blocks():
    content = serialize_srt([
        SubtitleSegment(index=1, start="00:00:01,200", end="00:00:04,000", text="你好")
    ])
    assert content == "1\n00:00:01,200 --> 00:00:04,000\n你好\n\n"
```

- [ ] **Step 2: Run tests and verify they fail**

Run: `python -m unittest backend.tests.test_srt -v`
Expected: import failure because `backend.app.subtitles.srt` does not exist.

- [ ] **Step 3: Implement minimal SRT parser and serializer**

```python
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class SubtitleSegment:
    index: int
    start: str
    end: str
    text: str

def parse_srt(content: str) -> list[SubtitleSegment]:
    blocks = re.split(r"\r?\n\r?\n+", content.strip())
    segments = []
    for block in blocks:
        lines = block.replace("\r\n", "\n").split("\n")
        if len(lines) < 3:
            continue
        start, end = [part.strip() for part in lines[1].split("-->", 1)]
        segments.append(SubtitleSegment(index=int(lines[0].strip()), start=start, end=end, text="\n".join(lines[2:])))
    return segments

def serialize_srt(segments: list[SubtitleSegment]) -> str:
    return "".join(f"{segment.index}\n{segment.start} --> {segment.end}\n{segment.text}\n\n" for segment in segments)
```

- [ ] **Step 4: Run tests and verify they pass**

Run: `python -m unittest backend.tests.test_srt -v`
Expected: 2 passed.

- [ ] **Step 5: Commit**

Run: `git add backend && git commit -m "feat: add srt parsing core"`

## Task 2: Translation Preserves Timeline

**Files:**
- Create: `backend/app/translation/providers.py`
- Create: `backend/app/translation/service.py`
- Create: `backend/app/translation/__init__.py`
- Create: `backend/tests/test_translation_service.py`

- [ ] **Step 1: Write failing translation tests**

```python
from backend.app.subtitles.srt import SubtitleSegment
from backend.app.translation.providers import StaticTranslationProvider
from backend.app.translation.service import translate_segments

def test_translate_segments_preserves_index_and_timestamps():
    source = [SubtitleSegment(index=7, start="00:00:01,000", end="00:00:02,000", text="こんにちは")]
    provider = StaticTranslationProvider({"こんにちは": "你好"})
    result = translate_segments(source, provider, target_language="简体中文", system_prompt="忠实翻译")
    assert result == [SubtitleSegment(index=7, start="00:00:01,000", end="00:00:02,000", text="你好")]
```

- [ ] **Step 2: Run tests and verify they fail**

Run: `python -m unittest backend.tests.test_translation_service -v`
Expected: import failure because translation modules do not exist.

- [ ] **Step 3: Implement provider protocol and translation service**

```python
from typing import Protocol

class TranslationProvider(Protocol):
    def translate_batch(self, texts: list[str], target_language: str, system_prompt: str) -> list[str]:
        ...

class StaticTranslationProvider:
    def __init__(self, translations: dict[str, str]):
        self._translations = translations

    def translate_batch(self, texts: list[str], target_language: str, system_prompt: str) -> list[str]:
        return [self._translations.get(text, text) for text in texts]
```

```python
from backend.app.subtitles.srt import SubtitleSegment
from backend.app.translation.providers import TranslationProvider

def translate_segments(
    segments: list[SubtitleSegment],
    provider: TranslationProvider,
    target_language: str,
    system_prompt: str,
    batch_size: int = 20,
) -> list[SubtitleSegment]:
    translated = []
    for offset in range(0, len(segments), batch_size):
        batch = segments[offset:offset + batch_size]
        translated_texts = provider.translate_batch([segment.text for segment in batch], target_language, system_prompt)
        if len(translated_texts) != len(batch):
            raise ValueError("translation provider returned a different number of segments")
        translated.extend(
            SubtitleSegment(index=segment.index, start=segment.start, end=segment.end, text=text)
            for segment, text in zip(batch, translated_texts)
        )
    return translated
```

- [ ] **Step 4: Run tests and verify they pass**

Run: `python -m unittest backend.tests.test_translation_service -v`
Expected: 1 passed.

- [ ] **Step 5: Commit**

Run: `git add backend && git commit -m "feat: preserve subtitles during translation"`

## Task 3: Settings And Queue Models

**Files:**
- Create: `backend/app/config/settings.py`
- Create: `backend/app/tasks/queue.py`
- Create: `backend/tests/test_settings.py`
- Create: `backend/tests/test_task_queue.py`

- [ ] **Step 1: Write failing tests for config and queue**

```python
from backend.app.config.settings import AppSettings, load_settings, save_settings

def test_settings_round_trip(tmp_path):
    path = tmp_path / "config.json"
    settings = AppSettings(translation_model="deepseek-chat", target_language="简体中文")
    save_settings(path, settings)
    assert load_settings(path).translation_model == "deepseek-chat"
```

```python
from backend.app.tasks.queue import TaskQueue

def test_queue_adds_multiple_files_as_waiting_tasks():
    queue = TaskQueue()
    tasks = queue.add_files(["a.mp4", "b.wav"])
    assert [task.status for task in tasks] == ["waiting", "waiting"]
    assert [task.source_path for task in tasks] == ["a.mp4", "b.wav"]
```

- [ ] **Step 2: Run tests and verify they fail**

Run: `python -m unittest backend.tests.test_settings backend.tests.test_task_queue -v`
Expected: import failures.

- [ ] **Step 3: Implement minimal settings and queue**

```python
from dataclasses import asdict, dataclass
import json
from pathlib import Path

@dataclass
class AppSettings:
    target_language: str = "简体中文"
    translation_provider: str = "openai-compatible"
    translation_model: str = ""
    api_base_url: str = ""
    api_key: str = ""
    system_prompt: str = "请将字幕忠实、完整地翻译为简体中文，保留语气和含义，不增删时间轴。"

def load_settings(path: Path) -> AppSettings:
    if not path.exists():
        return AppSettings()
    return AppSettings(**json.loads(path.read_text(encoding="utf-8")))

def save_settings(path: Path, settings: AppSettings) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(settings), ensure_ascii=False, indent=2), encoding="utf-8")
```

```python
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

@dataclass
class TaskRecord:
    id: str
    source_path: str
    status: str = "waiting"
    progress: int = 0
    stage: str = "等待中"
    error: str | None = None

class TaskQueue:
    def __init__(self):
        self._tasks: list[TaskRecord] = []

    def add_files(self, paths: list[str]) -> list[TaskRecord]:
        created = [TaskRecord(id=str(uuid4()), source_path=str(Path(path))) for path in paths]
        self._tasks.extend(created)
        return created

    def list_tasks(self) -> list[TaskRecord]:
        return list(self._tasks)
```

- [ ] **Step 4: Run tests and verify they pass**

Run: `python -m unittest backend.tests.test_settings backend.tests.test_task_queue -v`
Expected: 2 passed.

- [ ] **Step 5: Commit**

Run: `git add backend && git commit -m "feat: add settings and task queue models"`

## Task 4: App Skeleton And Startup

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/requirements.txt`
- Create: `package.json`
- Create: `frontend/package.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/styles.css`
- Create: `desktop/main/main.js`
- Create: `scripts/start.bat`

- [ ] **Step 1: Write minimal backend route tests**

```python
from fastapi.testclient import TestClient
from backend.app.main import create_app

def test_health_endpoint_returns_ok():
    client = TestClient(create_app())
    assert client.get("/api/health").json() == {"status": "ok"}
```

- [ ] **Step 2: Run test and verify it fails**

Run: `python -m unittest backend.tests.test_app -v`
Expected: import failure because `backend.app.main` does not exist.

- [ ] **Step 3: Implement FastAPI app and source startup files**

Implement `create_app()` with `/api/health`, `/api/settings`, and `/api/tasks` skeleton endpoints. Add Electron, Vite, React, and a Windows `start.bat` that runs `npm install` only when `node_modules` is missing, then starts the app.

- [ ] **Step 4: Run backend tests**

Run: `python -m unittest discover backend/tests -v`
Expected: all backend tests pass.

- [ ] **Step 5: Commit**

Run: `git add . && git commit -m "feat: add desktop app skeleton"`

## Self-Review

Spec coverage:

- Multiple file task queue is covered by Task 3 and displayed by Task 4 frontend.
- Timestamp-preserving translation is covered by Task 2.
- SRT generation primitives are covered by Task 1.
- GUI, Electron, and startup are covered by Task 4.
- ASR/ffmpeg provider internals remain adapter skeleton work after this first implementation slice.

The executable task steps are fully specified. The plan intentionally builds a tested skeleton before wiring real faster-whisper downloads and long-running media jobs.
