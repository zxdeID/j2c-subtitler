from dataclasses import dataclass
import re


@dataclass(frozen=True)
class SubtitleSegment:
    index: int
    start: str
    end: str
    text: str


def parse_srt(content: str) -> list[SubtitleSegment]:
    stripped = content.strip()
    if not stripped:
        return []

    blocks = re.split(r"\r?\n\r?\n+", stripped)
    segments: list[SubtitleSegment] = []
    for block in blocks:
        lines = block.replace("\r\n", "\n").split("\n")
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        start, end = [part.strip() for part in lines[1].split("-->", 1)]
        segments.append(
            SubtitleSegment(
                index=int(lines[0].strip()),
                start=start,
                end=end,
                text="\n".join(lines[2:]),
            )
        )
    return segments


def serialize_srt(segments: list[SubtitleSegment]) -> str:
    return "".join(
        f"{segment.index}\n{segment.start} --> {segment.end}\n{segment.text}\n\n"
        for segment in segments
    )
