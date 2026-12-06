# 作者口径：开发者 / 发布者 / 源作者

每个进应用仓的应用都有**三个作者身份**，不许混写、不许留空。门禁在两头执行：
打包前 `tools/lint-package.sh`，发布前应用仓的 `tools/verify.py`。

## 1. 三个角色

| 角色 | 是谁 | manifest 字段 | `fnpack.json` 字段 |
|---|---|---|---|
| **开发者** | 做系统适配、写生命周期脚本、打包的人或团队 | `maintainer` / `maintainer_url` | 同左 |
| **发布者** | 把 `.fpk` 发出来、维护这份应用源的人 | `distributor` / `distributor_url` | 同左 |
| **源作者**（README 里写作「原作者」） | 上游项目**最初的创造者与权利源头**，不是打包者 | `source_author` / `source_author_url` | 同左 |

开发者与发布者通常就是维护这个应用源的人，两个字段写同样的值、指向应用源仓库。
**源作者永远是上游那个项目**。

以 Motrix 为例（上游 `agalwood/Motrix`，MIT，最初作者 agalwood）：

```ini
maintainer        = <维护者>
maintainer_url    = https://github.com/<owner>/FnDepot
distributor       = <维护者>
distributor_url   = https://github.com/<owner>/FnDepot
source_author     = agalwood
source_author_url = https://github.com/agalwood/Motrix
```

本仓默认值来自环境变量 `FACTORY_OWNER` / `FACTORY_DEV_URL` / `FACTORY_PUB_URL`，
换一个维护者时改这三个变量即可，不用改规范。

## 2. 为什么要单独记源作者

- 官方 manifest 只有 `maintainer` 与 `distributor` 两个字段，**没有「上游作者」**。
  `source_author` / `source_author_url` 是本项目补的扩展键。
- 打包工具对未知键是原样保留：字段顺序会被重排，内容不变，包内 `manifest` 仍可查证。
- 官方应用源规范里的 `source_info.author` 指「这个应用源由谁维护」，**不是**上游作者，不要混用。
- 客户端对未知的应用级字段是忽略而不是报错，所以加这两个键不会让整份源同步失败。
- 打包适配不等于原创。写清上游项目、作者与许可，是再分发时的基本义务；也让用户知道
  出问题该找谁（上游功能缺陷找上游，打包/安装问题找发布者）。

官方口径：

- manifest 字段：<https://developer.fnnas.com/docs/core-concepts/manifest/>（`maintainer` 开发者、`distributor` 发布者）
- 应用源规范：<https://github.com/EWEDLCM/FnDepot>

## 3. 写在哪（六处，缺一不可）

| # | 位置 | 写什么 | 谁校验 |
|---|---|---|---|
| 1 | `apps/<App>/package/manifest` | 六字段 | `lint-package.sh` |
| 2 | 应用仓 `fnpack.json` 应用节点 | 六字段 | `verify.py` |
| 3 | 应用仓 `README.md` 应用列表 | 「原作者」列：`[owner/repo](上游项目主页)` | `verify.py` |
| 4 | `assets/<App>/README.md` | 「作者与来源」小节（应用页会渲染它） | 人工抽查 |
| 5 | `apps/<App>/README.md` | 技术说明里同样标出三个角色 | 人工抽查 |
| 6 | `.fpk` 包内 `manifest` | 随包分发，装上后仍可 `tar xf` 查证 | 打包工具原样保留 |

第 1 与第 2 处必须**逐字一致**，`verify.py` 会拦。

## 4. 取值规则

- `source_author`：上游 owner，大小写照抄；组织项目写组织名。
- `source_author_url`：项目主页，固定 `https://github.com/<owner>/<repo>`；
  不带 `/releases`、`/tree`、`/issues`、`latest/download`——那些会随发版漂移或 404。
- **「最初的创造者」** 指项目起源：不链 fork、不链下游镜像、不链二次封装。
  上游改过名或迁移过仓库时，写现在可访问的 origin 项目页，并在 `apps/<App>/README.md` 注明迁移链。
- **第三方收录**（不是自己打包、只做索引）：`maintainer*` 写实际打包者与其项目页，
  `distributor*` 写当前应用源，`source_author*` 仍写真正的上游原创者。

## 5. 门禁检查什么

`tools/lint-package.sh <package-dir>`：

- 六字段齐全，`maintainer` / `distributor` 与本仓固定值一致（可由 `FACTORY_*` 覆盖）；
- `source_author` 非空且不是占位符（`your-name`、`@...@`、`TODO`）；
- `source_author_url` 是项目主页形态，不含 `/releases`、`latest/download`。

`desc` **不再要求**带源作者链接：应用中心展示的是索引 `desc`，包内 `desc` 写用户看得懂的介绍即可。

`verify.py`：

- 索引里每个应用都有 `source_author` / `source_author_url` 且形态合法；
- 有 `package/manifest` 的应用，manifest 与索引六字段逐字一致；
- README 应用列表「原作者」列的链接等于索引 `source_author_url`。

发布流水线推送前跑 `verify.py --no-net`，口径不一致的索引推不上去。
