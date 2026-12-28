# 飞牛平台坑位清单

全部是在真机（fnOS 1.x，A311D/aarch64）上撞出来并复核过的，不是传闻。
写这条清单的目的：**下一个应用别再把同样的坑重踩一遍**。

## 1. `/vol1` 的权限层会覆盖 POSIX ACL、文件 capability 和用户组

现象：应用用户（`run-as: package`）访问 `/vol1` 下的其他目录 → `Permission denied`。

实测结论（逐条否掉）：

| 尝试 | 结果 |
|---|---|
| `setfacl -m u:<user>:rx <dir>` | 无效（被 trimacl/trimafs 覆盖） |
| `setcap` 给二进制加能力 | 无效 |
| 把用户加进 `Users` 组 | 无效 |
| 以 root 跑 | 有效，但违反 `run-as` 约定 |

**正解**：应用只读写自己的 `$TRIM_PKGVAR` 和 `data-share`（`$TRIM_DATA_SHARE_PATHS`），
跨目录访问找 fnOS 的授权接口（应用权限页），不要在打包里硬刚 ACL。
确实需要在 `/vol1` 上做"受限遍历"的（例如只读自己目录的上级），要准备 `O_PATH` 回退补丁这类方案 ——
那属于应用自身代码的兼容层，别指望系统权限放行。

## 2. `data-share` 里新建的文件被强制成 `0700`

- `touch`、`echo >`、下载器/curl 直接写，全是 `0700`；
- `umask 0022` 无效；`chmod` 有效；
- 后果：同机其他应用用户读不了，媒体服务器/同步工具全部取不到文件。

**正解**：启动时把用户数据目录 `chmod 0755`、文件 `0644`，并起一个跟随进程存活的轮询修新文件
（见 `specs/lifecycle.md` §7）。

## 3. 飞牛上的 node 进程名是 `MainThread`

`pgrep -x node` / `pgrep node` 匹配不到任何东西（`comm` 被改写）。
**正解**：遍历 `/proc/*/exe` 比对 realpath（见 `specs/lifecycle.md` §2）。

## 4. 向导值不进 `cmd/main`

`wizard_*` 只注入 install/upgrade/uninstall/config 的回调脚本，**不注入 `cmd/main`**。
想看用户填的端口，只能由回调写进 `config.env` 再 source。
这条不记住的典型后果：安装向导里改了端口，应用还在用默认端口，入口点进去 404。

## 5. `appcenter-cli` 的边角

- `stop` / `start` / `status` / `check` / `uninstall` 都是**位置参数**，没有 `restart`；
- `uninstall` **不接受 `--env`** → 卸载向导无法非交互传值，逻辑要用"直接跑脚本"验；
- 对已安装的应用再 `install-fpk` 会报错，升级要先卸载（数据在 `@appdata`，不会丢）；同版本重装报 `10236`，无 msg；
- 需要 root（用 sudo 或 root 登录）。**非 root 不是报「权限不足」，是直接 panic**：
  `panic: ApplyPermission for '[com.trim.sysinfo com.trim.main]' error, dial unix /run/trim_app_cgi/rpcbroker: connect: permission denied` 加一段 Go 栈，
  所以 `tests/accept.sh` 里凡是调 `appcenter-cli` 的段必须 `sudo` 跑；
- **带依赖声明的包 CLI 装不了**：`install_dep_apps` 非空 → `installation has dependency app changes that require App Center UI`。
  换依赖版本、先手动装好依赖、依赖处于 `nostart` 都无效（`nodejs_v26`/`nodejs_v24` 都试过）。
  反过来 `start` 依赖也不行：运行时类应用 `control.isStartStop=false`，`start` 报 `10332`，`nostart` 就是正常态；
- **卸载也需要向导参数**：`wizard/uninstall` 里有 `radio` 时，CLI 报 `uninstall requires custom wizard parameters; run it from App Center UI`；
- **改参数的正解是 `config post-wizard`**，不是重装：
  `app-center config <app> post-wizard --fields '{"customParameters":[{"key":"wizard_port","value":"30152"}]}'`。
  三种写法只有这一种对：传数组 → `fields must be a JSON object`；传 `{"wizard_port":"30152"}`（不在 `customParameters` 里）→ `code 10030` 且 msg 是空串；正确时回 `Posted wizard config for <app>`；
- **`app list` 有过渡态**：刚装完显示 `start`，一会儿才变 `running`；轮询判成功不要只认一个值。

## 6. 替换正在运行的二进制会 `Text file busy`

