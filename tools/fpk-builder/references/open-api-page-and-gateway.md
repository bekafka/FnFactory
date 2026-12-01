# 开放 API 页面能力、错误码与统一网关

本页蒸馏官方开发者文档最新版快照（`references/official-docs-live.md`）里的三块内容：开放 API 的**页面路由 / 页面交互**能力、**错误码**，以及**统一网关**（含登录态校验、身份 Header 与安全要求）。读者：fnOS 应用开发者、负责打包与审计的 agent。所有结论只来自该快照，引用处标注 live 行号。

## 版本门槛（逐字）

- 开放 API 整体：**「相关接口当前要求系统版本 `1.2.0401` 及以上，App 版本 `1.34.0` 及以上。」**（live 75）
- 本页页面路由、页面交互各接口在 API 清单中逐个标注：系统版本要求 `1.2.0401`、App 版本要求 `1.34.0`、Scope 均为「无」。
- 统一网关：**「`os_min_version=1.1.3100` 表示应用使用统一网关，国内版需要声明最低系统版本。」**（live 2519）；**「统一网关通过 Socket 转发请求，因此这里不需要声明 `service_port`。」**（live 2520）

## 页面路由 API（前端 JS SDK，逐字）

用途原文：应用可以通过 JS SDK 打开宿主系统页面或外部地址，例如打开文件、查看文件详情、进入文件管理器、打开应用设置页或跳转 URL（live 4889）。

| API（逐字） | 用途（逐字） | 签名 |
| --- | --- | --- |
| `openFile` | 让宿主系统打开指定文件，具体打开方式与文件管理中的一致 | `openFile(path: string): Promise<void \| null>` |
| `showFileDetails` | 打开文件详情页；用户可在详情页查看文件元数据，也可以查看或调整权限 | `showFileDetails(paths: string[], options?: object): Promise<void \| null>` |
| `openFileManager` | 打开文件管理器，并定位到指定路径 | `openFileManager(path: string): Promise<void \| null>` |
| `openAppSetting` | 打开当前应用的设置页 | `openAppSetting(): Promise<void \| null>` |
| `openURL` | 打开外部地址 | `openURL(url: string, target?: string, features?: string): Promise<void \| null>` |

- 官方 warning（live 4893）：**「打开文件、文件管理器或文件详情前，应用应确保目标路径来自授权范围，并按需要检查当前用户权限。页面路由只负责打开页面，不会替应用完成文件授权或权限判断。」** 路径若来自用户/请求输入，必须自己先过授权与权限检查。
- `openURL` 随宿主不同（live 4983、4981）：Web 宿主遵循浏览器 `window.open` 的行为；移动 WebView 宿主使用系统浏览器打开 URL。**「需要保持返回路径或刷新状态时，应用应自行设计回到原页面后的处理逻辑。」**
- 调用示例：`await sdk.openFile('/vol1/1000/demo.pdf');`、`await sdk.showFileDetails(['/vol1/1000/photos/1.jpg']);`、`await sdk.openFileManager('/vol1/1000');`、`await sdk.openAppSetting();`、`await sdk.openURL('https://example.com', '_blank');`

## 页面交互 API（前端 JS SDK，逐字）

| API（逐字） | 用途（逐字） | 签名 |
| --- | --- | --- |
| `setTitle` | 根据当前页面内容更新窗口标题 | `setTitle(title: string): Promise<void \| null>` |
| `$on('os/theme')` | 用户切换浅色/暗黑模式后立即更新界面 | `$on(event: 'os/theme', callback: (theme: 'dark' \| 'light') => void): Promise<void>` |
| `$on('os/language')` | 用户切换界面语言后立即更新文案 | `$on(event: 'os/language', callback: (language: string) => void): Promise<void>` |
| `setExitPageTips` | 页面存在未保存内容时设置离开确认提示 | `setExitPageTips(params?: { title?: string; content?: string }): Promise<void \| null>` |
| `close` | 关闭当前应用页面 | `close(): Promise<void \| null>` |

- `setExitPageTips`：保存完成后，再调用**不带参数**的 `setExitPageTips()` 清除提示（live 5136、5152）。
- 页面初始化时读取语言、主题和系统版本用 `getPlatformConfig`（属「平台配置」章节，live 3738：`getPlatformConfig(): Promise<PlatformConfig>`），返回 `config.language`、`config.theme` 等；前端页面优先用它，只有后端渲染/后端逻辑需要判语言版本时才用后端 API `trim.system.getPlatformConfig`（live 3723）。

## 宿主环境可用性（独立浏览器 vs 内嵌页面）

判定属性（live 3464–3467）：

