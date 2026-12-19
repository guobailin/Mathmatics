# Mathmatics

小学数学知识库（课内 1–6 年级 + 小学奥数）：按知识点组织，支持查询、打印、微信小程序访问，可持续增补。

> 质量状态（2026-11-08）：249/249 知识点正文与例题首轮审校已完成；课程标准逐条映射、12册教材逐册逐单元纸本核验、107条独立卡片逐卡专项审计仍在推进。详见 QUALITY_AUDIT.md、CURRICULUM_COVERAGE.md 和 CARD_AUDIT.md。

## 目录

- `DESIGN.md` — 总体设计方案
- `QUALITY_AUDIT.md` — 数学与教学质量审查报告
- `AUDIT_REGISTER.csv` — 249 个知识点逐项审查台账
- `CURRICULUM_COVERAGE.md` — 课程覆盖矩阵
- `CARD_AUDIT.md` — 速查卡质量审查
- `CONSISTENCY_AUDIT.md` — 正文、独立卡片、小程序三端一致性审查
- `CONSISTENCY_MATRIX.csv` — 249 个知识点三端映射矩阵
- `CONSISTENCY_ISSUES.csv` — 一致性问题与处理记录
- `exam/SOURCE_AUDIT.md` — 竞赛/测评资料来源审计（19份资料、497题，官方原始来源认证状态）
- `exam/SOURCE_REGISTER.csv` — 逐份资料来源证据登记
- `analysis/` — 本轮「小学奥数」真题区更新的模块解读（`analysis/olympiad/`）、模块审计与最终复核（`analysis/qa/`）
- `content/` — 唯一数据源：知识点 Markdown（YAML 元数据 + 讲解 + 例题）+ `curriculum.yaml` 课程大纲
- `templates/` — 新知识点模板
- `tools/build.py` — 构建工具：校验覆盖矩阵 → 索引 → 打印页 → 网页版 → 小程序数据
- `tools/enrich_exam_sections.py` — 把知识点「竞赛真题中的考察」从索引补成“题面 + 解题链接”
- `tools/check_exam_links.py` — 校验奥数真题区题面、解题链接与真题页锚点
- `dist/` — 构建产物（打印 HTML、网页版、小程序数据包）
- `miniprogram/` — 微信小程序源码（数据在 `miniprogram/data/`，由构建自动同步）
- `h5-preview/` — 小程序 H5 效果预览（近似版，`npm run dev` 启动本地预览）
- `delivery/` — 小程序静态编译证据包；`delivery/cards/` 另有 3 张 12×18 cm 可打印知识卡（中线定理 / 重心 / 圆排列公式）
- `参考讲义/` — 原始讲义素材

## 使用

```bash
python3 tools/build.py          # 校验 + 全量构建
python3 tools/build.py --check  # 只校验
python3 tools/check_exam_links.py  # 校验真题题面、链接与锚点（需先构建）
```

- 查询/浏览：打开 `dist/web/index.html`。首页是按「年级 → 领域 → 知识点」组织的知识地图（1–6 年级 + 奥数），支持搜索与状态筛选。
- 奥数专题按竞赛难度编排：每个知识点含 4 道 ★4–★7 例题，讲解含模型推导、高级变形与竞赛视角；课内知识点保持 2–4 道 ★3–★5 例题。
- 每个奥数知识点的「竞赛真题中的考察」已升级为：按原卷顺序列出题面、保留原有思路点评，并给出直达真题页对应题目的「查看完整解答」链接（117 个知识点、724 条真题引用、390 道不重复题目）。
- 打印：打开 `dist/print/<模块>.html`，浏览器 Cmd+P 出 PDF
- 12×18 cm 知识卡：打开 `delivery/cards/geometry-median-centroid-and-circular-permutation-12x18.html`，或直接打印同目录 PDF（3 页 = 3 张卡，按「实际大小 100%」打印）；详见 `delivery/cards/README.md`
- 小程序：微信开发者工具导入 `miniprogram/` 目录（选测试号即可预览；命令行调用需在 工具→设置→安全设置 中开启"服务端口"）
- H5 预览：`cd h5-preview && npm run dev`（或 `python3 tools/build_h5_preview.py` 重新生成）

## 竞赛真题区维护

- 真题索引的批量回填：`python3 tools/enrich_exam_sections.py`（默认只处理小学奥数板块；`--check` 只校验，`--all` 处理全站）。
- 回填后需重新构建并校验：`python3 tools/build.py && python3 tools/check_exam_links.py`。
- 链接规则与锚点格式见 `exam/README.md`；本轮解读与审计见 `analysis/olympiad/`。
- `tools/build_exam_index.py` 是旧的“摘要列表”写回脚本，会覆盖手工点评和同类题型；非必要不要运行，如运行请先备份，并在之后重新执行 `tools/enrich_exam_sections.py`。

## 增补知识点

```bash
cp templates/knowledge-point.md "content/<模块目录>/新知识点.md"
# 编辑内容，并把该知识点挂入 content/curriculum.yaml 对应年级/领域
python3 tools/build.py
```

`content/curriculum.yaml` 维护「年级 → 领域 → 知识点」大纲；大纲中 `content: null` 表示已列入地图、内容待补充。构建会校验每个知识点都已挂入大纲。

规则详见 `content/README.md`。

## 部署（GitHub Pages）

网页版、打印页与奥数速查卡由 GitHub Actions 自动构建部署；修改内容后推送到 main 会自动刷新。

```bash
bash tools/deploy_gh_pages.sh               # 构建 + 部署（约 1 分钟生效）
bash tools/deploy_gh_pages.sh --skip-build  # dist/ 已是最新时只部署
```

- 网页版（知识地图）：https://guobailin.github.io/Mathmatics/
- 奥数速查卡：https://guobailin.github.io/Mathmatics/cards/
- 速查卡 PDF：https://guobailin.github.io/Mathmatics/cards/cards.pdf
- 打印页：https://guobailin.github.io/Mathmatics/print/m01.html（m01–m12 共 12 个模块）
- 公式库 KaTeX 已本地化到 `assets/katex/`（构建时自动拷入 `dist/web` 与 `dist/print`），三端均不依赖外网 CDN
- 脚本会自动选择带 `pyyaml` + `markdown-it-py` 的 Python；也可 `PYTHON=/path/to/python3 bash tools/deploy_gh_pages.sh` 指定解释器
