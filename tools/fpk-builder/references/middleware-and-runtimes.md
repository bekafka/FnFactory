# fnOS 中间件与运行时依赖

面向「写 fnOS 应用并打包成 fpk」的开发者：本文只讲 `manifest` 里 `install_dep_apps` 的依赖声明语义，以及官方列出的中间件（Redis / MinIO / RabbitMQ）与运行时（Python / Node.js / Java）接入方式。

- 依据仅为官方 live 快照 `official-docs-live.md`（= <https://developer.fnnas.com/llms-full.txt>，抓取于 2032-9-24）第 1830–2033 行；本文「清单边界」一节列出的名字在 live 中不存在，不要把记忆里的其他版本号写进 manifest。

## install_dep_apps 语义

在 `manifest` 中声明依赖应用（live 1832–1836）：

```ini
install_dep_apps=database:cache
```

- 分隔符是冒号 `:`，一行写全部直接依赖；依赖顺序应显式声明，不要依赖默认行为。
- **依赖顺序：飞牛 fnOS 从右到左安装和启用依赖**（live 1840）。`database:cache` 意味着 `cache` 先就绪、`database` 后就绪；需要 `cache` 先于 `database` 时就照此声明（live 1842–1846）。
- **嵌套依赖不为当前应用递归解析**（live 1848、1855–1860）：依赖检查不递归，只查一层——某个依赖自己还依赖谁，系统不会替本应用补齐。同时需要 `database` 和 `cache` 时，即使其中一个也依赖另一个，也要在本应用里把两者都直接声明。
- **版本要求用 `>`，语义是「最低版本」**（live 1852–1858）：

```ini
install_dep_apps=database>2.2.2:cache
```

只有应用确实依赖「某个版本引入的特定行为」时才声明版本（live 1858），不要顺手锁版本。

### 官方建议（live 1868–1873）

- 只声明应用直接需要的依赖；在版本迭代中保持依赖名称稳定（名字漂移会让已装设备解析失败）。
- 在**干净设备**上测试安装，确认依赖链可用——这是官方唯一给出的验证方式。
- 依赖缺失或不可用时，显示清晰的用户可见错误信息，不要静默失败。

**工具侧校验（本 skill 实现，非官方契约）**：`scripts/fpk_lib/manifest.py` 按 `:` 切分并校验每段——拒绝空段、拒绝出现一个以上 `>`、`name` 与 `version` 各自套正则；它只做语法校验，「从右到左安装」的顺序语义由 fnOS 运行时决定，解析器不会替你检查顺序。

## 中间件服务

live 1881：应用可使用 Redis、MinIO 或 RabbitMQ 等中间件服务，在 `manifest` 中通过 `install_dep_apps` 声明。

### Redis

```ini
install_dep_apps=redis
```

官方示例的连接参数（逐字）：`host="127.0.0.1"`、`port=6379`、`db=1`，示例中**没有密码字段**（live 1894–1900）。

```python
import redis

pool = redis.ConnectionPool(host="127.0.0.1", port=6379, db=1,
                            decode_responses=True, max_connections=10)
client = redis.Redis(connection_pool=pool)
client.lpush("my_list", "item1", "item2")
print(client.lrange("my_list", 0, -1))
```

- 用 `ConnectionPool` 复用连接，`max_connections=10`；`decode_responses=True` 让读写值是 `str` 而非 `bytes`。
- 官方要求：使用**独立数据库编号或 key 前缀**避免与其他应用冲突（live 1908）——示例里的 `db=1` 就是这个用途，不要占 `db=0`。

### MinIO

```ini
install_dep_apps=minio
```

官方示例端点（逐字）：`endpoint="127.0.0.1:9000"`、`secure=False`（live 1921–1926）。

```python
from minio import Minio

client = Minio(endpoint="127.0.0.1:9000", access_key="your_access_key",
               secret_key="your_secret_key", secure=False)

if not client.bucket_exists("my-bucket"):
    client.make_bucket("my-bucket")
```

- `your_access_key` / `your_secret_key` 是**占位符**：官方在本节**没有给出** MinIO 默认凭据，也没有给获取方式（live 1923–1924）。不要把它当成可直接抄的默认账号密码。
- `secure=False` 对应本机 9000 明文端口；启用 TLS 才改 `True`。
- 建桶前先 `bucket_exists()` 判断，`make_bucket()` 不是幂等调用。
- 官方要求：安全保存访问密钥，**不要在应用包中硬编码生产凭据**（live 1934）。

### RabbitMQ

```ini
install_dep_apps=rabbitmq
```

官方示例连接参数（逐字）：`host="127.0.0.1"`、`port=5672`、`virtual_host="/"`、凭据 `pika.PlainCredentials("guest", "guest")`（live 1947–1954）。

```python
import pika

credentials = pika.PlainCredentials("guest", "guest")
connection = pika.BlockingConnection(pika.ConnectionParameters(
    host="127.0.0.1", port=5672, virtual_host="/", credentials=credentials))

channel = connection.channel()
channel.queue_declare(queue="my_queue", durable=True)
channel.basic_publish(exchange="", routing_key="my_queue", body=b"hello")
connection.close()
```