| 属性 | 说明（逐字） |
| --- | --- |
| `isWeb` | 当前运行时是否为 Web 环境。移动端 App 内嵌页面通常为 `false` |
| `isStandaloneWeb` | 当前页面是否是独立浏览器页面。如果为 `true`，页面没有运行在宿主环境中 |

- **只有 `$on` 有明确宿主限制**：`$on` 只支持 Web 宿主环境，也就是 `sdk.isWeb === true` 且 `sdk.isStandaloneWeb === false`；**移动端 App 内嵌页面和独立浏览器页面不支持 `$on`**（live 3484、5012、5016、5054、5086）。正确写法是先 `getPlatformConfig()` 取初值，再在 `if (sdk.isWeb === true && sdk.isStandaloneWeb === false)` 分支里监听（live 5070–5079、5096–5105）。官方要求：**「移动端 App 内嵌页面和独立浏览器页面不要展示依赖 `$on` 的调试入口或功能入口。」**（live 5022）
- `setTitle`、`setExitPageTips`、`close`、`getPlatformConfig` 属**普通页面能力，不需要走授权入口**（live 3480），官方未对它们声明「仅桌面内嵌可用」。
- 页面路由 4 个 API 官方同样未声明宿主限制；但 `openURL` 的表现随宿主变化（见上），独立浏览器页面下「返回原页面」的逻辑要自己设计。
- 需要用户参与的文件选择/授权能力才按 `isStandaloneWeb` 分流：`false` 直接调用，`true` 走 `openAppAuth` + `redirectUri`（live 3469–3472）；官方 tip：路由授权建议结合统一网关，保证应用页面、授权页面和回调页同源（live 3476）。

## 错误码总览

`code` 为 `0` 表示调用成功；非 `0` 表示本次调用失败。**后端 API 还需要同时看 HTTP 状态码**（live 5182）。两类：JSSDK 错误码（前端 JS SDK 调用宿主能力返回的业务结果）、API 错误码（后端 API 的 HTTP 状态码 + `code` + `msg`）（live 5175–5178）。

### JSSDK 错误码（前端）

| code | 含义 | 处理建议 |
| --- | --- | --- |
| `0` | 调用成功 | 不需要处理 |
| `1000000` | 服务或内部异常 | 服务状态异常，建议刷新状态后再试 |
| `1000001` | 登录或认证失败 | 重新登录或重新完成认证 |
| `1000002` | 管理员权限或 API Scope 不足 | 检查 API Scope 是否正确声明 |
| `1000030` | 请求不合法，或当前路径不支持该操作 | 检查请求参数、路径类型和当前能力状态 |
| `1000300` | 未找到已安装应用 | 确认应用已安装且运行中 |
| `1000701` | 路径不存在 | 提示用户重新选择一个存在的路径 |
| `1003103` | 应用权限校验失败 | 尝试重新安装应用 |
| `1003201` | 管理员已关闭该应用的普通用户授权能力 | 提示仅管理员可进行此操作 |

授权特例（live 5204）：普通用户调用应用共享授权入口时，宿主内直调可能返回 `code: 1` 和 `msg: "仅管理员可进行此操作"`；授权路由回调可能返回 `status: "error"` 和 `error: "access_denied"`。两者同义：当前用户没有权限执行该授权操作。

### API 错误码（后端）

| HTTP 状态码 | code | msg | 常见原因和处理建议 |
| --- | --- | --- | --- |
| `200` 或 `400` | `200001` | `Invalid Params` | 业务参数不合法，检查 JSON 格式、字段类型是否符合接口要求 |
| `401` | `200004` | `Unauthorized` | 检查应用后端是否拿到了有效 token |
| `403` | `200003` | `Forbidden` | 检查应用包是否声明了对应 API Scope，并确认 token 已包含该 Scope |
| `404` | `200005` | `Not Found` | 检查 `req` 是否写错、接口是否已注册，或当前系统版本是否提供该能力 |
| `200` 或 `500` | `200006` | `Internal Error` | 具体业务模块内部错误 |

### 码值段与排查归属

官方逐码给义、未逐段命名；下表是上面两张表的分组读法，用于快速定位责任层（**不是**官方原文措辞）。

