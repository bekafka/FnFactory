---
name: fnos-fpk-builder
description: Build, validate, inspect, release, install, replace, troubleshoot, and safely remove fnOS/飞牛 OS FPK application packages. Use when Codex works with fnpack, appcenter-cli, .fpk archives, fnOS manifests, native or Docker app templates, x86_64/ARM64 packaging, GitHub Actions release pipelines, or SSH-based deployment and smoke testing on a fnOS device. 中文触发：飞牛 fnOS 的 fpk 应用包打包/构建/审计/签名哈希/安装部署/实机冒烟验证，fnpack、appcenter-cli、manifest 契约。
---

# fnOS FPK Builder

Create evidence-backed fnOS packages without modifying the source project in place. Prefer the bundled Python tools for fragile archive, architecture, checksum, and remote lifecycle operations.

Resolve the directory containing this `SKILL.md` as `SKILL_DIR` before running bundled tools. The user's working directory is normally an application repository, so never assume `scripts/` resolves to this Skill:

```bash
SKILL_DIR=/absolute/path/to/fnos-fpk-builder
python3 "$SKILL_DIR/scripts/fpk.py" --help
```

## Route the request

1. Read [references/official-contract.md](references/official-contract.md) before creating or changing an fnOS package structure, manifest, lifecycle script, wizard, privilege, resource, UI entry, CGI, or gateway configuration.
2. Read [references/build-and-architecture.md](references/build-and-architecture.md) before cross-building, applying architecture overlays, choosing `platform`, or packaging Go, Rust, Node, Python, Docker, or other native dependencies.
3. Read [references/ci-release.md](references/ci-release.md) before authoring or changing release automation. Start from `assets/github-actions/fpk.yml` when it fits the project.
4. Read [references/remote-testing.md](references/remote-testing.md) before connecting to a device, installing, replacing, rolling back, collecting logs, or running smoke tests.
5. Read [references/security.md](references/security.md) before accepting root privilege, CGI/gateway exposure, secrets, symlinks, or unusual archive content.
6. Read [references/troubleshooting.md](references/troubleshooting.md) only when a command, build, install, start, or validation step fails.
7. Read [references/env-vars-and-errors.md](references/env-vars-and-errors.md) before writing or reviewing `cmd/*` lifecycle scripts, exit codes, or user-visible error handling.
8. Read [references/ui-and-wizard.md](references/ui-and-wizard.md) before writing `app/{ui}/config` entries, an `index.cgi`, wizard JSON, or icons.
9. Read [references/middleware-and-runtimes.md](references/middleware-and-runtimes.md) before depending on redis/MinIO/RabbitMQ or on the Python/Node.js/Java runtimes.
10. Read [references/open-api-calling.md](references/open-api-calling.md) and [references/open-api-page-and-gateway.md](references/open-api-page-and-gateway.md) before using the open API, `api-scope`, JS SDK page routing, or the unified gateway.

`references/official-docs-live.md` is the byte-exact official documentation snapshot (149,979 bytes, SHA-256 in `references/provenance.json`). Consult it whenever a distilled page is ambiguous, and prefer it over older revisions. `fpk.py sources --check` validates both the live URL and this snapshot. [references/official-docs-index.md](references/official-docs-index.md) maps each official page — and the `ckcoding/fnnas-docs` nightly mirror, which is navigation-only and structurally lacks the `/api/*` section — to the distilled page that covers it.

## Follow the core workflow

1. Inspect the repository and find the package root, existing build commands, prepared artifacts, target architectures, and release conventions. Do not assume a language or monorepo layout.
2. Run environment and project diagnostics:

   ```bash
   python3 "$SKILL_DIR/scripts/fpk.py" doctor --project /absolute/path/to/package
   ```

3. Build application binaries with the project's own locked build commands. Do not invent or silently execute an arbitrary prebuild shell command.
4. Put architecture-specific files in explicit overlay directories when the common package tree cannot already be built per architecture.
5. Build in isolated staging:

   ```bash
   python3 "$SKILL_DIR/scripts/fpk.py" build \
     --project /absolute/path/to/package \
     --out /absolute/path/to/dist \
     --arch both \
     --overlay-amd64 /absolute/path/to/amd64-overlay \
     --overlay-arm64 /absolute/path/to/arm64-overlay
   ```

6. Inspect every final artifact independently:

   ```bash
   python3 "$SKILL_DIR/scripts/fpk.py" inspect /absolute/path/to/app.fpk
   ```

7. Deploy only when the user authorized the target device and application. Diagnose the remote first, then use the lifecycle wrapper:

   ```bash
   python3 "$SKILL_DIR/scripts/fnos.py" doctor --host root@fnos-host
   python3 "$SKILL_DIR/scripts/fnos.py" deploy --host root@fnos-host /absolute/path/to/app.fpk
   ```

8. Report exact artifacts, SHA-256 values, target architecture, commands run, validations performed, remote status, and any skipped evidence.

Use `--json` on every command when results need to be consumed by an agent or CI.

