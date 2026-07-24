#!/usr/bin/env python3
"""Evidence-only audit of likely AI/CG visuals using Gemini native MP4 input.

The result separates classified and unclassified time. It is not production-source
verification and it never extracts still frames as a substitute for video input.
"""
from __future__ import annotations

import argparse
import base64
import json
import tempfile
import time
import urllib.error
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple

from analyze_video_gemini import (endpoint_for, extract_response_text, gemini_config,
    make_clip, parse_json_text, post_json, probe_video, require_program)

ALLOWED = {"likely_generative", "likely_non_generative", "uncertain"}
APPENDIX = """
<visual_provenance_audit>
纯证据审计；不得输出创作建议、生成提示词或复刻指令。仅输出 JSON：
{"intervals":[{"time_in_s":0,"time_out_s":0,"visual_source":"likely_generative|likely_non_generative|uncertain","confidence":0,"observed_style":null,"evidence":""}],"uncertainties":[]}
intervals 以片段内相对时间连续覆盖全段。likely_generative 仅是可见画面的疑似 AI/合成判读，不是验证制作来源。压缩、影视/广告、动画、图表、调色或风格化本身都不足以判为 AI，应写 uncertain。observed_style 只做非身份化客观描述。
</visual_provenance_audit>
""".strip()


def args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path); p.add_argument("--output", type=Path, required=True)
    p.add_argument("--source-id", required=True); p.add_argument("--title", default=None)
    p.add_argument("--segment-seconds", type=float, default=120); p.add_argument("--min-segment-seconds", type=float, default=15)
    p.add_argument("--replace-source", action="store_true")
    p.add_argument("--prompt", type=Path, default=Path(__file__).resolve().parents[1] / "references/video-analysis-prompt.md")
    return p.parse_args()


def ask(clip: Path, duration: float, start: float, source_id: str, title: str, prompt: str, key: str, endpoint: str) -> Dict[str, Any]:
    task = f"对完整原生 MP4 做视觉来源审计，不得抽帧。来源 {source_id}/{title}；原片 {start:.2f}s–{start + duration:.2f}s；时间戳从片段 0 开始。只输出 JSON。"
    body = {"systemInstruction": {"parts": [{"text": prompt + "\n" + APPENDIX}]}, "contents": [{"role": "user", "parts": [
        {"inlineData": {"mimeType": "video/mp4", "data": base64.b64encode(clip.read_bytes()).decode("ascii")}}, {"text": task}]}],
        "generationConfig": {"temperature": 0, "maxOutputTokens": 8192, "responseMimeType": "application/json"}}
    for attempt in range(3):
        try:
            return parse_json_text(extract_response_text(post_json(endpoint, key, body)))
        except urllib.error.HTTPError as exc:
            if exc.code not in {429, 500, 502, 503, 504} or attempt == 2: raise
        time.sleep(8 * (attempt + 1))
    raise RuntimeError("Gemini request failed")


def normalize(raw: Dict[str, Any], start: float, duration: float) -> Tuple[List[Dict[str, Any]], List[str]]:
    parsed = []
    for item in raw.get("intervals") or []:
        if not isinstance(item, dict): continue
        try: left, right = float(item.get("time_in_s", 0)), float(item.get("time_out_s", 0))
        except (TypeError, ValueError): continue
        if right > duration + .5 and left >= start - .5: left, right = left - start, right - start
        parsed.append((left, right, item))
    out, cursor = [], 0.0
    for left, right, item in sorted(parsed, key=lambda pair: pair[0]):
        left, right = min(duration, max(cursor, max(0, left))), min(duration, max(0, right))
        if left > cursor + .01: out.append({"time_in_s": round(start + cursor, 2), "time_out_s": round(start + left, 2), "visual_source": "unclassified", "confidence": 0, "observed_style": None, "evidence": "Native response did not cover this interval."})
        if right > left + .001:
            label = item.get("visual_source") if item.get("visual_source") in ALLOWED else "uncertain"
            out.append({"time_in_s": round(start + left, 2), "time_out_s": round(start + right, 2), "visual_source": label, "confidence": item.get("confidence"), "observed_style": item.get("observed_style"), "evidence": str(item.get("evidence") or "")})
        cursor = max(cursor, right)
    if cursor < duration - .01: out.append({"time_in_s": round(start + cursor, 2), "time_out_s": round(start + duration, 2), "visual_source": "unclassified", "confidence": 0, "observed_style": None, "evidence": "Native response ended before the source chunk ended."})
    return out, [str(x) for x in raw.get("uncertainties") or []]