应用常驻时 `cp`/`install` 覆盖包内可执行文件会失败。
**正解**：先 `appcenter-cli stop`，替换后再 `start`。
另外注意有些应用会**常驻子进程**（守护/旁路程序），停主进程不等于子进程已退出 —— 见 §2 的孤儿清扫。

## 7. GitHub `releases/latest` 对"只发预发布"的项目会返回 2023 年的旧稳定版

自动跟版流水线若用 `releases/latest`，会给一个只有 beta 的项目抓到几年前的 stable。
**正解**：`GET /repos/:owner/:repo/releases?per_page=N`，跳过 `draft`，**保留 prerelease**，
按 `published_at` 取最新，再把 tag 去掉前缀 `v` 当包版本。

## 8. `fpk.py inspect` 误报 `core` 目录

规则把任何 basename 为 `core` 的**目录**当成 core dump / vim swap，命中就 FAILED。
带 `dist/core/`、`node_modules/**/core/` 的上游包会全部被拦。
**正解**：已修成「只有文件才算」，代码与回归测试在 `tools/fpk-builder/`（补丁说明见 `tools/fpk-builder/LOCAL-PATCHES.md` §1）；
直接跑 `python3 tools/fpk-builder/scripts/fpk.py inspect <包>` 验证。

## 9. 日志没有轮转 = 迟早吃满盘

应用自己的日志和我们的 `info.log` 都是纯追加。实机上见过单文件 23MB 的 `info.log`。
**正解**：启动时按大小轮转，只留一份 `.1`（见 `specs/lifecycle.md` §6）。

## 10. 端口默认值别用 8080 / 8000

热门端口在 NAS 上大概率已被别的应用占着（尤其 8080 / 3000 / 5000）。
二选一：
- 默认给冷门端口（例如 2xxxx），向导里可改；
- 或启动前探测并自动换端口（有配置文件的应用可以做，见下一条）。

引擎类子进程（自带 RPC/监听端口的）默认端口撞车时，上游通常**直接 fatal 退出**。
如果它把端口存在自己的配置文件里，可以在启动前读出来、探测、换一个空闲端口写回去，
比"日志里警告一下然后起不来"好得多。

## 11. 图标与入口

- 包内图标：`ICON.PNG`（64×64）+ `ICON_256.PNG`（256×256），`app/ui/images/icon_64.png` / `icon_256.png`；
- 桌面入口 `app/ui/config` 里 `"port": "${wizard_port}"`，回调里再兜底重写一次；
- 想要"在桌面窗口内打开"用 `type: iframe`（应用若没发 `X-Frame-Options`/CSP `frame-ancestors` 限制）。

## 12. 卸载默认值必须是"保留"

CLI、系统内部调用、补全触发卸载时都不会带 `wizard_*`。
`uninstall_callback` 里 `${wizard_uninstall_mode:-keep}`，**默认保留**，删数据只能由用户显式选。

## 13. fnpack 版本之间的版本号校验差异（CI 必读）

在真机上实测的结果：

| fnpack | 来源 | `version=2.0.0-beta.49` | `version=2.0.0-49` |
|---|---|---|---|
| 1.2.3 | 官方 amd64（`static2.fnnas.com`） | ✅ 通过 | ✅ 通过 |
| 1.2.4 | 飞牛设备自带 arm64 | ❌ `Packing failed. Invalid version` | ✅ 通过 |

1.2.4 要求 `x.y.z[-r]` 且 `r` 是**整数**，任何 `beta.N`/`rc.N` 后缀都被拒。
1.2.3 时代官方只发过 amd64 工件（`fnnas-apps/fnpack` 与 static2 都无 arm64）；1.3.x 起才补上 Linux ARM，且资产名是 `linux-arm` 不是 `linux-arm64`。
1.3.3 起 `fnpack build` 默认要求开发者证书签名，没配证书必须显式加 `--nosign`（产物是未签名包）。

**打包厂的做法**（`_build-fpk.yml` 已固化）：

- 两个架构**统一在 x86 的 package job 用 amd64 fnpack 打包**（fnpack 只做打包不执行包内文件，宿主架构无所谓）；
- 当前随包二进制是 1.3.3，打包调用带 `--nosign`（签名证书接入是后续单独决定的事）。

**给新应用的推论**：版本号想保留上游的 `-beta.N`/`-rc.N` 后缀，就必须走本工厂的 CI；
在飞牛设备上直接用它的 `/usr/local/bin/fnpack`（1.2.4）打这种版本会失败。

## 14. GitHub Actions 可复用 workflow 的四个坑（都已修）

1. **`find | head` 的 SIGPIPE**：`set -o pipefail` 下 `find … | head -40` 在文件多于 40 个时
   必现 exit 141/1。所有展示用的管道加 `|| true`。
