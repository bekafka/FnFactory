.PHONY: check shellcheck test-tools docs-links

# 全部本地门禁：shell/YAML/JSON + lint 正反例 + 工具链自测
check: shellcheck test-tools
	bash tests/run.sh

shellcheck:
	shellcheck -S error \
	  tools/*.sh \
	  templates/cmd/main \
	  templates/cmd/uninstall_init \
	  templates/cmd/uninstall_callback \
	  templates/tests/accept.sh \
	  tests/run.sh

# vendored 工具链（tools/fpk-builder）的 74 个 unittest
test-tools:
	cd tools/fpk-builder && python3 -m unittest discover -s tests -q

# 文档内部相对链接自检（不需要额外依赖）
docs-links:
	python3 tests/check_docs_links.py
