#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""口播/文稿文风相似度测量仪（中文）

把"写得像不像对标创作者"变成可计算的读数与可执行的增删动作，供
`07-expression-quality.md` 的表达质量轨与 `fidelity-scorecard.md` 的 T3/T4 使用。

它解决的具体问题：`SKILL.md` 反模式里那条"不给视频 Agent 一堆形容词；要给时间、比例、
触发条件、范围与负面约束"——本脚本就是把表达层也拉到这个标准。定性检查回答"这段有没有
具体对象"，本脚本回答"比喻密度差多少、还要补几处"。两者互补，缺一不可。

## 三组指标

  L*  词汇/修辞：比喻密度、转折、疑问、第一/第二人称、身体感、外来标记物、AI 味词
  N*  分词派生（需要 jieba，缺失时自动跳过并标注）：专名密度、名动比、词汇多样性
  P*  句读/版式：小句长、平均句长、句长标准差、长句率、段落长度、单句段率

## 两个口径（反 Goodhart）

  v2  冻结口径：项目开始时就定下的特征集与权重，作为唯一的目标分数
  v3  扩展口径：额外纳入句长方差/长句率/直接引语/否定密度/断言语气

  写作时只看 v2 的缺口，v3 的权重不公开给写手。**v2 高而 v3 低 = 只学了表面。**
  两个口径都达标才算过。

## 用法

  # 单篇对标（最小用法）
  python3 measure_prose_similarity.py --benchmark ref.txt cand.md

  # 加语料做跨篇校准：靶子篇可能是特例，语料给出作者常态区间
  python3 measure_prose_similarity.py --benchmark ref.txt --corpus-dir corpus/ cand1.md cand2.md

  # 预算差：输出每个特征"还要增删几处"，把改稿变成确定动作
  python3 measure_prose_similarity.py --benchmark ref.txt --budget cand.md

  # v3 扩展口径 + 借句检查阈值
  python3 measure_prose_similarity.py --benchmark ref.txt --v3 --lcs-min 5 cand.md

  # 候选是 markdown 口播稿时，只取引用块内容
  python3 measure_prose_similarity.py --benchmark ref.txt --cand-mode quote cand.md

## 边界

- 只测**分布相似**，不测"人认不认"。必须与独立盲辨（T3）合用，禁止自评。
  依据 SkillLens（arXiv 2605.23899）：LLM 自评质量准确率约 46.4%，接近随机。
- 分数高不代表可以交付。借句检查（LCS）必须为 0，否则是抄写而非风格迁移。
- 特征值随体裁大幅波动。单篇对标容易过拟合——务必用 `--corpus-dir` 看常态区间。
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import statistics
import sys

CJK = r'[一-鿿]'

try:
    import jieba.posseg as _pseg
    import jieba as _jieba
    _jieba.setLogLevel(60)
    HAS_JIEBA = True
except Exception:                                    # noqa: BLE001
    HAS_JIEBA = False

# --------------------------------------------------------------------------- 词表
# 每个词表都要能被语料实测反驳。改词表前先跑一遍语料，看作者本人用不用。
SIMILE = r'((?<![好图想印录])像|简直|不亚于|如同|仿佛|相当于|堪比|一样|比(?!如|方|起来|例|重|较))'
FIRST = r'(我|咱|俺)'
SECOND = r'你'
TURN = r'(但是|但|然而|不过|可是|结果|反手|甚至|其实)'
QWORD = r'(吗|呢|啥|为什么|怎么|谁|难道)'
BODY = (r'(心率|后槽牙|脑洞|舌头|起茧|别扭|气色|瘦|咬|'
        r'脸上|眼里|嘴|发酸|出汗|发怵|手心)')
MARKED = r'(《[^》]{1,20}》|【[^】]{1,20}】|[A-Za-z]{2,}|\d+)'
DIALOG = r'(【[^】]{2,40}】|「[^」]{2,40}」|“[^”]{2,40}”)'
NEG = r'(不|没|别|甭|无)'
ASSERT = (r'(从来|根本|压根|一定|肯定|绝对|全是|只有|'
          r'再也|永远|必须|真的|完全|就是)')