2. **reusable workflow 里 `gh release`**：release job 没有 checkout 时
   `failed to run git: fatal: not a git repository` —— 可复用 workflow 不会继承调用方的
   检出状态，每个用 `gh` 的 job 都要自己 checkout。
3. **`$GITHUB_OUTPUT` 写多行 JSON**：file-command 格式要求单行值，直接 `echo "packages=$JSON"`
   会报 `Invalid format '  "x86": {'`。多行值必须用 heredoc 定界符：
   ```bash
   echo "packages<<__PKG__"; echo "$PACKAGES"; echo "__PKG__" >> "$GITHUB_OUTPUT"
   ```
   （`steps.<id>.outputs` 读出来是完整 JSON。）
4. **首次收录时 FnDepot 必须先有应用键**：发布 job 只写 `releases.<version>` 节点，
   `.apps[K]` 不存在时校验步骤会红。上架流程见 FnDepot 的 `tools/add-app.py`。

## 15. 集中式模型（FnDepot 装源码 + FnFactory 构建）的两个坑

1. **changelog 里的 `/` 和 `&` 会炸掉 sed 注入**：`sed "s/\${CHANGELOG}/${ESCAPED}/"`
   的替换文本含分隔符/`&` 时直接报 `unknown option to 's'`。用 python 做纯字符串
   `str.replace("${KEY}", value)` 最稳，无需任何转义。
   注意 YAML 块标量（`run: |`）里的 heredoc 代码必须缩进到块内，否则 YAML 解析失败。
2. **可复用 workflow 会收紧 token 权限**：调用方即使声明 `contents: write`，被调用
   workflow 顶层若写 `contents: read`，子 job 的 `GITHUB_TOKEN` 就是 read。
   集中式模型下推送目标就是调用方仓库（FnDepot），两处都必须 `contents: write`：
   ```yaml
   permissions:
     contents: write     # 被调用 workflow 顶层
   jobs:
     publish:
       permissions:
         contents: write # job 级（可选，显式更好）
   ```
   另需仓库设置 Actions 默认权限为 write（`PUT /repos/{repo}/actions/permissions/workflow`）。

## 16. 多应用共仓的 tag 规范

Release tag 必须带应用名前缀：`<App>-v<version>`（例：`<App>-v1.4.0`、`<App>-v2.0.0-beta.1`）。
否则两个应用同版本号会撞 tag，资产互相覆盖。资产名保持 `<App>-<version>-<arch>.fpk`。

## 17. 打包与向导的四类静默失误（都不报错，或报错不说人话）

1. **`fnpack build` 只打 `package/app/`**。载荷放到包根（和 `manifest` 同级）时，它照样打印
   `Packing successfully`，成品 56 KB、`app.tgz` 23 KB，载荷整个消失。装完载荷落在 `$APPDEST`
   （`target/` 根），所以 `install_callback` 解的是 `$APPDEST/xxx.tar.gz`，不是 `target/app/xxx.tar.gz`。
2. **向导没有 `switch` 类型**，布尔只能用 `radio` + `value: "true"/"false"`（字符串）；
   校验失败只报 `File "install" is not valid due to JSON format or content validation failure.`，
   **不指认哪个字段**，只能二分删字段定位。
3. **`rules` 的 `min`/`max` 是数值校验**，不是字符串长度。给口令写 `min: 8` 会让「留空不设口令」变成非法值；
   长度提示应放在 `apply-config.sh` 里告警。
4. **「留空 = 保持原值」平台不实现**。设置页提交空串会原样落进 `config.env`，端口被重置回默认。
   必须在 `apply-config.sh` 里自己写三级取值：向导值 → `config.env` 现值 → 默认值。

另：载荷 tar 要带 `--owner=0 --group=0`，否则构建机 uid 会漏进设备目录（装完 `target/` 属主成 `kafka:Administrators`）。

## 18. 跨机传输、远程执行与体积口径

1. **`/vol1` 下的目录 `mode` 可能是 `0`**（trimacl 层）。`tar --no-same-permissions` 只让 umask 参与还原，
   挡不住源文件本来就是 0；解开后 `ls`、`rm -rf` 全报 `Permission denied`。
   做拷贝的脚本一律追加：到达侧 `chmod -R u+rwX <dir>`，再 `find <dir> -type d -exec chmod 755 {} +`。
2. **远程 exec/ssh 通道约 60 秒就断**。构建、拉镜像这类长任务要 `nohup … > /tmp/x.log 2>&1 &` 起后台，
   再轮询日志与产物；`sleep 90` 等结果的写法会被杀，且看不出是被杀的。
