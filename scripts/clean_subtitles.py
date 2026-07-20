#!/usr/bin/env python3
"""Convert SRT/VTT subtitles into timestamped JSON and clean text."""

import argparse
import html
import json
import re
from pathlib import Path
from typing import List, Optional


TIMING = re.compile(
    r"(?P<start>(?:\d{1,2}:)?\d{2}:\d{2}[,.]\d{3})\s*-->\s*"
    r"(?P<end>(?:\d{1,2}:)?\d{2}:\d{2}[,.]\d{3})(?:\s+.*)?$"
)
TAG = re.compile(r"<[^>]+>")


def to_seconds(value: str) -> float:
    normalized = value.replace(",", ".")
    parts = normalized.split(":")
    if len(parts) == 2:
        hours = 0
        minutes, seconds = parts
    elif len(parts) == 3:
        hours, minutes, seconds = parts
    else:
        raise ValueError(f"Invalid subtitle timestamp: {value}")
    return round(int(hours) * 3600 + int(minutes) * 60 + float(seconds), 3)


def clean_text(lines: List[str]) -> str:
    value = " ".join(line.strip() for line in lines if line.strip())
    value = TAG.sub("", value)
    value = html.unescape(value)
    value = re.sub(r"\{\\[^}]+\}", "", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


def parse(path: Path) -> List[dict]:
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    segments: List[dict] = []
    index = 0
    while index < len(lines):
        match = TIMING.search(lines[index].strip())
        if not match:
            index += 1
            continue
        start = to_seconds(match.group("start"))
        end = to_seconds(match.group("end"))
        index += 1
        text_lines: List[str] = []
        while index < len(lines) and not TIMING.search(lines[index].strip()):
            if lines[index].strip() and not lines[index].strip().isdigit():
                text_lines.append(lines[index])
            index += 1
            if index < len(lines) and not lines[index].strip() and text_lines:
                break
        text = clean_text(text_lines)
        if not text or end < start:
            continue
        if segments and segments[-1]["text"] == text and start <= segments[-1]["end_s"] + 0.25:
            segments[-1]["end_s"] = max(segments[-1]["end_s"], end)
            segments[-1]["duration_s"] = round(
                segments[-1]["end_s"] - segments[-1]["start_s"], 3
            )
            continue
        segments.append(
            {
                "segment_id": f"T{len(segments) + 1:04d}",
                "start_s": start,
                "end_s": end,
                "duration_s": round(end - start, 3),
                "text": text,
            }
        )
    return segments


def write(path: Optional[Path], content: str) -> None:
    if path is None:
        return
    target = path.expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--json", type=Path, dest="json_output")
    parser.add_argument("--text", type=Path, dest="text_output")
    args = parser.parse_args()

    source = args.input.expanduser().resolve()
    if not source.is_file():
        raise SystemExit(f"Subtitle file does not exist: {source}")
    segments = parse(source)
    if not segments:
        raise SystemExit("No valid subtitle cues were found")

    json_text = json.dumps(
        {
            "source": str(source),
            "segment_count": len(segments),
            "duration_s": segments[-1]["end_s"],
            "segments": segments,
        },
        ensure_ascii=False,
        indent=2,
    ) + "\n"
    transcript = "\n".join(item["text"] for item in segments) + "\n"
    write(args.json_output, json_text)
    write(args.text_output, transcript)
    if not args.json_output and not args.text_output:
        print(json_text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