HEDGE = (r'(也许|可能|大概|似乎|应该是|或许|某种程度|'
         r'一定程度|往往|通常|据说|估计)')

# AI 味词表：源头是 Wikipedia:Signs of AI writing（WikiProject AI Cleanup），
# 中译参考 op7418/Humanizer-zh。这份表可以当硬门，因为在真人作者语料上实测命中为 0；
# 自己拍脑袋列的禁词表不行——见 references/prose-style-measurement.md §4。
SLOP_TERMS = [
    # 夸大象征意义与遗产
    '标志着', '见证了', '的体现', '的证明', '的提醒', '至关重要', '极其重要', '关键时刻',
    '关键性的', '凸显', '彰显', '反映了更广泛', '象征着', '奠定基础', '关键转折点',
    '不断演变的格局', '不可磨灭', '深深植根于', '持久的影响',
    # AI 高频词
    '此外', '与.{1,8}保持一致', '深入探讨', '相互作用', '复杂性', '的格局', '织锦',
    '宝贵的', '充满活力',
    # 宣传腔
    '令人叹为观止', '必游之地', '迷人的', '开创性的', '自然之美', '坐落于',
    '位于.{1,8}的中心', '致力于',
    # 模糊归因
    '行业报告显示', '观察者指出', '专家认为', '一些批评者认为', '多个来源',
    # 提纲式段落
    '面临若干挑战', '尽管存在这些挑战', '未来展望',
    # 否定式排比
    '不仅.{1,12}而且', '这不仅仅是.{1,12}而是', '不只是.{1,10}更是',
    # 填充与过度限定
    '为了实现这一目标', '由于.{1,10}的事实', '在这个时间点', '在.{1,10}的情况下',
    '具有.{1,8}的能力', '值得注意的是', '可以潜在地', '可能会被认为',
    # 通用积极结论
    '未来.{0,4}看起来光明', '激动人心的时代', '向正确方向迈出', '追求卓越',
    # 系动词回避
    '作为一个.{1,8}存在', '充当.{1,6}的角色',
]
SLOP = '(' + '|'.join(SLOP_TERMS) + ')'

# --------------------------------------------------------------------------- 权重
# v2 是冻结口径：项目一开始定下，之后不改，否则分数不可比。
WEIGHTS_V2 = {
    'L_simile': 3, 'N_propn': 3, 'L_marked': 2, 'L_body': 2, 'L_turn': 2,
    'L_first': 1.5, 'L_qword': 1.5, 'N_ttr': 1.5, 'N_noun': 1, 'N_verb': 1,
    'P_clause_len': 2.5, 'P_short_rate': 2.5, 'P_sent_len': 2, 'P_qsent': 1.5,
    'P_para_len': 3, 'P_onel_rate': 2,
}
# v3 额外维度：写作时不公开权重，专门用来抓"只刷了 v2"
WEIGHTS_V3_EXTRA = {
    'D_sent_sd': 3, 'D_long_rate': 2.5, 'D_dialog': 2, 'D_neg': 2, 'D_assert': 1.5,
}
PENALTY_V2 = {'L_slop': 3}
PENALTY_V3 = {'L_slop': 3, 'D_hedge': 2}


# --------------------------------------------------------------------------- 载入
def load(path: str, mode: str = 'plain') -> str:
    """mode: plain=整篇 | quote=只取 markdown 引用块（口播稿）| header=跳过前言头"""
    with open(path, encoding='utf-8') as fh:
        text = fh.read()
    if mode == 'header':
        text = re.sub(r'^.*?(?:说明|note)[：:][^\n]*\n', '', text, flags=re.S | re.I)
    if mode == 'quote':
        keep = []
        for line in text.split('\n'):
            s = line.strip()
            if s.startswith('>'):
                s = s.lstrip('>').strip()
                if s and not re.match(r'^(口播|旁白|narration)[：:]?$', s):
                    keep.append(s)
        text = '\n'.join(keep)
    return text


