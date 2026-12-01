# 环境变量与应用运行框架（fnOS FPK）

读者：编写 fnOS 应用 `cmd/*` 生命周期脚本的开发者，以及负责打包审计的 agent。全文取自同目录 `official-docs-live.md`（= `https://developer.fnnas.com/llms-full.txt`，抓取 2026-12-01，149,979 字节，sha256 `7c5b223c2f9f42f5c31e0bcbb78127bcd5aa9d74a0c30945884cd08266ada6ba`），行号均指该快照。

两条前提，先看：

1. 官方「环境变量」章节**不逐项标注生效时机与版本门槛**。下表「时机」「版本门槛」列凡写「live 未标注」的都是官方没写，不得用推测补齐；唯一有明确版本门槛的是开放 API 认证（见 `TRIM_API_TOKEN`）。
2. 变量由系统向**生命周期脚本和应用进程**同时提供（live 858）。具体哪个变量在哪个脚本里一定被注入，live 未逐脚本说明；脚本应按「可能为空」防御，而不是假定某阶段必有。

## 应用信息类

| 变量 | 含义（live 原文） | 时机 / 取值 | 版本门槛 |
| --- | --- | --- | --- |
| `TRIM_APPNAME` | 来自 `manifest.appname` 的应用名称 | 生命周期脚本与应用进程均可用（live 858） | live 未标注 |
| `TRIM_APPVER` | 当前应用版本 | 同上 | live 未标注 |
| `TRIM_OLD_APPVER` | 升级过程中的旧版本 | 升级阶段；live 未列具体脚本 | live 未标注 |
| `TRIM_APP_STATUS` | 当前操作，例如 `INSTALL`、`START`、`UPGRADE`、`UNINSTALL`、`STOP` 或 `CONFIG` | 按当前操作取值，可据此分支；取值集合即上游所列六个 | live 未标注 |

来源：live 867–872。

## 路径类

对应安装后目录树见 live 576–608（`/var/apps/{appname}/…`）。

| 变量 | 含义（live 原文） | 对应目录 |
| --- | --- | --- |
| `TRIM_APPDEST` | 已安装的 `target` 目录 | `target` → `/vol{n}/@appcenter/{appname}`（live 596） |
| `TRIM_APPDEST_VOL` | 应用安装所在的存储空间路径 | `/vol{n}`（目录树前缀，live 576–608） |
| `TRIM_PKGETC` | 应用配置目录 | `etc` → `/vol{n}/@appconf/{appname}`（live 597） |
| `TRIM_PKGVAR` | 运行时数据目录 | `var` → `/vol{n}/@appdata/{appname}`（live 598） |
| `TRIM_PKGTMP` | 临时目录 | `tmp` → `/vol{n}/@apptemp/{appname}`（live 599） |
| `TRIM_PKGHOME` | 应用用户数据目录 | `home` → `/vol{n}/@apphome/{appname}`（live 600） |
| `TRIM_PKGMETA` | 元数据目录 | `meta`（live 601） |

- live 884：**尽量使用这些变量，而不是在脚本中硬编码路径**；使用前先检查目录是否存在（live 992）。审计点：脚本里出现 `/vol1/...`、`/var/apps/...` 字面路径（除纯演示/诊断）即违反该口径。

## 端口

| 变量 | 含义（live 原文） | 时机 |
| --- | --- | --- |
| `TRIM_SERVICE_PORT` | `manifest.service_port` 声明的服务端口 | 服务类应用；脚本与 Docker Compose 中均可用（live 901、2939） |

- 未声明 `service_port` 的应用（如走统一网关 Socket 的包）没有该值来源，不要在脚本里假定其存在（live 2520 示例明确「不需要声明 `service_port`」）；Docker 应用应在 Compose 里用 `${TRIM_SERVICE_PORT}` 映射端口而不是写死（live 2932）。

## 用户与权限上下文

身份来源是 `config/privilege` 的 `username` / `groupname`（live 1007–1022）。

