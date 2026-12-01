# UI 入口、CGI、用户向导与图标

官方开发者文档最新版（live 快照）中「应用入口 / index.cgi / 用户向导 / 图标」四块的逐字蒸馏，行号见文末「来源」。
live 未记载的内容一律标为「**live 未记载**」——不要按旧快照、旧字段名或记忆补写。

## 入口文件与 ID 命名

- `manifest` 的 `desktop_uidir` 是「相对于应用目录的 UI 目录」，**默认值 `ui`**（live 804）；因此入口配置默认在 `app/ui/config`，JSON 顶层是 `.url` 对象（live 1264）。
- 入口 ID 应**保持稳定，并使用 `appname` 作为前缀**，例如 `myapp.main`（live 1264）。
- 多入口时用 `manifest` 的 `desktop_applaunchname` 指定「从应用中心应用卡片打开」的入口 ID；该 ID 应与 `{desktop_uidir}/config` 中定义的入口一致（live 805、1260）。
- 目录形态：`app/ui/config`、`app/ui/images/icon_64.png`、`app/ui/images/icon_256.png`（live 1252–1262）。
- 设计纪律：入口应保持克制，每个入口对应一个明确的用户任务；只声明应用**确实支持**的文件类型（live 1371、1370）。

## `.url` 字段逐条契约

- **`title`**：用户看到的入口名称（live 1270）。
- **`icon`**：**相对于 UI 目录**的图标路径；可用 `{0}` 表示不同尺寸，例如 `images/icon_{0}.png`（live 1271）。系统把 `{0}` 替换为所需尺寸，例如 `icon_64.png` 或 `icon_256.png`（live 2102）。
- **`type`**：打开方式（live 1272–1274）。`iframe` = 在飞牛 fnOS 桌面窗口内打开；`url` = 在浏览器标签页或外部 Web 视图中打开。取舍：需要在桌面窗口内打开用 `iframe`，需要完整浏览器能力用 `url`（live 1306）。**实测提醒**：入口 URL 需要携带查询串（例如固定访问密钥）时优先 `url`；`iframe` 下带查询串的解析未完全隔离验证（见下节「入口 URL 的能力边界」）。
- **`protocol`**：`http`、`https`，或使用**空字符串交给系统自适应处理**（live 1275；更新日志 2025-12-31 复述见 live 131）。「省略 `protocol` 时默认 `http`」**live 未记载**，与本条「空串才自适应」表述不同，不要写进交付物。
- **`port`**：服务端口；需要向导中收集的端口时使用 `${wizard_port}`（live 1276）。CGI 与统一网关入口会**忽略** `protocol`、`port`（live 1386、1414、1563–1564）。
- **`url`**：入口打开的路径；需要向导中收集的路径时使用 `${wizard_path}`（live 1277）。`${wizard_path}` 的可替换范围**只到 path 段**：放进查询串实测不生效（见下节）。
- **`allUsers`**：控制入口是否对所有用户可见（live 1278）。仅限管理员使用的入口建议**同时**用 `allUsers=false` + `control.accessPerm=readonly`（live 1310、1369）。
- **`fileTypes`**：文件入口支持的文件扩展名（live 1279）。
- **`noDisplay`**：在桌面隐藏入口，**但保留文件操作入口**（live 1280）。
- **`control`**：可选字段，定义应用设置中的入口设置行为（live 1281–1284）：`control.accessPerm=editable` 用户可以编辑；`=readonly` 用户可以查看但不能编辑；`=hidden` 隐藏该设置。
  - `control.portPerm` / `control.pathPerm` **live 未记载**（本快照只出现 `accessPerm`）。不要凭旧文档写入，也不要声称它们属于/废弃于某版本。
- **向导占位符版本门槛**：`${wizard_*}` 用于入口 `port`/`url`（live 1276–1277）；「应用入口配置支持使用环境变量」见于更新日志 2025-12-31（live 130）。live **未给具体系统版本号**，需要版本判断时只能引用这个日期条目。
- **实测边界（2026-10）**：`${host}`、`${wizard_port}` 在 authority 段可靠；`${wizard_*}` 出现在**查询串**里不会被替换——请求会退化成不带查询串的 `/`。不要把安装期才确定的密钥/令牌写进入口 URL 的查询串。

## 入口 URL 的能力边界（实测 2026-10）

官方契约只承诺「`port` / `url` 里可以用 `${wizard_*}`」，实际可用范围比字面更窄。以下结论来自真机 A/B：同一应用、同一桌面，只改包内 `ui/config` 与库里登记的入口，再点图标看服务端日志。

