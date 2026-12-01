# FnFactory

把应用源码打成飞牛 fnOS 能装的 `.fpk`，发成 Release，写回应用索引。

这个仓不产出应用。它提供三样东西：**可复用的构建流水线**、**写包必须遵守的规范**、**能落地的模板与工具**。

配套的应用仓叫 [FnDepot](#关于-fndepot)：应用源码、`.fpk` 资产和索引 `fnpack.json` 都在那边。客户端只读索引。

---

## 三分钟上手

```bash
make check          # 规范门禁 + 真 fnpack 出包，不联网、不编译
```

期望结尾是 `PASS=n FAIL=0`。它验证的是「这个仓自己没坏」。

要发一版、要写新应用的包、要查排障，看 **[`docs/`](docs/README.md)**——七篇，从「这是什么」到「工具链」。

---

## 一个版本是怎么出去的

```
FnDepot（应用仓）                          FnFactory（本仓）
apps/<App>/package/   ← 装进设备的东西
apps/<App>/packaging/ ← 构建时跑的东西      .github/workflows/_build-fpk.yml
fnpack.json           ← 客户端只读它        .github/workflows/_publish-index.yml
Releases              ← .fpk 放这里
        ↑                                              │
        └────────── 资产与索引都写回 FnDepot ───────────┘
```

四步：

| 步 | 干什么 |
|---|---|
| meta | 校验 `apps/<App>/package` 存在，`appname` 与目录名逐字相等，算出 `<App>-v<version>` |
| build | 两个架构各跑一个 runner：`lint-package.sh` → `packaging/build.sh` 产 payload → `fnpack build` |
| release | 把两个 `.fpk` 发成 Release（tag 带应用前缀，多应用共仓防撞） |
| publish | 读资产算 sha256/size → 写 `fnpack.json` → 同步 README → `verify.py` → push |

细节见 [`docs/02-工作原理.md`](docs/02-工作原理.md)。

---

## 写一个应用之前

规范在 `specs/`，模板在 `templates/`，CI 会真的拦：

| 规范 | 管什么 | 模板 |
|---|---|---|
| [`specs/authorship.md`](specs/authorship.md) | 三个作者：开发者、发布者、**源作者**（上游创造者）。写在哪六处、怎么校验 | `templates/manifest` |
| [`specs/uninstall.md`](specs/uninstall.md) | 卸载向导（保留配置 / 完全卸载）、`purge` 路径护栏 | `templates/wizard/uninstall` |
| [`specs/lifecycle.md`](specs/lifecycle.md) | `cmd/main`：进程身份校验、孤儿清扫、就绪判据、日志轮转、内存上限 | `templates/cmd/main` |
| [`specs/acceptance.md`](specs/acceptance.md) | 验收阶梯：状态 / 端点 / 鉴权 / 端到端 / 生命周期 / 运维项 | `templates/tests/accept.sh` |
| [`specs/pitfalls.md`](specs/pitfalls.md) | 平台坑位：ACL 权限层、`data-share` 强制 0700、预发布版本识别… | — |

三条硬约束：

1. **有持久化数据的应用必须给卸载方式选择**，默认保留配置，`purge` 必须有 `/vol1/@appdata/*` 路径护栏；
2. **`cmd/main` 必须做 `/proc/<pid>/exe` 身份校验**，不能用 `pgrep -x node` 做孤儿清扫；
3. **三个作者必须写清**，源作者是上游项目最初的创造者，不是打包者。

一键生成生命周期与卸载骨架：

```bash
tools/scaffold-lifecycle.sh \
  --pkg-dir apps/MyApp/package --app MyApp --prefix MYAPP --port 26800 \
  --health /healthz --mode entry --entry dist/server/index.mjs \
  --runtime-bin /var/apps/nodejs_v24/target/bin/node \
  --launch 'exec "$RUNTIME_BIN" --max-old-space-size="${MAX_OLD_SPACE:-512}" "$ENTRY"' \
  --save-dir '/vol1/@appshare/MyApp/downloads'
```

生成后会提示补三处 `TODO`（应用环境变量、首启默认值、端到端用例），并自动做语法与 JSON 校验。

---

## 接入一个新应用

1. **在应用仓建目录**：`apps/<App>/package/`（模板）+ `apps/<App>/packaging/build.sh`（payload 生产线）+ `apps/<App>/tests/`（验收）。目录名必须逐字等于 manifest 里的 `appname`。
2. **写 `build.sh`**：流水线传 `ARCH`、`PLATFORM`、`VERSION`、`PAYLOAD_DIR`，脚本负责把要进包的东西放进 `$PAYLOAD_DIR`。三类写法可直接抄 `examples/`：下预编译、下载型、需要编译。
3. **在应用仓上架（只做一次）**：跑该仓的 `tools/add-app.py`，**先建索引节点再发版**。跳过这步会静默失败——客户端直接跳过缺字段的应用，索引看起来完全正常。
4. **触发构建**：调用本仓的 `_build-fpk.yml`，`template_dir` 指向 `apps/<App>/package`，`build_script` 指向 `apps/<App>/packaging/build.sh`。调用方示例见 `examples/depot-build-app.yml`。

可复用 workflow 建议钉 tag（当前 `@v8`），不要钉 `@main`——改了不生效比改坏了更难查。

---

## 流水线文件

| 文件 | 作用 |
|---|---|
| [`_build-fpk.yml`](.github/workflows/_build-fpk.yml) | 双架构构建 → Release → 调发布 |
| [`_publish-index.yml`](.github/workflows/_publish-index.yml) | 写索引：首次收录防呆、`platform` 跟随、README 同步、`verify` 门禁 |
| [`_auto-upstream.yml`](.github/workflows/_auto-upstream.yml) | 上游巡检（清单驱动的形态在应用仓侧） |
| [`ci.yml`](.github/workflows/ci.yml) | 本仓自检：shellcheck、回归、工具链单测 |

`_publish-index.yml` 比常见做法多做的五件事：

1. **首次收录防呆**：键不存在直接失败，而不是写出缺字段的空壳；
2. **`platform` 跟随最新发布**：先 x86 后 arm 自动补上，只发 x86 时不会继续宣称支持 arm；
3. **README 收录表同步**：版本列按数值与预发布规则比较，不用 `sort -V`；
4. **推送前跑 `verify.py --no-net`**：结构不过就地失败，绝不推坏索引；
5. **并发保护**：同仓索引写入串行化，冲突时重放幂等步骤。

---

## 兼容基线

| 项 | 值 |
|---|---|
| 目标设备 | 飞牛 fnOS（aarch64 / x86_64 均支持） |
| payload ELF glibc | ≤ **2.36**，CI 有 `check-glibc.sh` 拦截 |
| 打包工具 | fnpack（随仓或 CI 固定版本；版本与产物架构无关） |
| 运行时 | 优先用设备自带的 Node / Python 依赖应用，不把运行时打进包 |

---

## 工具

| 工具 | 用途 |
|---|---|
| `tools/fpk-builder/scripts/fpk.py`、`fnos.py` | 打包、审计、远程装机、官方契约查询，见 [`docs/07-工具链.md`](docs/07-工具链.md) |
| `tools/lint-package.sh` | 规范门禁，CI 与本地同一条 |
| `tools/check-glibc.sh` | payload ELF 的 glibc 基线 |
| `tools/render-manifest.py` | manifest 占位符替换 |
| `tools/scaffold-lifecycle.sh` | 生成生命周期 / 卸载 / 验收骨架 |

---

## 关于 FnDepot

`FnDepot` 是这套体系里的应用仓：每个应用的源码、`assets/` 详情页、发布出来的 `.fpk`、以及索引 `fnpack.json`。本仓的流水线由它调用，产物也回落到它。

两仓分工的理由与索引契约见 [`docs/02-工作原理.md`](docs/02-工作原理.md)。

本项目实例：`bekafka/FnDepot` 与 `bekafka/FnFactory`。换人维护时，把文档与调用处的 owner 换成自己的即可。

---

## 许可

- 本仓：见 [`LICENSE`](LICENSE)。
- `tools/fpk-builder/` 是 vendored 子项目（MIT，上游 `kci-lnk/fn-fpk-builder-skill`），对它的改动记在 [`tools/fpk-builder/LOCAL-PATCHES.md`](tools/fpk-builder/LOCAL-PATCHES.md)。

---

## AI 在这个仓里干活

读 [`AGENTS.md`](AGENTS.md)：场景 → 文档的路由表，加上七条不能破的规矩。
