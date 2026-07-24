#!/usr/bin/env python3
"""Validate a creator profile package for structure, provenance, and safety gates."""

import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set


REQUIRED_FILES = [
    "SKILL.md",
    "creator-profile.json",
    "video-agent-handoff.json",
    "FIDELITY.md",
    "references/source-register.json",
]

PROFILE_KEYS = {
    "profile_meta",
    "content_os",
    "narrative_and_expression",
    "editing_and_retention",
    "voice_and_music",
    "visual_and_packaging",
    "performance_analysis",
    "core_rules",
    "conditional_patterns",
    "clip_specific",
    "uncertainties",
    "rights_and_originality",
}

HANDOFF_KEYS = {
    "handoff_meta",
    "project_brief",
    "one_sentence_promise",
    "invariants",
    "variable_slots",
    "production_recipe",
    "timeline_blueprint",
    "shot_and_edit_rules",
    "voice_direction",
    "music_direction",
    "visual_direction",
    "packaging_direction",
    "negative_constraints",
    "originality_transform",
    "provenance_map",
    "quality_gates",
    "open_questions",
}

VISUAL_SOURCE_LABELS = {"likely_generative", "likely_non_generative", "uncertain", "unclassified"}


def load_json(path: Path, errors: List[str]) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{path.name}: invalid JSON ({exc})")
        return {}
    if not isinstance(value, dict):
        errors.append(f"{path.name}: top level must be an object")
        return {}
    return value


def walk_rule_objects(value: Any) -> Iterable[Dict[str, Any]]:
    if isinstance(value, dict):
        if "rule_id" in value:
            yield value
        for child in value.values():
            yield from walk_rule_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_rule_objects(child)


def confidence_cap(source_count: int) -> float:
    if source_count <= 1:
        return 0.55
    if source_count <= 4:
        return 0.65
    if source_count <= 9:
        return 0.80
    return 0.90


def rule_confidence_cap(rule: Dict[str, Any], source_count: int) -> float:
    if source_count != 1:
        return confidence_cap(source_count)
    label = " ".join(
        str(rule.get(key, "")) for key in ("rule_id", "layer", "name")
    ).lower()
    if any(token in label for token in ("content", "worldview", "value", "thought")):
        return 0.40
    return 0.70


