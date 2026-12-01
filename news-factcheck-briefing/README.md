# news-factcheck-briefing

一个 WorkBuddy / Claude Code 兼容的 Agent Skill：从素材中逐条核对事实与时间，精简改写，再按领域或时间编排输出中文 PDF 汇报。

## 能做什么

- 采集 txt / docx / 图片截图 / 网页里的条目
- 逐条核对发生时间与真实性，做**原子化拆分**与五类裁定（属实 / 已更正 / 范围外 / 存疑 / 失实）
- 精简改写为无歧义条目（一句一事、主语明确、数字带单位）
- 按用户选定维度排版：**领域版 / 时间版 / 两版**（`--layout` 可选）
- 用 Edge 无头模式把 HTML 打成中文 PDF，无需 reportlab/weasyprint

## 适用场景

时政播报、新闻简报、政策梳理、竞品情报、学术资料核对、项目/会议纪要成稿、舆情汇总——任何"先核事实再成稿"的任务。

## 安装

把整个 `news-factcheck-briefing/` 目录放到：

- WorkBuddy：`~/.workbuddy/skills/news-factcheck-briefing/`
- Claude Code：项目的 `.claude/skills/` 或全局 skills 目录

重启后即可通过描述中的触发词自动调用。

## 用法

触发 skill 后，它按六步走：确认范围与输出形态 → 采集素材 → 逐条核对 → 精简改写 → 填事件库 → 生成验证。

核心生成脚本也可单独调用：

```bash
python scripts/build_briefing.py events.json --outdir ./out --layout domain   # 只出领域版
python scripts/build_briefing.py events.json --outdir ./out --layout time     # 只出时间版
python scripts/build_briefing.py events.json --outdir ./out --layout both     # 两版都出
```

`events.json` 结构见 `assets/events_template.json`。报头标题、领域分组、副标题都在 `meta` 里配置。

## 设计来源

流程来自思政小组时政播报实战。核查规则吸收了四个开源 skill 的设计：

- `findscripter/everything-skills` → `fact-checking`：断言原子化、五类裁定、来源打分、四类失真
- `johnalbertini14-glitch/fact-checker`：置信度与来源四级
- `huytran1120/vie-agentic-skills` → `fact-check-x-unified`：未核验草案与已核验结论分离、阶段门禁
- OSINT Fact Checker（TRAE 社区）：多源独立验证、反向证伪

## 许可证

MIT