| 变量 | 含义（live 原文） | 指向 |
| --- | --- | --- |
| `TRIM_USERNAME` | 专用应用用户 | 应用运行身份（`run-as=package` 时的包用户） |
| `TRIM_GROUPNAME` | 专用应用用户组 | 同上 |
| `TRIM_UID` | 应用用户 ID | 同上 |
| `TRIM_GID` | 应用用户组 ID | 同上 |
| `TRIM_RUN_USERNAME` | 当前执行脚本的用户 | **当前脚本进程** |
| `TRIM_RUN_GROUPNAME` | 当前执行脚本的用户组 | 当前脚本进程 |
| `TRIM_RUN_UID` | 当前执行脚本的 UID | 当前脚本进程 |
| `TRIM_RUN_GID` | 当前执行脚本的 GID | 当前脚本进程 |

- 逐字口径（live 897）：`TRIM_USERNAME` 表示应用用户。`TRIM_RUN_USERNAME` 表示当前脚本的执行用户，**在特权操作中可能不同**。
- 因此：以 root 运行的生命周期脚本要用 `TRIM_USERNAME` 降权，live 1063–1066 的示例是 `runuser -u "$TRIM_USERNAME" -- /var/apps/myapp/target/server/myapp`；不要用 `TRIM_RUN_USERNAME` 当服务身份。
- `TRIM_RUN_*` 适合诊断，不应作为鉴权依据（live 1082–1093）。

## 数据共享

| 变量 | 含义（live 原文） | 分隔符 | 生成方式 |
| --- | --- | --- | --- |
| `TRIM_DATA_SHARE_PATHS` | `config/resource` 声明的数据共享路径 | `:` | 安装应用时系统自动创建声明的共享目录并授予运行用户 ACL（live 1135） |
| `TRIM_DATA_ACCESSIBLE_PATHS` | 用户授权的可访问路径 | `:` | 用户在应用设置中授权目录（live 1073–1078、810–812） |

- 共享目录也可以用软链访问：`/var/apps/myapp/share/documents`（live 905、1131）。注意 live 自身两种拼写都出现——目录树写作 `shares/`（live 602），软链路径写作 `share/`（live 905、1131）；不要依赖该拼写差异。
- 使用这些路径读写前，应用**仍应验证文件权限**（live 907）。把内容返回给用户前还要用当前使用用户的 `uid` 检查目标路径权限（live 4674）。
- 版本门槛：live 未给。仅能查到文档更新日志（live 129，2025-12-31）记「环境变量文档新增授权目录列表相关说明」——这是**文档变更日期，不是系统版本门槛**，不要写成 `os_min_version` 依据。
- 通知机制：live **没有**描述这些路径在运行期变更时的通知/回调机制（live 未标注）。不要假定系统会通知应用刷新；需要刷新时由应用自己的配置流程（`config_*`）或页面上「刷新授权状态」类动作完成（live 3562 建议保留手动刷新按钮，属开放 API 场景）。

## 临时文件与日志

| 变量 | 含义（live 原文） | 时机 | 版本门槛 |
| --- | --- | --- | --- |
| `TRIM_TEMP_LOGFILE` | 生命周期脚本用于输出用户可见错误信息的临时日志文件 | 生命周期脚本内（协议见下节） | live 未标注 |
| `TRIM_TEMP_UPGRADE_FOLDER` | 升级过程临时目录 | 升级阶段 | live 未标注 |
| `TRIM_PKGINST_TEMP_DIR` | 安装时的临时解压目录 | 安装阶段 | live 未标注 |
| `TRIM_TEMP_TPKFILE` | 应用包解压目录 | 安装/升级解包阶段 | live 未标注 |

- `TRIM_PKGINST_TEMP_DIR` 与 `TRIM_TEMP_TPKFILE` 在 live 中的释义都落在「解压目录」附近（live 917–918），两者关系、生命周期与清理责任**live 未说明**；审计时不要据其推断路径层级或假设其存在，只按「临时目录，不要持久化数据」使用。

## 系统上下文

| 变量 | 含义（live 原文） |
| --- | --- |
| `TRIM_SYS_VERSION` | 完整飞牛 fnOS 版本 |
| `TRIM_SYS_VERSION_MAJOR` | 系统主版本 |
| `TRIM_SYS_VERSION_MINOR` | 系统次版本 |
| `TRIM_SYS_VERSION_BUILD` | 构建号 |
| `TRIM_SYS_ARCH` | 系统 CPU 架构 |
| `TRIM_KERNEL_VERSION` | 内核版本 |
| `TRIM_SYS_MACHINE_ID` | 设备唯一标识 |
| `TRIM_SYS_LANGUAGE` | 系统语言 |