- 库是 `pika`，用 `BlockingConnection` + `ConnectionParameters(virtual_host=...)`；注意是 `virtual_host` 而不是 `vhost`。
- `exchange=""` + `routing_key="my_queue"` 是走默认 exchange 直投队列的写法；`queue_declare(durable=True)` 才能让队列扛住 broker 重启。
- 官方要求：使用**应用专属的队列、交换机和路由键**（live 1963），不要复用公共队列名。
- 示例用 broker 默认账号 `guest`/`guest`，但同页又要求凭据不得提交到源码仓库或打包模板（live 1970）——把 `guest`/`guest` 写进 fpk 只适合本地开发，正式包应改为可注入凭据。

### 中间件建议（live 1965–1971）

只声明应用实际需要的中间件；在干净的飞牛 fnOS 设备上测试安装；服务不可用时显示清晰的用户可见错误信息；不要把凭据提交到源码仓库或打包模板；为数据库、桶、队列和 key 使用命名空间。

## 运行时环境

live 1979：应用可使用 Python、Node.js 或 Java 等打包运行时环境，同样通过 `install_dep_apps` 声明。**在生命周期脚本中调用运行时命令前，必须先把运行时 `bin` 目录加入 `PATH`**（live 2025）。

### Python

```ini
install_dep_apps=python312
```

官方给出的接入命令（逐字，live 1989–1994）：

```bash
export PATH=/var/apps/python312/target/bin:$PATH

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

- 路径约定：运行时装在 `/var/apps/<runtime>/target/bin`。
- 官方建议的隔离做法就是 **venv**：在应用目录建 `.venv`、`activate` 后用 `pip` 装应用自身依赖，而不是往运行时里全局装（live 1992–1994、2020）。

### Node.js

```ini
install_dep_apps=nodejs_v22
```

```bash
export PATH=/var/apps/nodejs_v22/target/bin:$PATH

node -v
npm -v
```

同一名字在官方 Native 案例中重复出现（live 2507、2512、2565），可确认 `install_dep_apps=nodejs_v22` 即「依赖 Node.js 运行时」。Node 自带 `npm`，无需额外声明。

### Java

```ini
install_dep_apps=java-21-openjdk
```

```bash
export PATH=/var/apps/java-21-openjdk/target/bin:$PATH

