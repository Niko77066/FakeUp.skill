# FakeUp.skill

把博主主页、频道链接或爆款视频，蒸馏成一套可以交给视频 Agent 执行的创作操作系统。

FakeUp.skill 不只总结“这个博主是什么风格”，而是建立一条从样本证据到视频生产规格的完整链路：拆解博主的思想与选题逻辑、叙事表达、剪辑留存、音色与配乐、画面美学、标题封面，再输出可复用的博主画像、Agent 交接包和专属子 Skill。

## 它能做什么

- 从博主主页或频道中分层抽取代表性视频，避免只研究单条爆款。
- 对视频进行逐镜头、逐秒拆解，区分客观观察与功能推断。
- 提炼思想与选题、叙事、剪辑、声音、音乐、视觉和包装七类创作 DNA。
- 为每条规则保留来源视频、时间码、置信度和失效条件。
- 生成结构化 `creator-profile.json` 与 `video-agent-handoff.json`。
- 生成可直接调用的博主专属子 Skill。
- 用评分卡和校验脚本检查证据完整性、执行可行性和原创性。
- 把口播的“人话”质量编译为事实、场景、推理与节奏的检查项，而不是把原稿当 few-shot 续写。
- 用 Gemini 原生视频审计疑似 AI/合成画面，单列覆盖率、未分类时段和占比边界。

## 支持的输入

| 输入 | 默认分析方式 |
|---|---|
| 1 条爆款视频 | 完整拆片，提炼暂定执行 DNA |
| 2–4 条视频 | 逐片拆解并做初步交叉验证 |
| 博主主页或频道链接 | 抽取 10–16 条代表性样本，建立完整画像 |
| 20–40 条视频、访谈或后台数据 | 深度分析时间演化、爆款差异和留存规律 |
| 本地视频、字幕或数据导出 | 本地优先，只在需要时补充公开信息 |

## 交付结果

每次完整蒸馏会得到一个自包含目录：

```text
[creator-slug]-video-profile/
├── SKILL.md
├── creator-profile.json
├── video-agent-handoff.json
├── FIDELITY.md
└── references/
    ├── source-register.json
    ├── research/
    └── videos/
```

- `SKILL.md`：针对该博主生成的可调用子 Skill。
- `creator-profile.json`：跨样本提炼出的创作 DNA、规则和证据引用。
- `video-agent-handoff.json`：脚本、分镜、剪辑、声音、音乐、视觉与包装规格。
- `FIDELITY.md`：保真度、原创性、证据质量和局限说明。

## 安装

克隆到 Codex Skills 目录：

```bash
git clone https://github.com/Niko77066/FakeUp.skill.git ~/.codex/skills/FakeUp.skill
```

Skill 的调用名来自 `SKILL.md`：

```text
$distill-video-creator
```

也可以把整个仓库放进其他兼容 Agent 的 skills 目录。

## 快速使用

把博主主页链接、频道链接、视频链接或本地素材交给 Agent，例如：

```text
使用 $distill-video-creator 分析这个博主主页：<URL>
提炼他的思想、选题、叙事、剪辑、音色、配乐和画面风格，
生成有证据溯源、可直接交给视频 Agent 执行的创作交接包。
```

分析单条视频时：

```text
使用 $distill-video-creator 深度拆解这条视频：<URL 或本地路径>
逐镜头提炼 Hook、节奏、剪辑、配音、音乐、画面和包装规则，
并明确哪些结论只适用于这一条视频。
```

## 辅助脚本

初始化一个博主画像项目：

```bash
python3 scripts/init_creator_project.py "博主名" --output ./work
```

读取本地视频技术参数：

```bash
python3 scripts/media_probe.py ./video.mp4 --output ./probe.json
```

使用 Gemini 3.5 Flash 原生视频输入做逐镜头、逐秒分析（不是抽帧）：

```bash
export GEMINI_API_KEY="你的密钥"
export GEMINI_BASE_URL="你的 Gemini 兼容网关；使用官方接口时可省略"
export GEMINI_MODEL="gemini-3.5-flash"

python3 scripts/analyze_video_gemini.py ./video.mp4 \
  --output ./creator-video-profile/references/videos/V01.json \
  --source-id V01 \
  --title "视频标题"
```

