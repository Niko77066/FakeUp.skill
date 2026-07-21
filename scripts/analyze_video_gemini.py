#!/usr/bin/env python3
"""Analyze one video with Gemini's native video input and emit strict evidence JSON.

The script sends MP4 bytes as Gemini ``inlineData``. It does not extract frames.
Long videos are split into native video clips, coverage-checked, and merged.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_BASE_URL = "https://generativelanguage.googleapis.com"
DEFAULT_MODEL = "gemini-3.5-flash"
DEFAULT_SEGMENT_SECONDS = 120.0
DEFAULT_MIN_SEGMENT_SECONDS = 30.0
MIN_ACCEPTABLE_COVERAGE = 0.92


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path, help="Local video file")
    parser.add_argument("--output", type=Path, required=True, help="Merged analysis JSON")
    parser.add_argument(
        "--prompt",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "references/video-analysis-prompt.md",
        help="Pure-observation system prompt",
    )
    parser.add_argument("--segment-seconds", type=float, default=DEFAULT_SEGMENT_SECONDS)
    parser.add_argument("--min-segment-seconds", type=float, default=DEFAULT_MIN_SEGMENT_SECONDS)
    parser.add_argument("--source-id", default="V01")
    parser.add_argument("--title", default=None)
    parser.add_argument("--keep-parts", action="store_true")
    parser.add_argument("--allow-partial", action="store_true")
    return parser.parse_args()


def require_program(name: str) -> None:
    try:
        subprocess.run([name, "-version"], check=True, capture_output=True)
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Required program is unavailable: {name}") from exc


def gemini_config() -> tuple[str, str, str]:
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise SystemExit("GEMINI_API_KEY is not set")
    base_url = os.environ.get("GEMINI_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/")
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL).strip()
    if not base_url or not model:
        raise SystemExit("GEMINI_BASE_URL and GEMINI_MODEL must not be empty")
    return key, base_url, model


def endpoint_for(base_url: str, model: str) -> str:
    if base_url.endswith("/v1beta"):
        return f"{base_url}/models/{model}:generateContent"
    return f"{base_url}/v1beta/models/{model}:generateContent"


def probe_video(path: Path) -> dict[str, Any]:
    completed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate:format=duration",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(completed.stdout)
    stream = (payload.get("streams") or [{}])[0]
    duration = float(payload["format"]["duration"])
    width = stream.get("width")
    height = stream.get("height")
    rate = str(stream.get("r_frame_rate") or "")
    fps = None
    if "/" in rate:
        numerator, denominator = rate.split("/", 1)
        if float(denominator):
            fps = float(numerator) / float(denominator)
    return {
        "duration_s": duration,
        "resolution": f"{width}x{height}" if width and height else None,
        "aspect_ratio": (
            f"{width // math.gcd(width, height)}:{height // math.gcd(width, height)}"
            if width and height
            else None
        ),
        "fps": round(fps, 3) if fps else None,
    }


def make_clip(source: Path, destination: Path, start_s: float, duration_s: float) -> float:
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            f"{start_s:.3f}",
            "-i",
            str(source),
            "-t",
            f"{duration_s:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "28",
            "-c:a",
            "aac",
            "-b:a",
            "64k",
            "-movflags",
            "+faststart",
            str(destination),
        ],
        check=True,
    )
    return float(probe_video(destination)["duration_s"])


def post_json(url: str, api_key: str, body: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "x-goog-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=1200) as response:
        return json.load(response)


def extract_response_text(payload: dict[str, Any]) -> str:
    candidates = payload.get("candidates") or []
    if not candidates:
        raise RuntimeError(f"Gemini returned no candidate: {json.dumps(payload)[:1000]}")
    parts = candidates[0].get("content", {}).get("parts", [])
    text = "\n".join(part.get("text", "") for part in parts if part.get("text"))
    if not text.strip():
        raise RuntimeError("Gemini returned no text")
    return text.strip()


def parse_json_text(text: str) -> dict[str, Any]:
    candidate = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    start, end = candidate.find("{"), candidate.rfind("}")
    attempts = [candidate]
    if start >= 0 and end > start:
        attempts.append(candidate[start : end + 1])
    for attempt in attempts:
        try:
            value = json.loads(attempt)
            if isinstance(value, dict):
                return value
        except json.JSONDecodeError:
            continue
    raise ValueError("Gemini response is not a JSON object")


def normalize_clock(analysis: dict[str, Any], expected_duration: float) -> dict[str, Any]:
    """Use the per-second timeline as canonical when shot timestamps drift."""
    timeline_by_sec: dict[int, dict[str, Any]] = {}
    spans: dict[str, list[int]] = {}
    for entry in analysis.get("sec_timeline") or []:
        if not isinstance(entry, dict):
            continue
        try:
            sec = int(float(entry.get("sec", 0)))
        except (TypeError, ValueError):
            continue
        if not 0 <= sec < math.ceil(expected_duration):
            continue
        raw_id = str(entry.get("shot_id") or "")
        if not raw_id:
            continue
        copied = dict(entry)
        copied["sec"] = sec
        timeline_by_sec[sec] = copied
        spans.setdefault(raw_id, []).append(sec)

    raw_shots = {
        str(shot.get("shot_id") or ""): dict(shot)
        for shot in analysis.get("shots") or []
        if isinstance(shot, dict) and str(shot.get("shot_id") or "") in spans
    }
    ordered_ids = sorted(raw_shots, key=lambda shot_id: min(spans[shot_id]))
    starts: list[float] = []
    for shot_id in ordered_ids:
        shot = raw_shots[shot_id]
        observed = float(min(spans[shot_id]))
        try:
            proposed = float(shot.get("time_in_s", observed))
        except (TypeError, ValueError):
            proposed = observed
        candidate = proposed if abs(proposed - observed) <= 5 else observed
        candidate = max(0.0, min(candidate, expected_duration))
        if starts:
            candidate = max(starts[-1] + 0.01, candidate)
        starts.append(round(candidate, 2))
    if starts:
        starts[0] = 0.0

    id_map: dict[str, str] = {}
    shots: list[dict[str, Any]] = []
    for index, shot_id in enumerate(ordered_ids):
        new_id = f"S{index + 1:04d}"
        id_map[shot_id] = new_id
        shot = raw_shots[shot_id]
        time_in = starts[index]
        time_out = starts[index + 1] if index + 1 < len(starts) else expected_duration
        shot["shot_id"] = new_id
        shot["time_in_s"] = round(time_in, 2)
        shot["time_out_s"] = round(time_out, 2)
        shot["duration_s"] = round(max(0.0, time_out - time_in), 2)
        shots.append(shot)

    timeline: list[dict[str, Any]] = []
    for sec in sorted(timeline_by_sec):
        entry = timeline_by_sec[sec]
        mapped = id_map.get(str(entry.get("shot_id") or ""))
        if not mapped:
            continue
        entry["shot_id"] = mapped
        timeline.append(entry)

    result = dict(analysis)
    result["meta"] = dict(result.get("meta") or {})
    result["meta"]["duration_s"] = round(expected_duration, 2)
    result["shots"] = shots
    result["sec_timeline"] = timeline
    result["cut_points"] = [shot["time_in_s"] for shot in shots]
    result.setdefault("comparison_notes", {})
    result.setdefault("uncertainties", [])
    result.setdefault("quality_notes", [])
    return result


def coverage(analysis: dict[str, Any], expected_duration: float) -> tuple[float, int, int]:
    shots = analysis.get("shots") or []
    timeline = analysis.get("sec_timeline") or []
    shot_coverage = sum(max(0.0, float(s["duration_s"])) for s in shots if isinstance(s, dict))
    seconds = {int(entry["sec"]) for entry in timeline if isinstance(entry, dict)}
    required = max(1, math.ceil(expected_duration))
    end_ratio = ((max(seconds) + 1) / expected_duration) if seconds else 0.0
    ratio = min(1.0, shot_coverage / expected_duration, len(seconds) / required, end_ratio)
    return ratio, len(shots), len(seconds)


def analyze_clip(
    clip: Path,
    duration_s: float,
    prompt: str,
    source_id: str,
    title: str,
    label: str,
    api_key: str,
    endpoint: str,
) -> dict[str, Any]:
    task = f"""
