# 输出数据契约

## 目录

1. 通用规则
2. `source-register.json`
3. 单视频证据文件
4. `creator-profile.json`
5. `video-agent-handoff.json`
6. 可选 `research/*-ai-visual-provenance.json`

## 1. 通用规则

- JSON 必须可解析，不写注释，不增加未定义的顶层键。
- 时间统一用秒，镜头边界精确到 0.01s；证据不足时精确到 0.1s。
- 未知值用 `null`，不以空字符串代替；空列表用 `[]`。
- 所有推断型规则包含 `confidence`、`evidence`、`counterevidence`。
- `confidence` 范围为 0–0.90，不得为 1。
- URL 不可访问时保留原 URL，并写 `access_status` 与失败原因。
- 所有 `source_id` 在 `source-register.json` 唯一，并能关联到单视频证据文件。

## 2. `source-register.json`

```json
{
  "creator": {
    "label": "用于项目识别的公开名称",
    "platform": "youtube|bilibili|douyin|xiaohongshu|instagram|tiktok|other",
    "homepage_url": null,
    "identity_confidence": 0.0
  },
  "sample_design": {
    "mode": "single_video|multi_video|homepage|local_only",
    "tier": "quick|standard|deep",
    "selection_date": "YYYY-MM-DD",
    "selection_notes": "",
    "known_biases": []
  },
  "sources": [
    {
      "source_id": "V01",
      "url_or_path": "",
      "title": "",
      "published_at": null,
      "duration_s": null,
      "public_metrics": {
        "views": null,
        "likes": null,
        "comments": null,
        "captured_at": null,
        "metric_confidence": null
      },
      "sample_role": "breakout|recent|baseline|negative_control|format_outlier|user_supplied",
      "relative_view_index": null,
      "format_label": null,
      "access_status": "complete|partial|metadata_only|failed",
      "rights_note": "",
      "analysis_file": "references/videos/V01.json"
    }
  ]
}
```

## 3. 单视频证据文件

每条核心样本写为 `references/videos/<source_id>.json`：

```json
{
  "source_id": "V01",
  "meta": {
    "duration_s": 0.0,
    "resolution": null,
    "aspect_ratio": null,
    "fps": null,
    "fps_confidence": null,
    "audio_presence": true,
    "language": null,
    "scene_overview": "",
    "dominant_palette": [],
    "observation_quality": "full_media|stream_view|screenshots_and_subtitles|metadata_only"
  },
  "content_map": {
    "one_sentence_promise": null,
    "target_viewer_problem": null,
    "central_claims": [],
    "evidence_types": [],
    "story_structure": [],
    "emotional_arc": [],
    "cta": null
  },
  "shots": [
    {
      "shot_id": "S001",
      "time_in_s": 0.0,
      "time_out_s": 0.0,
      "duration_s": 0.0,
      "transition_in": "cut|fade|dissolve|whip|flash|match|other",
      "transition_out": "cut|fade|dissolve|whip|flash|match|other",
      "camera": {
        "shot_size": null,
        "angle": null,
        "movement": null,
        "speed_style": null,
        "lens_estimate": null,
        "depth_of_field": null
      },
      "composition": {
        "framing": null,
        "subject_count": null,
        "subject_positions": [],
        "safe_area_notes": null
      },
      "lighting": {
        "key_direction": null,
        "quality": null,
        "contrast": null,
        "practicals": null,
        "color_temperature": null
      },
      "color": {
        "palette": [],
        "contrast_level": null,
        "saturation_level": null,
        "grade_observation": null
      },
      "subjects": "",
      "actions": "",
      "environment": "",
      "props": "",
      "text_on_screen": {
        "verbatim": null,
        "style": null,
        "position": null,
        "animation": null
      },
      "effects": [],
      "audio": {
        "dialogue_or_voiceover": null,
        "music": null,
        "sfx": [],
        "silence": false,
        "transition_relation": null
      },
      "content_function": "hook|promise|context|proof|escalation|pattern_interrupt|payoff|cta|loop|other",
      "retention_hypothesis": null,
      "objective_observation": "",
      "inference": null,
      "confidence": 0.0
    }
  ],
  "sec_timeline": [
    {
      "sec": 0,
      "shot_id": "S001",
      "visual_summary": "",
      "spoken_summary": null,
      "music_and_sfx": null,
      "content_function": null
    }
  ],
  "transcript_units": [
    {
      "time_in_s": 0.0,
      "time_out_s": 0.0,
      "speaker": null,
      "text": "",
      "claim_type": "claim|premise|evidence|heuristic|value|counterposition|uncertainty|other",
      "rhetorical_moves": []
    }
  ],
  "metrics": {
    "shot_duration_s": {"count": null, "median": null, "p25": null, "p75": null, "p90": null},
    "cuts_per_minute": null,
    "material_time_share": {"a_roll": null, "b_roll": null, "screen_recording": null, "animation": null, "still": null},
    "caption_coverage_pct": null,
    "caption_chars_per_s": null,
    "speech_rate": {"value": null, "unit": null},
    "pause_profile": null,
    "music_bpm": null,
    "integrated_lufs": null,
    "sfx_per_minute": null,
    "pattern_interrupt_interval_s": {"median": null, "range": null}
  },
  "cut_points": [],
  "uncertainties": [],
  "quality_notes": []
}
```

