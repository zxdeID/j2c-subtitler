import json
from json import JSONDecodeError
from typing import Any, Callable, Protocol
from urllib import request


class TranslationProvider(Protocol):
    def translate_batch(
        self,
        texts: list[str],
        target_language: str,
        system_prompt: str,
    ) -> list[str]:
        ...


class StaticTranslationProvider:
    def __init__(self, translations: dict[str, str]):
        self._translations = translations

    def translate_batch(
        self,
        texts: list[str],
        target_language: str,
        system_prompt: str,
    ) -> list[str]:
        return [self._translations.get(text, text) for text in texts]


Transport = Callable[[str, dict[str, str], dict[str, Any], int], dict[str, Any]]


def default_transport(
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout: int,
) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = request.Request(url, data=body, headers=headers, method="POST")
    with request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


class OpenAICompatibleTranslationProvider:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        temperature: float = 0.2,
        timeout: int = 120,
        transport: Transport = default_transport,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.timeout = timeout
        self.transport = transport

    def translate_batch(
        self,
        texts: list[str],
        target_language: str,
        system_prompt: str,
    ) -> list[str]:
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": (
                        f"请将下面 JSON 数组中的字幕逐条翻译为{target_language}，"
                        "只返回相同长度的 JSON 字符串数组：\n"
                        f"{json.dumps(texts, ensure_ascii=False)}"
                    ),
                },
            ],
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        response = self.transport(
            f"{self.base_url}/chat/completions",
            headers,
            payload,
            self.timeout,
        )
        content = response["choices"][0]["message"]["content"]
        translated = parse_translation_json_array(content)
        if not isinstance(translated, list) or not all(isinstance(item, str) for item in translated):
            raise ValueError("translation response must be a JSON string array")
        if len(translated) != len(texts):
            raise ValueError("translation response length does not match source text length")
        return translated


def parse_translation_json_array(content: str) -> list[Any]:
    cleaned = content.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    candidates = [cleaned]
    array_start = cleaned.find("[")
    array_end = cleaned.rfind("]")
    if array_start >= 0 and array_end > array_start:
        candidates.append(cleaned[array_start : array_end + 1])

    for candidate in candidates:
        if not candidate:
            continue
        try:
            parsed = json.loads(candidate)
        except JSONDecodeError:
            continue
        if isinstance(parsed, list):
            return parsed

    preview = cleaned[:160] or "<empty>"
    raise ValueError(f"translation model did not return a JSON array: {preview}")
