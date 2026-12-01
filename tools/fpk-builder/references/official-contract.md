# fnOS FPK 官方契约

本页是实现和审查 fnOS 应用包时的规范基线。除特别标注为“实测”外，内容均来自飞牛开发者文档。官方文档与本页冲突时，以官方最新文档为准；运行设备的偶然目录、旧版工具帮助或某个项目的做法不能覆盖官方契约。

## 目录

- [来源与适用范围](#来源与适用范围)
- [包目录和安装目录](#包目录和安装目录)
- [Manifest](#manifest)
- [生命周期和状态码](#生命周期和状态码)
- [环境变量、权限与资源](#环境变量权限与资源)
- [用户入口](#用户入口)
- [向导、依赖和运行时](#向导依赖和运行时)
- [开放 API](#开放-api)
- [图标与发布检查](#图标与发布检查)
- [CLI 契约](#cli-契约)
- [实测的 FPK 容器结构](#实测的-fpk-容器结构)

## 来源与适用范围

官方机器可读版本：

- `https://developer.fnnas.com/llms-full.txt`
- `https://developer.fnnas.com/llms.txt`

**本 Skill 内置了官方全文快照 `references/official-docs-live.md`**（149,979 字节，sha256 `7c5b223c2f9f42f5c31e0bcbb78127bcd5aa9d74a0c30945884cd08266ada6ba`，抓取于 2026-12-01），离线可查、`fpk.py sources --check` 会同时校验远端内容与本地快照。口径优先级：**快照/官方最新文档 > 本页蒸馏 > 设备实测**；凡与实测冲突处以实测为准并在文中标注。

版本标注说明：快照对应 2026-07-31 版官方文档。旧版本官方文档用 `New!` / `Update!` 徽标标注过 `V1.1.8+` 之类的字段版本，**新版已不再保留这些徽标**；因此本页只保留官方明确写出的版本门槛（如统一网关 `1.1.3100`、开放 API 系统 `1.2.0401` / App `1.34.0`）。需要兼容更早系统时，请以目标设备实测为准。

按主题蒸馏的参考文档（均由上述快照蒸馏）：

- [middleware-and-runtimes.md](middleware-and-runtimes.md)：中间件（redis / MinIO / RabbitMQ）与运行时（Python / Node.js / Java）依赖
- [env-vars-and-errors.md](env-vars-and-errors.md)：环境变量语义、生命周期脚本、用户可见错误与退出码
- [ui-and-wizard.md](ui-and-wizard.md)：应用入口 `.url`、CGI、用户向导、图标
- [open-api-calling.md](open-api-calling.md)：开放 API 调用方式、`api-scope`、文件授权与 ACL
- [open-api-page-and-gateway.md](open-api-page-and-gateway.md)：页面路由/交互 API、错误码、统一网关与登录认证

需要同时核对官方文档源码的开发者，可以通过 `FNNAS_DOCS_ROOT` 指向自己的本地文档仓库；Skill 只记录仓库内相对路径，不记录个人文件系统位置。

重点原文：

- `docs/core-concepts/framework.md`
- `docs/core-concepts/manifest.md`
- `docs/core-concepts/environment-variables.md`
- `docs/core-concepts/privilege.md`
- `docs/core-concepts/resource.md`
- `docs/core-concepts/app-entry.md`
- `docs/core-concepts/index-cgi.md`
- `docs/core-concepts/gateway-registration.md`
- `docs/core-concepts/wizard.md`
- `docs/core-concepts/dependency.md`
- `docs/core-concepts/runtime.md`
- `docs/core-concepts/icon.md`
- `docs/cli/fnpack.md`
- `docs/cli/appcentercli.md`

## 包目录和安装目录

fnpack 项目至少包含：

```text
app/
cmd/
config/
  privilege
  resource
wizard/
manifest
ICON.PNG
ICON_256.PNG
```

声明 `desktop_uidir` 时，`app/{desktop_uidir}/` 必须存在。UI 目录通常是 `app/ui/`，其中可包含 `config`、`index.cgi` 和 `images/`。

`fnpack build` 之前会检查以下路径，缺一即打包失败：`manifest`、`config/privilege`、`config/resource`、`ICON.PNG`、`ICON_256.PNG`、`app/`、`cmd/`、`wizard/`，以及声明了 `desktop_uidir` 时的 `app/{desktop_uidir}/`。注意 **`wizard/` 即使没有任何向导页面也必须存在**，这是"空骨架打包失败"的常见原因。

安装后使用 `/var/apps/{appname}` 作为稳定入口：

```text
/var/apps/{appname}/target  -> 实际应用文件
/var/apps/{appname}/etc     -> 持久配置
/var/apps/{appname}/var     -> 持久运行数据
/var/apps/{appname}/tmp     -> 临时数据
/var/apps/{appname}/home    -> 应用用户数据
/var/apps/{appname}/...     -> 系统为已声明共享目录建立访问链接
```

官方页面分别出现过 `share/` 与 `shares/` 表述；应用不要依赖该拼写差异。共享数据优先使用 `TRIM_DATA_SHARE_PATHS`，普通应用路径优先使用其他 `TRIM_*` 变量。不要把 `/volN/@appcenter`、`/usr/local/apps/@appcenter` 等某台设备上的物理位置写入应用逻辑。

## Manifest

基础字段：

- `appname`：稳定且唯一的应用 ID。当前实机 appcenter 约束长度为 3–32；官方文档未明确写出该限制，因此将它标记为设备观测约束并在目标设备复核。
- `version`：应用版本。**实测（fnpack 1.2.4，2026-10-04）**：只接受 `x.y.z` 或 `x.y.z-r`（x/y/z/r 均为整数），**四段版本号会被直接拒绝**——`Packing failed. Invalid version "0.0.2.1". Expected format: x.y.z[-r]`。上游用四段版本（如 `0.0.2.1`）时要先映射成三段 + 修订号（`0.0.2-1`），别等 build 失败才发现。
- `display_name`：用户可见名称。
- `desc`：应用描述。
- `source`：第三方应用使用 `thirdparty`。
- `maintainer`、`maintainer_url`：维护者信息。
- `distributor`、`distributor_url`：发布者与维护者不同时填写。

兼容和平台字段：

- `platform=x86`：x86 设备。
- `platform=arm`：ARM 设备。
- `platform=all`：同时支持 x86 与 ARM，仅用于不包含特定架构二进制的包（例如 Docker 应用）。不支持声明多个值。
- `os_min_version`、`os_max_version`：只声明真实测试过的范围。
- 旧 `arch` 字段已经废弃，不应再生成。

运行和入口字段：

- `ctl_stop=true|false`：是否在应用中心显示启动、停止与运行状态；静态页面、配置型或不应由用户手动启停的应用用 `false`。
- `service_port`：应用服务端口；不监听固定端口的应用可以省略，并按需设 `checkport=false`。
- `checkport=true|false`：启动前是否检查端口，默认 `true`。
- `desktop_uidir`：相对于 `app/` 的 UI 目录，默认 `ui`。
- `desktop_applaunchname`：应用卡片应打开的入口 ID。
- `micro_app=true`：使用前端 JS SDK / 开放 API 页面能力的前提（系统 ≥ `1.2.0401`、App ≥ `1.34.0`）。
- `disable_authorization_path`：是否隐藏授权目录设置。
- `install_type=root`：安装到系统分区；空值由用户选择存储位置。
- `install_dep_apps`：冒号分隔的直接依赖，可用 `name>version` 声明最低版本。
- `changelog`：面向用户的更新说明。

解析 manifest 时不要把它直接 `source` 到 shell。值可能有引号、空格或多行内容；解析器应保存原值边界，并对重复字段、缺失字段和非法平台给出明确错误。还要校验系统版本格式与上下限顺序、`name>version` 依赖表达式、1–65535 端口、布尔字段、`install_type` 以及不能逃出 `app/` 的 `desktop_uidir`。

## 生命周期和状态码

`cmd/` 可包含：

- `install_init`、`install_callback`
- `upgrade_init`、`upgrade_callback`（这些是官方包结构名称；本 Skill 的实机更新仍固定执行卸载后安装，不调用原位升级路径）
- `uninstall_init`、`uninstall_callback`
- `config_init`、`config_callback`
- `main`

官方升级流程可能先停止应用、升级完成后再启动，因此 `upgrade_*` 脚本必须能处理「应用当时处于停止状态」。本 Skill 的实机更新仍固定执行卸载后安装，不调用原位升级路径。

生命周期脚本需要尽量幂等。失败前把简短、可执行的用户提示写入 `TRIM_TEMP_LOGFILE`，同时返回非零状态。

**用户可见错误**（详见 [env-vars-and-errors.md](env-vars-and-errors.md)）：失败时把**简短、可执行**的错误信息写入 `TRIM_TEMP_LOGFILE`，再以非零状态退出；应用中心会在安装、启动、升级或配置流程中把该内容以对话框展示给用户。不要往该文件写长转储，也不要靠它承载业务日志。

> 口径提示：2026-07 版官方文档曾有一句「不写 `TRIM_TEMP_LOGFILE` 就直接 `exit 1` 会显示『执行XX脚本出错且原因未知』」，**新版官方文档已删除该表述**，本页因此不再作为契约收录（未经实机验证）。

`cmd/main` 接收 `start`、`stop`、`status`：

- `start`/`stop` 成功返回 `0`，失败返回 `1`。
- `status` 返回 `0` 表示运行中，返回 `3` 表示未运行。
- 不认识的动作返回 `1`。

状态检查应验证真正代表可用性的进程、PID 或容器，而不是无条件返回成功。PID 文件需要防止陈旧 PID 和 PID 复用误判。

## 环境变量、权限与资源

常用路径变量：

- `TRIM_APPDEST`、`TRIM_PKGETC`、`TRIM_PKGVAR`
- `TRIM_PKGTMP`、`TRIM_PKGHOME`、`TRIM_PKGMETA`
- `TRIM_APPDEST_VOL`

应用与系统上下文（完整语义、生效时机与版本门槛见 [env-vars-and-errors.md](env-vars-and-errors.md)）：

- `TRIM_APPNAME`、`TRIM_APPVER`、`TRIM_OLD_APPVER`、`TRIM_APP_STATUS`
- `TRIM_USERNAME`、`TRIM_GROUPNAME`、`TRIM_UID`、`TRIM_GID`（应用专用身份）
- `TRIM_RUN_USERNAME`、`TRIM_RUN_GROUPNAME`、`TRIM_RUN_UID`、`TRIM_RUN_GID`（当前执行脚本的身份；特权阶段可能与应用身份不同）
- `TRIM_SYS_VERSION` 及 `_MAJOR` / `_MINOR` / `_BUILD`、`TRIM_SYS_ARCH`、`TRIM_SYS_MACHINE_ID`、`TRIM_SYS_LANGUAGE`、`TRIM_KERNEL_VERSION`
- `TRIM_SERVICE_PORT`
- `TRIM_DATA_SHARE_PATHS`、`TRIM_DATA_ACCESSIBLE_PATHS`
- `TRIM_TEMP_LOGFILE`、`TRIM_TEMP_UPGRADE_FOLDER`、`TRIM_PKGINST_TEMP_DIR`、`TRIM_TEMP_TPKFILE`
- `TRIM_API_TOKEN`（调用开放 API 用，系统 ≥ 1.2.0401 / App ≥ 1.34.0；不得落盘或下发给前端）

权限默认使用专用包用户：

```json
{
  "defaults": {"run-as": "package"},
  "username": "myapp",
  "groupname": "myapp",
  "join-groups": ["video", "render"]
}
```

- `username` / `groupname` **可以省略**：省略时系统按 `manifest.appname` 生成。显式声明更可控（账号名不会随 appname 变动），也是本 Skill 打包时的默认要求；省略只会得到一条警告，不是错误。
- `join-groups` 仅在需要访问受系统用户组保护的资源时使用（例如视频设备与硬件加速相关的 `video`、`render`）。每加一个组都会扩大进程可访问范围，只加真正需要的。
- `run-as=root` 应触发高风险提示。只有生命周期脚本确实需要特权时才用，且长期服务应在启动前降权：

```bash
runuser -u "$TRIM_USERNAME" -- /var/apps/myapp/target/server/myapp
```

`config/resource` 可声明：

- `data-share`：由系统创建、并以 **Windows ACL**（不是 POSIX ACL）授权的共享目录。`name` 支持多级路径（推荐用应用名作顶级目录，如 `myapp/documents`）；`permission.rw` / `permission.ro` 只在**其他应用或系统用户**也要访问时才需要。系统会为应用运行用户自动授予所需 ACL。
- `usr-local-linker`：把稳定的 bin、lib、etc 接口链接到 `/usr/local/{bin,lib,etc}`，应用启动时创建、停止时移除。可执行文件名要带应用标识（如 `myapp-cli`），**避免 `cli`、`server`、`tool` 这类通用名**，否则会与系统命令或其它应用抢占同一路径。
- `docker-project`：指向 `app/` 下含 `docker-compose.yaml` 的项目目录（`path` 相对于 `app/`，如 `docker`）。
- `api-scope`：开放 API 的权限范围数组，**只声明实际用到的 scope**（如 `trim.file.userAccess`、`trim.file.userAcl`、`trim.system.getPlatformConfig`）；官方示例里的尾逗号是非法 JSON，照抄会解析失败。详见 [open-api-calling.md](open-api-calling.md)。

只声明应用实际需要的资源，资源名应跨版本稳定。

data-share 的访问路径有两种：环境变量 `TRIM_DATA_SHARE_PATHS`，以及应用目录下的链接容器。实测（2026-09-24，fnOS arm64）容器名为**复数** `shares/`，形如 `/var/apps/{appname}/shares/{name}` → `/vol1/@appshare/{name}`；官方文档写的是单数 `share/`。应用逻辑应优先用环境变量，不要硬编码任一拼写。

## 用户入口

端口入口用于独立服务；它不继承 NAS 登录态。入口的 `port` 应与 `manifest.service_port` 及服务监听保持一致。

CGI 入口：

- 常用路径为 `/cgi/ThirdParty/{appname}/index.cgi/`。
- 系统在调用 CGI 前检查 NAS 登录态。
- `protocol` 和 `port` 对 CGI 路由无效。
- 不支持 WebSocket，不适合长请求、高流量 API 或常驻服务。

统一网关：

- `gatewayPrefix` 使用 `/app/{appname}` 或其稳定子路径。
- `gatewaySocket` 只写 socket 文件名；服务在 `${TRIM_APPDEST}` 创建它。
- 系统验证会话后转发到 Unix Socket。
- 身份 Header 为 `X-Trim-Userid`、`X-Trim-Isadmin`、`X-Trim-Username`。
- 网关只提供已登录身份，业务权限仍由应用验证。
- HTTP 和 WebSocket 路由都应保持在声明的前缀下。

`app/ui/config` 是 JSON。入口 ID 使用 appname 前缀，并与 `desktop_applaunchname` 对齐。文件打开入口收到的 `path` 查询参数仍是不可信输入。

`.url` 下的入口字段（详见 [ui-and-wizard.md](ui-and-wizard.md)）：

- `type`：`iframe` 在 fnOS 桌面窗口内嵌打开，`url` 在浏览器标签页/外部视图打开（别写反）。
- `protocol`：`http`、`https`，或**空字符串交给系统自适应**。
- `port`：独立服务入口的端口，CGI 与统一网关入口不需要声明。
- `url`：应用内相对路径；`allUsers=false` 表示仅管理员可见。
- `fileTypes` + `noDisplay`：文件右键入口关联的扩展名，以及是否只在右键菜单出现；右键打开时系统自动追加 `path` 全路径参数。
- `control.accessPerm`：入口在应用设置中的可编辑性（`editable` / `readonly` / `hidden`）；仅管理员可见的入口建议同时用 `allUsers=false` + `accessPerm=readonly`。旧版官方文档还列过 `portPerm` / `pathPerm`，**新版文档已不再记载**，不要在新包中使用。
- `port`、`url` 可用 `${wizard_port}`、`${wizard_path}` 这类占位符引用向导变量。

统一网关入口需要 `os_min_version` 至少 `1.1.3100`，且不需要 `service_port`；网关路由会忽略 `protocol` 与 `port`。Docker 应用走网关时，必须把 `${TRIM_APPDEST}` 挂进容器，否则声明的 socket 在容器外根本不存在。

## 向导、依赖和运行时

四种向导文件为 `install`、`upgrade`、`uninstall`、`config`，内容都是步骤数组。字段值会作为同名环境变量交给生命周期脚本。

- 自定义字段建议使用 `wizard_` 前缀。
- 不要使用系统保留的 `TRIM_` 前缀。
- 密钥使用 `password` 类型，但脚本仍不得记录该值。
- UI 校验不是安全边界，生命周期脚本必须再次校验。

`install_dep_apps` 的多个依赖按从右到左的顺序安装和启用，且不会递归补齐嵌套依赖。当前应用直接需要的依赖应全部显式声明。

官方运行时示例包括 `python312`、`nodejs_v22`、`java-21-openjdk`。调用前将对应 `/var/apps/{runtime}/target/bin` 加入 `PATH`，并在干净设备验证依赖确实可安装。另有 2026-11 实机验证可用的 `bunjs`（不在官方 live 快照的名字清单里，声明与调用写法见 [middleware-and-runtimes.md](middleware-and-runtimes.md)）。

## 开放 API

开放 API 让应用调用 fnOS 的开放能力（读用户文件、页面路由等），要求 **fnOS ≥ 1.2.0401 且 App ≥ 1.34.0**：

- 前端使用 `@trimjs/web-app` 的 JS SDK；前提是 `manifest` 声明 `micro_app=true`。
- 权限在 `config/resource` 的 `api-scope` 里声明，只声明实际用到的范围。
- 后端 API 不是普通 HTTP 服务：走 Unix socket `/var/run/trim_open_gateway_apiscope.socket` 的 `POST /api/v1/trimapp`，认证用 `TRIM_API_TOKEN`（每次从环境变量读取，**禁止落盘、写库或下发给前端**）。
- 文件访问必须先取得用户授权（`pickSharedFile` 管理员共享授权 / `pickUserFile` 个人授权）；拿到授权后仍要用 `trim.file.checkUserACL` 按**当前用户**判断可读/可写/可删。文件授权不可查询，也没有删除接口。
- 页面路由与页面交互 API 只负责打开页面，**不替应用做授权判断**。

字段级契约、调用示例、错误码与统一网关细节见 [open-api-calling.md](open-api-calling.md)、[open-api-page-and-gateway.md](open-api-page-and-gateway.md)。

## 图标与发布检查

- `ICON.PNG`：64×64。
- `ICON_256.PNG`：256×256。
- PNG 或 JPG、sRGB、单文件不超过 1024 KB。
- 画布为**完整正方形**；视觉主体用**圆角矩形**风格，**不要**用直角大方块铺满画布（圆角、留白、阴影尽量与系统图标一致）。
- 入口使用 `images/icon_{0}.png` 时，UI 目录下对应的 `icon_64.png` 与 `icon_256.png` 都必须存在（与包根的两张是不同用途的文件）。
- 入口使用 `images/icon_{0}.png` 时，相应 64 和 256 图标必须存在。

发布前至少覆盖首次安装、卸载后安装新版本、启动、停止、重启、卸载保留/删除数据、权限拒绝、依赖不可用、资源不足及所有声明架构。

## CLI 契约

官方 fnpack 1.2.3 文档入口：

```bash
fnpack create <appname>
fnpack create <appname> --template docker
fnpack create <appname> --without-ui true
fnpack build
fnpack build --directory <path>
```

1.2.3 二进制实测还接受 `build -d <path>`，但自动化应优先使用帮助中确认的参数，不能把旧 fnOS 设备上的 fnpack 1.0.0 当成发布构建器。

官方 appcenter-cli 文档入口：

```bash
appcenter-cli install-fpk myapp.fpk
appcenter-cli install-fpk myapp.fpk --env config.env
appcenter-cli install-local
appcenter-cli default-volume
appcenter-cli list
appcenter-cli start myapp
appcenter-cli stop myapp
```

不同设备版本的帮助文本可能不完整。远程自动化应先执行只读探测，再调用已验证的子命令，并保留原始输出。

## 实测的 FPK 容器结构

以下是对 fnpack 1.2.3 产物的观察，不是文档承诺：

- `.fpk` 是 gzip 压缩 tar。
- 外层包含 `manifest`、`app.tgz`、`cmd/`、`config/`、`wizard/` 和图标。
- `manifest.checksum` 等于 `app.tgz` 字节内容的 MD5。
- fnpack 会把 staging 中的 `.DS_Store` 带入产物，因此构建前必须主动清理或拒绝。

审计器应验证这些实测不变量，但报错应说明这是当前工具链格式验证，而非永不变化的公开格式。外层发布制品另外生成 SHA-256。
