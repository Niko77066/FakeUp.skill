---
name: distill-video-creator
description: |
  从博主主页链接、频道链接、单条或多条爆款视频、本地视频与字幕中，蒸馏可迁移的“视频创作操作系统”：思想与选题模型、叙事和表达DNA、逐镜头剪辑、声音与配乐、画面美学、标题封面和留存机制，并生成有证据溯源、可直接交给视频Agent使用的创作交接包与博主专属子Skill。用户要求复刻/学习/拆解某个博主、分析账号或爆款、制作相似内容、建立creator profile/style bible/video-agent handoff、审计成片相似度时使用。仅做基于授权或公开材料的抽象风格学习；不协助冒充真人、克隆未授权声音或逐字逐镜复制受保护作品。
---

# 博主视频蒸馏器

把样本转换为一套可运行、可验证、可更新的视频创作操作系统。学习“选择和组合内容的方法”，不要复制具体作品的脚本、镜头序列、音乐录音或身份特征。

方法论融合两层：

1. **证据层**：逐镜头、逐秒记录样本中已经发生的内容，不混入创作建议。
2. **迁移层**：跨样本提炼稳定规律，转换为视频 Agent 的不变量、变量槽、节奏曲线和生产约束。

每条迁移规则必须指回来源视频与时间码。没有证据的“像”只是印象，不进入交接包。

## 入口与默认档位

| 用户输入 | 默认动作 | 结论边界 |
|---|---|---|
| 1 条爆款视频 | 快速档：完整拆片 + 暂定执行DNA | 可分析剪辑/声音/画面；不得宣称已掌握博主思想 |
| 2–4 条视频 | 快速增强档：逐片拆解 + 初步交叉验证 | 稳定规律置信度最高 0.65 |
| 博主主页/频道 | 标准档：抽取 10–16 条分层样本 | 可建立完整创作操作系统 |
| 20–40 条视频、访谈、直播或后台数据 | 深度档 | 可分析时间演化、爆款差异与留存规律 |
| 本地视频/字幕/数据导出 | 本地优先；联网只补缺口 | 用户要求“只用这些材料”时不得联网补充 |

用户已给可访问材料时直接推进，不先做问卷。仅在目标平台、语言或交付目录会实质改变结果且无法推断时提一个短问题。

## 固定交付物

在一个自包含目录中交付：

```text
[creator-slug]-video-profile/
├── SKILL.md                         # 可直接调用的博主专属视频子Skill
├── creator-profile.json             # 证据层：跨样本创作DNA
├── video-agent-handoff.json         # 迁移层：视频Agent执行规格
├── FIDELITY.md                      # 保真与原创性评分卡
└── references/
    ├── source-register.json         # 样本、角色、指标、访问状态
    ├── research/                    # 六路调研底稿
    ├── videos/                      # 每条视频的逐镜头拆解JSON
    └── sources/                     # 已获许可保存的原视频、字幕和截图
```

先运行：

```bash
python3 scripts/init_creator_project.py <creator-name> --output <parent-dir>
```

最终 JSON 字段必须遵循 [schemas.md](references/schemas.md)。博主专属 `SKILL.md` 遵循 [creator-skill-template.md](references/creator-skill-template.md)。

## 工作流

### Phase 0：定义身份、权限与成功标准

1. 确认主页或视频属于同一创作者；同名账号不得自动合并。
2. 记录目标平台、内容语言、视频形态、目标时长和交付用途。
3. 把“完美复刻”改写为可测目标：
   - 内容与观点框架一致；
   - 叙事、剪辑、声音、音乐、画面规律相似；
   - 新视频仍为原创，不复用独特脚本、镜头序列或受保护录音；
   - 每个结论有来源和置信度。
4. 记录权限状态。精确克隆可识别真人音色、脸或身份，必须有本人明确授权；否则只输出非身份化的声音与出镜方向。完整规则见 [rights-and-safety.md](references/rights-and-safety.md)。