- live 933：系统变量适合用于**诊断和兼容性检查**；不要让实际行为与 `manifest` 声明的支持范围冲突（即不要在运行时偷偷支持 `os_min_version` 之外的系统）。
- `TRIM_SYS_MACHINE_ID` 是设备唯一标识：属设备级信息，别写进用户可见日志或对外响应。

## 开放 API 认证

| 变量 | 含义（live 原文） | 注入方式 | 版本门槛 |
| --- | --- | --- | --- |
| `TRIM_API_TOKEN` | 应用调用开放 API 时使用的认证 token | 系统在调用应用脚本时自动注入，例如启动 `cmd/main` 等后端脚本（live 3660） | 开放 API 需系统 `1.2.0401` 及以上、App `1.34.0` 及以上（live 75） |

- 用法：`Authorization: Bearer <token>`，请求体不额外传认证字段（live 3674）。
- live 3670 逐字警告：`TRIM_API_TOKEN` 可能会在应用重新注册、重新安装或运行环境变化后更新。应用每次调用时都应从当前进程环境变量读取，**不要把它持久化到数据库、文件或应用配置中，也不要写进前端代码或静态文件**。
- 审计点：代码里出现把该 token 写盘、写进前端 bundle 或写进 `etc/` 的行为即视为失败项。

## 向导变量（无 `TRIM_` 前缀）

- 向导中收集的值会变成环境变量，**这些变量不使用 `TRIM_` 前缀**（live 937）。字段名即变量名：字段 `wizard_username` → 环境变量 `wizard_username`（live 1700、1718）。

| 向导文件 | 展示时机 | 收集值的去向 |
| --- | --- | --- |
| `wizard/install` | 安装时显示 | 作为环境变量提供给生命周期脚本 |
| `wizard/upgrade` | 升级时显示 | 同上 |
| `wizard/uninstall` | 卸载时显示 | 同上（如保留/删除数据的选择，live 680） |
| `wizard/config` | 安装后从应用设置中显示 | 提交后的值**继续作为环境变量提供给应用使用**（live 1692） |

- live 991 / 1808：自定义向导变量**不要使用 `TRIM_` 前缀**，该前缀保留给系统变量；向导值属于不可信输入（live 994），UI 校验不是安全边界，脚本内必须复验。

## 用户可见错误协议

live 的完整口径（逐字）：

- 「生命周期脚本可以在返回失败码前，将清晰的错误信息写入 `TRIM_TEMP_LOGFILE`。」（live 734）
- 「生命周期脚本失败时，请在以非零状态退出前，将清晰的错误信息写入 `TRIM_TEMP_LOGFILE`。」（live 920）
- 「这类信息应简短并可执行。它们可能会在安装、启动、升级或配置流程中展示给用户。」（live 743）
- 变量定义：「生命周期脚本用于输出用户可见错误信息的临时日志文件。」（live 915）
- 建议项：「使用 `TRIM_TEMP_LOGFILE` 输出清晰的用户可见错误信息。」（live 995）

live 736–740 的官方示例（原文，归类为 `cmd/main`）：`if [ ! -f "$TRIM_PKGETC/config.conf" ]; then echo "Missing configuration file." > "$TRIM_TEMP_LOGFILE"; exit 1; fi`

即协议为：**先写 `TRIM_TEMP_LOGFILE`，再以非零状态退出（`exit 1`）**，用户即可在对应流程中看到该条信息。

### live 未记载、不得当契约的两点

1. **「不写则用户只看到『执行XX脚本出错且原因未知』」**：该文案在 live 全文 0 命中。「未写时的默认兜底提示」live 未给出原文，任何具体文案都无官方依据；引用它必须标注为非官方观察。
2. **「`TRIM_TEMP_LOGFILE` 只在 `cmd/main`、`cmd/install_*`、`cmd/upgrade_*` 有效，`cmd/config_*`、`cmd/uninstall_*` 不支持」**：live 未记载该作用域限制，且与之**直接冲突**——live 743 明确把「配置流程」列入错误信息可能展示的范围。在实机逐脚本验证前，不要把它写进契约或审计规则；反过来说，也不能因为「配置流程可能展示」就假定 `uninstall_*` 一定支持。