一致性要求：`shot.duration_s = time_out_s - time_in_s`；shots 连续覆盖全片；`cut_points` 与 shot 入点一致；`sec_timeline` 无缺口。

## 4. `creator-profile.json`

这是证据层的跨样本画像，不包含某个新项目的具体创作内容。

```json
{
  "profile_meta": {
    "creator_label": "",
    "platforms": [],
    "analysis_date": "YYYY-MM-DD",
    "source_count": 0,
    "fully_analyzed_source_count": 0,
    "sample_window": {"from": null, "to": null},
    "tier": "quick|standard|deep",
    "overall_confidence": 0.0,
    "method_version": "distill-video-creator/1.0"
  },
  "content_os": {
    "audience": {"primary": null, "secondary": null, "viewer_problem": null},
    "channel_promise": null,
    "worldview_models": [],
    "topic_selection_heuristics": [],
    "decision_rules": [],
    "values": [],
    "anti_patterns": [],
    "internal_tensions": [],
    "honest_boundaries": []
  },
  "narrative_and_expression": {
    "hook_system": [],
    "story_structures": [],
    "argument_patterns": [],
    "evidence_preferences": [],
    "language_fingerprint": {},
    "humor_and_emotion": {},
    "cta_and_endings": []
  },
  "editing_and_retention": {
    "pacing_profile": {},
    "cut_logic": [],
    "material_mix": {},
    "caption_system": {},
    "motion_graphics_system": {},
    "pattern_interrupts": [],
    "audio_editing": [],
    "retention_hypotheses": []
  },
  "voice_and_music": {
    "voice_performance": {},
    "recording_and_mix": {},
    "music_system": {},
    "sound_effect_vocabulary": [],
    "silence_usage": []
  },
  "visual_and_packaging": {
    "camera_and_composition": {},
    "lighting": {},
    "color_system": {},
    "settings_props_wardrobe": {},
    "graphics_and_typography": {},
    "title_system": [],
    "thumbnail_system": [],
    "multiplatform_adaptation": []
  },
  "performance_analysis": {
    "stable_channel_dna": [],
    "breakout_amplifiers": [],
    "baseline_patterns": [],
    "negative_controls": [],
    "format_conditions": [],
    "time_evolution": []
  },
  "core_rules": [],
  "conditional_patterns": [],
  "clip_specific": [],
  "uncertainties": [],
  "rights_and_originality": {
    "permission_level": "A|B|C|D",
    "voice_clone_authorized": false,
    "likeness_use_authorized": false,
    "music_reuse_authorized": false,
    "disclosure_required": true,
    "originality_transform_minimum": 5,
    "notes": []
  }
}
```

`worldview_models`、`topic_selection_heuristics`、`core_rules`、`conditional_patterns` 等规则数组统一使用：

```json
{
  "rule_id": "CONTENT-001",
  "name": "",
  "instruction_or_model": "",
  "condition": null,
  "evidence": [{"source_id": "V01", "time_range": "00:00.00-00:15.20", "note": ""}],
  "counterevidence": [],
  "confidence": 0.0,
  "failure_condition": null,
  "originality_note": ""
}
```

## 5. `video-agent-handoff.json`

这是迁移层。它可以填入具体新选题，也可以保留变量槽。