| 码值段 | 归属层 | 含义分类 | 优先排查 |
| --- | --- | --- | --- |
| `0` | 通用 | 成功 | — |
| `1000000` | 平台 10 0000x | 系统/服务异常 | 宿主服务状态，稍后重试、刷新状态 |
| `1000001` | 平台 10 0000x | 认证 | 登录态、token、重新认证 |
| `1000002` | 平台 10 0000x | 权限/Scope | 包内 `api-scope` 声明、token 内的 Scope |
| `1000030` | 平台 10 0003x | 参数与能力 | 请求参数、路径类型、当前是否支持该操作 |
| `1000300` | 应用状态 10 00 3xx | 应用未安装/未运行 | App Center 安装与运行状态 |
| `1000701` | 文件路径 10 00 7xx | 路径不存在 | 重新选择存在的路径 |
| `1003103` / `1003201` | 应用权限 10 03 1xx / 3xx | 应用权限、普通用户授权被关闭 | 重装应用 / 仅管理员可操作 |
| `200001` | 后端 20 000x | 参数 | JSON 格式、字段类型 |
| `200003` | 后端 20 000x | 权限 | 声明并申请对应 Scope |
| `200004` | 后端 20 000x | 认证 | 后端是否拿到有效 token |
| `200005` | 后端 20 000x | 路由/版本 | `req` 写法、接口是否注册、系统版本 |
| `200006` | 后端 20 000x | 系统异常 | 业务模块内部错误，查应用自身日志 |

排查顺序建议：认证（`1000001`/`200004`）→ 权限与 Scope（`1000002`/`200003`/`1003xxx`）→ 参数与路径（`1000030`/`1000701`/`200001`）→ 路由与版本（`200005`）→ 系统异常（`1000000`/`200006`）。

## 统一网关：定位与选择访问模型

统一网关为应用提供飞牛 fnOS 访问域名下的稳定系统 URL：发送到网关路径的请求会先由飞牛 fnOS 校验，再转发到应用本地 Unix Socket（live 1504）。适用场景：复用系统访问域名，同时运行长期服务、支持 WebSocket 或提供 API（live 1506）。常见网关路径为 `/app/{appname}`，`index.cgi` 常见路径为 `/cgi/ThirdParty/{appname}/index.cgi/`（live 1519）。

选择依据（live 1510–1521 归纳）：

- 简单静态页面：`index.cgi` 适合，统一网关支持。
- 常驻服务：`index.cgi` 不推荐，统一网关适合。
- WebSocket：`index.cgi` **不支持**，统一网关支持。
- NAS 登录态：`index.cgi` 在调用 CGI 前校验；统一网关在**转发到服务前**校验，并提供用户 Header。
- 性能：`index.cgi` 每次请求启动 CGI 进程；统一网关转发到长期运行的服务。
- 适配成本：统一网关需要服务适配网关路由和鉴权。
- 另有余地：应用要暴露自己的独立服务端口、且不需要接入 NAS 登录态时，用端口服务（live 1521）。

工作方式（live 1525–1530）：① 应用通过 `gatewayPrefix` 注册公开路径；② 应用服务监听 `gatewaySocket` 声明的 Unix Socket；③ 用户打开网关路径（例如 `/app/myapp`）；④ 飞牛 fnOS 校验用户会话；⑤ 转发到 `/var/apps/myapp/target/app.sock`；⑥ 应用在需要用户上下文时读取网关转发的用户 Header。

## 入口配置（`app/ui/config`）

在 `app/ui/config` 的 `.url["myapp.main"]` 里声明（完整原文示例含 `title`/`icon`/`type`/`protocol`，见 live 1536–1551）：

```json title="app/ui/config"
"myapp.main": { "gatewayPrefix": "/app/myapp", "gatewaySocket": "app.sock", "url": "/app/myapp", "allUsers": true }
```

该配置注册 `/app/myapp`，请求转发到 `/var/apps/myapp/target/app.sock`（live 1553–1563）。

## `gatewayPrefix` / `gatewaySocket` 字段规则（逐字硬约束）

- 注册生效条件：**「统一网关入口由 `gatewayPrefix` 和 `gatewaySocket` 决定。`protocol` 和 `port` 会被忽略，不参与统一网关路由。」**（live 1565）→ 两个字段同时声明才成立；`protocol`、`port` 对统一网关入口无效（live 1569–1570）。
- `gatewayPrefix`（live 1573–1575）：
  - 使用 `/app/{appname}` 或 `/app/{appname}/{customPath}`。
  - **路径应在版本之间保持稳定。**
  - **使用简单、URL 安全的名称。公开路径中避免使用点号。**（注意：live 原文是「避免」而非「不得包含」；本机建议仍按硬约束处理，点号路径易与静态路由/`{customPath}` 解析相撞）
- `gatewaySocket`（live 1578–1580）：
  - **只填写 Socket 文件名**，例如 `app.sock`（不要写目录）。
  - **Socket 文件应放在已安装应用的 `target` 目录下。**
  - **脚本中可使用 `${TRIM_APPDEST}` 定位该目录。**