## Enforce safety invariants

- Treat official fnOS documentation as the behavioral authority. Treat repository scripts and device observations as implementation evidence, not universal API guarantees.
- Pin and verify `fnpack`. Never replace a failed checksum with an observed value.
- Use `platform=all` only when the payload contains no architecture-specific native executable or library. Build separate `x86` and `arm` packages otherwise.
- Reject path traversal, absolute paths, unsafe links, duplicate archive members, Mach-O/PE binaries, mixed ELF architectures, checksum mismatch, and native binaries that contradict the target.
- Never package `.DS_Store`, VCS data, private keys, credential files, or local environment files.
- Stage a copy and rewrite only the staged manifest. Never mutate source manifests or prepared artifacts during packaging.
- Use fnOS runtime variables such as `TRIM_APPDEST`, `TRIM_PKGETC`, and `TRIM_PKGVAR`. Use `/var/apps/{appname}` only as the stable installed entry point when a variable is unavailable.
- Warn on root privilege and broad network/file exposure. Do not silently downgrade declared privileges.
- Never install an FPK over an installed app. For every redeploy or update, stop the target, uninstall it, verify `status=noinstall`, and only then call `install-fpk`; abort if the uninstall postcondition fails. Treat `--clean` only as a deprecated compatibility flag. Require `--yes` for standalone uninstall.
- Never disable SSH host-key verification or print environment-file contents.
- Use a uniquely named `fpk-skill-smoke-*` package for smoke tests. Never repurpose an existing application as the test fixture.

## Command map

Local FPK operations:

```text
python3 "$SKILL_DIR/scripts/fpk.py" toolchain   Inspect or install the verified fnpack tool
python3 "$SKILL_DIR/scripts/fpk.py" init        Create an official native or Docker project
python3 "$SKILL_DIR/scripts/fpk.py" doctor      Validate host and source package readiness
python3 "$SKILL_DIR/scripts/fpk.py" build       Stage, package, inspect, name, and hash FPKs
python3 "$SKILL_DIR/scripts/fpk.py" inspect     Audit a project directory or final FPK
python3 "$SKILL_DIR/scripts/fpk.py" sources     Show provenance or verify source content hashes
```

Remote fnOS operations:

```text
python3 "$SKILL_DIR/scripts/fnos.py" doctor     Inspect device architecture and CLI versions
python3 "$SKILL_DIR/scripts/fnos.py" deploy     Select, upload, verify, uninstall/reinstall, and verify
python3 "$SKILL_DIR/scripts/fnos.py" status     Query application status
python3 "$SKILL_DIR/scripts/fnos.py" logs       Discover or tail application-owned logs
python3 "$SKILL_DIR/scripts/fnos.py" start      Start an installed application
python3 "$SKILL_DIR/scripts/fnos.py" stop       Stop an installed application
python3 "$SKILL_DIR/scripts/fnos.py" uninstall  Explicitly remove an application
python3 "$SKILL_DIR/scripts/fnos.py" smoke      Build and exercise an isolated disposable package
```

Run a command with `--help` instead of guessing an option. Exit codes are `0` for success, `1` for an operation or validation failure, and `2` for invalid arguments or an unsupported environment.

## Validate changes to this skill

Run the complete local suite:

```bash
python3 -m unittest discover -s tests -v
VALIDATOR="${CODEX_SKILL_CREATOR_DIR:-$HOME/.codex/skills/.system/skill-creator}/scripts/quick_validate.py"
python3 "$VALIDATOR" .
```

When `FNPACK_BIN` points to verified fnpack 1.2.3, the integration suite must build real native and Docker fixtures. For substantial revisions, run the clean-room prompts and rubric in `evals/` with fresh agents and compare them with a no-skill baseline.

## 本机适配（local adaptation — fnOS arm64 / DSH）

本节及 `LOCAL-PATCHES.md` 是本机改动，不属于上游正文。上游更新后如冲突，以 `LOCAL-PATCHES.md` 为准重新施加。

本机 skill 名与目录为 **`fnos-fpk-builder`**（2026-09-25 由上游名 `fn-fpk-builder-skill` 改名，详见 `LOCAL-PATCHES.md` 第九节）；上游仓库名仍是 `kci-lnk/fn-fpk-builder-skill`，跟版命令不变。

**这个 skill 自带 fnpack，不需要联网装工具**：`bin/fnpack-linux-arm64`（1.2.4，官方未发布该架构工件）+ `bin/fnpack-linux-amd64`（官方 1.2.3），清单与 sha256 见 `bin/ledger.json`。工具链按哈希信任、**版本号只告警不拦截**（上游硬性要求 1.2.3，会误杀本机可用的 1.2.4），因此下面的命令直接可跑，不必加 `--allow-unverified-fnpack`、也不必设 `FNPACK_BIN`：

