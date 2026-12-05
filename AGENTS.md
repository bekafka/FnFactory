# AGENTS.md

给在这个仓里干活的 AI。人也可以读，规矩是一样的。

**这个仓是构建机器人**：把应用仓里的源码打成 `.fpk`、发 Release、写回索引。这里不产出应用。

## 场景 → 入口

先定位场景，再只读那一篇。不要从头到尾读完七篇。

| 你要做的事 | 去读 |
|---|---|
| 第一次接触这个仓，不知道它是干什么的 | [`docs/01-这是什么.md`](docs/01-这是什么.md) |
| 要理解一条包是怎么从源码走到设备上的 | [`docs/02-工作原理.md`](docs/02-工作原理.md) |
| 写新应用的包：manifest、`cmd/`、向导、图标、卸载 | [`docs/03-写一个应用.md`](docs/03-写一个应用.md) + 对应 `specs/` |
| 发一版、补发、把版本推进索引 | [`docs/04-构建与发布.md`](docs/04-构建与发布.md) → [`docs/05-常用命令.md`](docs/05-常用命令.md) |
| 只想要命令 | [`docs/05-常用命令.md`](docs/05-常用命令.md) |
| 构建红了、应用装上了但不工作、索引不更新 | [`docs/06-排障.md`](docs/06-排障.md)（先按症状查表，再走归因路径） |
| 用 `fpk.py` / `fnos.py` / 门禁脚本 | [`docs/07-工具链.md`](docs/07-工具链.md) |
| 官方规定：manifest 字段、`cmd/` 契约、退出码、开放 API | `tools/fpk-builder/references/`，索引在 `docs/07-工具链.md` §3 |
| 改 workflow、改规范、改模板 | 先读 `specs/`，再读 `tests/` 里对应的用例 |

## 目录地图

```
AGENTS.md              本文件：场景路由 + 铁律
README.md              人读的总览：是什么、四步链路、怎么接入
docs/                  七篇正文 + README 地图（01 是什么 → 07 工具链）
specs/                 硬规范：authorship / uninstall / lifecycle / acceptance / pitfalls
templates/             可继承骨架：cmd/main、卸载三件套、向导、验收脚本
tools/
├── fpk-builder/       vendored 工具链（MIT）：fpk.py / fnos.py / references / 74 个测试 / fnpack
├── fnpack-linux-*     指向 fpk-builder/bin/ 的软链（保持老路径可用）
├── lint-package.sh    规范门禁（CI 在用）
├── check-glibc.sh     payload glibc 基线（CI 在用）
├── render-manifest.py manifest 占位符替换（CI 在用）
└── scaffold-lifecycle.sh 一键生成生命周期骨架
tests/                 本仓回归：run.sh + fixtures + 真 fnpack 出包
examples/              调用方示例与三类 build.sh
.github/workflows/     _build-fpk / _publish-index / _auto-upstream / ci
```

## 铁律

1. **不在 fnOS 主机上编译**。打包不执行包内文件，可以在本机用打包工具出包；需要编译（Go / Rust / 原生模块）就换一台同架构的机器。
2. **提交前跑 `make check`**：`shellcheck -S error` + `bash tests/run.sh`。动了 `tools/fpk-builder/` 还要跑 `cd tools/fpk-builder && python3 -m unittest discover -s tests -q`。
3. **只 `git add` 你改的路径**，不要 `git add -A`——工作区常有构建产物。
4. **tag 不移动**。改了可复用 workflow 就开新 tag，并同步调用方的 `@vN`；钉点没更新等于没改。
5. **同一事实只写一处**。规范在 `specs/`，官方契约在 `tools/fpk-builder/references/`，判断与做法在 `docs/`；其余位置写链接。
6. **外部可见的动作先问**：触发 workflow、推送、发版、改索引，都要先确认；查证、诊断、本地构建可以直接做。
   **改完代码不等于可以发**：任何一次代码调整（哪怕只是 CSS）都要先交给人验证——本地出包、装机、看效果——得到「可以发」的回复再触发 workflow。自己验过、冒烟全绿、CI 绿，都不是发布许可。
7. **结论要能自证**：改动 → 命令 → 输出。CI 绿只证明流程跑完，不证明字节对；包要用 sha256、manifest、架构位验。

## 改动收敛顺序

改 `specs/` 或 `templates/` → 先补 `tests/` 用例 → 再改 `tools/*.sh` 门禁 → 最后改文档。

只改文档也要跑 `make docs-links`（相对链接）和 `make check`（`tests/run.sh` 会 `bash -n` 全仓 shell、解析 workflow 与 examples 的 YAML、校验 JSON 与 lint 正反例）。

## 写文档时

- 先结论后证据，一句话能说清就不写三段。
- 不写具体日期和「某月某日修了什么」，结论留下，过程不留。
- 不写个人环境、账号、内网地址。
- 命令要能直接粘贴；路径写全，或写清相对谁。
