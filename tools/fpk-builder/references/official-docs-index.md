# 官方文档索引与镜像对照

本页解决一个具体问题：**「这条规定在官方哪一页、本 Skill 的哪一篇里」**。

- **权威来源**：`references/official-docs-live.md`（官方 `llms-full.txt` 的字节级快照，2026-12-01，149,979 B，sha256 `7c5b223c…a6ba`）。
- **导航镜像**：`https://github.com/ckcoding/fnnas-docs` —— 每晚 20:00 自动抓取官方站点、转成逐页 Markdown 的存档。本机镜像副本：`/vol1/@team/公共/fnnas-docs/`，锚定提交 `a8a7050`（2026-07-31）。
- 镜像只用于**定位与历史追溯**，不作为权威：它的抓取范围是 `/docs/**`（见其 `scripts/sync_fnnas_docs.py` 的路由过滤），**结构上不包含 `/api/*`**，因此开放 API 那一整块永远不会出现在镜像里。

## 页面 ↔ 蒸馏文档对照

| 官方页面（镜像路径） | 本 Skill 的落点 |
|---|---|
| `docs/core-concepts/manifest.md` | [official-contract.md](official-contract.md) › Manifest |
| `docs/core-concepts/privilege.md` | [official-contract.md](official-contract.md) › 权限；[security.md](security.md) |
| `docs/core-concepts/resource.md` | [official-contract.md](official-contract.md) › 资源（data-share / usr-local-linker / docker-project） |
| `docs/core-concepts/app-entry.md` | [ui-and-wizard.md](ui-and-wizard.md) › 入口 `.url` |
| `docs/core-concepts/index-cgi.md` | [ui-and-wizard.md](ui-and-wizard.md) › CGI |
| `docs/core-concepts/wizard.md` | [ui-and-wizard.md](ui-and-wizard.md) › 向导 |
| `docs/core-concepts/icon.md` | [ui-and-wizard.md](ui-and-wizard.md) › 图标；[official-contract.md](official-contract.md) › 图标与发布检查 |
| `docs/core-concepts/environment-variables.md` | [env-vars-and-errors.md](env-vars-and-errors.md) |
| `docs/core-concepts/framework.md` | [env-vars-and-errors.md](env-vars-and-errors.md) › 生命周期与退出码；[official-contract.md](official-contract.md) › 生命周期和状态码 |
| `docs/core-concepts/dependency.md` | [middleware-and-runtimes.md](middleware-and-runtimes.md) › `install_dep_apps` 语义 |
| `docs/core-concepts/middleware.md` | [middleware-and-runtimes.md](middleware-and-runtimes.md) › 中间件 |
| `docs/core-concepts/runtime.md` | [middleware-and-runtimes.md](middleware-and-runtimes.md) › 运行时 |
| `docs/core-concepts/gateway-registration.md` | [open-api-page-and-gateway.md](open-api-page-and-gateway.md) › 统一网关；[security.md](security.md) › 入口与业务鉴权 |
| `docs/cli/fnpack.md` | [build-and-architecture.md](build-and-architecture.md)；[official-contract.md](official-contract.md) › CLI 契约 |
| `docs/cli/appcentercli.md` | [remote-testing.md](remote-testing.md)；[official-contract.md](official-contract.md) › CLI 契约 |
| `docs/quick-started/prerequisites.md` | [official-contract.md](official-contract.md) › 来源与适用范围 |
| `docs/quick-started/create-application.md` | [ui-and-wizard.md](ui-and-wizard.md) › CGI（HelloFnos 实战） |
| `docs/quick-started/test-application.md` | [remote-testing.md](remote-testing.md) |
| `docs/quick-started/publish-application.md` | [ci-release.md](ci-release.md) › 发布前设备验证 |
| `docs/examples/native.md` | [build-and-architecture.md](build-and-architecture.md) › 静态/CGI、语言与运行形态 |
| `docs/examples/docker.md` | [build-and-architecture.md](build-and-architecture.md) › Docker |
| `docs/update-log.md` | 版本门槛的依据（如统一网关 `1.1.3100`、fnpack `1.2.3`） |
| `docs/guide.md`、`docs/README.md`、`docs/category/*.md` | 站点导航，无技术内容 |

## 镜像缺失的官方分区

镜像只覆盖 `/docs/**`；以下页面（官方 2026-07-31 新增，位于 `/api/*`）**在镜像里不存在**，只能从 live 快照查阅，或看本 Skill 的蒸馏：

| 官方页面 | 本 Skill 的落点 |
|---|---|
| `/api/calling`（概述、调用方式）、`/api/platform` | [open-api-calling.md](open-api-calling.md) |
| `/api/authorization/*`（共享授权、个人授权、文件权限检查、路径转换） | [open-api-calling.md](open-api-calling.md) |
| `/api/page/*`（页面路由、页面交互）、`/api/error-codes` | [open-api-page-and-gateway.md](open-api-page-and-gateway.md) |

## 镜像与快照的规模对照（2026-09-24）

| 指标 | 官方 live 快照 | 镜像 `ALL_DOCS.md` |
|---|---|---|
| 字节 | 149,979 | 97,613 |
| `##` 分节 | 200 | 177 |
| 文档页 | 官方单文件聚合 | 28 页 / 3,587 行（另有 2 张本地化图片） |
| 覆盖分区 | `/docs/**` + `/api/**` | 仅 `/docs/**` |
| 校验 | `sha256 7c5b223c…a6ba` | `sha256 3d27a434…1a756`（提交 `a8a7050`） |
| 最后更新 | 官方 2026-07-31 更新后抓取 | 镜像同步于 2026-07-31 |

镜像的逐页内容与 live 快照按页抽样一致（manifest / privilege / icon / app-entry / middleware 抽查未见差异），所以**可以放心用它定位页面**，但判断「官方到底怎么规定的」仍要回到 live 快照。

## 用法

```bash
# 本机镜像副本
MIRROR=/vol1/@team/公共/fnnas-docs
grep -rn "关键词" "$MIRROR/docs/"            # 逐页检索，命中会带页面路径
git -C "$MIRROR" log --oneline -- docs/core-concepts/manifest.md   # 该页的变更历史
git -C "$MIRROR" diff a8a7050~1 a8a7050 -- docs/                   # 上一次同步改了什么
```

## 刷新与判定

1. 抓 live 快照（流程见 `LOCAL-PATCHES.md` 第七节），哈希写回 `references/provenance.json`。
2. 同步镜像：`git -C /vol1/@team/公共/fnnas-docs pull`，记录新的提交号。
3. **镜像提交比快照新时**，说明官方改了文档：先 diff 镜像的 `docs/`，再以 live 快照为准更新本 Skill 的蒸馏文档；镜像自己永远不足以作为依据。
4. 若官方新增 `/api` 之外的新分区，镜像同样可能漏抓 —— 判定完整性用「快照的 `##` 分节数 vs 镜像的 177」这类计数对照。

## 来源

- 官方：`https://developer.fnnas.com/llms-full.txt`（快照 sha256 `7c5b223c2f9f42f5c31e0bcbb78127bcd5aa9d74a0c30945884cd08266ada6ba`，2026-09-24 抓取）
- 镜像：`https://github.com/ckcoding/fnnas-docs`，提交 `a8a7050`（2026-07-31），`ALL_DOCS.md` sha256 `3d27a43469f7d21219db26a4c0b11d6cacb4cea5fa12f0732697ba785cc1a756`，28 页 / 3,587 行；抓取范围 `/docs/**`（其 `scripts/sync_fnnas_docs.py`）
- 对照数据采集于 2026-09-24/25，本页数字以当时两份文件为准