### Phase 1：构建代表性样本，而非只看爆款

主页输入时，优先建立 10–16 条分层样本：

- 4 条最高表现爆款；
- 4 条最近发布；
- 2–4 条中位表现基线；
- 1–2 条低表现或异常样本，用于反证；
- 至少覆盖 2 种主题或栏目、2 个时间段。

若拿不到平台后台指标，用公开播放、互动、发布时间与账号中位数估算相对表现，并标注 `metric_confidence`。不要把“播放高”直接等同于“由某个剪辑技巧导致”。

给每个样本分配角色：`breakout`、`recent`、`baseline`、`negative_control`、`format_outlier`。选择与采集细节见 [analysis-framework.md](references/analysis-framework.md)。

### Phase 2：采集原始证据

按以下优先级采集：

1. 用户提供的原视频、字幕、后台留存、创作复盘；
2. 创作者本人主页、原始视频、直播、采访、播客、文章；
3. 平台公开元数据、评论和字幕；
4. 可靠二手采访或行业分析；
5. 无法验证的转述只作为线索，不作为结论证据。

主页受登录、反爬或地区限制时，不绕过访问控制。改用浏览器中可见页面、用户导出的链接清单/字幕/视频文件，或缩小交付范围并标注缺口。

本地视频先探测元数据：

```bash
python3 scripts/media_probe.py <video-file> --output <probe.json>
```

用户要求基于原视频深度分析、强调“原生视频理解”或明确拒绝抽帧时，必须优先使用 Gemini 原生视频输入，读取完整的 [video-analysis-prompt.md](references/video-analysis-prompt.md)，并运行：

```bash
python3 scripts/analyze_video_gemini.py <video-file> \
  --output <references/videos/V01.json> \
  --source-id V01 \
  --title "视频标题"
```

脚本把 MP4 片段作为 Gemini `inlineData` 直接提交，不用抽帧代替视频。长视频默认按 120 秒原生片段分析；覆盖不足时自动回退为 60 秒或 30 秒，再校时、合并与验证。必须使用以下环境变量，不把密钥写入命令、日志、Skill、项目文件或 Git 历史：

| 环境变量 | 要求 | 默认值 |
|---|---|---|
| `GEMINI_API_KEY` | 必填 | 无 |
| `GEMINI_BASE_URL` | 自定义网关时设置 | `https://generativelanguage.googleapis.com` |
| `GEMINI_MODEL` | 可覆盖 | `gemini-3.5-flash` |

若用户明确要求原生视频分析，但环境中没有密钥、模型不支持视频，或网关拒绝 `inlineData`，停止并报告该缺口；不得悄悄降级成抽帧后宣称完成原生视频分析。只有用户允许降级时，才能使用在线播放、字幕或截图，并在 `observation_quality` 与 `quality_notes` 中明确标注。

字幕清洗时保留时间码：

```bash
python3 scripts/clean_subtitles.py <input.srt-or-vtt> --json <segments.json> --text <transcript.txt>
```

### Phase 3：逐视频双阶段拆解

对每条核心样本执行两遍，禁止边看边直接写“怎么复刻”。

#### 3A：证据遍——只描述发生了什么

使用 Gemini 原生视频流程时，完整拆解约束与严格输出 schema 以 [video-analysis-prompt.md](references/video-analysis-prompt.md) 为准；该 Prompt 是证据层指令，不得掺入迁移层创作建议。

1. 粗分镜：识别 cut、fade、whip、match cut、叠化、速度变化与音频转场。
2. 细分秒：逐秒标注主体、动作、构图、镜头运动、字幕、声音、音乐和信息功能。
3. 转写：把旁白/对白与画面、字幕、B-roll、音效对齐。
4. 量化：在可测时计算镜头时长分布、cuts/min、A-roll/B-roll 比例、字幕密度、语速、停顿、BPM、响度与画面色彩；不可测则写 `null`。
5. 推断镜头、灯光、录音链或调色时，必须附置信度，不得伪装成元数据。