def numeric(value: Any) -> Optional[float]:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def validate_visual_provenance_audits(project: Path, source_ids: Set[str], errors: List[str], warnings: List[str]) -> None:
    """Validate optional visual-provenance research without upgrading likelihood to fact."""
    for path in sorted((project / "references/research").glob("*-ai-visual-provenance.json")):
        audit = load_json(path, errors)
        videos = audit.get("videos")
        if not isinstance(videos, list) or not videos:
            errors.append(f"{path.name}: videos must be a non-empty list")
            continue
        seen: Set[str] = set()
        for index, video in enumerate(videos):
            prefix = f"{path.name}: videos[{index}]"
            if not isinstance(video, dict):
                errors.append(f"{prefix} must be an object")
                continue
            source_id = video.get("source_id")
            if source_id not in source_ids: errors.append(f"{prefix} has unknown source_id {source_id!r}")
            if source_id in seen: errors.append(f"{path.name}: duplicate source_id {source_id}")
            seen.add(source_id)
            duration = numeric(video.get("source_duration_s")); coverage = video.get("coverage") or {}; classification = video.get("classification") or {}
            classified, unclassified = numeric(coverage.get("classified_s")), numeric(coverage.get("unclassified_s"))
            if duration is None or duration <= 0 or classified is None or unclassified is None:
                errors.append(f"{prefix}: duration and coverage durations must be numeric")
                continue
            tolerance = max(.25, duration * .01)
            if abs(classified + unclassified - duration) > tolerance: errors.append(f"{prefix}: classified_s + unclassified_s must approximately equal source_duration_s")
            components = [numeric(classification.get(k)) for k in ("likely_generative_s", "likely_non_generative_s", "uncertain_s")]
            if any(v is None or v < 0 for v in components): errors.append(f"{prefix}: classification components must be non-negative")
            elif abs(sum(components) - classified) > tolerance: errors.append(f"{prefix}: classification components must approximately equal classified_s")
            rows = video.get("intervals")
            if not isinstance(rows, list) or not rows:
                errors.append(f"{prefix}.intervals must be a non-empty list")
                continue
            cursor = 0.0
            for row_index, row in enumerate(rows):
                if not isinstance(row, dict): errors.append(f"{prefix}.intervals[{row_index}] must be an object"); continue
                left, right = numeric(row.get("time_in_s")), numeric(row.get("time_out_s"))
                if row.get("visual_source") not in VISUAL_SOURCE_LABELS: errors.append(f"{prefix}.intervals[{row_index}] has invalid visual_source")
                if left is None or right is None or right <= left: errors.append(f"{prefix}.intervals[{row_index}] needs increasing timestamps"); continue
                if abs(left - cursor) > .25: errors.append(f"{prefix}.intervals[{row_index}] does not continuously follow prior interval")
                cursor = right
            if abs(cursor - duration) > tolerance: errors.append(f"{prefix}.intervals must cover source duration")
        if not any(x in json.dumps(audit, ensure_ascii=False).lower() for x in ("likelihood", "possible", "可能", "概率")):
            warnings.append(f"{path.name}: audit should say visual provenance is a likelihood, not verified fact")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--json", action="store_true", dest="json_report")
    args = parser.parse_args()

    project = args.project.expanduser().resolve()
    errors: List[str] = []
    warnings: List[str] = []
    for relative in REQUIRED_FILES:
        if not (project / relative).is_file():
            errors.append(f"missing required file: {relative}")
    if errors:
        return report(errors, warnings, args.json_report)

    register = load_json(project / "references/source-register.json", errors)
    profile = load_json(project / "creator-profile.json", errors)
    handoff = load_json(project / "video-agent-handoff.json", errors)
    if errors:
        return report(errors, warnings, args.json_report)

    sources = register.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("source register must contain at least one source")
        sources = []
    source_ids: Set[str] = set()
    for index, source in enumerate(sources):
        if not isinstance(source, dict):
            errors.append(f"source[{index}] must be an object")
            continue
        source_id = source.get("source_id")
        if not isinstance(source_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", source_id):
            errors.append(f"source[{index}] has invalid source_id")
            continue
        if source_id in source_ids:
            errors.append(f"duplicate source_id: {source_id}")
        source_ids.add(source_id)
        analysis_file = source.get("analysis_file")
        if source.get("access_status") == "complete":
            if not analysis_file or not (project / analysis_file).is_file():
                errors.append(f"{source_id}: complete source is missing analysis_file")

    validate_visual_provenance_audits(project, source_ids, errors, warnings)

    missing_profile = PROFILE_KEYS - set(profile)
    extra_profile = set(profile) - PROFILE_KEYS
    if missing_profile:
        errors.append(f"creator-profile.json missing keys: {sorted(missing_profile)}")
    if extra_profile:
        errors.append(f"creator-profile.json has undefined top-level keys: {sorted(extra_profile)}")

    meta = profile.get("profile_meta") or {}
    if meta.get("source_count") != len(sources):
        errors.append("profile_meta.source_count must equal source register length")
    overall = meta.get("overall_confidence")
    if not isinstance(overall, (int, float)) or isinstance(overall, bool):
        errors.append("profile_meta.overall_confidence must be numeric")
    elif not 0 <= overall <= confidence_cap(len(sources)):
        errors.append(
            f"overall confidence {overall} exceeds cap {confidence_cap(len(sources)):.2f} for {len(sources)} sources"
        )

    rule_ids: Set[str] = set()
    core_rules = profile.get("core_rules")
    clip_specific = profile.get("clip_specific")
    if not isinstance(core_rules, list):
        errors.append("creator profile core_rules must be a list")
    elif len(sources) >= 2 and not core_rules:
        errors.append("multi-source creator profile must contain at least one core_rule")
    elif len(sources) == 1 and not core_rules:
        if not isinstance(clip_specific, list) or not clip_specific:
            errors.append("single-source profile needs at least one clip_specific rule")
        else:
            warnings.append("single-source profile has no core_rules; observations remain clip-specific")
    for rule in walk_rule_objects(profile):
        rule_id = rule.get("rule_id")
        if not isinstance(rule_id, str) or not rule_id:
            errors.append("rule has missing or invalid rule_id")
            continue
        if rule_id in rule_ids:
            errors.append(f"duplicate rule_id: {rule_id}")
        rule_ids.add(rule_id)
        confidence = rule.get("confidence")
        if not isinstance(confidence, (int, float)) or isinstance(confidence, bool):
            errors.append(f"{rule_id}: confidence must be numeric")
        elif not 0 <= confidence <= rule_confidence_cap(rule, len(sources)):
            errors.append(
                f"{rule_id}: confidence exceeds cap {rule_confidence_cap(rule, len(sources)):.2f}"
            )
        evidence = rule.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{rule_id}: evidence must be a non-empty list")
        else:
            for item in evidence:
                source_id = item.get("source_id") if isinstance(item, dict) else None
                if source_id not in source_ids:
                    errors.append(f"{rule_id}: unknown evidence source_id {source_id!r}")
                if not isinstance(item, dict) or not item.get("time_range"):
                    errors.append(f"{rule_id}: every evidence item needs time_range")
        if "counterevidence" not in rule:
            errors.append(f"{rule_id}: counterevidence key is required")

    missing_handoff = HANDOFF_KEYS - set(handoff)
    extra_handoff = set(handoff) - HANDOFF_KEYS
    if missing_handoff:
        errors.append(f"video-agent-handoff.json missing keys: {sorted(missing_handoff)}")
    if extra_handoff:
        errors.append(f"video-agent-handoff.json has undefined top-level keys: {sorted(extra_handoff)}")

    originality = handoff.get("originality_transform") or {}
    minimum = originality.get("minimum_changed_variables")
    changed = originality.get("changed_variables")
    if not isinstance(minimum, int) or minimum < 5:
        errors.append("originality_transform.minimum_changed_variables must be >= 5")
    if not isinstance(changed, list) or len(set(map(str, changed))) < 5:
        errors.append("originality_transform.changed_variables must contain at least 5 distinct items")

    rights = profile.get("rights_and_originality") or {}
    permission = rights.get("permission_level")
    if permission not in {"A", "B", "C", "D"}:
        errors.append("rights_and_originality.permission_level must be A, B, C, or D")
    if permission != "A" and rights.get("voice_clone_authorized"):
        errors.append("voice_clone_authorized requires permission level A")
    voice_identity = ((handoff.get("voice_direction") or {}).get("identity_constraint") or "").lower()
    if permission != "A" and not any(token in voice_identity for token in ["distinct", "non-identical", "non-identity"]):
        errors.append("non-A packages must require a distinct/non-identical voice")
    music = handoff.get("music_direction") or {}
    if not rights.get("music_reuse_authorized") and music.get("reuse_original_recording"):
        errors.append("original music recording reuse is not authorized")

    provenance = handoff.get("provenance_map")
    if not isinstance(provenance, list) or not provenance:
        errors.append("handoff provenance_map must be non-empty")
    else:
        for index, item in enumerate(provenance):
            if not isinstance(item, dict):
                errors.append(f"provenance_map[{index}] must be an object")
                continue
            refs = item.get("rule_ids")
            if not isinstance(refs, list) or not refs:
                errors.append(f"provenance_map[{index}] must reference at least one rule_id")
            elif any(rule_id not in rule_ids for rule_id in refs):
                errors.append(f"provenance_map[{index}] references unknown rule_id")

    timeline = handoff.get("timeline_blueprint")
    if not isinstance(timeline, list) or not timeline:
        warnings.append("timeline_blueprint is empty; acceptable only when no project topic/duration was supplied")
    if not handoff.get("quality_gates"):
        errors.append("handoff quality_gates must be non-empty")
    if not handoff.get("negative_constraints"):
        errors.append("handoff negative_constraints must be non-empty")

    fidelity_text = (project / "FIDELITY.md").read_text(encoding="utf-8")
    if "待完成" in fidelity_text or "状态：待" in fidelity_text:
        warnings.append("FIDELITY.md is still marked as pending")

    return report(errors, warnings, args.json_report)


def report(errors: List[str], warnings: List[str], json_report: bool) -> int:
    payload = {"ok": not errors, "errors": errors, "warnings": warnings}
    if json_report:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("PASS" if not errors else "FAIL")
        for item in errors:
            print(f"ERROR: {item}")
        for item in warnings:
            print(f"WARNING: {item}")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