def feats(text: str) -> dict:
    n = len(re.findall(CJK, text)) or 1
    p100 = lambda x: round(x * 100 / n, 2)                                # noqa: E731
    paras = [p for p in text.split('\n') if len(re.findall(CJK, p)) >= 4]
    clauses = [c for c in re.split(r'[。！？；，、\n]', text) if re.findall(CJK, c)]
    clen = [len(re.findall(CJK, c)) for c in clauses]
    sents = [s for s in re.split(r'[。！？\n]', text) if len(re.findall(CJK, s)) >= 2]
    slen = [len(re.findall(CJK, s)) for s in sents]
    punc = round(len(re.findall(r'[。，！？；、]', text)) * 100 / n, 2)
    # 标点密度过低 = 无标点转写（ASR），句读类指标无意义，一律置 None
    punctuated = punc >= 5.0

    out = {
        'chars': n, 'punc_p100': punc,
        'L_simile': p100(len(re.findall(SIMILE, text))),
        'L_first': p100(len(re.findall(FIRST, text))),
        'L_turn': p100(len(re.findall(TURN, text))),
        'L_qword': p100(len(re.findall(QWORD, text))),
        'L_body': p100(len(re.findall(BODY, text))),
        'L_marked': p100(len(re.findall(MARKED, text))),
        'L_slop': p100(len(re.findall(SLOP, text))),
        'D_dialog': p100(len(re.findall(DIALOG, text))),
        'D_neg': p100(len(re.findall(NEG, text))),
        'D_assert': p100(len(re.findall(ASSERT, text))),
        'D_hedge': p100(len(re.findall(HEDGE, text))),
        'D_2nd': p100(len(re.findall(SECOND, text))),
        'P_clause_len': round(sum(clen) / len(clen), 2) if punctuated and clen else None,
        'P_short_rate': round(sum(1 for c in clen if c <= 6) / len(clen), 3) if punctuated and clen else None,
        'P_sent_len': round(sum(slen) / len(slen), 2) if punctuated and slen else None,
        'P_qsent': p100(text.count('？')) if punctuated else None,
        'P_para_len': round(n / len(paras), 1) if paras else None,
        'P_onel_rate': round(sum(1 for p in paras if len(re.findall(CJK, p)) <= 12) / len(paras), 3) if paras else None,
        'D_sent_sd': round(statistics.pstdev(slen), 2) if punctuated and len(slen) > 1 else None,
        'D_long_rate': round(sum(1 for x in slen if x >= 30) / len(slen), 3) if punctuated and slen else None,
    }
    if HAS_JIEBA:
        words = [(w.word, w.flag) for w in _pseg.cut(text)
                 if re.search(CJK, w.word) or w.flag[0] in 'mx']
        content = [w for w in words if w[1][0] in 'nvarm']
        propn = [w for w in words if w[1] in ('nr', 'ns', 'nt', 'nz', 'nrt')]
        out.update({
            'N_propn': p100(len(propn)),
            'N_propn_u': p100(len(set(w[0] for w in propn))),
            'N_noun': p100(len([w for w in words if w[1][0] == 'n'])),
            'N_verb': p100(len([w for w in words if w[1][0] == 'v'])),
            'N_ttr': round(len(set(w[0] for w in content)) / max(len(content), 1), 3),
        })
    else:
        out.update(dict.fromkeys(('N_propn', 'N_propn_u', 'N_noun', 'N_verb', 'N_ttr')))
    return out


# --------------------------------------------------------------------------- 借句
def ngrams(text: str, k: int) -> set:
    s = ''.join(re.findall(CJK, text))
    return {s[i:i + k] for i in range(len(s) - k + 1)}


def containment(cand: str, ref: str, k: int = 4) -> float:
    a, b = ngrams(cand, k), ngrams(ref, k)
    return round(len(a & b) / max(len(a), 1) * 100, 2)