3. **别在 NAS 上拉容器镜像**：`ghcr` 单层实测 ~70 KB/s，7 分钟一层没下完；同镜像在云主机 20 秒。
   NAS 只负责装与验，构建放能跑容器的机器。
4. **`fnpack` 必须同架构运行**（ELF 二进制，amd64 版在 aarch64 上 `Exec format error`）。
   本地脚本按 `uname -m` 选 `fnpack-linux-{amd64,arm64}` 并支持 `FNPACK_BIN` 覆盖；
   fnpack 只打包不执行包内文件，所以宿主机架构与目标架构无关。
5. **瘦身省磁盘不省下载**：`/app` 595 MiB → 删掉 `*.map`/`*.d.ts`/tests/文档后 387 MiB（−35%），
   但内层 `server.tar.gz` 只从 96 降到 93 MiB、成品 FPK 仍 96.4 MB —— 文本本来就被压掉了。
6. **内层再套一层 gzip 基本白做**：FPK 96.4 MB ≈ 内层 93 MB + 外壳，说明外层没压出东西。
   推论（未验证）：内层换成不压缩的 `server.tar` 应得同样大小、但省掉一次几百 MB 的 gzip；
   下次先测再决定。

## 19. App Center 状态机与运行时契约

1. **`start` 失败一次，应用永久卡 `starting`**，之后 `stop`/`uninstall` 一律 `Something wrong with appcenter: code 10500`
   （无文档、不自愈）。改 `appcenter` 库 `app.status` 会被 daemon 覆写。唯一解锁：`systemctl restart trim_main.service`
   （App Center 后端，无反向依赖，约 5 秒，不影响已运行应用）。
2. **`install_callback` 里的 `start` 不计入状态机**：服务真起来了（`health 200`），界面仍 `starting`；
   必须再 `appcenter-cli start <App>`（返回 `is already started`）才翻 `running`。
3. **`cmd/main` 的 PATH 里没有 node**：fnOS 的 node 是应用，在 `/var/apps/nodejs_v*/target/bin/node`；
   `#!/usr/bin/env node` 直接 `No such file or directory`。用绝对路径 shebang 或显式加 PATH。
4. **`TRIM_PKGVAR` 会污染手动测试**：在别的应用 shell 里跑 `cmd/main`，日志写去别人的 `@appdata` 目录。
   手动验证必须显式覆盖 `TRIM_PKGVAR`/`TRIM_APPDEST`。
5. **目录布局**：`/var/apps/<App>/` 是入口（`cmd`/`manifest`/`config`/`wizard`），`target` 软链到
   `/vol1/@appcenter/<App>`（升级整体替换），`@appconf` 是配置，`@appmeta` 常为空，`$TRIM_PKGVAR` → `/vol1/@appdata/<App>`。
6. **卸载不删自制数据目录**：`/vol1/1000/...` 下自己建的目录会完整保留，既不清理也不重建；
   想卸干净得自己写删除 + 护栏。
7. **打包与安装期的「不用折腾」清单**：`--nosign` 够用（只提示 `Accepting package signature risk`）；
   `platform` 写 `arm`；`desktop_uidir` 无 `ui/` 也能跑；`config/privilege` 的 `run-as: root` 合法；
   `manual-install` 须为 `enable`；`appcenter-cli` 输出带 `\r`，脚本里 `tr '\r' '\n'`。

## 20. 桌面入口的 `port` 会把打开 URL 钉死

`app/ui/config` 的入口里写 `"port": "28996"`，平台打开时拼出来的是**绝对地址**
`http://<NAS IP>:28996/app/<App>/`。这个值在包里写死，向导/设置页把实际端口改成别的值时它不跟着变
（实际端口写在 `config.env`），于是点开就是连接被拒。2026-12-06 FnComponent 1.0.6 装的时候
28996 还被上一个应用占着、`install_callback` 顺延到 28997，打开失败就是这么来的。

- 微应用正解：**入口里不写 `port`**，只留 `gatewaySocket` + `gatewayPrefix` + `url`（`/app/<App>/`）。
  平台走网关 socket，端口怎么改都不影响打开。本机 6 个能用的微应用（ipatool、videocut、logmanager、
  fndepot、m.text.editor、deepseek.harness）无一写 `port`，`fnmedia-ext` 写的是 `"port": ""`。
- 直连端口的应用才写 `port`，那种情况下改端口要重打包（`ui/config` 在 `target` 里，安装时整体替换）。
- `tools/lint-package.sh` 已按这条放宽：入口有非空 `port`，**或者**有 `gatewaySocket` + `gatewayPrefix`
  且 `url` 以 `/app/` 开头，二者其一即可。
