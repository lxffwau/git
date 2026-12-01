# -*- coding: utf-8 -*-
"""从 docx 提取纯文本，无第三方依赖。

用法：python extract_docx.py <file.docx> [-o out.txt]
"""
import sys, zipfile, argparse
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def extract(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    root = ET.fromstring(xml)
    body = root.find(f"{W}body")
    lines = []
    if body is None:
        return ""
    for p in body.findall(f"{W}p"):
        text = "".join(t.text or "" for t in p.iter(f"{W}t"))
        if text.strip():
            lines.append(text)
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("docx")
    ap.add_argument("-o", "--output")
    args = ap.parse_args()
    text = extract(args.docx)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"已写入 {args.output}（{len(text)} 字符）")
    else:
        print(text)
