# fnOS 开放 API（open API）：调用方式与文件授权

本文件蒸馏自官方开发者文档 live 快照 `references/official-docs-live.md` 的 3346–4887 行（抓取 2032-9-24）。这是官方「系统能力开放第一期」，官方文档最新版新增，本 skill 此前**完全未覆盖**。能力分两半：**前端 JS SDK**（跑在应用页面里，做需要用户参与的选择/授权、读平台配置、监听语言主题）与**后端 API**（跑在应用服务端，查授权结果、查文件权限、转路径）。

## 1. 版本与前置门槛

| 项 | 要求 |
| --- | --- |
| 系统版本 | `1.2.0401`（即 fnOS ≥ 1.2.0401） |
| App 版本 | `1.34.0`（即 App ≥ 1.34.0） |
| manifest | 用 JS SDK 必须声明 `micro_app=true`，否则「应用页面不会按微应用环境加载，JS SDK 相关能力可能无法初始化」 |

官方对**每个**接口都标注同一组要求（系统 `1.2.0401` / App `1.34.0`，无例外），但没有说明低于门槛时的报错表现，也没解释「App 版本」指哪个客户端。

## 2. `api-scope` 声明（接入前提）

声明位置：应用包的 `config/resource`（JSON）。系统按此判断应用能否申请/调用对应能力。官方示例数组末尾带尾逗号（严格 JSON 非法），实际写包时要删掉。

```json
{
  "api-scope": [
    "trim.file.userAccess",
    "trim.file.userAcl",
  ]
}
```

| 能力 | 需声明的 Scope |
| --- | --- |
| 应用共享授权管理 | `trim.file.sharedAccess` |
| 用户授权管理 | `trim.file.userAccess` |
| 文件权限检查 | `trim.file.userAcl` |
| 路径转换 | `trim.file.path` |
| 平台配置读取（后端） | `trim.system.getPlatformConfig` |

官方明确警告：**只声明确实会用到的 Scope，不要写满**；且「声明只是接入前提，实际可访问的目录/文件仍取决于用户授权、管理员设置和 token 校验」。

## 3. 前端 JS SDK：安装与初始化

包 `@trimjs/web-app`（npm）：`npm install @trimjs/web-app`。文件选择/授权类能力**必须由用户点击触发**；在页面加载、定时器或异步回调里自动打开授权页会被浏览器拦截新窗口。

```js
import { TrimApp } from '@trimjs/web-app';

const sdk = new TrimApp();
const config = await sdk.getPlatformConfig();
```

## 4. 两种运行环境：宿主内 vs 独立浏览器

| 属性 | 类型 | 说明（逐字要点） |
| --- | --- | --- |
| `isWeb` | boolean | 当前运行时是否为 Web 环境。移动端 App 内嵌页面通常为 `false` |
| `isStandaloneWeb` | boolean | 当前页面是否是独立浏览器页面；为 `true` 表示页面**没有运行在宿主环境中** |

授权入口按 `isStandaloneWeb` 分叉：

- `false`（宿主内，即 fnOS 桌面/微应用容器）：**直接调用** `pickSharedFile` / `pickUserFile` / `authorizeSharedFile` / `authorizeUserFile`，**选择器调用会直接返回本次授权结果**。
- `true`（独立浏览器页面）：调用 `openAppAuth` 打开系统授权页面，通过 `redirectUri` 回调页接收结果。

`$on`（监听主题/语言变化）**只支持 Web 宿主环境**，即 `sdk.isWeb === true` 且 `sdk.isStandaloneWeb === false`；移动端 App 内嵌页面与独立浏览器页面都不支持。读取平台配置、设置标题等普通能力不需要走授权入口。

## 5. 授权跳转与回调处理

官方建议 `openAppAuth` 默认用 `target: '_blank'`，授权完成后系统跳到调用时传入的 `redirectUri`：

```js
const authState = createAuthState();

if (sdk.isStandaloneWeb) {
  await sdk.openAppAuth('pickUserFile', {
    appName: 'your-app',
    directory: true,
    redirectUri: '/app/your-app/callback.html',
    state: authState,
  }, {
    target: '_blank',
    features: 'width=750,height=630',
  });
} else {
  await sdk.pickUserFile({ directory: true });
}
```