1. **入口只在安装时登记一次。** 安装时应用中心把包内 `app/ui/config` 的 `url` / `type` / `port` 抄进自己的库（PostgreSQL `appcenter.app_service`）。之后改**已安装**的 `{appdata}/ui/config` 再 stop/start，登记值不变——**改端口、改路径、换密钥想影响桌面图标，只能重装**（直接改库不是可交付方案）。升级是否重新登记**未实测**，不要假定。
2. **查询串里的占位符不替换。** 在向导字段真实存在、`app_env` 里也有值的情况下，`/?k=${wizard_xxx}` 打开后服务端只收到 `/`（查询串和值一起丢失）。个别组合（`iframe` + 占位符）下值会被并进 path（`/<值>`）。换成**字面量** `/?k=<值>` 立即正常。
3. **字面量查询串可用。** 已发布应用里有 `?ver=0.0.1`、`?uH1=…` 等在用；实测 `?k=<固定值>` 也能直接打开。
4. **推论：入口 URL 只适合承载「打包时就确定」的东西**（端口、固定路径、固定密钥）。安装期才确定的秘密进不去：
   - 要「点图标免登录」→ 凭据只能**构建时写死**，代价是随包公开、不可轮换（已装用户的图标带着旧值，换值等于要求重装）；
   - 要「安装时自选凭据」→ 保留应用自己的登录页，首次打开粘贴一次（cookie 有效期取决于应用）。
5. **验证方法**（比读压缩过的前端代码快）：
   - 看服务端**请求日志里的 path**（`/` 还是 `/<值>`，直接说明查询串去哪了）；
   - 查库里的登记行，与包内 `ui/config` 逐字段比对；
   - 桌面是 SPA，改库后先刷新再点。

```sql
-- 安装后核对登记到的入口（表结构以设备为准）
select a.app_name, s.service_name, s.type, s.url
  from app_service s join app a on a.id = s.app_id
 where a.app_name = '<AppName>';
```

## 桌面图标入口示例

```json title="app/ui/config"
{
  ".url": {
    "myapp.main": {
      "title": "My App", "icon": "images/icon_{0}.png", "type": "iframe",
      "protocol": "http", "port": "8080", "url": "/", "allUsers": true
    }
  }
}
```

（live 1290–1304。）管理员专用入口把 `allUsers` 设为 `false` 并加 `"control": {"accessPerm": "readonly"}`（live 1312–1328）。

## 文件右键入口（fileTypes + noDisplay）

```json title="app/ui/config"
{ ".url": { "myapp.editor": {
  "title": "Text Editor", "icon": "images/editor_{0}.png", "type": "iframe",
  "protocol": "http", "port": "8080", "url": "/edit", "allUsers": true,
  "fileTypes": ["txt", "md", "json"], "noDisplay": true } } }
```

（live 1335–1351。）用户通过该入口打开文件时，**飞牛 fnOS 会在 URL 后追加 `path` 查询参数**（live 1353），即右键打开时自动补 `?path=<文件全路径>`：

```text
http://localhost:8080/edit?path=/vol1/Users/admin/Documents/example.txt
```

**必须把文件路径视为用户输入**，读取或修改前验证访问权限（live 1359）。

## CGI 入口：`app/ui/index.cgi`

- 作用：基于 CGI 的轻量入口。应用提供可执行的 `app/ui/index.cgi`，用户打开配置好的 CGI URL 时，飞牛 fnOS 会调用该文件（live 1384）。
- 登录态：飞牛 fnOS 在调用 CGI 入口前**校验 NAS 用户登录态**（live 1386）。
- 路由：`protocol` 和 `port` 会被忽略；请求沿用当前访问域名，直接按配置的 `url` 路径访问（live 1386、1414）。常用路径 `/cgi/ThirdParty/{appname}/index.cgi/`（live 1399）。
- **CGI 入口不声明端口**；服务类应用通常通过应用端口或统一网关暴露 UI（live 365）。
- 适用/不适用：适合简单静态页面或兼容轻量包；只处理普通 HTTP，**不支持 WebSocket**。需要后台进程、WebSocket、流式响应、长时间请求、高流量 API 或复杂 API 时，改用端口服务或统一网关（live 1390–1392）。
- 文件位置 `app/ui/index.cgi`（live 1427）。**打包工具会在打包过程中处理可执行权限**；在设备上手动测试时请确认该文件可以执行（live 1430）——源码仓库里保持 `chmod +x` 仍是最稳做法。

### 静态资源 CGI 骨架（关键变量逐字保留）

官方示例把 `index.cgi` 之后的请求路径映射到已安装的 `www` 目录（live 1434–1486）；`BASE_PATH` 必须与安装后的应用路径一致（live 423）：

