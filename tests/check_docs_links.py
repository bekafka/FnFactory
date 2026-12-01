#!/usr/bin/env python3
"""检查仓内 Markdown 的相对链接是否存在。

只查本地相对路径（跳过 http(s)、mailto、绝对路径、带空格的占位符、锚点）。
用法：python3 tests/check_docs_links.py [仓库根]
"""

import glob
import os
import re
import sys

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def targets(root):
    files = glob.glob(os.path.join(root, "docs", "*.md"))
    for name in ("README.md", "AGENTS.md"):
        path = os.path.join(root, name)
        if os.path.exists(path):
            files.append(path)
    return files


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bad = []
    for f in sorted(targets(root)):
        for m in LINK.finditer(open(f, encoding="utf-8").read()):
            t = m.group(1).split("#")[0]
            if not t or t.startswith(("http", "mailto:", "/")) or "<" in t:
                continue
            if not os.path.exists(os.path.join(os.path.dirname(f), t)):
                bad.append(f"{os.path.relpath(f, root)} -> {t}")
    if bad:
        print("坏链：")
        print("\n".join(bad))
        return 1
    print(f"链接检查通过（{len(targets(root))} 个文件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