def audit(source: Path, start: float, duration: float, depth: int, ns: argparse.Namespace, prompt: str, key: str, endpoint: str, work: Path) -> Tuple[List[Dict[str, Any]], List[str], int]:
    clip = work / f"{ns.source_id}_{start:08.2f}_{start + duration:08.2f}_{depth}.mp4"
    actual = make_clip(source, clip, start, duration)
    rows, notes = normalize(ask(clip, actual, start, ns.source_id, ns.title or source.name, prompt, key, endpoint), start, actual)
    covered = sum(float(x["time_out_s"]) - float(x["time_in_s"]) for x in rows if x["visual_source"] != "unclassified") / actual
    if covered >= .92 or actual <= ns.min_segment_seconds + .5: return rows, notes, 1
    half = actual / 2
    a = audit(source, start, half, depth + 1, ns, prompt, key, endpoint, work)
    b = audit(source, start + half, actual - half, depth + 1, ns, prompt, key, endpoint, work)
    return a[0] + b[0], a[1] + b[1], a[2] + b[2]


def main() -> None:
    ns = args()
    if not ns.video.is_file(): raise SystemExit(f"Video not found: {ns.video}")
    if ns.segment_seconds <= 0 or ns.min_segment_seconds <= 0: raise SystemExit("Segment durations must be positive")
    require_program("ffprobe"); require_program("ffmpeg")
    key, base, model = gemini_config(); endpoint, prompt = endpoint_for(base, model), ns.prompt.read_text(encoding="utf-8")
    total = float(probe_video(ns.video)["duration_s"]); rows: List[Dict[str, Any]] = []; notes: List[str] = []; count = 0
    with tempfile.TemporaryDirectory(prefix="fakeup-ai-audit-") as tmp:
        start = 0.0
        while start < total - .05:
            duration = min(ns.segment_seconds, total - start)
            got, caveats, n = audit(ns.video, start, duration, 0, ns, prompt, key, endpoint, Path(tmp))
            rows += got; notes += caveats; count += n; start += duration
    totals: Counter = Counter(); styles: Counter = Counter()
    for row in rows:
        seconds = float(row["time_out_s"]) - float(row["time_in_s"]); totals[row["visual_source"]] += seconds
        if row["visual_source"] == "likely_generative" and row.get("observed_style"): styles[str(row["observed_style"])] += seconds
    classified = sum(totals[x] for x in ALLOWED)
    record = {"source_id": ns.source_id, "source_duration_s": round(total, 2), "method": "Gemini native MP4 input; contiguous adaptive segments; evidence-only visual provenance appendix.", "coverage": {"requested_segment_seconds": ns.segment_seconds, "minimum_segment_seconds": ns.min_segment_seconds, "returned_segment_count": count, "classified_s": round(classified, 2), "unclassified_s": round(totals["unclassified"], 2), "classified_pct": round(classified / total, 4)}, "classification": {"likely_generative_s": round(totals["likely_generative"], 2), "likely_non_generative_s": round(totals["likely_non_generative"], 2), "uncertain_s": round(totals["uncertain"], 2), "likely_generative_min_share_of_full_video": round(totals["likely_generative"] / total, 4), "likely_generative_share_of_classified_time": round(totals["likely_generative"] / classified, 4) if classified else None}, "dominant_style_clusters_by_observed_seconds": [{"style": x, "seconds": round(y, 2)} for x, y in styles.most_common(20)], "intervals": rows, "uncertainties": ["Visual provenance is a likelihood judgement, not verified source metadata.", "Unclassified time remains in the full-video denominator and is excluded from classified-time shares."] + notes}
    output = ns.output.resolve(); output.parent.mkdir(parents=True, exist_ok=True)
    existing = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
    if not ns.replace_source and any(x.get("source_id") == ns.source_id for x in existing.get("videos", [])): raise SystemExit(f"{ns.source_id} already exists; use --replace-source")
    videos = [x for x in existing.get("videos", []) if x.get("source_id") != ns.source_id] + [record]
    output.write_text(json.dumps({"audit_meta": {"scope": "Evidence-only visual provenance audit; no generated footage or source assets are reused.", "classification_boundary": "Likelihood from visible native-video evidence, not verified production metadata."}, "videos": videos}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {output}: {ns.source_id}, {classified / total:.1%} classified")


if __name__ == "__main__": main()