```bash
#!/bin/bash
BASE_PATH="/var/apps/HelloFnos/target/www"
URI_NO_QUERY="${REQUEST_URI%%\?*}"                       # 去掉查询串
REL_PATH="/"
case "$URI_NO_QUERY" in
  *index.cgi*) REL_PATH="${URI_NO_QUERY#*index.cgi}" ;;  # 取 index.cgi 之后的路径
esac
if [ -z "$REL_PATH" ] || [ "$REL_PATH" = "/" ]; then REL_PATH="/index.html"; fi
TARGET_FILE="${BASE_PATH}${REL_PATH}"

if echo "$TARGET_FILE" | grep -q '\.\.'; then             # 目录穿越 → 400
  echo "Status: 400 Bad Request"; echo "Content-Type: text/plain; charset=utf-8"; echo ""; echo "Bad Request"; exit 0
fi
if [ ! -f "$TARGET_FILE" ]; then                          # 缺失 → 404
  echo "Status: 404 Not Found"; echo "Content-Type: text/plain; charset=utf-8"; echo ""; echo "404 Not Found"; exit 0
fi

case "${TARGET_FILE##*.}" in                              # 后缀 → MIME
  html|htm) mime="text/html; charset=utf-8" ;;
  css) mime="text/css; charset=utf-8" ;;
  js) mime="application/javascript; charset=utf-8" ;;
  png) mime="image/png" ;;
  jpg|jpeg) mime="image/jpeg" ;;
  svg) mime="image/svg+xml" ;;
  *) mime="application/octet-stream" ;;
esac
echo "Content-Type: $mime"; echo ""; cat "$TARGET_FILE"
```

CGI 安全（live 1490–1496）：把每个请求路径都视为用户输入；拒绝 `..` 等目录穿越；只从预期的应用目录提供文件；对缺失或非法文件返回明确状态码；**不要直接执行来自请求参数的命令**；**不要将请求路径拼接到 shell 命令中执行**。

## 用户向导：四种文件

飞牛 fnOS 支持四种向导文件（live 1689–1692），都在应用包 `wizard/` 目录（安装后位于 `/var/apps/{appname}/wizard/`，live 603–607）：

- **`wizard/install`**：安装时显示。
- **`wizard/upgrade`**：升级时显示。
- **`wizard/uninstall`**：卸载时显示（例如让用户选择保留或删除数据，live 680）。
- **`wizard/config`**：安装后从应用设置中显示；用户可以继续修改应用配置，提交后的值会继续作为环境变量提供给应用使用。

只有当应用确实需要用户提供无法安全自动检测或默认处理的信息时才使用向导（live 1683）。

## 向导 JSON 结构

每个向导文件都是**由步骤组成的 JSON 数组**（live 1696–1700）：`stepTitle` 步骤标题、`items` 该步骤中显示的表单项、`field` 字段名且收集到的值会成为**同名环境变量**。

```json title="wizard/install"
[
  { "stepTitle": "Setup",
    "items": [
      { "type": "text", "field": "wizard_username", "label": "Username",
        "initValue": "admin",
        "rules": [{ "required": true, "message": "Enter a username" }] }
    ] }
]
```

（live 1702–1724。字段 `wizard_username` 会变成名为 `wizard_username` 的环境变量。）

## 表单项类型（逐字）

| 类型 | 用途 |
| --- | --- |
| `text` | 短文本、端口、路径、用户名等普通值 |
| `password` | 不应明文显示的密钥或令牌 |
| `radio` | 少量互斥选项 |
| `checkbox` | 多选项 |
| `select` | 较长的互斥选项列表 |
| `switch` | 布尔风格选项 |
| `tips` | 只读提示文本 |

（live 1728–1736。）带选项字段用 `options: [{ "label": ..., "value": ... }]`，配 `initValue` 给默认值（live 1740–1756）。`tips` 无 `field`，用 `helpText` 承载文本（live 1761–1765）。

## 校验规则 `rules`

`rules` 是数组，逐条给 `message`（live 1768–1795）：

```json
{ "type": "text", "field": "wizard_port", "label": "Service port",
  "rules": [ { "required": true, "message": "Enter a port" },
             { "pattern": "^[0-9]+$", "message": "Use numbers only" } ] }
```

- **`required`**：必填。
- **`min`** 和 **`max`**：长度或数值范围。
- **`len`**：固定长度。
- **`pattern`**：正则表达式。

## 向导值 → 同名环境变量

