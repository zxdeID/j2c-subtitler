from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Protocol


DEFAULT_SYSTEM_PROMPT = "请将字幕忠实、完整地翻译为简体中文，保留语气和含义，不增删时间轴。"

API_KEY_SECRET_NAME = "translate_flow_api_key"


class SecretStore(Protocol):
    """密钥存储抽象：生产环境使用系统凭据库（keyring），测试可注入内存替身。"""

    def get(self, key: str) -> str: ...

    def set(self, key: str, value: str) -> None: ...


class KeyringSecretStore:
    """基于 keyring 的密钥存储，调用系统凭据库（Windows Credential Manager 等）。"""

    def __init__(self, service_name: str = "translate-flow"):
        self._service_name = service_name

    def get(self, key: str) -> str:
        try:
            import keyring

            return keyring.get_password(self._service_name, key) or ""
        except Exception:
            # keyring 不可用时优雅降级为空密钥，不阻断启动
            return ""

    def set(self, key: str, value: str) -> None:
        try:
            import keyring

            if value:
                keyring.set_password(self._service_name, key, value)
            else:
                # 清空时删除凭据，避免残留
                try:
                    keyring.delete_password(self._service_name, key)
                except Exception:
                    pass
        except Exception:
            pass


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


def load_settings(
    path: Path,
    secret_store: SecretStore | None = None,
) -> AppSettings:
    if not path.exists():
        return AppSettings()
    data = json.loads(path.read_text(encoding="utf-8"))
    # api_key 不再从明文配置读取，改由 secret_store 提供
    data.pop("api_key", None)
    api_key = secret_store.get(API_KEY_SECRET_NAME) if secret_store else ""
    return AppSettings(**data, api_key=api_key)


def save_settings(
    path: Path,
    settings: AppSettings,
    secret_store: SecretStore | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = asdict(settings)
    # API Key 不落盘，改存 secret_store（生产环境为系统凭据库）
    api_key = data.pop("api_key", "")
    if secret_store is not None:
        secret_store.set(API_KEY_SECRET_NAME, api_key)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )