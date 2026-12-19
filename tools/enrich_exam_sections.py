#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把「竞赛真题中的考察」从“索引”升级为“题面 + 直达链接”。

数据口径
--------
- 题面来自 `exam/answers/<试卷>.md` 中每道题的 `**题目**`（扫描件整理稿使用
  `**题目简述**`）；`tools/exam_pages.py` 会把 `### 第 N 题` 渲染成带
  `id="qN"` 的标题，链接落到同一道题。
- 每个知识点的原有“思路/点评”与星级保留不动；只替换真正的真题条目，
  “同类题型”等人工补充条目原样收进本节末尾的「同类题型补充」。
- 默认只处理“小学奥数”板块（curriculum.yaml 的 oly）+ 06～12 奥数模块中的
  知识点，可用 --all 扩展到全站。

用法
----
    python3 tools/enrich_exam_sections.py --check   # 只校验，不写入
    python3 tools/enrich_exam_sections.py           # 写入
    python3 tools/enrich_exam_sections.py --all     # 全站 165 个知识点
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from exam_pages import PAPERS, anchor_for_no  # noqa: E402

ANSWERS = ROOT / "exam" / "answers"
SECTION = "## 竞赛真题中的考察"
SECTION_RE = re.compile(r"\n## 竞赛真题中的考察\n.*?(?=\n(?:## |<!-- card:auto -->)|\Z)", re.S)

# 历史写法/别名 → 规范试卷短名 + 可能附带的试次
PAPER_ALIASES = {
    "2022-2023 全国总测评 第二试": ("2022-23 全国总测评", "二试"),
    "2022-2023 全国总测评 第一试": ("2022-23 全国总测评", "一试"),
    "2022-2023 全国总测评": ("2022-23 全国总测评", ""),
    "2024 世少赛 1 月": ("2024.1 世少赛", ""),
    "测评考前 60 题": ("考前 60 题", ""),
}
SHORT2NAME = {short: name for name, short, _slug in PAPERS}
SHORT2SLUG = {short: slug for _name, short, slug in PAPERS}
SHORT_ORDER = {short: i for i, (_name, short, _slug) in enumerate(PAPERS)}

QUESTION_FIELD_RE = re.compile(
    r"(?:^|\n)(?:- )?\*\*题目(简述)?\*\*[：:]\s*(.*?)"
    r"(?=\n(?:- )?\*\*(?:答案|解析|关键步骤|知识点|思路/方法|方法|难度|验算|思路)\*\*|\Z)",
    re.S,
)
HEADING_NO_RE = re.compile(r"^第([一二])试 第 (\d+) 题|^第 (\d+) 题|^Q(\d+)$")
BULLET_RE = re.compile(r"^- \*\*(?P<label>.+?)\*\*(?P<rest>.*)$")
STARS_RE = re.compile(r"（(?P<stars>★+)）\s*$")


def parse_answer_md(paper: str) -> dict:
    """返回 {题号: {"text", "summary"}}，题号与 JSON 的 no 字段一致。"""
    path = ANSWERS / f"{paper}.md"
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^### (.+)$", text, flags=re.M)
    out = {}
    for i in range(1, len(parts), 2):
        heading, body = parts[i].strip(), parts[i + 1]
        m = HEADING_NO_RE.match(heading)
        if not m:
            continue
        if m.group(1):  # 第一试 / 第二试
            qno = ("一试" if m.group(1) == "一" else "二试") + m.group(2)
        elif m.group(3):
            qno = m.group(3)
        else:
            qno = m.group(4)
        qm = QUESTION_FIELD_RE.search(body)
        if not qm:
            continue
        dm = re.search(r"\*\*难度\*\*[：:]\s*(★+)([0-9]?)", body)
        stars = ""
        if dm:
            stars = "★" * (int(dm.group(2)) if dm.group(2) else len(dm.group(1)))
        out[qno] = {
            "text": qm.group(2).strip(),
            "summary": qm.group(1) == "简述",
            "stars": stars,
        }
    return out


def load_questions():
    return {short: parse_answer_md(name) for name, short, _slug in PAPERS}


