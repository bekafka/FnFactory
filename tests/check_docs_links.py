#!/usr/bin/env python3
"""检查仓内文档的引用：

1. Markdown 相对链接是否存在（跳过 http(s)、mailto、绝对路径、带空格的占位符、锚点）。
2. 行内代码（反引号）里点名到的仓内路径是否存在，例如 `docs/06-排障.md`、
   `tools/fpk-builder/references/official-contract.md:146`。只检查看起来像本仓路径的词：
   以 docs/ specs/ templates/ tools/ tests/ examples/ .github/ 开头，或根目录
   README.md / AGENTS.md / CHANGELOG.md / Makefile / LICENSE；含占位符（<>{}$*…）、
   以 . 或 / 开头的词跳过。

用法：python3 tests/check_docs_links.py [仓库根]
"""

import glob
import os
import re
import sys

LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
CODE_SPAN = re.compile(r"`([^`\n]+)`")

PATH_ROOTS = ("docs/", "specs/", "templates/", "tools/", "tests/", "examples/", ".github/")
ROOT_FILES = {"README.md", "AGENTS.md", "CHANGELOG.md", "Makefile", "LICENSE"}
# 这些路径属于 FnDepot（应用仓）而不是本仓，文档里按应用仓根书写，跳过存在性检查
FOREIGN_PATHS = {"tools/add-app.py", "tools/verify.py", "tests/accept.sh"}
# 行内代码里的路径 token：允许中文文件名，但不含空白
TOKEN = re.compile(r"[^\s]+")
# 路径后可能跟行号 / 锚点（`foo.md:12`、`foo.md#3`）
LINE_SUFFIX = re.compile(r"(:\d+(-\d+)?|#.*)$")


def targets(root):
    files = glob.glob(os.path.join(root, "docs", "*.md"))
    files += glob.glob(os.path.join(root, "specs", "*.md"))
    for name in ("README.md", "AGENTS.md", os.path.join("templates", "README.md")):
        path = os.path.join(root, name)
        if os.path.exists(path):
            files.append(path)
    return files


def check_links(root, files):
    bad = []
    for f in sorted(files):
        text = open(f, encoding="utf-8").read()
        # 行内代码里的 `[a](b)` 是示例写法，不是 Markdown 链接
        text = CODE_SPAN.sub("", text)
        for m in LINK.finditer(text):
            t = m.group(1).split("#")[0]
            if not t or t.startswith(("http", "mailto:", "/")) or "<" in t:
                continue
            if not os.path.exists(os.path.join(os.path.dirname(f), t)):
                bad.append(f"{os.path.relpath(f, root)} -> {t}")
    return bad


def looks_like_repo_path(token):
    if any(ch in token for ch in "<>{}$*?…[]()") or "..." in token:
        return False
    if token.startswith((".", "/")):
        return False
    if token in FOREIGN_PATHS:
        return False
    if token in ROOT_FILES:
        return True
    return token.startswith(PATH_ROOTS)


def check_code_paths(root, files):
    bad = []
    for f in sorted(files):
        rel = os.path.relpath(f, root)
        for m in CODE_SPAN.finditer(open(f, encoding="utf-8").read()):
            for raw in TOKEN.findall(m.group(1)):
                # 去行号/锚点与常见尾随标点
                tok = LINE_SUFFIX.sub("", raw).strip(".,;:。").rstrip(".,;:。")
                if not looks_like_repo_path(tok):
                    continue
                if not os.path.exists(os.path.join(root, tok)):
                    bad.append(f"{rel} -> `{tok}`")
    return bad


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = targets(root)
    bad = check_links(root, files) + check_code_paths(root, files)
    if bad:
        print("坏引用：")
        print("\n".join(sorted(set(bad))))
        return 1
    print(f"链接检查通过（{len(files)} 个文件，含行内代码路径）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
