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
    ├── research/                    # 六路调研底稿与按需专项审计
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

脚本把 MP4 片段作为 Gemini `inlineData` 直接提交，不用抽帧代替视频。长视频默认按 120 秒原生片段分析；覆盖不足时自动回退为 60 秒、30 秒或 15 秒，再校时、合并与验证。必须使用以下环境变量，不把密钥写入命令、日志、Skill、项目文件或 Git 历史：

| 环境变量 | 要求 | 默认值 |
|---|---|---|
| `GEMINI_API_KEY` | 必填 | 无 |
| `GEMINI_BASE_URL` | 自定义网关时设置 | `https://generativelanguage.googleapis.com` |
| `GEMINI_MODEL` | 可覆盖 | `gemini-3.5-flash` |

若用户明确要求原生视频分析，但环境中没有密钥、模型不支持视频，或网关拒绝 `inlineData`，停止并报告该缺口；不得悄悄降级成抽帧后宣称完成原生视频分析。只有用户允许降级时，才能使用在线播放、字幕或截图，并在 `observation_quality` 与 `quality_notes` 中明确标注。

若用户要求判断、统计或复盘 AI/合成画面的风格与占比，先完成上述逐视频证据遍，再运行原生视频专项审计：

```bash
python3 scripts/audit_ai_visual_provenance_gemini.py <video-file> \
  --output <references/research/08-ai-visual-provenance.json> \
  --source-id V01 --title "视频标题"
```

专项审计的边界：

- 仍以完整 MP4 的连续原生片段提交 Gemini，不用抽帧替代；默认从 120 秒自适应缩短到 15 秒，记录请求片段、返回片段和未覆盖时间。
- 只允许 `likely_generative`、`likely_non_generative`、`uncertain` 三种画面来源判读；模型没有覆盖到的时间单独写 `unclassified`，不得暗中计入任一类。
- 只报告“全片下限占比”和“已分类时长占比”，并明确这只是可见证据的可能性判断，**不是**制作来源事实。字幕、低清、调色、动画或 CG 风格本身都不能作为 AI 证据。
- `observed_style` 只写客观可见的媒介、构图、色彩、运动和文字来源线索；不输出复刻指令、生成提示词或可复用原素材。

字幕清洗时保留时间码：

```bash
python3 scripts/clean_subtitles.py <input.srt-or-vtt> --json <segments.json> --text <transcript.txt>
```

拿到转写或字幕文本后，**先做语料保真度检查再进入表达层分析**。表层行文只能从携带表层信号的语料里学：标点密度 <5 处/百汉字 = 无标点转写，句读节奏、长短句配比、段落结构全部学不到；专名被转成同音错字时，跨域并置的笑点载体等于被删掉。检查项与阈值见 [prose-style-measurement.md](references/prose-style-measurement.md) §1①。

结论写进 `source-register.json` 的 `surface_usable`。**表层不可用的语料只能供轨道 1/3/6 的叙事骨架使用，不得用于轨道 2 的语言指纹。** 不要用一份无标点 ASR 去学口播节奏然后宣称完成了表达层分析。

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

### Phase 4：六路蒸馏、专项审计与交叉验证

把证据分成六条研究轨：

| 轨道 | 提炼对象 | 研究底稿 |
|---|---|---|
| 1 思想与选题 | 世界观、受众承诺、选题过滤器、判断启发式、反模式 | `01-content-os.md` |
| 2 叙事与表达 | Hook、论证、故事、例子、幽默、CTA、语言指纹 | `02-narrative-expression.md` |
| 3 剪辑与留存 | 镜头密度、切点逻辑、节奏曲线、字幕、动效、重参与 | `03-editing-retention.md` |
| 4 声音与音乐 | 音色描述、语速、重音、停顿、混音、BGM、音效 | `04-voice-music.md` |
| 5 画面与包装 | 摄影、灯光、调色、场景、服化道、标题、封面 | `05-visual-packaging.md` |
| 6 表现与反证 | 爆款相对基线的差异、低表现反例、时间演化、争议 | `06-performance-counterevidence.md` |

按需增加以下专项；它们不替代六路底稿：

| 专项 | 触发条件 | 研究底稿 |
|---|---|---|
| 人话表达质量 OS | 用户要把口播作为生产重点、提供可授权的文字基准，或担心“AI 味” | `07-expression-quality.md` |
| AI/合成视觉来源审计 | 用户要求 AI 画面风格、出现时段或占比 | `08-ai-visual-provenance.json` |

`07-expression-quality.md` 不是“把样稿塞进 few-shot 库”。将可见表达提炼为 `F(事实骨架, 受众处境, 场景选择, 推理动作, 节奏, 编辑约束)`：先核事实和受众代价，再选择能看见的具体场景，随后给出可回溯的机制判断。记录句长变化、具体名词/动作/成本、论证推进、幽默触发和自我修正等**抽象特征**，并为每条规则留下时间码证据。

