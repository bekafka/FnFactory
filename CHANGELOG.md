# Changelog

## Unreleased

### Changed

- 随包 fnpack 从 1.2.3（arm64 为厂商 1.2.4）升到官方 **1.3.3**（amd64 与 ARM 均为官方下载，ARM 资产名 `linux-arm`）；1.3.3 默认要求开发者证书签名，`_build-fpk.yml`、`builder.py`、`tests/run.sh` 统一改传 `--nosign`（可用 `FNPACK_SIGN_KEY`/`FNPACK_SIGN_CERT` 启用签名），`tools/SHA256SUMS`、`bin/ledger.json`、`references/provenance.json`、两处 CI 模板哈希同步更新。
- 新增 `@v9` 钉点；`_build-fpk.yml` 内部引用 `_publish-index.yml@v9`。

### Fixed

- `tests/check_docs_links.py`：除 Markdown 相对链接外，还检查行内代码里点名的仓内路径（`docs/…`、`tools/…` 等）；顺带修正 `docs/07` 里指向不存在的 `specs/official-contract.md` 的引用与过期的 `make check` 数字。
- `_publish-index.yml`：首次收录的报错提示改用现行 `add-app.py --key …` 参数写法（旧文案里的 `<应用仓库链接> -c <分类>` 已不存在）。
- 文档示例 `jaq` 统一为 `jq`（`docs/05-常用命令.md`）。
- `tools/fpk-builder/tests/test_bundled_toolchain.py`：两个断言只在 aarch64 成立（amd64 的 bundled 就是官方 1.2.3 下载，`verified_by` 是 `official-download`），改为从实际 sha256 推导期望值，见 `tools/fpk-builder/LOCAL-PATCHES.md` §2。
- `tests/run.sh`：`fpk-builder` 并入后 `find` 会扫到更多文件，章节编号重排并插入「文档链接」段。
- manifest 注入：多行 changelog 规范化为单行，新增 `tools/render-manifest.py` 做行格式与占位符校验。
- `templates/cmd/main`：先 source `config.env` 再读取 `PREFIX_*`，修复 `PORT` 被 `MAX_OLD_SPACE` 覆盖、其他配置被忽略的问题。
- `templates/cmd/main`：`RUNTIME_BIN` 可配置，支持 Node 之外的 entry 运行时；Node 自动带 `--max-old-space-size`；端口 1-65535 校验。
- `tools/scaffold-lifecycle.sh`：验收脚本写到 `apps/<App>/tests/`；binary/entry 模式必填参数校验；`--runtime-bin`。
- `_build-fpk.yml`：Release tag 默认 `<App>-v<version>` 并强校验；fnpack 必须报告 `Packing successfully` 且恰好一个 `.fpk`。
- `_build-fpk.yml`：拆分 build/package，统一在 x86 runner 用 amd64 fnpack 打包，移除 arm64 qemu；build/publish 共用 `asset_pattern`；新增 `GLIBC_MAX=2.36` payload ELF 检查。
- `_publish-index.yml`：并发串行化 + push 冲突 `fetch/rebase` 重试；`platform` 跟随最新 release 的 packages；README 最新版使用 `version_key`；索引 checkout 取完整历史。
- `_auto-upstream.yml`：改用 releases 列表（保留 prerelease），支持 `build_app_key`，只记录“已触发”，Release 不存在会重试。
- `templates/tests/accept.sh`：补鉴权阶段；e2e 未实现直接 FAIL；端口从 config.env 读取；进程匹配不再误伤其他 Node 应用。
- `templates/cmd/uninstall_callback`：`PKGVAR` 归一化与 `@STATE_PATHS@` 路径穿越护栏。
- `tools/lint-package.sh`：去注释后再匹配；新增 appname/manifest 占位符/config JSON/图标/桌面入口检查。
- examples：修复旧仓库名、`template_dir`、`git log | head` SIGPIPE、架构自检、Docker manifest jq 解析、runtime-dep 误拷全仓。

### Added

- `.github/workflows/ci.yml` + `tests/run.sh` + `tests/fixtures/` 回归测试。
- `tools/fpk-builder/`：vendored 工具链（`fpk.py` 6 子命令 / `fnos.py` 8 子命令 / `references/` 14 篇官方契约 / 74 个 unittest），`tools/fnpack-linux-*` 改为指向其 `bin/` 的软链，二进制只存一份。
- `docs/`：16 篇项目文档 + README（渐进式披露，00 现状 → 15 工具链），`AGENTS.md` 作为 AI 入口。
- `tests/check_docs_links.py` + `make docs-links`：文档相对链接自检，已并入 `tests/run.sh`。
- `make test-tools`：跑 `tools/fpk-builder` 的 74 个 unittest；`ci.yml` 增加同名步骤。
- `Makefile`、`.gitattributes`、Dependabot 配置、自动跟版调用示例。
