from typing import Protocol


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
