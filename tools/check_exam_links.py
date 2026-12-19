#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验知识点「竞赛真题中的考察」的题面、链接与真题页锚点。

用法（先构建）：
    python3 tools/build.py
    python3 tools/check_exam_links.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "dist" / "web"
EXAM = ROOT / "exam" / "answers"

sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import enrich_exam_sections as enrich  # noqa: E402


def main() -> int:
    errors: list[str] = []

    # 1. 校验真题页：每道题都有唯一锚点
    anchors_by_page: dict[str, int] = {}
    for page in sorted((WEB / "exam").glob("*.html")):
        if page.name == "index.html":
            continue
        html = page.read_text(encoding="utf-8")
        ids = re.findall(r'<h3 id="(q[0-9-]+)">', html)
        anchors_by_page[page.name] = len(ids)
        if len(ids) != len(set(ids)):
            errors.append(f"{page.name}: 题目锚点重复")
        if not ids:
            errors.append(f"{page.name}: 没有任何题目锚点")

    # 2. 校验知识点正文里的链接都能落到真实锚点
    html = (WEB / "index.html").read_text(encoding="utf-8")
    links = set(re.findall(r'(exam/[^"\\]+\.html#q[0-9-]+)', html))
    if not links:
        errors.append("dist/web/index.html: 未发现任何真题链接")
    missing_pages = set()
    missing_anchors = set()
    for link in sorted(links):
        page, anchor = link.split("#", 1)
        target = WEB / page
        if not target.exists():
            missing_pages.add(page)
            continue
        if f'<h3 id="{anchor}">' not in target.read_text(encoding="utf-8"):
            missing_anchors.add(link)
    for page in sorted(missing_pages):
        errors.append(f"链接目标页不存在：{page}")
    for link in sorted(missing_anchors):
        errors.append(f"链接锚点不存在：{link}")

    # 3. 校验每个有真题索引的知识点：条目都有题面且都有链接
    checked = 0
    questions = enrich.load_questions()
    for path in enrich.scope_files(False):
        rel = str(path.relative_to(ROOT))
        text = path.read_text(encoding="utf-8")
        if text.count("```") % 2:
            errors.append(f"{rel}: 代码围栏数量为奇数，可能截断了题面/代码块")
        if "## 竞赛真题中的考察" not in text:
            continue
        section = text.split("## 竞赛真题中的考察", 1)[1].split("\n## ", 1)[0]
        if "暂无直接标注" in section:
            continue
        checked += 1
        blocks = re.split(r"^### 真题 \d+｜", section, flags=re.M)[1:]
        for block in blocks:
            head, _, body = block.partition("\n")
            m = re.match(r"^(?P<label>.+?)(?:（(?P<stars>★+)）)?$", head.strip())
            if not m:
                errors.append(f"{rel}: 真题标题无法解析：{head[:60]}")
                continue
            label = m.group("label").strip()
            stars = m.group("stars") or ""
            parsed = enrich.resolve_label(label)
            if not parsed:
                errors.append(f"{rel}: 真题标题无法映射：{label}")
                continue
            short, qno = parsed
            qrec = questions.get(short, {}).get(qno)
            if not qrec:
                errors.append(f"{rel}: 找不到真题原文：{label}")
                continue
            tm = re.search(r"\*\*题目\*\*：(.*?)(?=\n\n\*\*思路与点评\*\*|\n\n\*\*解答\*\*)", body, re.S)
            if not tm:
                errors.append(f"{rel}: 真题块缺少题面：{label}")
            elif tm.group(1).strip() != qrec["text"]:
                errors.append(f"{rel}: 题面与答案卷不一致：{label}")
            if qrec.get("stars") and stars != qrec["stars"]:
                errors.append(f"{rel}: 星级与答案卷不一致：{label}")
            if not re.search(r"\[[^\]]+\]\(exam/[-\w]+\.html#q[0-9-]+\)", block):
                errors.append(f"{rel}: 真题块缺少解题链接：{label}")
        if not blocks and "同类题型" not in text:
            errors.append(f"{rel}: 真题 section 有内容但没有真题块")

    print(f"真题页面：{len(anchors_by_page)} 个；唯一链接：{len(links)} 条；"
          f"检查知识点：{checked} 个")
    got = sum(anchors_by_page.values())
    print(f"真题锚点：{got} 个")
    if errors:
        print(f"FAIL：{len(errors)} 个问题")
        for e in errors[:50]:
            print("  -", e)
        return 1
    print("PASS：题面、链接、锚点全部对应。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
