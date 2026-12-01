# -*- coding: utf-8 -*-
"""从事件库 JSON 生成 HTML 汇报，并用 Edge 无头模式打印为 PDF。

用法：
  python build_briefing.py <events.json> --outdir <dir> [--layout domain|time|both]
                           [--edge /path/to/msedge.exe] [--no-pdf]

layout:
  domain  只出「领域版」
  time    只出「时间版」
  both    两版都出（默认，可用 meta.default_layout 覆盖）
"""
import os, sys, json, html, argparse, subprocess
from collections import OrderedDict

WEEK_CN = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]

STATUS_BADGE = {
    "ok": "", "corrected": "已更正", "out_of_range": "范围外",
    "unverified": "存疑", "false": "失实",
}

CSS = r"""
@page { size: A4; margin: 16mm 15mm 15mm 15mm; }
* { box-sizing: border-box; }
body { font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
  color: #1a1a1a; font-size: 10.5pt; line-height: 1.62; margin: 0; }
.masthead { border-bottom: 2.5pt solid #b01b1b; padding-bottom: 8pt; margin-bottom: 4pt; }
.kicker { color: #b01b1b; font-size: 9pt; letter-spacing: 2pt; font-weight: 700; }
h1 { font-size: 20pt; margin: 4pt 0 2pt; color: #111; letter-spacing: 1pt; }
.sub { color: #555; font-size: 9.5pt; margin-bottom: 2pt; }
.auditlead { background: #fff8f2; border-left: 3pt solid #d9822b; padding: 7pt 10pt;
  margin: 10pt 0 4pt; font-size: 9pt; color: #5a3a1a; }
.auditlead b { color: #b01b1b; }
h2 { font-size: 12.5pt; color: #b01b1b; margin: 14pt 0 6pt; padding: 3pt 8pt;
  border-left: 4pt solid #b01b1b; background: #faf0f0; page-break-after: avoid; }
.item { page-break-inside: avoid; margin: 0 0 6pt; padding: 5pt 8pt;
  border: 0.6pt solid #e6e6e6; border-radius: 4pt; background: #fff; }
.item.flag-corrected { border-left: 3pt solid #d9822b; background: #fffaf5; }
.item.flag-out_of_range, .item.flag-unverified, .item.flag-false { opacity: .72; }
.meta { font-size: 8.5pt; color: #888; margin-bottom: 2pt; }
.tag { display: inline-block; background: #b01b1b; color: #fff; border-radius: 3pt;
  padding: .5pt 6pt; font-size: 8pt; margin-right: 6pt; }
.badge { display: inline-block; border: .6pt solid #d9822b; color: #b0560b; border-radius: 3pt;
  padding: .5pt 5pt; font-size: 7.5pt; margin-left: 5pt; }
.ttl { font-weight: 700; font-size: 10.5pt; color: #111; }
.fact { margin-top: 2pt; font-size: 10pt; color: #333; }
.note { margin-top: 3pt; font-size: 8.5pt; color: #b0560b; }
.audit { margin-top: 16pt; border-top: 1.5pt solid #ccc; padding-top: 8pt; }
.audit h2 { background: #f5f5f5; color: #333; border-left-color: #666; }
.audit-row { margin-bottom: 5pt; font-size: 9pt; page-break-inside: avoid; }
.audit-row .k { font-weight: 700; color: #b01b1b; }
.audit-row .v { color: #444; }
.excl { font-size: 8.5pt; color: #666; margin-top: 6pt; padding: 6pt 8pt; background: #f7f7f7; }
.excl li { margin-bottom: 2pt; }
.foot { margin-top: 12pt; border-top: 1pt solid #ddd; padding-top: 5pt;
  font-size: 8pt; color: #999; text-align: center; }
"""


def weekday(date_str):
    import datetime
    try:
        y, m, d = map(int, date_str.split("-"))
        return WEEK_CN[datetime.date(y, m, d).weekday()]
    except Exception:
        return ""


def esc(s):
    return html.escape(str(s) if s is not None else "")


def item_html(e, show_domain=True):
    date = e.get("date", "")
    short = f"{date[5:7]}月{date[8:]}日" if len(date) >= 10 else date
    meta = f"{short} {weekday(date)}"
    tag = f'<span class="tag">{esc(e.get("domain",""))}</span>' if show_domain else ""
    badge = ""
    if e.get("status", "ok") != "ok":
        badge = f'<span class="badge">{STATUS_BADGE.get(e["status"],"")}</span>'
    note = ""
    if e.get("note"):
        label = "核校" if e["status"] != "unverified" else "说明"
        note = f'<div class="note">{label}：{esc(e["note"])}</div>'
    flag = f'flag-{e["status"]}' if e.get("status", "ok") != "ok" else ""
    return f"""<div class="item {flag}"><div class="meta">{tag}{meta}{badge}</div>
<div class="ttl">{esc(e.get('title',''))}</div>
<div class="fact">{esc(e.get('fact',''))}</div>{note}</div>"""


def audit_html(data, events):
    notes = data.get("audit_notes", [])
    rows = "".join(
        f'<div class="audit-row"><span class="k">【{esc(k)}】</span>'
        f'<span class="v">{esc(v)}</span></div>' for k, v in notes)
    excl = "".join(f"<li>{esc(x)}</li>" for x in data.get("excluded", []))
    total = len([e for e in events if e.get("status") in ("ok", "corrected")])
    exc_block = ""
    if data.get("excluded"):
        exc_block = (f'<div class="excl"><b>未纳入正刊的素材：</b><ul>{excl}</ul></div>')
    return f"""<div class="audit"><h2>附：时间核校与取舍说明</h2>
<div class="audit-row" style="color:#333;">正刊共收录 <b>{total}</b> 条经核实要点。
{esc(data.get('meta',{}).get('range',''))}</div>{rows}{exc_block}</div>"""