def borrowed_spans(cand: str, ref: str, min_len: int = 5, max_len: int = 20) -> list:
    """候选与参照共有的连续片段（去掉被更长片段包含的）。风格迁移的硬门是 0。"""
    c = ''.join(re.findall(CJK, cand))
    r = ''.join(re.findall(CJK, ref))
    found: list = []
    for length in range(max_len, min_len - 1, -1):
        for i in range(len(c) - length + 1):
            s = c[i:i + length]
            if s in r and not any(s in kept for kept in found):
                found.append(s)
    return sorted(found, key=len, reverse=True)


# --------------------------------------------------------------------------- 打分
def similarity(cand: dict, bench: dict, v3: bool = False):
    weights = dict(WEIGHTS_V2, **WEIGHTS_V3_EXTRA) if v3 else dict(WEIGHTS_V2)
    penalties = PENALTY_V3 if v3 else PENALTY_V2
    total = wsum = 0.0
    detail = []
    for key, w in weights.items():
        b, c = bench.get(key), cand.get(key)
        if b is None or c is None:
            detail.append((key, b, c, None))
            continue
        close = (1.0 if c == b else 0.0) if b == 0 else max(0.0, 1 - min(1.0, abs(c - b) / abs(b)))
        total += close * w
        wsum += w
        detail.append((key, b, c, round(close * 100, 1)))
    score = total / wsum * 100 if wsum else 0.0
    pen = 0.0
    for key, w in penalties.items():
        b, c = bench.get(key) or 0, cand.get(key) or 0
        if c > b:
            pen += min(w * (c - b) / max(b, 0.05), w)
    return round(max(0.0, score - pen), 1), detail, round(pen, 1)


def budget(cand: dict, bench: dict, corpus: list | None = None) -> None:
    n = cand['chars']
    print(f"\n=== 写作预算差（候选 {n} 字，参照 {bench['chars']} 字）===")
    print(f"{'特征':<14}{'参照密度':>9}{'候选密度':>9}{'目标计数':>9}{'当前计数':>9}{'需增删':>8}"
          + ('   语料区间' if corpus else ''))
    density_keys = [k for k in list(WEIGHTS_V2) + list(WEIGHTS_V3_EXTRA) + ['L_slop', 'D_hedge', 'D_2nd']
                    if not k.startswith('P_') and k not in ('N_ttr', 'D_sent_sd', 'D_long_rate')]
    for key in dict.fromkeys(density_keys):
        b, c = bench.get(key), cand.get(key)
        if b is None or c is None:
            continue
        rng = ''
        if corpus:
            vals = [x[key] for x in corpus if x.get(key) is not None]
            if vals:
                rng = f'   {min(vals)}~{max(vals)}'
        print(f'{key:<14}{b:>9.2f}{c:>9.2f}{b * n / 100:>9.1f}{c * n / 100:>9.1f}{b * n / 100 - c * n / 100:>+8.1f}{rng}')
    print('\n（比率类，直接对齐数值）')
    for key in ('P_sent_len', 'P_clause_len', 'P_short_rate', 'P_para_len',
                'P_onel_rate', 'N_ttr', 'D_sent_sd', 'D_long_rate'):
        b, c = bench.get(key), cand.get(key)
        if b is None or c is None:
            continue
        rng = ''
        if corpus:
            vals = [x[key] for x in corpus if x.get(key) is not None]
            if vals:
                rng = f'   语料 {min(vals)}~{max(vals)}'
        print(f'{key:<14}{b:>9}{c:>9}{rng}')