完整的纯观察拆解 Prompt 位于 `references/video-analysis-prompt.md`。密钥只从环境变量读取，不要写入仓库、命令参数或交付包。

审计疑似 AI/合成画面的风格、时段与下限占比（仍是原生视频，不是抽帧）：

```bash
python3 scripts/audit_ai_visual_provenance_gemini.py ./video.mp4 \
  --output ./creator-video-profile/references/research/08-ai-visual-provenance.json \
  --source-id V01 \
  --title "视频标题"
```

输出是可见证据的可能性判断，不是已验证的制作来源；未分类时段不会被计入任一类。

清洗 SRT 或 WebVTT 字幕：

```bash
python3 scripts/clean_subtitles.py ./subtitle.srt \
  --json ./segments.json \
  --text ./transcript.txt
```

测量文风相似度（有可授权对标文本时）：

```bash
python3 scripts/measure_prose_similarity.py \
  --benchmark ./benchmark-article.txt \
  --corpus-dir ./same-author-corpus/ \
  --budget ./candidate-script.md
```

把"写得像不像"变成可计算读数与确定动作集：输出每个特征的目标计数、当前计数与需增删几处，标出靶子篇越界于语料区间的项（防单篇过拟合），并做 ≥5 字借句检查（非零时退出码为 1，可直接接 CI）。方法见 `references/prose-style-measurement.md`。

验证最终交付包：

```bash
python3 scripts/validate_creator_package.py ./creator-video-profile
```

Python 脚本只依赖标准库；`media_probe.py` 需要系统中可调用 `ffprobe`；`measure_prose_similarity.py` 可选装 `jieba` 以启用专名与词汇多样性指标（未安装时自动跳过并在 stderr 标注）。

## 工作原理

```text
主页 / 视频 / 字幕
        ↓
代表性抽样与来源登记
        ↓
逐镜头证据 + 功能解释
        ↓
六路蒸馏 + 口播质量 / 视觉来源专项审计
        ↓
Creator Profile
        ↓
Video Agent Handoff + 子 Skill
        ↓
保真度与原创性校验
```

核心原则是“迁移方法，不复制作品”：证据层只记录样本中实际发生的内容，迁移层再把稳定规律编译成 Agent 可执行的参数、条件、变量槽和制作约束。

## 使用边界

- 单条爆款只能支持视频级结论，不能证明已经掌握博主完整思想体系。
- 公开播放量只能说明相关性，没有后台实验时不宣称某种剪辑技巧必然导致爆款。
- 不把推断写成事实，不伪造不可访问的视频、数据或时间码。
- 不协助冒充真人、伪造背书，或逐字逐镜复制原作品。
- 输出目标是高保真的方法学习，同时保留新主题、新案例和原创表达。

## 项目结构

```text
FakeUp.skill/
├── SKILL.md
├── README.md
├── agents/
│   └── openai.yaml
├── references/
│   ├── analysis-framework.md
│   ├── creator-skill-template.md
│   ├── fidelity-scorecard.md
│   ├── prose-style-measurement.md
│   ├── rights-and-safety.md
│   ├── schemas.md
│   └── video-analysis-prompt.md
└── scripts/
    ├── analyze_video_gemini.py
    ├── audit_ai_visual_provenance_gemini.py
    ├── clean_subtitles.py
    ├── init_creator_project.py
    ├── measure_prose_similarity.py
    ├── media_probe.py
    └── validate_creator_package.py
```

## 方法来源

心智蒸馏、三重验证和规则生成思路借鉴 [Nuwa Skill](https://github.com/alchaincyf/nuwa-skill)。视频证据拆解框架结合了逐镜头观察、时间线分析、内容结构、声音、音乐、画面和表现归因。

文风相似度的量化测量、预算差迭代与反 Goodhart 三道锁见 `references/prose-style-measurement.md`；其中 AI 味词表源自 [Wikipedia:Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing)（WikiProject AI Cleanup 维护），中译参考 [Humanizer-zh](https://github.com/op7418/Humanizer-zh)；可数化风格规格的写法参考 [zanai-writing-skill](https://github.com/FrichXi/zanai-writing-skill)。