#### 3B：功能遍——解释每个选择在完成什么任务

给每个时间段标注功能：`hook`、`promise`、`context`、`proof`、`escalation`、`pattern_interrupt`、`payoff`、`cta`、`loop`。进一步回答：

- 观众此刻为什么继续看？
- 信息、情绪与视觉刺激怎样递进？
- 画面和声音谁承担主信息，谁承担强化？
- 切点按语义、动作、呼吸还是音乐节拍发生？
- 这是频道稳定习惯，还是本条内容的特殊需要？

逐视频结果写入 `references/videos/<source_id>.json`，不得增加 schema 之外的键。

### Phase 4：六路蒸馏与交叉验证

把证据分成六条研究轨：

| 轨道 | 提炼对象 | 研究底稿 |
|---|---|---|
| 1 思想与选题 | 世界观、受众承诺、选题过滤器、判断启发式、反模式 | `01-content-os.md` |
| 2 叙事与表达 | Hook、论证、故事、例子、幽默、CTA、语言指纹 | `02-narrative-expression.md` |
| 3 剪辑与留存 | 镜头密度、切点逻辑、节奏曲线、字幕、动效、重参与 | `03-editing-retention.md` |
| 4 声音与音乐 | 音色描述、语速、重音、停顿、混音、BGM、音效 | `04-voice-music.md` |
| 5 画面与包装 | 摄影、灯光、调色、场景、服化道、标题、封面 | `05-visual-packaging.md` |
| 6 表现与反证 | 爆款相对基线的差异、低表现反例、时间演化、争议 | `06-performance-counterevidence.md` |

环境支持独立 Agent 时可并行六轨，但每轨必须落盘；不支持时串行执行。任何轨道失败都不得阻塞其他轨道。

对候选规律执行视频版“三重验证”：

1. **跨样本复现**：至少出现在 2 条不同视频；稳定 DNA 建议 ≥3 条。
2. **生成力**：能指导一个全新主题的选择或制作，而非只解释原片。
3. **排他性**：能区分该博主与同赛道通用做法。

三重通过进入 `core_rules`；通过 1–2 项降级为 `conditional_patterns`；只在单片出现则保留为 `clip_specific`。同时记录反证与失效条件，不要强行统一矛盾。

### Phase 5：生成视频 Agent 交接包

先写 `creator-profile.json`，再从证据层派生 `video-agent-handoff.json`。不得反向为了一个好看的创作指令篡改观察结果。

交接包必须包含：

- `invariants`：跨主题都应保持的思想、叙事、剪辑、声音、音乐、画面规律；
- `variable_slots`：必须原创替换的主题、案例、场景、措辞、道具、镜头和音乐；
- `production_recipe`：按时间百分比定义 Hook、承诺、递进、回报、CTA；
- `shot_and_edit_rules`：镜头时长分布、切点逻辑、字幕、动效、B-roll、重参与间隔；
- `voice_direction`：非身份化音色、语速、重音、停顿、情绪和混音规格；
- `music_direction`：音乐功能、类型、BPM/能量曲线、入退点、ducking 和可授权检索词；
- `visual_direction`：构图、景别、运动、灯光、色彩、材质、图形系统；
- `negative_constraints`：该博主明确不用或会破坏辨识度的做法；
- `provenance_map`：每个规则对应的 `source_id + time_range`；
- `originality_transform`：至少 5 个必须改变的表达变量，防止逐字逐镜复制。

如用户给了具体新选题，在同一交接包中填充 `project_brief` 和 `timeline_blueprint`；未给选题则保留明确的变量槽，不擅自编造项目目标。
未给选题时，`originality_transform.changed_variables` 表示视频 Agent 实例化项目时**必须改变**的变量清单，不表示已经生成了具体新内容。

