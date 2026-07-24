#!/usr/bin/env python3
"""Initialize a self-contained creator video profile project."""

import argparse
import hashlib
import json
import re
from datetime import date
from pathlib import Path


RESEARCH_FILES = [
    "01-content-os.md",
    "02-narrative-expression.md",
    "03-editing-retention.md",
    "04-voice-music.md",
    "05-visual-packaging.md",
    "06-performance-counterevidence.md",
    "07-expression-quality.md",
]


def slugify(value: str) -> str:
    ascii_slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if ascii_slug:
        return ascii_slug[:48].strip("-")
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()[:8]
    return f"creator-{digest}"


def dump_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def source_register(creator: str) -> dict:
    return {
        "creator": {
            "label": creator,
            "platform": "other",
            "homepage_url": None,
            "identity_confidence": 0.0,
        },
        "sample_design": {
            "mode": "single_video",
            "tier": "quick",
            "selection_date": date.today().isoformat(),
            "selection_notes": "",
            "known_biases": [],
        },
        "sources": [],
    }


def creator_profile(creator: str) -> dict:
    return {
        "profile_meta": {
            "creator_label": creator,
            "platforms": [],
            "analysis_date": date.today().isoformat(),
            "source_count": 0,
            "fully_analyzed_source_count": 0,
            "sample_window": {"from": None, "to": None},
            "tier": "quick",
            "overall_confidence": 0.0,
            "method_version": "distill-video-creator/1.0",
        },
        "content_os": {
            "audience": {"primary": None, "secondary": None, "viewer_problem": None},
            "channel_promise": None,
            "worldview_models": [],
            "topic_selection_heuristics": [],
            "decision_rules": [],
            "values": [],
            "anti_patterns": [],
            "internal_tensions": [],
            "honest_boundaries": [],
        },
        "narrative_and_expression": {
            "hook_system": [],
            "story_structures": [],
            "argument_patterns": [],
            "evidence_preferences": [],
            "language_fingerprint": {},
            "humor_and_emotion": {},
            "cta_and_endings": [],
        },
        "editing_and_retention": {
            "pacing_profile": {},
            "cut_logic": [],
            "material_mix": {},
            "caption_system": {},
            "motion_graphics_system": {},
            "pattern_interrupts": [],
            "audio_editing": [],
            "retention_hypotheses": [],
        },
        "voice_and_music": {
            "voice_performance": {},
            "recording_and_mix": {},
            "music_system": {},
            "sound_effect_vocabulary": [],
            "silence_usage": [],
        },
        "visual_and_packaging": {
            "camera_and_composition": {},
            "lighting": {},
            "color_system": {},
            "settings_props_wardrobe": {},
            "graphics_and_typography": {},
            "title_system": [],
            "thumbnail_system": [],
            "multiplatform_adaptation": [],
        },
        "performance_analysis": {
            "stable_channel_dna": [],
            "breakout_amplifiers": [],
            "baseline_patterns": [],
            "negative_controls": [],
            "format_conditions": [],
            "time_evolution": [],
        },
        "core_rules": [],
        "conditional_patterns": [],
        "clip_specific": [],
        "uncertainties": [],
        "rights_and_originality": {
            "permission_level": "D",
            "voice_clone_authorized": False,
            "likeness_use_authorized": False,
            "music_reuse_authorized": False,
            "disclosure_required": True,
            "originality_transform_minimum": 5,
            "notes": [],
        },
    }


def handoff() -> dict:
    return {
        "handoff_meta": {
            "creator_profile_ref": "creator-profile.json",
            "generated_at": date.today().isoformat(),
            "target_agent": "generic-video-agent",
            "profile_confidence": 0.0,
        },
        "project_brief": {
            "topic": None,
            "audience": None,
            "platform": None,
            "duration_s": None,
            "aspect_ratio": None,
            "goal": None,
            "language": None,
            "available_assets": [],
            "constraints": [],
        },
        "one_sentence_promise": None,
        "invariants": {
            "content": [],
            "narrative": [],
            "editing": [],
            "voice": [],
            "music": [],
            "visual": [],
            "packaging": [],
        },
        "variable_slots": [
            {
                "slot": "topic",
                "required": True,
                "value": None,
                "originality_requirement": "必须是新主题",
            }
        ],
        "production_recipe": {
            "content_pipeline": [],
            "duration_normalized_structure": [],
            "information_curve": [],
            "emotion_curve": [],
            "retention_events": [],
        },
        "timeline_blueprint": [],
        "shot_and_edit_rules": [],
        "voice_direction": {
            "identity_constraint": "use a distinct, non-identical voice unless authorized",
            "performance": {},
            "recording": {},
            "mix": {},
        },
        "music_direction": {
            "reuse_original_recording": False,
            "licensed_search_terms": [],
            "bpm_range": None,
            "energy_curve": [],
            "cue_points": [],
            "ducking": None,
        },
        "visual_direction": {},
        "packaging_direction": {
            "title_formulas": [],
            "thumbnail_formula": None,
            "promise_match_check": None,
        },
        "negative_constraints": [],
        "originality_transform": {
            "minimum_changed_variables": 5,
            "changed_variables": [],
            "forbidden_reuse": [],
        },
        "provenance_map": [],
        "quality_gates": [],
        "open_questions": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("creator_name")
    parser.add_argument("--output", type=Path, default=Path.cwd())
    parser.add_argument("--slug", help="ASCII skill slug; generated when omitted")
    args = parser.parse_args()

    slug = slugify(args.slug or args.creator_name)
    project = args.output.expanduser().resolve() / f"{slug}-video-profile"
    if project.exists():
        raise SystemExit(f"Refusing to overwrite existing project: {project}")

    for relative in [
        "references/research",
        "references/videos",
        "references/sources/videos",
        "references/sources/transcripts",
        "references/sources/images",
    ]:
        (project / relative).mkdir(parents=True, exist_ok=True)

    dump_json(project / "references/source-register.json", source_register(args.creator_name))
    dump_json(project / "creator-profile.json", creator_profile(args.creator_name))
    dump_json(project / "video-agent-handoff.json", handoff())

    for filename in RESEARCH_FILES:
        title = filename.removesuffix(".md").split("-", 1)[-1].replace("-", " ").title()
        (project / "references/research" / filename).write_text(
            f"# {title}\n\n状态：待调研\n\n", encoding="utf-8"
        )

    (project / "SKILL.md").write_text(
        "---\n"
        f"name: {slug}-video-profile\n"
        "description: |\n"
        f"  {args.creator_name}的视频创作操作系统。完成调研后按 distill-video-creator 的模板填充。\n"
        "---\n\n"
        f"# {args.creator_name}视频创作操作系统\n\n状态：待蒸馏。\n",
        encoding="utf-8",
    )
    (project / "FIDELITY.md").write_text(
        "# 保真度评分卡\n\n状态：待完成调研与验证。\n", encoding="utf-8"
    )

    print(project)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