def resolve_label(label: str):
    """`2025 春·走美 第 4 题` → (`2025 春·走美`, `4`)；失败返回 None。"""
    label = label.strip()
    # 新版统一显示为“2022-23 全国总测评 第二试 第 7 题”
    m = re.match(r"^(?P<short>.+?) 第(?P<trial>[一二])试 第 (?P<qno>\d+) 题$", label)
    if m:
        short = m.group("short").strip()
        trial = "一试" if m.group("trial") == "一" else "二试"
        if short in PAPER_ALIASES:
            short, prefix = PAPER_ALIASES[short]
            trial = prefix or trial
        return short, trial + m.group("qno")
    m = re.match(r"^(?P<short>.+?) 第 (?P<qno>.+?) 题$", label)
    if m:
        short, qno = m.group("short").strip(), m.group("qno").strip().replace(" ", "")
        if short in PAPER_ALIASES:
            short, prefix = PAPER_ALIASES[short]
            if prefix:
                return short, prefix + qno
        if qno.startswith("Q"):
            qno = qno[1:]
        return short, qno
    m = re.match(r"^(?P<short>.+?) Q(?P<qno>\d+)$", label)
    if m:
        short, qno = m.group("short").strip(), m.group("qno")
        if short in PAPER_ALIASES:
            short, _prefix = PAPER_ALIASES[short]
        return short, qno
    return None


def display_label(short: str, qno: str) -> str:
    m = re.match(r"^(一|二)试(\d+)$", qno)
    if m:
        trial = "第一试" if m.group(1) == "一" else "第二试"
        return f"{short} {trial} 第 {m.group(2)} 题"
    return f"{short} 第 {qno} 题"


def sort_key(short: str, qno: str):
    paper = SHORT_ORDER.get(short, 999)
    m = re.match(r"^(一|二)试(\d+)$", qno)
    if m:
        return (paper, 0 if m.group(1) == "一" else 1, int(m.group(2)))
    return (paper, 0, int(qno) if qno.isdigit() else 999)


def link_for(short: str, qno: str) -> str:
    return f"exam/{SHORT2SLUG[short]}.html#{anchor_for_no(qno)}"


def parse_section(section: str):
    """拆出一个知识点 section 里的真题条目与人工补充条目。

    同时支持旧版 `- **2025 春·走美 第 4 题**：点评（★★★）` 和新版
    `### 真题 1｜…（★★★）` 块，因此脚本可以重复运行而不会丢内容。
    """
    entries, extras = [], []

    if "### 真题 " in section:
        parts = re.split(
            r"^### 真题 \d+｜(?P<label>.+?)(?:（(?P<stars>★+)）)?$",
            section, flags=re.M,
        )
        # parts = [前导, label1, stars1, body1, label2, stars2, body2, ...]
        for i in range(1, len(parts), 3):
            label = parts[i].strip()
            stars = parts[i + 1] or ""
            body = parts[i + 2]
            parsed = resolve_label(label)
            if not parsed:
                extras.append(f"- **{label}**")
                continue
            note = ""
            nm = re.search(r"\*\*思路与点评\*\*：(.+?)(?=\n\n\*\*解答\*\*|\Z)", body, re.S)
            if nm:
                note = " ".join(nm.group(1).split()).strip()
            entries.append({
                "short": parsed[0],
                "qno": parsed[1],
                "label": display_label(parsed[0], parsed[1]),
                "stars": stars,
                "note": note,
                "old": "",
            })

    extra_region = section
    if "### 真题 " in section:
        extra_region = section.split("#### 同类题型补充", 1)[1] \
            if "#### 同类题型补充" in section else ""
    for line in extra_region.splitlines():
        m = BULLET_RE.match(line)
        if not m:
            continue
        label = m.group("label").strip()
        rest = m.group("rest")
        if label == "同类题型":
            extras.append(line)
            continue
        parsed = resolve_label(label)
        if not parsed:
            extras.append(line)
            continue
        if "### 真题 " in section:
            continue  # 新版 section 已处理过，避免把内嵌 bullet 当旧索引
        note = rest.lstrip("：: ").strip()
        stars = ""
        sm = STARS_RE.search(note)
        if sm:
            stars = sm.group("stars")
            note = note[:sm.start()].rstrip()
        entries.append({
            "short": parsed[0],
            "qno": parsed[1],
            "label": display_label(parsed[0], parsed[1]),
            "stars": stars,
            "note": note,
            "old": line,
        })
    return entries, extras


