#!/usr/bin/env python3
"""Probe local media with ffprobe and emit normalized JSON metadata."""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional


def number(value: Any) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def rational(value: Optional[str]) -> Optional[float]:
    if not value or value in {"0/0", "N/A"}:
        return None
    if "/" not in value:
        return number(value)
    left, right = value.split("/", 1)
    denominator = number(right)
    numerator = number(left)
    if numerator is None or not denominator:
        return None
    return numerator / denominator


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rotation(stream: Dict[str, Any]) -> Optional[int]:
    tags = stream.get("tags") or {}
    if "rotate" in tags:
        try:
            return int(tags["rotate"])
        except (TypeError, ValueError):
            pass
    for item in stream.get("side_data_list") or []:
        if "rotation" in item:
            try:
                return int(item["rotation"])
            except (TypeError, ValueError):
                pass
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--sha256", action="store_true", help="Hash the full input file")
    args = parser.parse_args()

    media = args.input.expanduser().resolve()
    if not media.is_file():
        raise SystemExit(f"Input file does not exist: {media}")
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise SystemExit("ffprobe is required but was not found on PATH")

    process = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(media),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if process.returncode != 0:
        raise SystemExit(process.stderr.strip() or "ffprobe failed")
    raw = json.loads(process.stdout)
    streams = raw.get("streams") or []
    video = next((item for item in streams if item.get("codec_type") == "video"), None)
    audio_streams = [item for item in streams if item.get("codec_type") == "audio"]
    fmt = raw.get("format") or {}

    width = video.get("width") if video else None
    height = video.get("height") if video else None
    display_aspect_ratio = video.get("display_aspect_ratio") if video else None
    if not display_aspect_ratio and width and height:
        display_aspect_ratio = f"{width}:{height}"

    payload = {
        "path": str(media),
        "file_size_bytes": media.stat().st_size,
        "sha256": sha256(media) if args.sha256 else None,
        "format_name": fmt.get("format_name"),
        "duration_s": number(fmt.get("duration")),
        "bit_rate_bps": number(fmt.get("bit_rate")),
        "video": None,
        "audio": [],
    }
    if video:
        payload["video"] = {
            "codec": video.get("codec_name"),
            "profile": video.get("profile"),
            "width": width,
            "height": height,
            "resolution": f"{width}x{height}" if width and height else None,
            "display_aspect_ratio": display_aspect_ratio,
            "pixel_format": video.get("pix_fmt"),
            "fps": rational(video.get("avg_frame_rate")) or rational(video.get("r_frame_rate")),
            "time_base": video.get("time_base"),
            "duration_s": number(video.get("duration")),
            "bit_rate_bps": number(video.get("bit_rate")),
            "color_space": video.get("color_space"),
            "color_transfer": video.get("color_transfer"),
            "color_primaries": video.get("color_primaries"),
            "rotation_degrees": rotation(video),
        }
    for item in audio_streams:
        payload["audio"].append(
            {
                "codec": item.get("codec_name"),
                "profile": item.get("profile"),
                "sample_rate_hz": number(item.get("sample_rate")),
                "channels": item.get("channels"),
                "channel_layout": item.get("channel_layout"),
                "duration_s": number(item.get("duration")),
                "bit_rate_bps": number(item.get("bit_rate")),
                "language": (item.get("tags") or {}).get("language"),
            }
        )

    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        output = args.output.expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