## 生命周期脚本与调用时机

| 脚本 | 作用（live 原文） | 流程中的位置 |
| --- | --- | --- |
| `install_init` | 安装文件应用前执行。 | 安装：`install_init` → 应用包文件 → `install_callback` |
| `install_callback` | 安装文件应用后执行。 | 同上 |
| `main` | 处理 `start`、`stop` 和 `status`。 | 运行控制（见下节） |
| `upgrade_init` | 升级前执行。 | 升级：`upgrade_init` → 应用新包 → `upgrade_callback` |
| `upgrade_callback` | 升级后执行。 | 同上 |
| `uninstall_init` | 卸载前执行。 | 卸载：`uninstall_init` → 移除已安装文件 → `uninstall_callback` |
| `uninstall_callback` | 卸载清理后执行。 | 同上 |
| `config_init` | 配置变更应用前执行。 | 配置：`config_init` → 更新配置变量 → `config_callback` |
| `config_callback` | 配置变更应用后执行。 | 同上 |

来源：live 623–693（表 621–631、各流程图 635–685）。

- live 639：脚本应尽量**具备可重复执行能力**；开发和恢复过程中，安装、升级和配置流程都可能被重新执行 → 幂等是硬要求。
- 升级：适合处理数据迁移、配置迁移和兼容性检查；**如果应用正在运行，飞牛 fnOS 可能会在升级前停止应用，并在升级完成后重新启动**（live 665–667）。脚本不能假定升级期间服务仍在跑。
- 卸载：卸载逻辑应**尊重用户数据**；如果允许用户选择保留或删除数据，在 `wizard/uninstall` 收集，并在卸载脚本中执行（live 680）。
- 配置：当用户配置变更需要**更新文件、重启服务或通知应用进程**时使用该流程（live 693）；`wizard/config` 提交的值会继续作为环境变量提供给应用（live 1692）。
- 安装：需要在应用首次启动前完成的检查和初始化可放在该流程（live 652）。

## 运行控制与退出码

`cmd/main` 负责处理应用运行状态（live 697）。退出码（live 724–728，逐字）：

- `0`：成功，或在 `status` 中表示正在运行。
- `1`：失败。
- `3`：在 `status` 中表示未运行。

官方 `status` 代码注释（live 714，逐字）：`# Return 0 when running, 3 when not running.` 未识别的动作返回 `1`（live 718–720、977）。

- `start` / `stop` 必须由脚本自己完成真实启停（live 703–711），不要把启停交给系统兜底。
- `manifest` 里 `ctl_stop=true` 表示应用有启动、停止和状态检查逻辑，应用中心会**显示启动、停止和运行状态**（live 2521、2870）；`ctl_stop=false` 会隐藏启动和停止控制，适用于只提供静态页面、不运行后台服务的应用（live 323、724）。
- 状态查询时机：live **未写**系统轮询状态的方式与间隔（live 未标注），只定义了 `status` 的 `0`/`3` 语义，以及 `ctl_stop` 控制入口显示。因此审计只应校验语义正确，不要凭空设置「轮询超时」要求。
- `status` 必须检查真正代表可用性的进程/端口/容器，不能无条件 `exit 0`：官方示例用 `pgrep -f "myapp.*$TRIM_SERVICE_PORT"`（live 972–975）。Docker 应用的「状态一直显示未运行」常见原因是 `cmd/main` 中的容器名与 Compose 的 `container_name` 不一致（live 3136）。PID 文件方式要防陈旧 PID 与 PID 复用误判。

## 审计速查（脚本作者最常写错）