def main() -> int:
    ap = argparse.ArgumentParser(description='中文口播/文稿文风相似度测量仪')
    ap.add_argument('candidates', nargs='+', help='候选稿（.md/.txt）')
    ap.add_argument('--benchmark', required=True, help='对标原文（参照系）')
    ap.add_argument('--corpus-dir', help='同作者其他篇目目录，用于跨篇校准（强烈建议）')
    ap.add_argument('--cand-mode', default='quote', choices=['plain', 'quote', 'header'],
                    help='候选稿读取方式，markdown 口播稿用 quote（默认）')
    ap.add_argument('--bench-mode', default='header', choices=['plain', 'quote', 'header'])
    ap.add_argument('--v3', action='store_true', help='用 v3 扩展口径打分')
    ap.add_argument('--budget', action='store_true', help='输出预算差表')
    ap.add_argument('--lcs-min', type=int, default=5, help='借句检查的最小片段长度（默认 5 字）')
    ap.add_argument('--json', help='把结果写成 JSON')
    args = ap.parse_args()

    if not HAS_JIEBA:
        print('[提示] 未安装 jieba，N_* 专名/词汇多样性指标已跳过。装上可提高判别力：pip install jieba\n',
              file=sys.stderr)

    bench_text = load(args.benchmark, args.bench_mode)
    bench = feats(bench_text)
    corpus, corpus_names = [], []
    if args.corpus_dir:
        for p in sorted(glob.glob(os.path.join(args.corpus_dir, '*.txt'))
                        + sorted(glob.glob(os.path.join(args.corpus_dir, '*.md')))):
            corpus.append(feats(load(p, 'header')))
            corpus_names.append(os.path.basename(p))

    if corpus:
        print('=== 跨篇校准：靶子篇 vs 同作者语料 ===')
        print('靶子篇可能是特例。语料区间之外的靶子值，写进预算表前先想清楚要复刻"那一篇"还是"作者常态"。')
        print(f"\n{'特征':<14}{'靶子篇':>9}{'语料均值':>9}{'语料区间':>16}   判定")
        for key in list(WEIGHTS_V2) + list(WEIGHTS_V3_EXTRA) + ['L_slop', 'D_hedge', 'D_2nd']:
            vals = [x[key] for x in corpus if x.get(key) is not None]
            b = bench.get(key)
            if not vals or b is None:
                continue
            lo, hi = min(vals), max(vals)
            flag = '' if lo <= b <= hi else '⚠️ 靶子篇是特例'
            print(f'{key:<14}{b:>9}{statistics.mean(vals):>9.2f}{f"{lo}~{hi}":>16}   {flag}')
        print()

    results = {}
    for path in args.candidates:
        text = load(path, args.cand_mode)
        cand = feats(text)
        score, detail, pen = similarity(cand, bench, args.v3)
        other, _, _ = similarity(cand, bench, not args.v3)
        spans = borrowed_spans(text, bench_text, args.lcs_min)
        caliber = 'v3 扩展' if args.v3 else 'v2 冻结'
        print(f'=== {os.path.basename(path)} ===')
        print(f'  {caliber}口径 = {score}/100   （另一口径 {other}；扣分 {pen}）')
        print(f'  借句检查：≥{args.lcs_min} 字公共片段 {len(spans)} 个'
              + (f' → {spans[:6]}  ❌ 必须改写' if spans else '  ✅'))
        print(f'  4-gram 含入率：{containment(text, bench_text)}%')
        print(f"  {'特征':<14}{'参照':>9}{'候选':>9}{'接近度%':>9}")
        for key, b, c, close in detail:
            fb = 'NA' if b is None else f'{b:g}'
            fc = 'NA' if c is None else f'{c:g}'
            fk = 'NA' if close is None else f'{close:g}'
            print(f'  {key:<14}{fb:>9}{fc:>9}{fk:>9}')
        if args.budget:
            budget(cand, bench, corpus or None)
        print()
        results[path] = {'score_selected_caliber': score, 'score_other_caliber': other,
                         'caliber': caliber, 'penalty': pen, 'borrowed_spans': spans,
                         'containment_4gram': containment(text, bench_text), 'features': cand}

    if args.json:
        with open(args.json, 'w', encoding='utf-8') as fh:
            json.dump({'benchmark': {'path': args.benchmark, 'features': bench},
                       'corpus': dict(zip(corpus_names, corpus)),
                       'candidates': results,
                       'gates': {'v2_min': 85, 'v3_min': 80, 'borrowed_spans_max': 0,
                                 'note': '机器分只测分布相似；必须与独立盲辨（fidelity T3）合用，禁止自评'}},
                      fh, ensure_ascii=False, indent=2)
        print(f'JSON → {args.json}')

    failed = [p for p, r in results.items() if r['borrowed_spans']]
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
