from dataclasses import dataclass
import importlib.util
from pathlib import Path
import shutil
from typing import Callable, Protocol

from backend.app.subtitles.srt import SubtitleSegment, serialize_srt


@dataclass(frozen=True)
class TaskExecutionResult:
    stage: str
    progress: int
    ja_srt_path: str | None = None


class TaskRunner(Protocol):
    def run(self, source_path: str) -> TaskExecutionResult:
        ...


class MissingAsrRunner:
    def run(self, source_path: str) -> TaskExecutionResult:
        raise RuntimeError("当前版本尚未接入 faster-whisper/ffmpeg 执行模块")


@dataclass(frozen=True)
class DependencyCheck:
    ffmpeg_path: str | None
    has_faster_whisper: bool
    has_whisper: bool


def check_dependencies() -> DependencyCheck:
    return DependencyCheck(
        ffmpeg_path=shutil.which("ffmpeg"),
        has_faster_whisper=importlib.util.find_spec("faster_whisper") is not None,
        has_whisper=importlib.util.find_spec("whisper") is not None,
    )


class MediaTranscriptionRunner:
    def __init__(
        self,
        dependency_check: DependencyCheck | None = None,
        output_dir: Path = Path("data/outputs"),
        transcriber: Callable[[str], list[dict[str, object]]] | None = None,
    ):
        self.dependency_check = dependency_check
        self.output_dir = output_dir
        self.transcriber = transcriber

    def run(self, source_path: str) -> TaskExecutionResult:
        dependencies = self.dependency_check or check_dependencies()
        if not dependencies.ffmpeg_path:
            raise RuntimeError("未检测到 ffmpeg，请先安装或配置 ffmpeg")
        if not dependencies.has_faster_whisper and not dependencies.has_whisper:
            raise RuntimeError("未检测到 faster-whisper 或 openai-whisper，请先安装任意一种 Python 依赖")
        source = Path(source_path)
        if not source.exists():
            raise RuntimeError(f"源文件不存在：{source_path}")

        raw_segments = self._transcribe(source_path)
        srt_segments = [
            SubtitleSegment(
                index=index,
                start=format_srt_timestamp(float(segment["start"])),
                end=format_srt_timestamp(float(segment["end"])),
                text=str(segment["text"]).strip(),
            )
            for index, segment in enumerate(raw_segments, start=1)
        ]

        self.output_dir.mkdir(parents=True, exist_ok=True)
        ja_srt_path = self.output_dir / f"{source.stem}.ja.srt"
        ja_srt_path.write_text(serialize_srt(srt_segments), encoding="utf-8")
        return TaskExecutionResult(stage="日语字幕已生成", progress=60, ja_srt_path=str(ja_srt_path))

    def _transcribe(self, source_path: str) -> list[dict[str, object]]:
        if self.transcriber:
            return self.transcriber(source_path)

        if self.select_backend() == "faster-whisper":
            return self._transcribe_with_faster_whisper(source_path)
        return self._transcribe_with_openai_whisper(source_path)

    def select_backend(self) -> str:
        dependencies = self.dependency_check or check_dependencies()
        if dependencies.has_faster_whisper:
            return "faster-whisper"
        return "openai-whisper"

    def _transcribe_with_faster_whisper(self, source_path: str) -> list[dict[str, object]]:
        from faster_whisper import WhisperModel

        model = WhisperModel("base", device="auto", compute_type="auto")
        segments, _info = model.transcribe(source_path, language="ja")
        return [
            {"start": segment.start, "end": segment.end, "text": segment.text}
            for segment in segments
        ]

    def _transcribe_with_openai_whisper(self, source_path: str) -> list[dict[str, object]]:
        import whisper

        model = whisper.load_model("base")
        result = model.transcribe(source_path, language="ja")
        return [
            {"start": segment["start"], "end": segment["end"], "text": segment["text"]}
            for segment in result["segments"]
        ]


def format_srt_timestamp(seconds: float) -> str:
    milliseconds = round(seconds * 1000)
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, milliseconds = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{whole_seconds:02},{milliseconds:03}"