- 向导值作为环境变量提供给**生命周期脚本**（`cmd/install_init`、`install_callback`、`upgrade_*`、`uninstall_*`、`config_*`，live 623–637），可用于生成配置文件、选择安装模式、设置端口或路径、控制可选功能（live 1799）。
- 命名规则（live 1812–1815）：使用稳定字段名——**改字段名就是改环境变量名**；自定义字段建议用 `wizard_` 前缀（如 `wizard_port`）；自定义向导字段**不要使用 `TRIM_` 前缀**（保留给系统变量）；尽量兼容已发布版本用过的字段名。
- 脚本中把向导值当字符串处理，并在使用前再次校验（live 1808）；`password` 类值不要写入日志（live 1822–1823）。
- 非交互安装用环境变量文件灌入向导值（live 3153–3166）；含账号、密码、Token 的文件不应提交到仓库（live 3168）：

```bash
appcenter-cli install-fpk myapp.fpk --env config.env
# config.env: wizard_admin_username=admin / wizard_database_type=sqlite
#              wizard_app_port=8080 / wizard_agree_terms=true
```

## 图标硬规范

- 包根目录必须包含两个图标文件：`ICON.PNG` 64 x 64 px；`ICON_256.PNG` 256 x 256 px（live 2039–2042）。
- 设计要求（live 2058–2064）：格式 **PNG 或 JPG**；色彩空间 **sRGB**；文件大小**不超过 1024 KB**；画布为**完整正方形图片**；图标视觉主体应使用**圆角矩形风格**，不要使用直角满铺的方形主体，圆角、留白和阴影应尽量与系统图标保持一致。
- 两个尺寸应使用一致的视觉识别；图标在 64 x 64 px 下仍需清晰可辨，重要内容不要贴近画布边缘，也不要依赖过细的文字或装饰细节（live 2064）。
- 入口图标：推荐放 `app/ui/images/`（`icon_64.png`、`icon_256.png`），在 `app/ui/config` 用 `"icon": "images/icon_{0}.png"` 引用（live 2072–2102）。包图标用于应用中心、安装包识别；入口图标用于桌面图标、文件打开方式，用途不同（live 2035）。
- 打包前检查清单（live 2110–2114）：根目录含 `ICON.PNG` 与 `ICON_256.PNG`；单个图标 ≤ 1024 KB；64 px 仍能看清主体；主体是圆角矩形而不是直角方块铺满画布；若入口写了 `images/icon_{0}.png`，则 `icon_64.png` 和 `icon_256.png` **都已**放入 UI 目录。

## 本 Skill 审计已覆盖 / 仍需人工核对

- 已覆盖（`scripts/fpk_lib/archive.py`）：`app/ui/config` 与 `wizard/*` 必须是合法 JSON（`:325–336`，wizard 必须是数组、入口必须是对象）；`ICON.PNG`/`ICON_256.PNG` 的 PNG/JPEG 可读性、尺寸 64/256 与 1024 KB 上限（`:396–408`）；`cmd/*` 执行位（`:490–491`）。
- 仍需人工核对：入口字段语义（`type`/`protocol`/`port`/`url`/`allUsers`/`fileTypes`/`noDisplay`/`control.accessPerm`）、`{0}` 图标模板对应的两个文件是否都存在、`app/ui/index.cgi` 的执行位（审计当前只对 `cmd/*` 报错）、向导字段命名与 `rules` 是否满足本文契约。

## 来源

行号均指 `references/official-docs-live.md`（= <https://developer.fnnas.com/llms-full.txt>，抓取于 2026-12-01，149,979 字节，sha256 `7c5b223c2f9f42f5c31e0bcbb78127bcd5aa9d74a0c30945884cd08266ada6ba`）。

| live 章节 | 行范围 | 上游 Source |
| --- | --- | --- |
| `# 应用入口` | 1230–1372 | `docs/core-concepts/app-entry` |
| `# index.cgi` | 1376–1492 | `docs/core-concepts/index-cgi` |
| `# 用户向导` | 1673–1820 | `docs/core-concepts/wizard` |
| `# 图标` | 2027–2110 | `docs/core-concepts/icon` |
| `# 更新日志`（protocol 空串自适应、入口支持环境变量） | 111–132 | `docs/update-log` |
| `# 创建应用`（桌面入口/CGI 入口、CGI 不声明端口） | 339–419 | `docs/quick-started/create-application` |
| `# Manifest`（`desktop_uidir`、`desktop_applaunchname`） | 796–806 | `docs/core-concepts/manifest` |
| `# 应用框架`（`wizard/` 目录、生命周期脚本、卸载向导） | 570–601、617–687 | `docs/core-concepts/framework` |
| `# 环境变量`（向导变量命名） | 929–939 | `docs/core-concepts/environment-variables` |
| `# appcenter-cli`（`--env` 灌入向导值） | 3141–3162 | `docs/cli/appcentercli` |
| `# 统一网关`（第三种入口、`protocol`/`port` 被忽略） | 1496–1583 | `docs/core-concepts/gateway-registration` |