请严格执行 system prompt，对这个独立 MP4 片段做原生音画分析。不得只分析封面、开头或若干抽帧。
来源：{source_id} / {title}
片段：{label}
输入文件实际时长：{duration_s:.2f}s

只输出严格 JSON，不要解析总览或 Markdown 围栏。meta.duration_s 必须接近 {duration_s:.2f}；
shots 从 0 连续覆盖片尾；sec_timeline 从 0 覆盖到 {max(0, math.floor(duration_s) - 1)}。
快速表情包、截图、动画、屏录、实拍、影视素材之间的每次切换都分别记录。
不可辨认处写 null 或 uncertainties，不得虚构，不得输出创作/生成提示词。
""".strip()
    body = {
        "systemInstruction": {"parts": [{"text": prompt}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "inlineData": {
                            "mimeType": "video/mp4",
                            "data": base64.b64encode(clip.read_bytes()).decode("ascii"),
                        }
                    },
                    {"text": task},
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 65536,
            "responseMimeType": "application/json",
        },
    }
    payload = None
    for attempt in range(1, 4):
        try:
            payload = post_json(endpoint, api_key, body)
            break
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code not in {429, 500, 502, 503, 504} or attempt == 3:
                raise RuntimeError(f"Gemini HTTP {exc.code}: {detail[:2000]}") from exc
        except (TimeoutError, urllib.error.URLError):
            if attempt == 3:
                raise
        time.sleep(8 * attempt)
    if payload is None:
        raise RuntimeError("Gemini request did not return a payload")
    return normalize_clock(parse_json_text(extract_response_text(payload)), duration_s)


def analyze_interval(
    source: Path,
    start_s: float,
    duration_s: float,
    depth: int,
    args: argparse.Namespace,
    prompt: str,
    api_key: str,
    endpoint: str,
    work: Path,
) -> list[tuple[float, float, str, dict[str, Any]]]:
    label = f"{args.source_id}_{start_s:08.2f}-{start_s + duration_s:08.2f}_d{depth}"
    clip = work / "clips" / f"{label}.mp4"
    actual = make_clip(source, clip, start_s, duration_s)
    print(f"[{label}] native video analysis: {actual:.2f}s", flush=True)
    analysis = analyze_clip(
        clip,
        actual,
        prompt,
        args.source_id,
        args.title or source.name,
        label,
        api_key,
        endpoint,
    )
    ratio, shots, seconds = coverage(analysis, actual)
    print(f"[{label}] coverage={ratio:.3f} shots={shots} seconds={seconds}", flush=True)
    if ratio >= MIN_ACCEPTABLE_COVERAGE:
        return [(start_s, actual, label, analysis)]
    if actual <= args.min_segment_seconds + 0.5:
        analysis["quality_notes"].append(
            f"Coverage is {ratio:.1%} at the minimum segment size; manual review required."
        )
        return [(start_s, actual, label, analysis)]
    half = actual / 2
    print(f"[{label}] insufficient coverage; retrying as two native video clips", flush=True)
    return analyze_interval(
        source, start_s, half, depth + 1, args, prompt, api_key, endpoint, work
    ) + analyze_interval(
        source, start_s + half, actual - half, depth + 1, args, prompt, api_key, endpoint, work
    )


def merge_parts(
    parts: list[tuple[float, float, str, dict[str, Any]]],
    total_duration: float,
    probe: dict[str, Any],
) -> dict[str, Any]:
    first_meta = parts[0][3].get("meta", {}) if parts else {}
    merged: dict[str, Any] = {
        "meta": {
            "duration_s": round(total_duration, 2),
            "resolution": probe["resolution"],
            "aspect_ratio": probe["aspect_ratio"],
            "fps": probe["fps"],
            "fps_confidence": 0.99 if probe["fps"] else None,
            "scene_overview": " | ".join(
                str(part.get("meta", {}).get("scene_overview") or "") for _, _, _, part in parts
            ),
            "dominant_palette": first_meta.get("dominant_palette"),
            "audio_presence": bool(first_meta.get("audio_presence", True)),
            "tolerances": first_meta.get("tolerances") or {},
        },
        "shots": [],
        "sec_timeline": [],
        "cut_points": [],
        "comparison_notes": {},
        "uncertainties": [],
        "quality_notes": [],
    }
    global_id = 0
    for start, _, label, part in parts:
        id_map: dict[str, str] = {}
        for shot in part.get("shots") or []:
            global_id += 1
            old_id = str(shot.get("shot_id") or "")
            new_id = f"S{global_id:04d}"
            id_map[old_id] = new_id
            copied = dict(shot)
            copied["shot_id"] = new_id
            copied["time_in_s"] = round(start + float(shot["time_in_s"]), 2)
            copied["time_out_s"] = round(start + float(shot["time_out_s"]), 2)
            copied["duration_s"] = round(copied["time_out_s"] - copied["time_in_s"], 2)
            merged["shots"].append(copied)
        for entry in part.get("sec_timeline") or []:
            old_id = str(entry.get("shot_id") or "")
            if old_id not in id_map:
                continue
            copied = dict(entry)
            copied["sec"] = int(round(start + float(entry["sec"])))
            copied["shot_id"] = id_map[old_id]
            merged["sec_timeline"].append(copied)
        merged["uncertainties"].extend(f"[{label}] {v}" for v in part.get("uncertainties") or [])
        merged["quality_notes"].extend(f"[{label}] {v}" for v in part.get("quality_notes") or [])

    merged["shots"].sort(key=lambda shot: shot["time_in_s"])
    for index, shot in enumerate(merged["shots"]):
        shot["time_in_s"] = 0.0 if index == 0 else merged["shots"][index - 1]["time_out_s"]
        next_start = (
            merged["shots"][index + 1]["time_in_s"]
            if index + 1 < len(merged["shots"])
            else total_duration
        )
        shot["time_out_s"] = round(next_start, 2)
        shot["duration_s"] = round(shot["time_out_s"] - shot["time_in_s"], 2)
    merged["cut_points"] = [shot["time_in_s"] for shot in merged["shots"]]
    timeline_by_sec = {int(entry["sec"]): entry for entry in merged["sec_timeline"]}
    merged["sec_timeline"] = [timeline_by_sec[sec] for sec in sorted(timeline_by_sec)]
    merged["quality_notes"].append(
        f"Merged {len(parts)} coverage-validated native video clips; no frame extraction used."
    )
    return merged


def main() -> None:
    args = parse_args()
    if not args.video.is_file():
        raise SystemExit(f"Video not found: {args.video}")
    if args.segment_seconds <= 0 or args.min_segment_seconds <= 0:
        raise SystemExit("Segment durations must be positive")
    require_program("ffprobe")
    require_program("ffmpeg")
    api_key, base_url, model = gemini_config()
    endpoint = endpoint_for(base_url, model)
    prompt = args.prompt.read_text(encoding="utf-8")
    probe = probe_video(args.video)

    output_parent = args.output.resolve().parent
    output_parent.mkdir(parents=True, exist_ok=True)
    if args.keep_parts:
        work_context = None
        work = output_parent / f".{args.output.stem}-parts"
        work.mkdir(parents=True, exist_ok=True)
    else:
        work_context = tempfile.TemporaryDirectory(prefix="fakeup-gemini-")
        work = Path(work_context.name)

    parts: list[tuple[float, float, str, dict[str, Any]]] = []
    start = 0.0
    total = float(probe["duration_s"])
    while start < total - 0.05:
        requested = min(args.segment_seconds, total - start)
        parts.extend(
            analyze_interval(
                args.video, start, requested, 0, args, prompt, api_key, endpoint, work
            )
        )
        start += requested

    merged = merge_parts(parts, total, probe)
    ratio, shots, seconds = coverage(merged, total)
    if ratio < MIN_ACCEPTABLE_COVERAGE and not args.allow_partial:
        raise SystemExit(
            f"Merged coverage {ratio:.1%} is below {MIN_ACCEPTABLE_COVERAGE:.0%}; "
            "rerun with smaller segments or use --allow-partial"
        )
    args.output.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Wrote {args.output}: coverage={ratio:.3f}, shots={shots}, seconds={seconds}",
        flush=True,
    )
    if work_context is not None:
        work_context.cleanup()


if __name__ == "__main__":
    main()
