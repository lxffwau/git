# news-factcheck-briefing

> 先核事实，再成稿 —— 一个把混乱素材变成**经得起核对**的中文 PDF 汇报的 Agent Skill。

一个 WorkBuddy / Claude Code 兼容的 Agent Skill。它从本地素材中批量提取要点，逐条核对发生时间与真实性，精简改写为无歧义条目，再按**领域**或**时间**（可单选、可双选）编排，输出可直接打印的中文 PDF。

最初为思政小组时政播报而写，现已通用化，适用于任何"先核事实再成稿"的场景。

---

## 目录

- [特性](#特性)
- [适用场景](#适用场景)
- [安装](#安装)
- [快速开始](#快速开始)
- [事件库格式](#事件库格式)
- [核校规则](#核校规则)
- [输出说明](#输出说明)
- [注意事项](#注意事项)
- [常见问题](#常见问题)
- [项目结构](#项目结构)
- [设计来源](#设计来源)
- [许可证](#许可证)

---

## 特性

- **素材广吃**：txt / md / docx / 图片截图 / 网页，逐条提取不遗漏
- **原子化核对**：一个句子含多个事实就拆成多个单元，分别取证，不打包带过
- **五类裁定**：`ok` 属实 / `corrected` 已更正 / `out_of_range` 范围外 / `unverified` 存疑 / `false` 失实
- **来源分级**：T0 一手原始 → T1 权威机构 → T2 主流二手 → T3 社交/AI 生成，交叉印证要求独立来源
- **双维度可选**：`--layout domain | time | both`，领域版按可配置分组，时间版按发生日期
- **中文 PDF**：Edge 无头模式打印 HTML，无需 reportlab / weasyprint，中文渲染正常
- **核校留痕**：正文标注更正/存疑，文末附完整《时间核校与取舍说明》，可审计

## 适用场景

| 场景 | 例子 |
|---|---|
| 时政播报 | 思政小组一周时政要点，按领域+时间双版本输出 |
| 新闻简报 | 每日要闻抓取后核实真伪，按主题分类 |
| 政策梳理 | 新规文件逐条核对生效日期与条文 |
| 竞品情报 | 竞品发布动态核实，按产品/时间编排 |
| 学术资料 | 论文引用、数据来源的真实性核对 |
| 项目纪要 | 会议记录里的事实澄清与成稿 |

## 安装

把整个 `news-factcheck-briefing/` 目录放到 skills 目录：

| 平台 | 路径 |
|---|---|
| WorkBuddy | `~/.workbuddy/skills/news-factcheck-briefing/` |
| Claude Code | 项目的 `.claude/skills/` 或全局 skills 目录 |

重启或新开会话后，通过描述中的触发词自动调用（如"核对时间做时政播报""按领域整理成 PDF""资料核对成稿"）。

**环境要求**：

- Python 3（仅用标准库，无第三方依赖）
- Microsoft Edge（用于 HTML → PDF；无 Edge 时可用 `--no-pdf` 只出 HTML）
- 联网（核对阶段需要搜索权威来源）

## 快速开始

### 方式一：触发 skill（推荐）

在对话里说：

> "把这批素材核对时间后按领域整理成 PDF"

skill 会引导六步：确认范围 → 采集素材 → 逐条核对 → 精简改写 → 填事件库 → 生成验证。

### 方式二：直接跑脚本

```bash
# 1. 复制模板并填写
cp assets/events_template.json events.json
# 编辑 events.json，填入 meta 和 events

# 2. 生成（三种 layout 任选）
python scripts/build_briefing.py events.json --outdir ./out --layout domain   # 只出领域版
python scripts/build_briefing.py events.json --outdir ./out --layout time     # 只出时间版
python scripts/build_briefing.py events.json --outdir ./out --layout both     # 两版都出

# 3. 无 Edge 或只要 HTML
python scripts/build_briefing.py events.json --outdir ./out --layout both --no-pdf
```

输出：`out/汇报_领域版.pdf/.html`、`out/汇报_时间版.pdf/.html`。

## 事件库格式

`events.json` 结构见 [`assets/events_template.json`](assets/events_template.json)。核心字段：

### meta

| 字段 | 说明 | 示例 |
|---|---|---|
| `report_title` | 报头标题 | `"时政播报"` / `"AI 行业动态核对"` |
| `kicker` | 眉题 | `"思政小组 · 时政播报"` |
| `range` | 核对区间 | `"2026年11月26日—12月1日"` |
| `compiled_by` | 页脚署名 | `"思政小组 · 2026年12月1日编制"` |
| `audit_summary` | 核校结论摘要 | `"已核对，1处笔误已更正"` |
| `default_layout` | 不传 `--layout` 时的默认值 | `"domain"` / `"time"` / `"both"` |
| `domain_groups` | 领域版分组映射（key=组名，value=domain 标签数组） | 见模板 |
| `domain_subtitle` / `time_subtitle` | 两版副标题 | 可选 |

### events

每条事件：

```json
{
  "date": "2026-11-28",
  "domain": "社会",
  "title": "兴平卖惨骗捐案通报",
  "fact": "陕西兴平通报……4人被逮捕，86名学生已分流安置。",
  "status": "corrected",
  "note": "原素材记为12月28日，经核实官方通报发布于11月28日。"
}
```

| 字段 | 必填 | 说明 |
|---|---|---|
| `date` | ✅ | `YYYY-MM-DD`，用于排序和星期核对 |
| `domain` | ✅ | 细标签，须出现在 `meta.domain_groups` 的某个数组里，否则归入"其他" |
| `title` | ✅ | 极简标题 |
| `fact` | ✅ | 精简后的一句话事实 |
| `status` | ✅ | `ok` / `corrected` / `out_of_range` / `unverified` / `false` |
| `note` | 建议 | `status != ok` 时写明原因和依据 |

`audit_notes` 是 `[[标题, 说明], ...]` 数组，`excluded` 是未纳入正刊的条目字符串数组。

## 核校规则

完整规则见 [`references/factcheck-rules.md`](references/factcheck-rules.md)。要点：

1. **先核对，后成稿**：任何条目写入汇报前必须过核查流程
2. **原子化**：一句多事实拆开分别核查
3. **区分"无证据"与"有反证"**：前者标 `unverified`，后者才标 `false`
4. **独立来源 ≠ 多个链接**：同一通稿被十家转载仍算一个来源
5. **时间硬核对**：用 `datetime` 算星期，不心算；同题多源分属不同日期要分别标注
6. **专项排查**：张冠李戴、幻觉引文、数字漂移、过时为真

## 输出说明

每版 PDF 包含：

- **报头**：标题 + 副标题 + 核对区间
- **核校结论摘要**：一句话说明更正/范围外/存疑数量
- **正文**：按领域（可配置分组）或按日期（每天标星期）分组
- **状态徽标**：`status != ok` 的条目用不同边框色和徽标标出，并显示 `note`
- **附：时间核校与取舍说明**：逐条列出更正、范围外、存疑、日期核对
- **未纳入素材**：来源存疑或无日期的条目备查

## 注意事项

**务必阅读**：

1. **Edge 路径**：脚本自动探测 `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe` 和 `C:\Program Files\Microsoft\Edge\Application\msedge.exe`。非 Windows 或自定义安装位置时用 `--edge /path/to/msedge.exe` 指定，或用 `--no-pdf` 只出 HTML 再自行打印。
2. **临时 profile**：脚本每次用系统临时目录创建唯一 Edge profile，用完即删。输出目录不会残留 `_edge_tmp_profile`。若杀毒软件拦截临时目录，需放行。
3. **中文标题路径**：Edge 的 `file:///` URL 必须带盘符，脚本已转绝对路径。不要手工改成相对路径，否则报 `ERR_FILE_NOT_FOUND`。
4. **示例数据是占位**：`assets/events_template.json` 里的事件是演示用的虚构条目，正式使用必须替换。
5. **核对要联网**：取证阶段需要 WebSearch / WebFetch。无法联网时，宁可标 `unverified`，不要臆断为真。
6. **权威来源优先**：政府官网、新华社、央视等 T0/T1 来源优先于公众号、微语报、短视频截图（T3）。
7. **涉台港澳表述**：遵循一个中国原则，使用"中国台湾地区""中国香港""中国澳门"等规范表述。
8. **PDF 大小**：大量条目时 PDF 可能达数百 KB 至数 MB，属正常。
9. **不在仓库存放真实素材**：本仓库只存 skill 源码和模板，`.gitignore` 已排除生成的 `汇报_*.pdf/html`。

## 常见问题

**Q：没有 Edge 怎么办？**
A：用 `--no-pdf` 生成 HTML，再用任意浏览器打印为 PDF；或安装 Microsoft Edge。

**Q：领域分组怎么改？**
A：改 `meta.domain_groups`，key 是显示组名，value 是 domain 标签数组。事件的 `domain` 不在任何数组里会归入"其他"。

**Q：只想出一种版本？**
A：`--layout domain` 或 `--layout time`。不传则用 `meta.default_layout`。

**Q：`status` 该填什么？**
A：核实无误 `ok`；有误且已查到正确值 `corrected`；日期在区间外 `out_of_range`；查不到权威来源 `unverified`；有权威反证 `false`。

**Q：为什么同一事件出现两次？**
A：同题多源分属不同日期时应分别标注，不要混用。正文会显示两处并注明日期。

## 项目结构

```
news-factcheck-briefing/
├── SKILL.md                       # skill 主流程（触发条件、六步法、输出结构）
├── README.md                      # 本文件
├── LICENSE                        # MIT
├── .gitignore
├── assets/
│   └── events_template.json       # 事件库模板（含时政分组示例）
├── references/
│   └── factcheck-rules.md         # 核查规则（原子化、五类裁定、来源分级、四类失真）
└── scripts/
    ├── build_briefing.py          # 事件库 JSON → HTML → PDF，--layout 可选
    └── extract_docx.py            # docx 纯文本提取（无第三方依赖）
```

## 设计来源

流程来自思政小组时政播报实战。核查规则吸收了四个开源 skill 的设计：

- [`findscripter/everything-skills`](https://github.com/findscripter/everything-skills) → `fact-checking`：断言原子化、五类裁定、来源打分、四类失真
- [`johnalbertini14-glitch/fact-checker`](https://skillmd.com/skills/johnalbertini14-glitch/fact-checker)：置信度与来源四级
- [`huytran1120/vie-agentic-skills`](https://github.com/huytran1120/vie-agentic-skills) → `fact-check-x-unified`：未核验草案与已核验结论分离、阶段门禁
- OSINT Fact Checker（TRAE 社区）：多源独立验证、反向证伪

## 许可证

MIT © lxffwau