def render_section(entries, extras, questions) -> tuple[str, list[str]]:
    problems = []
    entries = sorted(entries, key=lambda e: sort_key(e["short"], e["qno"]))
    # 同一道题在同一个知识点下只保留一条（以题面最新为准）
    seen = set()
    unique = []
    for e in entries:
        key = (e["short"], e["qno"])
        if key in seen:
            problems.append(f"重复条目已合并：{e['label']}")
            continue
        seen.add(key)
        unique.append(e)

    lines = [SECTION, ""]
    if unique:
        lines.append("> 下列真题按原卷顺序排列；题面照录自 `exam/answers/`，"
                     "点击「查看完整解答」可直达对应题目。")
    else:
        lines.append("> 本考点在现有六年级竞赛资料中暂无单题标注的真题；"
                     "以下为同类题型补充。")
    lines.append("")
    for idx, e in enumerate(unique, 1):
        qrec = questions.get(e["short"], {}).get(e["qno"])
        if not qrec or not qrec["text"]:
            problems.append(f"未找到题面：{e['label']}")
            continue
        stars = qrec.get("stars") or e["stars"]
        star_text = f"（{stars}）" if stars else ""
        lines.append(f"### 真题 {idx}｜{e['label']}{star_text}")
        lines.append("")
        lines.append(f"**题目**：{qrec['text']}")
        lines.append("")
        if e["note"]:
            lines.append(f"**思路与点评**：{e['note']}")
            lines.append("")
        label = "查看完整解答" if not qrec["summary"] else "查看完整解答（原卷扫描件整理）"
        lines.append(f"**解答**：[{label} →]({link_for(e['short'], e['qno'])})")
        lines.append("")
    if extras:
        lines.append("#### 同类题型补充（非单题真题）")
        lines.append("")
        lines.extend(extras)
        lines.append("")
    lines.append("> 题目与解答均来自 `exam/answers/` 对应试卷文件；"
                 "跨卷汇总见 `exam/SUMMARY.md`。")
    lines.append("")
    return "\n".join(lines), problems


def scope_files(use_all: bool):
    files = {}
    for path in sorted((ROOT / "content").glob("*/*.md")):
        if not use_all:
            if not re.match(r"content/(?:0[6-9]|1[0-2])-", str(path.relative_to(ROOT))):
                continue
        files[path.resolve()] = path
    if not use_all:
        curriculum = yaml.safe_load((ROOT / "content" / "curriculum.yaml").read_text(encoding="utf-8"))
        for board in curriculum.get("boards", []):
            if board.get("key") != "oly":
                continue
            for domain in board.get("domains", []):
                for topic in domain.get("topics", []):
                    cid = topic.get("content")
                    if not cid:
                        continue
                    for path in (ROOT / "content").glob("*/*.md"):
                        raw = path.read_text(encoding="utf-8")
                        m = re.search(r"^id:\s*(\S+)\s*$", raw, re.M)
                        if m and m.group(1) == cid:
                            files[path.resolve()] = path
                            break
    return list(files.values())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验与报告，不写入")
    ap.add_argument("--all", action="store_true", help="处理全站所有知识点")
    args = ap.parse_args()

    questions = load_questions()
    files = scope_files(args.all)
    problems = []
    changed = 0
    for path in files:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT)
        if SECTION in text:
            m = SECTION_RE.search(text)
            if not m:
                problems.append(f"{rel}: 找到 section 标题但无法定位范围")
                continue
            section = m.group(0).lstrip("\n")
            entries, extras = parse_section(section)
            if not entries and not extras:
                if "暂无直接标注" in section:
                    continue
                problems.append(f"{rel}: 真题 section 为空")
                continue
            new_section, probs = render_section(entries, extras, questions)
            problems.extend(f"{rel}: {p}" for p in probs)
            new_text = text[:m.start()] + "\n" + new_section + text[m.end():]
        else:
            # 尚无 section 的知识点：把空占位放在速查卡前（与现有位置一致）
            marker = "<!-- card:auto -->"
            if marker not in text:
                marker = "## 例题"
            if marker not in text:
                problems.append(f"{rel}: 找不到插入位置")
                continue
            placeholder = (
                f"{SECTION}\n\n"
                "> 现有六年级竞赛资料中暂无直接标注到本题的真题；"
                "可先浏览 [竞赛真题总览](exam/index.html)，后续补入。\n\n"
            )
            new_text = text.replace(marker, placeholder + marker, 1)
        if args.check:
            if new_text != text:
                changed += 1
        else:
            if new_text != text:
                path.write_text(new_text, encoding="utf-8")
                changed += 1

    print(f"范围：{len(files)} 个知识点；"
          f"{'将改动' if args.check else '已改动'} {changed} 个")
    if problems:
        print(f"发现 {len(problems)} 个需人工确认的点：")
        for p in problems:
            print("  -", p)
    else:
        print("未发现未映射/重复/缺失题面的条目。")


if __name__ == "__main__":
    main()