### Phase 6：构建博主专属子Skill

按 [creator-skill-template.md](references/creator-skill-template.md) 生成 `[creator-slug]-video-profile/SKILL.md`。子Skill必须：

1. 先判断问题是否需要查最新事实或平台数据；需要时先研究。
2. 以“该博主的创作操作系统”工作，不直接冒充本人。
3. 每次创作都执行：选题过滤 → 一句话承诺 → 节奏蓝图 → 镜头/声音规格 → 原创性检查。
4. 遇到低置信度规则时明确标注假设，不把推断写成事实。
5. 生成内容时只使用抽象规律；引用原话、原音乐或原画面必须单独核查许可。

### Phase 7：验证、评分与交付

运行：

```bash
python3 scripts/validate_creator_package.py <creator-profile-dir>
```

再按 [fidelity-scorecard.md](references/fidelity-scorecard.md) 做三类验证：

1. **已知样本回放**：仅用画像预测 3 条已分析视频的选择，检查方向是否一致。
2. **新主题前向测试**：给一个博主没做过的题，检查能否生成相似但原创的方案。
3. **盲辨测试**：隐藏博主名字，检查内容/剪辑/声音/画面 DNA 是否有辨识度，同时没有复刻具体作品。

若有独立 Agent，答题与评分必须分离；不得用生成者自评自证。总分低于 75 时修订一次；仍低于 75 则交付当前最佳版本，并在 `FIDELITY.md` 标注薄弱维度。

## 置信度硬规则

- 任何结论不得为 1.0。
- 1 条样本：思想/价值观结论最高 0.40；可见执行特征最高 0.70。
- 2–4 条样本：稳定规律最高 0.65。
- 5–9 条多样样本：最高 0.80。
- ≥10 条跨时间、跨栏目样本且有反证：最高 0.90。
- 推断设备、镜头、插件、调色 LUT、音色成因、音乐来源时，再乘以证据质量系数。
- “未观察到”不等于“从不使用”。

## 失败与降级

| 触发 | 处理 | 兜底 |
|---|---|---|
| 主页无法访问 | 使用浏览器可见内容或用户导出 | 改为用户提供的 1–3 条视频快速档 |
| 视频无法下载 | 不绕过限制；用在线播放、字幕、截图和元数据 | 标注无法量化的音画字段 |
| 没有字幕 | 音频转写 | 只做可见画面与声音功能分析，台词设为 `null` |
| 只有爆款、无基线 | 只提炼爆款机制 | 所有“频道稳定规律”标为暂定 |
| 无后台留存 | 用切点、重参与和评论做留存代理 | 不编造 CTR、AVD 或完播率 |
| 音乐无法识别 | 描述功能、BPM、配器和能量 | 提供可授权检索词，不猜曲名 |
| 精确音色未获授权 | 输出非身份化声音规格 | 使用不同声纹的相似能量/节奏配音 |
| 证据互相冲突 | 按时间、栏目或场景分层 | 并列保留，不编造统一解释 |

## 反模式

- 不把一条爆款当成整个人的思想体系。
- 不把所有高频做法都叫“独特 DNA”；必须通过排他性检验。
- 不用“高级感、电影感、网感”代替可测规格。
- 不声称知道未公开的 CTR、AVD、设备、插件或制作意图。
- 不逐字改写原脚本，不复排原分镜，不使用原音乐录音或克隆未授权声纹。
- 不把可访问性失败当成授权绕过的理由。
- 不给视频 Agent 一堆形容词；要给时间、比例、触发条件、范围与负面约束。

## 方法来源

心智蒸馏与三重验证方法借鉴 [Nuwa Skill](https://github.com/alchaincyf/nuwa-skill)（MIT）；逐镜头证据层使用 [video-analysis-prompt.md](references/video-analysis-prompt.md)。详细的跨样本分析法见 [analysis-framework.md](references/analysis-framework.md)。
