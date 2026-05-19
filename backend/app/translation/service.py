from backend.app.subtitles.srt import SubtitleSegment
from backend.app.translation.providers import TranslationProvider


def translate_segments(
    segments: list[SubtitleSegment],
    provider: TranslationProvider,
    target_language: str,
    system_prompt: str,
    batch_size: int = 20,
) -> list[SubtitleSegment]:
    translated: list[SubtitleSegment] = []
    for offset in range(0, len(segments), batch_size):
        batch = segments[offset : offset + batch_size]
        translated_texts = provider.translate_batch(
            [segment.text for segment in batch],
            target_language,
            system_prompt,
        )
        if len(translated_texts) != len(batch):
            raise ValueError("translation provider returned a different number of segments")
        translated.extend(
            SubtitleSegment(
                index=segment.index,
                start=segment.start,
                end=segment.end,
                text=text,
            )
            for segment, text in zip(batch, translated_texts)
        )
    return translated
