from dataclasses import asdict, dataclass
import json
from pathlib import Path


DEFAULT_SYSTEM_PROMPT = "请将字幕忠实、完整地翻译为简体中文，保留语气和含义，不增删时间轴。"


@dataclass
class AppSettings:
    asr_backend: str = "auto"
    asr_model_size: str = "small"
    asr_quality_preset: str = "balanced"
    asr_beam_size: int = 5
    asr_vad_filter: bool = True
    asr_initial_prompt: str = ""
    target_language: str = "简体中文"
    translation_provider: str = "openai-compatible"
    translation_model: str = ""
    api_base_url: str = ""
    api_key: str = ""
    temperature: float = 0.2
    batch_size: int = 20
    request_timeout: int = 120
    system_prompt: str = DEFAULT_SYSTEM_PROMPT


def load_settings(path: Path) -> AppSettings:
    if not path.exists():
        return AppSettings()
    return AppSettings(**json.loads(path.read_text(encoding="utf-8")))


def save_settings(path: Path, settings: AppSettings) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(asdict(settings), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