- `createAuthState()` 是**应用自己生成并保存**的业务 `state`；回调页必须用它确认结果来自本次请求。
- 回调页两步：`parseAppAuthCallback(window.location.href)` 解析 URL 中的授权结果 → 校验 `state` → 通知原页面刷新授权路径并关闭窗口（`window.opener.postMessage(..., window.location.origin)`）。
- 官方建议结合**统一网关**使用：保证应用页面、授权页面、`redirectUri` 回调页同域，回调页才能安全 `postMessage` 并做同源校验。
- 移动端/平板浏览器里 `_blank` 可能变成新标签/分屏/宿主自定义页面，`window.opener` 可能不存在、`window.close()` 也不一定生效 → **原页面必须保留「刷新授权状态」按钮**兜底。
- 想保证一定回到当前页面可用 `target: '_self'`（跳转原页面，回调链路更稳定）。

## 6. 后端 API 统一请求结构

```http
POST /api/v1/trimapp
Unix Socket: /var/run/trim_open_gateway_apiscope.socket
Content-Type: application/json
Authorization: Bearer <token>
```

**只能由应用服务端经 Unix Socket 调用**；禁止前端浏览器直连、禁止把 token 暴露给前端。

```bash
curl --unix-socket /var/run/trim_open_gateway_apiscope.socket \
  -X POST http://localhost/api/v1/trimapp \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <token>' \
  -d '{"reqId":"1","req":"trim.system.getPlatformConfig","appName":"your-app","data":{}}'
```

请求体：`reqId`(string, 选填, 原样回传)、`req`(string, 必填, 能力标识)、`appName`(string, 必填, 应用名)、`data`(object, 选填, 接口参数)。响应体：`reqId`、`code`(number, **`0` 表示成功**)、`msg`、`data`(any)。

**token 与 `TRIM_API_TOKEN`**：

- 系统在调用应用脚本（如启动 `cmd/main`）时**自动注入** token 到环境变量 `TRIM_API_TOKEN`；应用不需要自己申请或生成。
- 后端从 `process.env.TRIM_API_TOKEN` 读取，放进 `Authorization: Bearer <token>`；**请求体里不需要额外认证字段**。
- 官方警告：token 可能在**重新注册、重新安装或运行环境变化后更新**，每次调用都要从当前进程环境变量读取，**不要持久化到数据库/文件/应用配置，也不要写进前端代码或静态文件**。

## 7. 授权与文件：两种授权方式

选型：**是否需要按使用用户区分内容**——不需要 → 应用共享授权（管理员配固定目录）；需要 → 用户个人授权（当前用户自己选）。根本前提（官方原文）：应用服务通常以**独立的应用用户**运行，不是以当前登录用户运行；系统需把路径 ACL 授予「应用用户」后，应用才能实际访问。**拿到授权路径 ≠ 绕过当前使用用户的系统权限**：返回文件列表、预览、写入或删除前，仍要按当前用户 `uid` 检查权限。

### 7.1 应用共享授权路径（管理员，仅目录）

| 接口 | 类型 | Scope |
| --- | --- | --- |
| `pickSharedFile` | 前端 JS SDK | `trim.file.sharedAccess` |
| `authorizeSharedFile` | 前端 JS SDK | `trim.file.sharedAccess` |
| `trim.file.getSharedAccessibleFolders` | 后端 API | `trim.file.sharedAccess` |
| `trim.file.delSharedAccessibleFolder` | 后端 API | `trim.file.sharedAccess` |

- **只支持目录授权，不支持文件授权**（文件授权走用户个人授权）。
- **仅管理员可操作**：普通用户调用会失败——宿主内直调返回 `{"code":1,"msg":"仅管理员可进行此操作","data":[]}`；授权路由回调返回 `{"status":"error","error":"access_denied","method":"pickSharedFile","appName":"your-app","state":"..."}`。
- `pickSharedFile(params?: SharedFilePickerParams): Promise<AppBridgeResponse<string[]> | undefined>`，`data` = 管理员授权给当前应用的目录路径。
- `authorizeSharedFile(path: string)`：**已知目录**尚未授权或被移除时，让管理员重新确认。
- 查询：`trim.file.getSharedAccessibleFolders`，`data` 传空对象 → `{"paths":["/vol1/1000/data"]}`。
- 删除：`trim.file.delSharedAccessibleFolder`，`data: {"path":"/vol1/1000/data"}` → `{"suc":true}`。

