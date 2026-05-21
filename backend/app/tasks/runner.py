from dataclasses import dataclass
import importlib.util
from pathlib import Path
import shutil
from typing import Callable, Protocol

from backend.app.config.settings import AppSettings, load_settings
from backend.app.subtitles.srt import SubtitleSegment, serialize_srt
from backend.app.translation.providers import OpenAICompatibleTranslationProvider, TranslationProvider
from backend.app.translation.service import translate_segments


@dataclass(frozen=True)
class TaskExecutionResult:
    stage: str
    progress: int
    ja_srt_path: str | None = None
    translated_srt_path: str | None = None


class TaskRunner(Protocol):
    def run(self, source_path: str) -> TaskExecutionResult:
        ...


class MissingAsrRunner:
    def run(self, source_path: str) -> TaskExecutionResult:
        raise RuntimeError("转录模块尚未安装，请安装 faster-whisper/openai-whisper 和 ffmpeg")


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
        output_dir: Path | None = None,
        transcriber: Callable[[str], list[dict[str, object]]] | None = None,
        translation_provider: TranslationProvider | None = None,
        settings_path: Path = Path("data/config.json"),
        faster_whisper_model_factory: Callable[[str, str, str], object] | None = None,
        openai_whisper_model_loader: Callable[[str], object] | None = None,
    ):
        self.dependency_check = dependency_check
        self.output_dir = output_dir
        self.transcriber = transcriber
        self.translation_provider = translation_provider
        self.settings_path = settings_path
        self.faster_whisper_model_factory = faster_whisper_model_factory
        self.openai_whisper_model_loader = openai_whisper_model_loader

    def run(self, source_path: str) -> TaskExecutionResult:
        dependencies = self.dependency_check or check_dependencies()
        if not dependencies.ffmpeg_path:
            raise RuntimeError("未检测到 ffmpeg，请先安装并加入 PATH")
        if not dependencies.has_faster_whisper and not dependencies.has_whisper:
            raise RuntimeError("未检测到 faster-whisper 或 openai-whisper，请先安装 Python 依赖")
        source = Path(source_path)
        if not source.exists():
            raise RuntimeError(f"媒体文件不存在：{source_path}")

        settings = load_settings(self.settings_path)
        raw_segments = self._transcribe(source_path, settings)
        srt_segments = [
            SubtitleSegment(
                index=index,
                start=format_srt_timestamp(float(segment["start"])),
                end=format_srt_timestamp(float(segment["end"])),
                text=str(segment["text"]).strip(),
            )
            for index, segment in enumerate(raw_segments, start=1)
        ]

        output_dir = self.output_dir or source.parent
        output_dir.mkdir(parents=True, exist_ok=True)
        ja_srt_path = output_dir / f"{source.stem}.ja.srt"
        ja_srt_path.write_text(serialize_srt(srt_segments), encoding="utf-8")
        provider = self.translation_provider or self._build_translation_provider(settings)
        translated_segments = translate_segments(
            srt_segments,
            provider,
            target_language=settings.target_language,
            system_prompt=settings.system_prompt,
            batch_size=settings.batch_size,
        )
        translated_srt_path = output_dir / f"{source.stem}.zh-Hans.srt"
        translated_srt_path.write_text(serialize_srt(translated_segments), encoding="utf-8")
        return TaskExecutionResult(
            stage="中文字幕已生成",
            progress=100,
            ja_srt_path=str(ja_srt_path),
            translated_srt_path=str(translated_srt_path),
        )

    def _build_translation_provider(self, settings: AppSettings) -> TranslationProvider:
        if not settings.api_base_url or not settings.translation_model:
            raise RuntimeError("请先保存翻译设置：Base URL 和模型名称不能为空")
        return OpenAICompatibleTranslationProvider(
            base_url=settings.api_base_url,
            api_key=settings.api_key,
            model=settings.translation_model,
            temperature=settings.temperature,
            timeout=settings.request_timeout,
        )

    def _transcribe(self, source_path: str, settings: AppSettings) -> list[dict[str, object]]:
        if self.transcriber:
            return self.transcriber(source_path)

        if self.select_backend(settings) == "faster-whisper":
            return self._transcribe_with_faster_whisper(source_path, settings)
        return self._transcribe_with_openai_whisper(source_path, settings)

    def select_backend(self, settings: AppSettings | None = None) -> str:
        settings = settings or AppSettings()
        if settings.asr_backend != "auto":
            return settings.asr_backend

        dependencies = self.dependency_check or check_dependencies()
        if dependencies.has_faster_whisper:
            return "faster-whisper"
        return "openai-whisper"

    def _transcribe_with_faster_whisper(self, source_path: str, settings: AppSettings) -> list[dict[str, object]]:
        factory = self.faster_whisper_model_factory
        if factory is None:
            from faster_whisper import WhisperModel

            factory = WhisperModel

        model = factory(settings.asr_model_size, device="auto", compute_type="auto")
        transcribe_options = {
            "language": "ja",
            "beam_size": settings.asr_beam_size,
            "vad_filter": settings.asr_vad_filter,
        }
        if settings.asr_initial_prompt.strip():
            transcribe_options["initial_prompt"] = settings.asr_initial_prompt.strip()
        segments, _info = model.transcribe(source_path, **transcribe_options)
        return [
            {"start": segment.start, "end": segment.end, "text": segment.text}
            for segment in segments
        ]

    def _transcribe_with_openai_whisper(self, source_path: str, settings: AppSettings) -> list[dict[str, object]]:
        loader = self.openai_whisper_model_loader
        if loader is None:
            import whisper

            loader = whisper.load_model

        model = loader(settings.asr_model_size)
        transcribe_options = {
            "language": "ja",
            "beam_size": settings.asr_beam_size,
        }
        if settings.asr_initial_prompt.strip():
            transcribe_options["initial_prompt"] = settings.asr_initial_prompt.strip()
        result = model.transcribe(source_path, **transcribe_options)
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