除非权利人明确授予保存和再利用文字的权限，不得把完整原稿、连续台词或可识别段落保存为 few-shot、长期记忆或生产提示词。即使有授权，也优先保存结构化摘要、规则和短小必要引文，生成时不得复用独特表述、段落顺序或笑点落点。

表达层同时要有**量化测量层**。只做逐段定性检查的实测水位是：同题材、同事实、同样按"事实—场景—机制"自查的稿子，对标相似度 52/100，仅比一份完全不同体裁的说明文高 7.5 分。定性检查回答"这段的判断前面有没有具体对象"，量化测量回答"比喻密度还差多少、还要补几处"——两层缺一不可，顺序是**先定性过，再量化补**。

有可授权的对标文本时运行：

```bash
python3 scripts/measure_prose_similarity.py \
  --benchmark <对标原文.txt> --corpus-dir <同作者语料目录/> --budget <候选稿.md>
```

它输出每个特征的"目标计数 / 当前计数 / 需增删"，把改稿变成确定动作集；并自动标出**靶子篇越界于语料区间**的特征——单篇定的预算表容易过拟合，实测过靶子篇的比喻密度是同作者语料上限 2.7 倍的情况。完整方法（五步工作流、三道锁、三个决定"AI 味"的分布维度、禁词表能不能当硬门、与通用去 AI 味指南的三处冲突裁决）见 [prose-style-measurement.md](references/prose-style-measurement.md)。

逐段定性检查同样必做，且不靠机械禁词：

1. 关键判断前是否有具体可感的对象、动作、代价或证据；
2. 推理是否真的向前推进，而非连续套用同一种反问、转折或结论句型；
3. 比喻、幽默和口语是否来自当下题材与事实，而非通用梗；
4. 长短句是否服务于信息与情绪，而非全篇同一节拍；
5. 是否已通过原创性检查，避免回到源稿的连续措辞、独特比喻或论证架构。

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
- `quality_gates`：至少包含“事实—场景—机制”口播检查；如做了 AI 视觉审计，还须包含来源/许可表与不把疑似占比当目标配额的检查；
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
6. 口播生成按 `F(事实骨架, 受众处境, 场景选择, 推理动作, 节奏, 编辑约束)` 先写后校；不得把原稿当 few-shot 续写器。

### Phase 7：验证、评分与交付

运行：

```bash
python3 scripts/validate_creator_package.py <creator-profile-dir>
```

再按 [fidelity-scorecard.md](references/fidelity-scorecard.md) 做三类验证：

1. **已知样本回放**：仅用画像预测 3 条已分析视频的选择，检查方向是否一致。
2. **新主题前向测试**：给一个博主没做过的题，检查能否生成相似但原创的方案。
3. **盲辨测试**：隐藏博主名字，检查内容/剪辑/声音/画面 DNA 是否有辨识度，同时没有复刻具体作品。

如果交付包含 `08-ai-visual-provenance.json`，验证器还必须检查：每条视频的分类时长、未分类时长和源视频时长能够核对；全片下限占比与已分类时长占比分开标示；不把 `likely_generative` 写成已验证的制作事实。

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
- 不把可授权的参考文案误当成可无限复用的 few-shot；表达质量学习的是事实、场景、推理和节奏的约束，不是续写原作者。
- 不把“疑似 AI/合成画面”写成已验证来源，或把其出现比例变成强制仿制配额。
- 不把可访问性失败当成授权绕过的理由。
- 不用无标点转写语料去学句读节奏，然后宣称完成了表达层分析；语料保真度不合格就只做叙事骨架。
- 不把文风相似度分数当成可交付信号。机器分只测分布相似，必须与借句归零和独立盲辨合用；写手不得给自己打风格分。
- 不给视频 Agent 一堆形容词；要给时间、比例、触发条件、范围与负面约束。

## 方法来源

心智蒸馏与三重验证方法借鉴 [Nuwa Skill](https://github.com/alchaincyf/nuwa-skill)（MIT）；逐镜头证据层使用 [video-analysis-prompt.md](references/video-analysis-prompt.md)。详细的跨样本分析法见 [analysis-framework.md](references/analysis-framework.md)。

文风相似度的量化测量、预算差迭代与反 Goodhart 三道锁见 [prose-style-measurement.md](references/prose-style-measurement.md)；其中 AI 味词表源自 [Wikipedia:Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing)（WikiProject AI Cleanup），中译参考 [Humanizer-zh](https://github.com/op7418/Humanizer-zh)；可数化风格规格的写法参考 [zanai-writing-skill](https://github.com/FrichXi/zanai-writing-skill)。