`SharedFilePickerParams`：`title?`、`okText?`、`sidebarGroup?`、`creatable?`（宿主支持时允许在选择器内建文件夹）、`disabledPaths?`。

### 7.2 用户个人授权路径（当前用户，目录或文件）

| 接口 | 类型 | Scope |
| --- | --- | --- |
| `pickUserFile` | 前端 JS SDK | `trim.file.userAccess` |
| `authorizeUserFile` | 前端 JS SDK | `trim.file.userAccess` |
| `trim.file.getUserAccessibleFolders` | 后端 API | `trim.file.userAccess` |
| `trim.file.delUserAccessibleFolder` | 后端 API | `trim.file.userAccess` |

- **目录授权**：`pickUserFile({ directory: true, ... })`，用户选完系统自动授权，`data` = 已授权目录路径。**目录授权只支持单选**（传了 `multiple` 也按单个目录处理）。
- **文件授权**：`pickUserFile({ directory: false, accept: ['.jpeg','.png'] })`，`accept` 限制可选扩展名，`data` = 已授权文件路径。
- **文件授权不写入可查询的目录列表**：不会出现在 `trim.file.getUserAccessibleFolders` 中，调用成功后直接使用 `pickUserFile` 或授权回调返回的路径。
- `authorizeUserFile(path: string)`：已知目录或文件路径重新申请授权；目录之后仍可通过查询接口同步，文件直接用返回值。
- 查询须带当前用户 `uid`：`trim.file.getUserAccessibleFolders`，`data: {"uid":1000}` → `{"paths":["/vol1/home/user"]}`；官方要求「应用应先通过统一网关确认当前使用用户，并使用该用户的 `uid` 作为查询条件」。
- 删除：`trim.file.delUserAccessibleFolder`，`data: {"uid":1000,"path":"/vol1/home/user"}` → `{"suc":true}`。

`FilePickerParams`：`multiple?`、`directory?`、`accept?`、`sidebarGroup?`、`title?`、`okText?`、`creatable?`、`disabledPaths?`。

`SidebarGroup` 枚举（控制选择器左侧分组与顺序）：`myFiles` 我的文件、`otherShare` 他人共享、`external` 外接存储、`remote` 远程挂载、`favorites` 我的收藏、`team` 团队空间。

`AppBridgeResponse<T> = { code: number; msg: string; data: T }`，`0` 成功；选择器类方法可能返回 `undefined`。

### 7.3 目录授权 vs 文件授权

| 维度 | 目录授权 | 文件授权 |
| --- | --- | --- |
| 入口 | `pickSharedFile`（管理员）/ `pickUserFile({directory:true})` | 仅 `pickUserFile({directory:false})` / `authorizeUserFile(文件路径)` |
| 多选 | 只支持单选 | `multiple` 可用 |
| 可查询 | 是（`getSharedAccessibleFolders` / `getUserAccessibleFolders`） | **否**，只能用选择器/回调返回值 |
| 可删除 | 是（对应 del 接口） | 官方未给文件授权的查询/删除接口 |

## 8. 文件权限检查：`trim.file.checkUserACL`

Scope `trim.file.userAcl`，后端 API。用途是**判断当前使用用户能不能访问某路径，不用于给应用授权**。请求 `req` 为 `trim.file.checkUserACL`，`data`：

- `uid`(number, 必填) 要检查权限的用户 UID；`path`(string | string[], 必填, 不能为空) 可传单个或数组，例如 `{"uid":1000,"path":["/vol1/1000/data/test.txt","/vol1/1000/data/demo"]}`。
- 成功响应 `data` 为数组：`[{"path":"/vol1/1000/data/test.txt","readable":true,"writable":false,"deletable":false}]`。
- 判断语义：**只返回 `readable: true` 的内容**；涉及写入再查 `writable`，涉及删除再查 `deletable`。
- **路径不存在，或应用无权读取路径状态 → 该路径返回默认结果，`readable`/`writable`/`deletable` 全为 `false`**（两种情况无法从返回值区分）。

## 9. 路径转换：`trim.file.convertPath`

Scope `trim.file.path`，后端 API。**页面不要直接展示 `/vol1/...` 内部路径**，用它换成用户能看懂的语义化路径。