java --version
```

### Bun（`bunjs`，官方 live 快照未收录、实机可用）

```ini
install_dep_apps=bunjs
```

- 2026-11 在飞牛 aarch64 实机验证：`manifest` 写 `install_dep_apps=bunjs` 后，应用中心会装出运行时应用
  `bunjs`（版本随官方发布，实测 1.3.9），可执行文件在 `/var/apps/bunjs/target/bin/bun`
  （`/var/apps/bunjs/target` 软链到 `/vol1/@appcenter/bunjs`）。
- 它**不在**官方 live 文档列出的 6 个名字里（见「清单边界」），但确实是 fnOS 的运行时应用；
  用前在目标设备 `appcenter-cli list | grep bunjs` 确认已装上，不要只信文档快照。
- 版本由运行时应用自己管：应用若要求最低版本，要在安装/启动脚本里 `bun --version` 自检并给用户可见错误，
  不要假定它是最新（实测环境中 `bunjs` 可能是 1.3.9，而上游程序默认缓存的是 1.4.x）。

### 运行时建议（live 2022–2027）

声明应用实际使用的运行时包；生命周期脚本中调用运行时命令前先把运行时 `bin` 加入 `PATH`；应用自身依赖保存在应用目录或专用虚拟环境中；在干净的飞牛 fnOS 设备上测试应用包，确认运行时依赖可以正确安装。

## 清单边界

官方 live 全文（5225 行）里出现过的依赖应用名**只有这 6 个**（`bunjs` 不在该快照，但实机可用，见下）：

| 类别 | 名字 | live 行 |
| --- | --- | --- |
| 中间件 | `redis` | 1880 |
| 中间件 | `minio` | 1907 |
| 中间件 | `rabbitmq` | 1933 |
| 运行时 | `python312` | 1978 |
| 运行时 | `nodejs_v22` | 1994 |
| 运行时 | `java-21-openjdk` | 2007 |
| 运行时（**实测补充，非本快照**） | `bunjs` | —（2026-11 飞牛 aarch64 实测 `install_dep_apps=bunjs` 生效） |

以下名字在本快照中**零命中**（已对全文 grep 校验），不得当作官方可用依赖写进 manifest 或文档：`mariadb`；`python311` / `python310` / `python39` / `python38`；`nodejs_v20` / `nodejs_v18` / `nodejs_v16` / `nodejs_v14`；`java-17-openjdk` / `java-11-openjdk`。需要它们时先回官方 live 复核是否已新增。

- live 中**没有** `New! V1.1.8+` 这类版本门槛标记，也**没有**「即将上线」条目（全文唯一带版本号的是更新日志里的 fnpack `V1.2.3` / `V1.2.0` / `V1.0.4`，live 100、130、148，与依赖应用无关）；`database`、`cache` 只是语义占位符，不是真实应用名（live 1835、1839、1859）。

## 调用系统运行时（bun / node / python 等）的落地写法

声明 `install_dep_apps` 只保证「系统把运行时装好」；应用要真的用它，还要在生命周期脚本里做三件事：

1. **PATH 前插运行时 bin**：`export PATH="/var/apps/<runtime>/target/bin:$PATH"`。
   live 2025 明确要求；否则 `bun`/`node` 会落到系统自带旧版本或直接找不到。
2. **上游只认固定路径时，用绝对路径环境变量钉死**：例如 Magpie 只看 `MAGPIE_BUN`，设了就完全跳过
   自带的下载/校验/自动升级。这类「必须给绝对路径」的开关要写进启动脚本的 `build_env()`，
   **不要写进会被 `apply-config.sh` / 向导提交整体重写的 `config.env`**（实测会被抹掉）。
3. **先探测、失败就明确报错，绝不静默回退**：
   ```bash
   [ -x "$MAGPIE_BUN" ] || { echo "系统 Bun 不可执行（请安装并启用 bunjs）" >&2; exit 1; }
   ```
   设了外部运行时开关却没装好时，很多程序不会退回自带副本，而是直接失败；静默回退会让人误以为在用系统版本。

**验收必须到进程级**，不能只报「依赖已声明」：

```bash
# 子进程 exe 是否指向系统运行时（而不是应用缓存里的内部副本）
for p in /proc/[0-9]*; do e=$(readlink "$p/exe" 2>/dev/null); case "$e" in *bun*) echo "${p##*/} $e";; esac; done
tr '\0' '\n' < /proc/<pid>/environ | grep -E '^(MAGPIE_BUN|PATH)='
```

三者同时成立才算「真的改用系统运行时」：`MAGPIE_BUN`（或等价开关）指向
`/var/apps/<runtime>/target/bin/<exe>`、PATH 含该 bin 目录、**缓存里已没有内部副本进程**。
运行时应用本身可以是 `nostart`（`appcenter-cli list` 里 `bunjs` 就是 nostart），不影响被调用。

## 反直觉与踩坑

1. **依赖顺序是右到左**（`a:b` 里 `b` 先安装启用，与「从左往右读」的直觉相反，live 1840）；`>` 是**最低版本**不是锁定版本，不支持 `=`、`>=` 等写法（live 1852）。
2. **嵌套依赖只查一层**：依赖的依赖必须自己再显式声明一次，否则装完才会发现缺（live 1848、1856）。
3. MinIO 的 `access_key` / `secret_key` 是占位符，官方未给默认凭据（live 1923–1924）；RabbitMQ 的 `guest`/`guest` 是示例账号，与「凭据不得入库入模板」的建议并存（live 1947 vs 1964）。
4. 中间件端点都写死为回环地址 `127.0.0.1`（6379 / 9000 / 5672）：这是「依赖应用与本应用同机」的模型，不要改写成外部主机。
5. 依赖缺失/服务不可用必须给用户可见错误（live 1873、1963），生命周期脚本不要静默退出或吞错；运行时命令不加 PATH 就可能落到系统自带旧版本（live 2025）。
6. 声明依赖 ≠ 运行时可安装成功：官方唯一验证手段是在干净设备上装一遍（live 1872、2021）。
7. **声明了运行时 ≠ 用了运行时**：`install_dep_apps=bunjs` 只保证装好；没在脚本里前插 PATH 或设
   `MAGPIE_BUN` 这类开关，程序仍会去下载/使用自己的副本。验收看子进程 exe 与 `/proc/<pid>/environ`，不看 manifest。
8. **bun 常见的两个「版本不一致」坑**：`command -v bun` 在 fnOS 上常为空（bun 只在
   `/var/apps/bunjs/target/bin`，不在默认 PATH）；应用缓存里的 bun 版本可能与 `bunjs` 应用版本不同
   （实测 1.4.x vs 1.3.9），插件/脚本若依赖新语法要先自检版本。

## 来源

- 快照文件：`references/official-docs-live.md`，即 <https://developer.fnnas.com/llms-full.txt>，抓取于 2026-12-01，149,979 字节，sha256 `7c5b223c2f9f42f5c31e0bcbb78127bcd5aa9d74a0c30945884cd08266ada6ba`。
- 读取范围：第 1830–2033 行。
  - `# 应用依赖`：live 1830–1873
  - `# 中间件服务`（页尾 Source: `https://developer.fnnas.com/docs/core-concepts/middleware`，见 live 1877）：live 1879–1971
  - `# 运行时环境`（页尾 Source: `https://developer.fnnas.com/docs/core-concepts/runtime`，见 live 1975）：live 1977–2027
- 交叉引用（仅用于确认名字，不在本次覆盖范围）：live 804、2132、2507、2518、2571。