## 应用要求、转发规则与会话校验

应用要求（live 1584–1588，逐字要点）：

- 应用服务应监听 `gatewaySocket` 声明的 Unix Socket。
- Docker 应用也可以使用统一网关：**将 `${TRIM_APPDEST}` 挂载到容器内**，并让容器中的服务在该目录下创建对应的 Socket。
- **「HTTP 和 WebSocket 路由应保持在声明的 `gatewayPrefix` 下。」**（不要把 HTTP/WS 路由挂到前缀之外）
- **「不要信任客户端传入的用户 ID。请使用飞牛 fnOS 转发的网关鉴权 Header。」**
- **「读取文件或执行用户相关操作前，请验证请求路径和输入。」**

会话校验（live 1592–1594、1619）：应用通过统一网关访问时，飞牛 fnOS 会先校验用户会话，再将请求转发给应用。**「网关确认用户已登录。应用仍然需要负责自己的业务鉴权规则。」**

网关透传的身份 Header（live 1598–1602）：

| Header | 说明 | 示例 |
| --- | --- | --- |
| `X-Trim-Userid` | 当前用户 UID | `1000` |
| `X-Trim-Isadmin` | 当前用户是否为管理员 | `true` 或 `false` |
| `X-Trim-Username` | 当前用户名 | `admin` |

转发到应用的请求示例（live 1606–1611）：`GET /app/myapp/list`，附带 `X-Trim-Userid: 1000`、`X-Trim-Isadmin: true`、`X-Trim-Username: admin`。

应用侧读取（Node.js，HTTP Header 为小写：`x-trim-userid` / `x-trim-isadmin` / `x-trim-username`，`isAdmin` 需 `=== "true"` 比较，live 1616–1622）。官方定性：这些值**可以作为网关提供的可信身份上下文使用，但应用仍需要执行自己的业务鉴权**（live 1625）。

## WebSocket

- **「WebSocket 可以复用同一个网关前缀和 Socket。」** 建议将 WebSocket 路由放在稳定的子路径下，例如 `/app/myapp/ws`（live 1629–1633）。
- 连接地址按当前页面协议择 `ws:` / `wss:`，拼 `window.location.host` + 网关前缀（live 1638–1639）。
- **「通过网关建立的 WebSocket 连接，也会在连接建立时获得同样的身份上下文。连接建立后，应将连接绑定到 `X-Trim-Userid`。」**（live 1653）
- **「不要信任 WebSocket 消息中由客户端发送的用户 ID。」**（live 1655）连接建立后一律以握手时的 Header 身份为准，消息里的 `userId`/`uid` 字段只能当作数据、不能当作身份。

## 鉴权与安全清单

**「网关校验登录状态，不负责业务权限。」** 应用仍应执行（live 1659–1664）：用户只能访问自己的数据；管理接口需要管理员身份；高风险操作需要明确的权限检查；文件路径和记录 ID 需要结合当前用户进行校验。

通过网关提供文件访问时，限制访问范围（live 1666–1671，逐字）：标准化请求路径；**拒绝 `..` 目录穿越**；只从预期目录提供文件；不暴露密钥、数据库、配置文件或私有日志。

未鉴权接口最小暴露（live 1673）：**「OAuth 回调等公开回调路径应保持窄而明确。未鉴权路径只开放所需的 HTTP 方法和数据。」**

## 来源

全部来自权威快照 `references/official-docs-live.md`（= https://developer.fnnas.com/llms-full.txt，149,979 字节，sha256 `7c5b223c2f9f42f5c31e0bcbb78127bcd5aa9d74a0c30945884cd08266ada6ba`；本页写作时以 `sha256sum` 复核一致）。

| live 章节标题 | live 行范围 | 对应官方源（live 内嵌 Source 行） |
| --- | --- | --- |
| `# 页面路由` | 4881–5006 | https://developer.fnnas.com/api/page/routing |
| `# 页面交互` | 5008–5163 | https://developer.fnnas.com/api/page/ui |
| `# 错误码` | 5173–5225 | https://developer.fnnas.com/api/error-codes |
| `# 统一网关` | 1496–1668 | https://developer.fnnas.com/docs/core-concepts/gateway-registration |

本页另引用了快照中四处非核心行段（无独立 Source URL 行，标题与行号如下）：`# 更新日志` 63–69（版本门槛）、`# Native 应用案例` 2502–2514（`os_min_version` 与 `service_port`）、`# 平台配置` 3711–3747（`getPlatformConfig`）、`# 调用方式` 3454–3480（宿主环境判定）。