```json
{
  "handoff_meta": {
    "creator_profile_ref": "creator-profile.json",
    "generated_at": "YYYY-MM-DD",
    "target_agent": "generic-video-agent",
    "profile_confidence": 0.0
  },
  "project_brief": {
    "topic": null,
    "audience": null,
    "platform": null,
    "duration_s": null,
    "aspect_ratio": null,
    "goal": null,
    "language": null,
    "available_assets": [],
    "constraints": []
  },
  "one_sentence_promise": null,
  "invariants": {
    "content": [],
    "narrative": [],
    "editing": [],
    "voice": [],
    "music": [],
    "visual": [],
    "packaging": []
  },
  "variable_slots": [
    {"slot": "topic", "required": true, "value": null, "originality_requirement": "必须是新主题"}
  ],
  "production_recipe": {
    "content_pipeline": [],
    "duration_normalized_structure": [],
    "information_curve": [],
    "emotion_curve": [],
    "retention_events": []
  },
  "timeline_blueprint": [
    {
      "segment_id": "SEG01",
      "time_or_pct": "0%-5%",
      "purpose": "hook",
      "spoken_content": null,
      "visual_content": null,
      "camera_and_edit": null,
      "voice_direction": null,
      "music_and_sfx": null,
      "on_screen_text": null,
      "payoff_or_open_loop": null,
      "source_rule_ids": []
    }
  ],
  "shot_and_edit_rules": [],
  "voice_direction": {
    "identity_constraint": "use a distinct, non-identical voice unless authorized",
    "performance": {},
    "recording": {},
    "mix": {}
  },
  "music_direction": {
    "reuse_original_recording": false,
    "licensed_search_terms": [],
    "bpm_range": null,
    "energy_curve": [],
    "cue_points": [],
    "ducking": null
  },
  "visual_direction": {},
  "packaging_direction": {"title_formulas": [], "thumbnail_formula": null, "promise_match_check": null},
  "negative_constraints": [],
  "originality_transform": {
    "minimum_changed_variables": 5,
    "changed_variables": [],
    "forbidden_reuse": []
  },
  "provenance_map": [
    {"handoff_item": "", "rule_ids": [], "evidence": []}
  ],
  "quality_gates": [],
  "open_questions": []
}
```

### 时间蓝图规则

- 时长未知时使用百分比，不伪造秒数。
- 时长确定后把百分比换算为秒，并保证段落无缺口、无重叠。
- 每个 segment 至少关联一个 `source_rule_id`；纯项目事实可例外，但需写明来源为用户 brief。
- `spoken_content` 可以是内容意图或新写草案，不得长段改写原视频台词。
- `voice_direction` 默认非身份化；只有权限级别 A 且范围明确时才允许精确身份规格。

### 交接指令对象

`invariants` 各层、`production_recipe` 各数组、`shot_and_edit_rules`、`negative_constraints` 和 `quality_gates` 不要只写孤立的 rule id 或形容词。统一使用可执行对象：

```json
{
  "handoff_id": "H-EDIT-001",
  "instruction": "解释段每 6–12 秒安排一次由语义触发的视觉重参与",
  "condition": "解释段；情绪回报段除外",
  "parameters": {
    "interval_s": {"min": 6, "max": 12},
    "preferred_types": ["b-roll", "punch-in", "on-screen-proof"]
  },
  "source_rule_ids": ["EDIT-003"],
  "priority": "must|should|optional",
  "validation": "成片时间线中任意解释段不得连续 12 秒无信息或视觉变化"
}
```

`negative_constraints` 的 `instruction` 写禁止事项；`quality_gates` 的 `validation` 写可判定的通过条件。允许 `parameters` 为 `{}`，不允许把未知参数编造成精确数字。

当 `project_brief.topic` 为 `null` 时，`originality_transform.changed_variables` 表示未来实例化项目时必须改变的变量；当 topic 已填充时，它表示本项目已经落实改变的变量。两种情况均至少列 5 项。

## 6. 可选 `research/*-ai-visual-provenance.json`

仅当用户明确要求分析 AI/合成画面风格、时段或占比时创建。它是独立研究底稿，**不向单视频证据 JSON 添加新字段**。

```json
{
  "audit_meta": {
    "scope": "Evidence-only visual provenance audit",
    "classification_boundary": "Likelihood from visible native-video evidence, not verified production metadata"
  },
  "videos": [
    {
      "source_id": "V01",
      "source_duration_s": 0.0,
      "method": "Gemini native MP4 input; contiguous adaptive segments",
      "coverage": {"requested_segment_seconds": 120.0, "minimum_segment_seconds": 15.0, "returned_segment_count": 0, "classified_s": 0.0, "unclassified_s": 0.0, "classified_pct": 0.0},
      "classification": {"likely_generative_s": 0.0, "likely_non_generative_s": 0.0, "uncertain_s": 0.0, "likely_generative_min_share_of_full_video": 0.0, "likely_generative_share_of_classified_time": 0.0},
      "dominant_style_clusters_by_observed_seconds": [{"style": "", "seconds": 0.0}],
      "intervals": [{"time_in_s": 0.0, "time_out_s": 0.0, "visual_source": "likely_generative|likely_non_generative|uncertain|unclassified", "confidence": 0.0, "observed_style": null, "evidence": ""}],
      "uncertainties": []
    }
  ]
}
```

要求：`intervals` 以秒连续、不重叠地覆盖原片；`unclassified_s` 必须保留在全片分母且排除出“已分类时长占比”；`likely_generative_min_share_of_full_video` 永远是下限/可能性描述，不能写成已验证制作来源。