1. **硬编码路径**：违反 live 884；一律用 `TRIM_APPDEST`/`TRIM_PKGETC`/`TRIM_PKGVAR`/`TRIM_PKGTMP`/`TRIM_PKGHOME`/`TRIM_PKGMETA`。
2. **`status` 无条件返回 0**：`ctl_stop=true` 时应用中心据此显示运行态（live 2876），假阳性会让用户看到「运行中」的服务已经死了。
3. **`exit 3` 写成别的码**：未运行必须是 `3`，不能用 `1` 代替（live 726–728）。
4. **错误信息不写 `TRIM_TEMP_LOGFILE` 或写成长文件转储**：live 743 要求简短、可执行；未写时用户拿不到原因（兜底文案 live 未记载，不要照抄民间说法）。
5. **把处理脚本身份当服务身份**：特权阶段 `TRIM_RUN_USERNAME` 可能是 root，服务必须降权到 `TRIM_USERNAME`（live 897、1057–1060）。
6. **持久化 `TRIM_API_TOKEN`**：live 3670 明确禁止写盘/写前端；且该 token 会随重装、重注册、环境变化更新。

## 与 `official-contract.md` 的口径差异（供主 agent 处理）

1. **环境变量清单不全**：`official-contract.md`「环境变量、权限与资源」一节（第 131–143 行）缺少 `TRIM_GROUPNAME`、`TRIM_UID`、`TRIM_GID`、`TRIM_RUN_USERNAME`/`TRIM_RUN_GROUPNAME`/`TRIM_RUN_UID`/`TRIM_RUN_GID`、`TRIM_TEMP_TPKFILE`、`TRIM_API_TOKEN`、`TRIM_SYS_VERSION_MAJOR`/`TRIM_SYS_VERSION_MINOR`/`TRIM_SYS_VERSION_BUILD`、`TRIM_SYS_MACHINE_ID`、`TRIM_SYS_LANGUAGE`（live 888–895、905、912、918–925）。
2. **升级路径说法需并列官方行为**：第 120 行标注 `upgrade_init`/`upgrade_callback` 为「官方包结构名称；本 Skill 实机更新固定卸载后安装」——live 654–667 给出官方升级流程与「升级前可能停应用、升级后重启」，建议补上该行为描述，同时保留 Skill 的实机选择说明。
3. **错误协议展示面可补**：第 125 行只说「失败前把简短、可执行的用户提示写入 `TRIM_TEMP_LOGFILE`」，可补 live 743 的展示范围（安装、启动、升级或配置流程）；但**不要**补入任何「默认兜底文案」或「脚本作用域限制」，live 无据（见上文「live 未记载」）。
4. **share/ 与 shares/ 拼写**：第 79 行的谨慎口径与 live 一致，无需修改（live 602 用 `shares/`，live 905、1131 用 `share/`）。
5. **向导变量前缀**：第 197–198 行「建议 `wizard_` 前缀 / 不要使用保留的 `TRIM_` 前缀」与 live 991、1808 一致，仅措辞强弱不同（live 是「不要使用」），可选统一为禁止式。

## 来源

- `# 环境变量`：`official-docs-live.md` 第 856–997 行（页首 `Source: …/core-concepts/environment-variables`，第 854 行）——应用信息 867–872、路径 874–884、用户与权限 886–897、网络和资源 899–907、开放 API 认证 909–911、日志和临时文件 913–920、系统上下文 922–933、向导变量 935–945、示例 947–987、建议 989–995。
- `# 应用框架`：第 570–745 行（`Source: …/core-concepts/framework`，第 568 行）——安装后目录 576–608、关键目录 610–621、生命周期脚本 623–639、安装流程 641–652、升级流程 654–667、卸载流程 669–680、配置流程 682–693、运行控制 695–730、用户可见错误 732–743。
- 旁证（同快照）：`# 应用权限` 1001–1103（`TRIM_RUN_*` 与降权 1063–1093）、`# 应用资源` 1109–1161（`data-share` 与 `TRIM_DATA_SHARE_PATHS` 1135–1137）、`# 用户向导` 1677–1816（向导变量 1681、1692、1700、1724、1812–1814）、`# 更新日志` 63–138（开放 API 版本门槛 75、授权目录列表条目 129）、`## 接口调用认证` 3656–3680（`TRIM_API_TOKEN`）、ACL 检查 4674、Docker 状态排查 3136、`ctl_stop` 示例 318/323、2509/2521、2868/2876。
- 快照 sha256：`7c5b223c2f9f42f5c31e0bcbb78127bcd5aa9d74a0c30945884cd08266ada6ba`（149,979 字节，抓取于 2026-12-01）。