- 请求 `req` 为 `trim.file.convertPath`，`data: {"path":["/vol1/1000/photo","/vol1/1000/demo.pdf"],"language":"zh-CN"}`。
- `path`(string | string[], 必填) 原始路径；`language`(string, 必填, 如 `zh-CN`/`en-US`)**必须传**，应按当前界面语言传值，避免路径展示文案不一致。
- 响应：`data: {"status":0,"result":[{"path":"/vol1/1000/photo","semanticPath":"存储空间1/admin 的文件/photo"}]}`；`status` 为 `0` 表示成功，`semanticPath` 即给用户看的语义化路径。

## 10. 平台配置

| 接口 | 类型 | Scope |
| --- | --- | --- |
| `getPlatformConfig` | 前端 JS SDK | 无 |
| `trim.system.getPlatformConfig` | 后端 API | `trim.system.getPlatformConfig` |

- 前端优先：页面初始化调 `sdk.getPlatformConfig()`；只有后端渲染/后端逻辑要判断系统语言、版本时才用后端 API。
- 前端返回类型：`{ theme: 'dark'|'light'; language: string; systemLanguage?: string; appVersion?: string; systemVersion: string; format: { date?: string; time?: string } }`（`systemLanguage`/`appVersion`/`format.*` 官方注明「可能为空」）。
- 后端 `data` 固定传空对象，成功响应 `data` 只有 `{"systemLanguage":"zh-CN","systemVersion":"1.2.0401"}`。

## 11. 官方未说明 / 含糊之处（不要自行补全）

1. **门槛行为未定义**：低于系统 `1.2.0401` 或 App `1.34.0` 时的降级/报错未写；「App 版本」指哪个客户端未写。
2. **错误码不在本节范围**：官方另有「错误码」章节（live 5171 行起）解释 `code`；本节接口一律只写「`0` 表示成功」。
3. **统一网关只说「建议结合使用」**：如何部署/接入、如何从网关取当前使用用户 `uid`，本范围内没有说明。
4. **`openAppAuth` / `parseAppAuthCallback` 没有正式签名**：只有示例；回调成功时的字段结构未给（只给了 `access_denied` 失败结构 `status`/`error`/`method`/`appName`/`state`）。
5. **文件授权的生命周期缺失**：不可查询；是否过期、如何撤销、`delUserAccessibleFolder` 能否删文件授权，均未说明。
6. **`creatable`/`disabledPaths` 语义含糊**：前者只写「宿主支持时」，后者未说明是否对 `openAppAuth` 路由同样生效。
7. **平台配置前后端字段不一致**：后端页写 `systemLanguage`「固定式 zh-CN」，前端类型却标注 `systemLanguage?`（可能为空）——官方原文如此，按实际返回值处理。
8. 目录授权「只支持单选」与 `FilePickerParams.multiple` 共存，多选对目录无效只在提示里一句带过。

## 来源

- 快照：`references/official-docs-live.md`（= https://developer.fnnas.com/llms-full.txt，抓取 2026-12-01，149,979 字节，sha256 `7c5b223c2f9f42f5c31e0bcbb78127bcd5aa9d74a0c30945884cd08266ada6ba`）
- 本轮蒸馏覆盖 3346–4887 行：

| 章节 | 行范围 | 原始 Source |
| --- | --- | --- |
| `# 概述` | 3340–3373 | developer.fnnas.com（概览页） |
| `# 调用方式` | 3378–3706 | https://developer.fnnas.com/api/calling |
| `# 平台配置` | 3711–3855 | https://developer.fnnas.com/api/platform-config |
| `# 授权与文件概览` | 3860–3947 | https://developer.fnnas.com/api/authorization/overview |
| `# 应用共享授权路径` | 3952–4283 | https://developer.fnnas.com/api/authorization/shared-access |
| `# 用户个人授权路径` | 4288–4659 | https://developer.fnnas.com/api/authorization/user-access |
| `# 文件权限检查` | 4664–4769 | https://developer.fnnas.com/api/authorization/file-acl |
| `# 路径转换` | 4774–4876 | https://developer.fnnas.com/api/authorization/path-convert |

- 紧邻但**未纳入**：`# 页面路由`（4881 起，/api/page/routing）、`# 页面交互`（/api/page/ui）、`# 错误码`（5165 起，/api/error-codes）。