```bash
export SKILL_DIR=/vol1/@appshare/deepseek.harness/dsh-data/skills/fnos-fpk-builder
python3 "$SKILL_DIR/scripts/fpk.py" toolchain --json    # verified_by=bundled, version=1.2.4 + 一条版本告警
python3 "$SKILL_DIR/scripts/fpk.py" doctor --project <包根目录> --target-arch arm64 --json
python3 "$SKILL_DIR/scripts/fpk.py" build --project <包根目录> --out <dist> --arch arm64 --json
python3 "$SKILL_DIR/scripts/fpk.py" inspect <dist>/*.fpk --json
python3 "$SKILL_DIR/scripts/fpk.py" sources --check --json   # 兼核内置 fnpack 的哈希有无漂移
```

**CI / 发布流水线不在本 skill**：`bekafka/FnDepot`（应用源码 + 索引）+ `bekafka/FnFactory`
（可复用 workflow + specs/ + templates/）那一套集中式构建发布，见 **`fnos-fpk-cicd`** skill。
本 skill 只管"怎么打出一个合规的包"。

**官方模板的占位符应当补齐**（不改也能出包，但会留下警告）：`config/privilege` 的 `username`/`groupname` 为空现在只给**警告**——按官方新版口径，省略时系统会按 `manifest.appname` 生成账号；`manifest` 的 `display_name` / `desc` / `maintainer` / `distributor` 仍是 `display-name` / `app-description` / `your-name` 占位符；`cmd/*` 需可执行位。`platform` 由 staging 按目标架构改写（`--arch arm64` → 包内 `platform=arm`），无需手改。

**远端半个 skill 已打通**：root 的回环密钥已配好（`/root/.ssh/id_ed25519`，指纹 `SHA256:fehENN…akSg`，无口令），`127.0.0.1` 已在 `known_hosts` 内，主机密钥校验未被降级。本机自连直接用：

```bash
python3 "$SKILL_DIR/scripts/fnos.py" doctor --host root@127.0.0.1 --json   # arm64 / appcenter-cli 1.0.2 / default-volume 1
python3 "$SKILL_DIR/scripts/fnos.py" status <appname> --host root@127.0.0.1 --json
python3 "$SKILL_DIR/scripts/fnos.py" smoke  --host root@127.0.0.1 --json    # 真装一次性 app，装完自卸载并查残留
```

`smoke` 已实测通过（唯一一次性 appname、无共享目录、无端口；卸载后包账号与 `@appconf/@apphome/@appmeta/@appdata` 全部清空，独立复核无残留）。操作生产应用仍需用户显式授权；撤销密钥的办法见 `LOCAL-PATCHES.md` 第六节第 2 条。

回归测试（本机实测 71 passed / 1 skipped；带 `FNPACK_BIN` 时 75 passed 含真实 fnpack 集成）：

```bash
cd "$SKILL_DIR" && python3 -m unittest discover -s tests
FNPACK_BIN="$SKILL_DIR/bin/fnpack-linux-arm64" python3 -m unittest discover -s tests
```

### 官方文档快照与两次更新的合并（2026-09-24）

`references/official-docs-live.md` 是官方 `llms-full.txt` 的字节级快照（149,979 B，sha256 `7c5b223c…a6ba`），已取代外部 skill 里冻结在 2026-05-09 的文档合集。本轮把官方 **2026-07-05** 与 **2026-07-31** 两次更新补进来了，其中 07-31 是整块新能力：

| 新增/更新 | 落点 |
|---|---|
| 开放 API（JS SDK + 后端 API + `api-scope` + 文件授权/ACL + 页面路由与交互 + 错误码；要求 fnOS ≥ 1.2.0401 / App ≥ 1.34.0） | `references/open-api-calling.md`、`references/open-api-page-and-gateway.md` |
| 中间件（redis / MinIO / RabbitMQ）与运行时（`python312` / `nodejs_v22` / `java-21-openjdk`）依赖 | `references/middleware-and-runtimes.md` |
| 环境变量语义、生命周期退出码、用户可见错误协议 | `references/env-vars-and-errors.md` |
| 入口 `.url` 全字段、CGI 骨架、向导表单/校验、图标规范 | `references/ui-and-wizard.md` |
| manifest `micro_app`、`service_port` 可省略、`platform` 语义、`join-groups`、资源与打包必需项 | `references/official-contract.md` |
| 开发期快循环（`install-local` / `--env config.env` / `default-volume`）、开放 API 冒烟、发布前设备验证清单 | `references/remote-testing.md`、`references/ci-release.md` |

口径纪律：**以快照为准**。旧版官方文档里的 `New!` / `Update!` 徽标与部分字段版本号（如 `1.1.8+`、`portPerm`）在新版已不再记载，相应表述已从契约中移除或标注来源；快照中没有的兜底文案与脚本作用域限制一律不入库。刷新快照后必须同步 `references/provenance.json` 的 `sha256` / `snapshot_sha256`，否则 `sources --check` 会报漂移。

设备内开发循环（不必每次完整 build + install-fpk）：

```bash
cd <包根目录> && appcenter-cli install-local
appcenter-cli install-fpk <app>.fpk --env config.env   # 向导值用 wizard_* 键名灌入
```