def head(meta, title, subtitle):
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<title>{esc(title)}</title><style>{CSS}</style></head><body>
<div class="masthead"><div class="kicker">{esc(meta.get('kicker','时政播报'))}</div>
<h1>{esc(title)}</h1><div class="sub">{esc(subtitle)} ｜ 区间：{esc(meta.get('range',''))}</div></div>
<div class="auditlead"><b>核校结论：</b>{esc(meta.get('audit_summary','已逐条核对事实与时间，详见文末核校说明。'))}</div>"""


def build_domain(data):
    meta = data["meta"]
    groups = OrderedDict((g, []) for g in meta.get("domain_groups", {}))
    other = "其他"
    for e in data["events"]:
        if e.get("status") in ("out_of_range", "unverified", "false"):
            continue
        dom = e.get("domain", "")
        target = next((g for g, members in meta.get("domain_groups", {}).items()
                       if dom in members), other)
        groups.setdefault(target, []).append(e)
    body = ""
    for g, items in groups.items():
        if not items:
            continue
        items = sorted(items, key=lambda e: e.get("date", ""))
        body += f"<h2>{esc(g)}（{len(items)}条）</h2>"
        for e in items:
            body += item_html(e, show_domain=True)
    excluded = [e for e in data["events"] if e.get("status") in ("out_of_range", "unverified", "false")]
    if excluded:
        body += "<h2>范围外 / 存疑事件（备查）</h2>"
        for e in excluded:
            body += item_html(e, show_domain=True)
    base = meta.get("report_title", "事实核对汇报")
    return (head(meta, f"{base} · 领域版", meta.get("domain_subtitle", "按领域分类编排")) + body
            + audit_html(data, data["events"])
            + f'<div class="foot">{esc(meta.get("compiled_by",""))} ｜ 领域版</div></body></html>')


def build_time(data):
    meta = data["meta"]
    groups = OrderedDict()
    for e in data["events"]:
        groups.setdefault(e.get("date", ""), []).append(e)
    body = ""
    for date in sorted(groups):
        items = groups[date]
        short = f"{date[5:7]}月{date[8:]}日" if len(date) >= 10 else date
        body += f"<h2>{short} · {weekday(date)}（{len(items)}条）</h2>"
        for e in items:
            body += item_html(e, show_domain=True)
    base = meta.get("report_title", "事实核对汇报")
    return (head(meta, f"{base} · 时间版", meta.get("time_subtitle", "按发生日期编排")) + body
            + audit_html(data, data["events"])
            + f'<div class="foot">{esc(meta.get("compiled_by",""))} ｜ 时间版</div></body></html>')


def find_edge(explicit=None):
    if explicit and os.path.exists(explicit):
        return explicit
    for p in [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]:
        if os.path.exists(p):
            return p
    return None


def to_pdf(edge, html_path, pdf_path):
    # Edge 的 file:// URL 必须带盘符，故一律转绝对路径
    html_abs = os.path.abspath(html_path)
    pdf_abs = os.path.abspath(pdf_path)
    # 每次用系统临时目录里唯一且纯净的 profile：避免相对路径、中文路径、
    # 上一次残留占用导致的 "无法创建数据目录" 弹窗，用完即删不留垃圾。
    import tempfile, shutil
    profile = tempfile.mkdtemp(prefix="wb_edge_pdf_")
    cmd = [edge, "--headless=new", "--disable-gpu", f"--user-data-dir={profile}",
           "--no-pdf-header-footer", f"--print-to-pdf={pdf_abs}",
           "file:///" + html_abs.replace("\\", "/")]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    finally:
        for _ in range(3):
            try:
                shutil.rmtree(profile, ignore_errors=False)
                break
            except Exception:
                import time
                time.sleep(0.5)
        else:
            shutil.rmtree(profile, ignore_errors=True)
    ok = os.path.exists(pdf_abs) and os.path.getsize(pdf_abs) > 1000
    if ok:
        print(f"OK   {os.path.basename(pdf_abs)} ({os.path.getsize(pdf_abs)//1024} KB)")
    else:
        print(f"FAIL {pdf_abs}\n{r.stderr[-800:]}")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("events_json")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--layout", choices=["domain", "time", "both"], default=None)
    ap.add_argument("--edge", default=None)
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()

    with open(args.events_json, encoding="utf-8") as f:
        data = json.load(f)
    os.makedirs(args.outdir, exist_ok=True)

    layout = args.layout or data.get("meta", {}).get("default_layout", "both")
    builds = []
    if layout in ("domain", "both"):
        builds.append(("领域版", build_domain(data)))
    if layout in ("time", "both"):
        builds.append(("时间版", build_time(data)))

    edge = None if args.no_pdf else find_edge(args.edge)
    if not args.no_pdf and not edge:
        print("找不到 Edge，请指定 --edge 或使用 --no-pdf 只生成 HTML")
        sys.exit(2)

    for name, content in builds:
        hp = os.path.join(args.outdir, f"汇报_{name}.html")
        with open(hp, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"HTML: {hp}")
        if edge:
            to_pdf(edge, hp, os.path.join(args.outdir, f"汇报_{name}.pdf"))


if __name__ == "__main__":
    main()
