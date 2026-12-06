#!/bin/bash
# ==============================================================================
# 打包规范门禁：在 CI 里对应用包的模板做结构检查。
#
#   tools/lint-package.sh <package-template-dir>   # 例如 apps/MyApp/package
#
# 只检查"规范里写成硬性要求"的部分，风格问题不管。任何一条不过就 exit 1。
# 规范：specs/authorship.md、specs/uninstall.md、specs/lifecycle.md、specs/acceptance.md
# ==============================================================================
set -u
DIR="${1:-}"
DIR="${DIR%/}"
FAIL=0

pass() { printf '  [PASS] %s\n' "$1"; }
fail() { printf '  [FAIL] %s\n' "$1"; FAIL=$((FAIL + 1)); }
skip() { printf '  [SKIP] %s\n' "$1"; }
# 门禁只看可执行文本：去掉整行/行尾注释后再匹配。
# 注意这是粗略切分，只用于“断言行里真的有代码”，不用于安全执行。
code() { sed -E 's/(^|[[:space:]])#.*$//' "$1"; }

# 读 manifest 里某个键的第一处值（去 CR、去首尾空白、脱引号）
field() {
  grep -E "^$1[[:space:]]*=" "$DIR/manifest" 2>/dev/null | head -1 \
    | tr -d '\r' | sed -E 's/^[^=]*=[[:space:]]*//; s/[[:space:]]+$//; s/^"(.*)"$/\1/'
}

# 无服务应用（manifest 里 ctl_stop=false）：没有常驻进程，通常也没有 Web 面板。
# 官方契约（live 317 / 724 / 784）明确 ctl_stop=false 用于「静态页面、配置型、或不应由
# 用户手动启停」的应用，因此「查进程身份 / 查孤儿 / 查健康端点 / 必须有桌面入口」这些
# 断言对它们结构上不适用；但这类包必须真的暴露点东西（命令或页面），否则装上没有意义。
NO_SERVICE=0
if [ -f "$DIR/manifest" ] && [ "$(field ctl_stop)" = "false" ]; then
  NO_SERVICE=1
fi

[ -n "$DIR" ] && [ -d "$DIR" ] || { echo "usage: $0 <package-template-dir>" >&2; exit 2; }

# 归一化成绝对路径：后面用「父目录名 == appname」校验应用身份，
# 传相对路径（如 package）时 dirname 会退化成 "."，导致必然误报。
DIR="$(cd "$DIR" 2>/dev/null && pwd)"

echo "== 包结构：$DIR"

# ── 0. 载荷范围：fnpack 只打 app/，包根多出来的东西会被静默丢弃 ───────────────
# 不报错、不告警，只是「包里没有」。所以这里主动拦，别指望 fnpack。
ROOT_ALLOWED='manifest cmd config wizard app ICON.PNG ICON_256.PNG'
stray=""
for e in $(find "$DIR" -mindepth 1 -maxdepth 1 -printf '%f\n' 2>/dev/null); do
  case " $ROOT_ALLOWED " in *" $e "*) ;; *) stray="$stray $e" ;; esac
done
if [ -n "$stray" ]; then
  fail "包根有 app/ 之外的内容，fnpack 会静默丢弃：$stray"
else
  pass "包根只有规范条目（manifest / cmd / config / wizard / app / ICON*）"
fi

if [ -d "$DIR/app" ]; then
  if [ -n "$(find "$DIR/app" -type f -print -quit 2>/dev/null)" ]; then
    pass "app/ 下有载荷（$(find "$DIR/app" -type f | wc -l) 个文件）"
  else
    fail "app/ 是空的：装上之后 target/ 里什么都没有"
  fi
else
  skip "app/ 由 build.sh 生成，模板目录里没有（构建期必须有）"
fi

# ── 1. 必需文件 ───────────────────────────────────────────────────────────────
REQUIRED="manifest cmd/main config/privilege config/resource ICON.PNG ICON_256.PNG"
if [ "$NO_SERVICE" = "1" ]; then
  pass "ctl_stop=false：按无服务应用校验（不要求 app/ui/config）"
else
  REQUIRED="$REQUIRED app/ui/config"
fi
for f in $REQUIRED; do
  [ -f "$DIR/$f" ] && pass "存在 $f" || fail "缺少 $f"
done

# 无服务应用必须暴露命令行入口或桌面入口，二者皆无等于装上没有可用入口
if [ "$NO_SERVICE" = "1" ]; then
  if grep -q 'usr-local-linker' "$DIR/config/resource" 2>/dev/null || [ -f "$DIR/app/ui/config" ]; then
    pass "无服务应用暴露了命令入口（usr-local-linker）或桌面入口"
  else
    fail "无服务应用既没声明 usr-local-linker，也没有 app/ui/config：用户装上之后没有任何可用入口"
  fi
fi

# ── 2. 生命周期脚本语法 ──────────────────────────────────────────────────────
for f in cmd/main cmd/install_callback cmd/config_callback cmd/upgrade_callback cmd/uninstall_callback; do
  [ -f "$DIR/$f" ] || { skip "没有 $f（可接受，但 uninstall_callback 建议有）"; continue; }
  bash -n "$DIR/$f" 2>/dev/null && pass "$f 语法通过" || fail "$f 有语法错误"
done

# ── 3. 卸载规范（specs/uninstall.md）────────────────────────────────────────
uninst="$DIR/cmd/uninstall_callback"
if [ -f "$uninst" ]; then
  code "$uninst" | grep -q 'wizard_uninstall_mode:-keep' \
    && pass "卸载默认保留（keep）" \
    || fail "uninstall_callback 默认值不是 keep（必须是 \${wizard_uninstall_mode:-keep}）"
  code "$uninst" | grep -q '/vol1/@appdata/\*' \
    && pass "purge 有路径护栏" \
    || fail "uninstall_callback 缺少 /vol1/@appdata/* 路径护栏"
  code "$uninst" | grep -q 'TRIM_TEMP_LOGFILE' \
    && pass "卸载日志写 TRIM_TEMP_LOGFILE" \
    || fail "卸载日志应写 TRIM_TEMP_LOGFILE（purge 会删掉 info.log）"
else
  fail "缺少 cmd/uninstall_callback（有状态的应用必须提供卸载方式）"
fi

wiz="$DIR/wizard/uninstall"
if [ -f "$wiz" ]; then
  if python3 - "$wiz" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
items = [i for step in data for i in step.get("items", [])]
radio = [i for i in items if i.get("field") == "wizard_uninstall_mode"]
assert radio, "缺少 field=wizard_uninstall_mode 的表单项"
r = radio[0]
assert r.get("type") == "radio", "wizard_uninstall_mode 必须是 radio"
assert r.get("initValue") == "keep", "默认值必须是 keep"
values = [o.get("value") for o in r.get("options", [])]
assert "keep" in values and "purge" in values, f"选项需同时包含 keep/purge，实际 {values}"
PY
  then pass "卸载向导结构正确（radio / keep 默认 / keep+purge）"; else fail "卸载向导 JSON 不符合规范"; fi
else
  fail "缺少 wizard/uninstall（有状态的应用必须给用户选择）"
fi

# ── 4. 生命周期规范（specs/lifecycle.md）────────────────────────────────────
main="$DIR/cmd/main"
if [ -f "$main" ]; then
  if [ "$NO_SERVICE" = "1" ]; then
    # 无常驻进程：进程身份/孤儿清扫/健康端点都不适用，改为校验生命周期分支完整、
    # 且没有照抄服务模板的「无条件 exit 0」假运行态。
    pass "ctl_stop=false：跳过进程类断言（本应用无常驻进程）"
    code "$main" | grep -qE '(start|stop|status)\)' \
      && pass "cmd/main 有 start/stop/status 分支" \
      || fail "cmd/main 缺 start/stop/status 分支"
    if code "$main" | grep -qE '^\s*exit 0\s*$' && ! code "$main" | grep -qE '(start|stop|status)\)'; then
      fail "cmd/main 像是服务模板占位（只有 exit 0，没有真实分支）"
    fi
  else
    code "$main" | grep -q 'readlink "/proc/' && pass "cmd/main 做了 /proc/<pid>/exe 身份校验" \
      || fail "cmd/main 没有 /proc/<pid>/exe 身份校验（会把死进程当成 running）"
    if code "$main" | grep -qE '^[[:space:]]*[^#].*pgrep[[:space:]]+-x[[:space:]]+node'; then
      fail "cmd/main 使用了 pgrep -x node（飞牛上 comm=MainThread，匹配不到）"
    else
      pass "未使用 pgrep -x node"
    fi
    code "$main" | grep -q 'find_orphans\|/proc/\$pid/exe\|/proc/\$p/exe\|ls /proc' \
      && pass "有 /proc 遍历的孤儿兜底" \
      || fail "cmd/main 没有孤儿清扫逻辑"
  fi
  code "$main" | grep -q 'info.log.1' && pass "日志轮转已实现" || skip "没有日志轮转（长时间运行前建议加）"
  code "$main" | grep -q 'healthz\|/health' && pass "有健康端点探测" || skip "就绪判据不是健康端点"
fi

# ── 5. 配置与向导 ───────────────────────────────────────────────────────────
if [ -f "$DIR/manifest" ]; then
  grep -q 'install_dep_apps' "$DIR/manifest" && pass "manifest 声明了 install_dep_apps" || skip "未依赖官方运行时"
fi

for f in config/privilege config/resource app/ui/config; do
  if [ -f "$DIR/$f" ]; then
    python3 -m json.tool "$DIR/$f" >/dev/null 2>&1 \
      && pass "$f 是合法 JSON" \
      || fail "$f 不是合法 JSON"
  fi
done

if [ -f "$DIR/app/ui/config" ]; then
  if python3 - "$DIR/app/ui/config" <<'PY'
import json, sys
data = json.load(open(sys.argv[1]))
urls = data.get(".url") or {}
assert urls, "缺少 .url"

# 入口能被打开有两种合法形态：
#   1) 写死 port：平台拼出 http://<nas>:<port><url>，端口改了打开就会连不上；
#   2) 走网关照：gatewaySocket + gatewayPrefix + url 以 /app/ 开头，端口随意改都不影响打开。
# 微应用（micro_app）应该用第 2 种，否则设置页/向导里改端口后打开页仍是旧端口。
def reachable(entry):
    if str(entry.get("port") or "").strip():
        return True
    sock = str(entry.get("gatewaySocket") or "").strip()
    prefix = str(entry.get("gatewayPrefix") or "").strip()
    url = str(entry.get("url") or "").strip()
    return bool(sock and prefix and url.startswith("/app/"))

assert any(reachable(e) for e in urls.values()), "没有可打开的桌面入口（需要 port，或 gatewaySocket+gatewayPrefix+/app/ 前缀的 url）"
for name, entry in urls.items():
    assert entry.get("icon"), f"{name} 缺少 icon"
PY
  then pass "app/ui/config 有桌面入口与 icon（port 或网关入口）"; else fail "app/ui/config 结构不符合预期"; fi
fi

if [ -f "$DIR/wizard/install" ]; then
  if [ "$NO_SERVICE" = "1" ]; then
    # 无服务应用没有端口，向导里通常是「可选凭据 / 开关」这类字段。
    # 这里仍要求向导结构合法且至少有一个字段，但不强求 wizard_port。
    if python3 - "$DIR/wizard/install" <<'PY'
import json, sys
steps = json.load(open(sys.argv[1]))
assert isinstance(steps, list) and steps, "向导必须是非空数组"
items = [i for step in steps for i in step.get("items", [])]
assert items, "向导里没有任何字段"
fields = [i.get("field") for i in items if i.get("field")]
assert fields, "向导里没有带 field 的输入项"
for i in items:
    t = i.get("type")
    assert t, "向导项缺 type"
    if t == "text" and i.get("field"):
        assert "label" in i, f"{i['field']} 缺 label"
PY
    then pass "安装向导结构合法（无服务应用，不要求端口字段）"
    else fail "安装向导 JSON 不符合规范（结构/字段/label）"; fi
  elif python3 - "$DIR/wizard/install" <<'PY'
import json, sys
items = [i for step in json.load(open(sys.argv[1])) for i in step.get("items", [])]
ports = [i for i in items if i.get("field") == "wizard_port"]
assert ports, "没有 wizard_port 字段"
v = str(ports[0].get("initValue", ""))
assert v.isdigit(), f"wizard_port 默认值不是数字：{v!r}"
port = int(v)
assert 1 <= port <= 65535, f"wizard_port 越界：{port}"
assert v not in {"8080", "8000", "3000", "5000"}, f"默认端口 {v} 是热门端口，容易冲突"
PY
  then pass "安装向导：端口字段有非热门默认值"; else fail "安装向导端口默认值不合规（缺字段 / 非数字 / 越界 / 热门端口）"; fi
fi

# ── 6. 作者口径（specs/authorship.md）────────────────────────────────────────
# 三个作者：开发者 maintainer / 发布者 distributor / 源作者 source_author。
# 默认口径：开发者与发布者都写本仓库所有者（bekafka），源作者指上游项目最初的
# 创造者与权利源头。允许应用自带口径：应用在 apps/<App>/authorship.env 里声明
# FACTORY_OWNERS="<owner>…"，由流水线注入环境变量；例如纯上游署名的包声明
# FACTORY_OWNERS="pnpm"，此时 maintainer/distributor 必须是 pnpm 之一。
# 不声明时只有 bekafka 合法 —— 这样既有应用口径一字不变。
ALLOWED_OWNERS="${FACTORY_OWNERS:-${FACTORY_OWNER:-bekafka}}"

owner_allowed() {
  local o="$1" x
  [ -n "$o" ] || return 1
  for x in $ALLOWED_OWNERS; do [ "$o" = "$x" ] && return 0; done
  return 1
}
url_owner_ok() { # $1=url $2=owner
  case "$1" in
    "https://github.com/$2/"*) return 0 ;;
    *) return 1 ;;
  esac
}

mval() {
  # 取 manifest 里某个键的第一处值，去掉 CR、首尾空白与包裹引号
  grep -E "^$1[[:space:]]*=" "$DIR/manifest" 2>/dev/null | head -1 \
    | tr -d '\r' \
    | sed -E 's/^[^=]*=[[:space:]]*//; s/[[:space:]]+$//; s/^"(.*)"$/\1/'
}

if [ -f "$DIR/manifest" ]; then
  echo "== manifest 契约"
  expected_app="$(basename "$(dirname "$DIR")")"
  actual_app="$(mval appname)"
  [ "$actual_app" = "$expected_app" ] \
    && pass "appname=$actual_app 与目录名一致" \
    || fail "appname=${actual_app:-缺失} 与目录名 $expected_app 不一致"
  [ "$(mval version)" = '${VERSION}' ] \
    && pass "version 占位符保留" \
    || fail "version 必须是 \${VERSION}（流水线注入），实际 $(mval version)"
  [ "$(mval platform)" = '${PLATFORM}' ] \
    && pass "platform 占位符保留" \
    || fail "platform 必须是 \${PLATFORM}（流水线注入），实际 $(mval platform)"
  [ "$(mval changelog)" = '${CHANGELOG}' ] \
    && pass "changelog 占位符保留" \
    || fail "changelog 必须是 \${CHANGELOG}（流水线注入），实际 $(mval changelog)"
  # appname 会变成系统目录名与专用用户名，飞牛安装器对它有硬校验：
  # 「app name (xxx) length must be between 3 and 32」——两字符的名字（如 uv、gh）
  # 打包与发版都能过，直到用户点安装才被拒，所以在这里前置拦掉。
  _name_len=${#actual_app}
  if [ "$_name_len" -ge 3 ] && [ "$_name_len" -le 32 ]; then
    pass "appname 长度合法（$_name_len 字符，要求 3–32）"
  else
    fail "appname 长度 $_name_len 不合法：飞牛安装器要求 3–32 字符（太短的换个名字，如 uvbin）"
  fi
  if printf '%s' "$actual_app" | grep -Eq '^[A-Za-z0-9][A-Za-z0-9._-]*$'; then
    pass "appname 字符集合规（字母数字与 . _ -，不以符号开头）"
  else
    fail "appname 含非法字符：$actual_app（只允许字母、数字、. _ -，且不以符号开头）"
  fi
  [ -n "$(mval display_name)" ] && pass "display_name 非空" || fail "display_name 为空"
  [ -n "$(mval desc)" ] && pass "desc 非空" || fail "desc 为空"

  echo "== 作者口径（specs/authorship.md）"
  maint=$(mval maintainer);      maint_url=$(mval maintainer_url)
  dist=$(mval distributor);      dist_url=$(mval distributor_url)
  src=$(mval source_author);     src_url=$(mval source_author_url)

  owner_allowed "$maint" && pass "开发者 maintainer=$maint（允许口径：$ALLOWED_OWNERS）" \
    || fail "maintainer 必须是 $ALLOWED_OWNERS 之一，实际 ${maint:-缺失}"
  url_owner_ok "$maint_url" "$maint" && pass "开发者主页 maintainer_url=$maint_url" \
    || fail "maintainer_url 应是 https://github.com/<maintainer>/…，实际 ${maint_url:-缺失}"
  owner_allowed "$dist" && pass "发布者 distributor=$dist（允许口径：$ALLOWED_OWNERS）" \
    || fail "distributor 必须是 $ALLOWED_OWNERS 之一，实际 ${dist:-缺失}"
  url_owner_ok "$dist_url" "$dist" && pass "发布仓库 distributor_url=$dist_url" \
    || fail "distributor_url 应是 https://github.com/<distributor>/…，实际 ${dist_url:-缺失}"

  case "$src" in
    ""|your-name|@*@|TODO*) fail "缺少源作者 source_author（上游项目最初的作者/组织）" ;;
    *) pass "源作者 source_author=$src" ;;
  esac

  if printf '%s' "$src_url" | grep -qE '^https://github\.com/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+/?$'; then
    pass "源作者项目页 source_author_url=$src_url"
    url_owner=$(printf '%s' "$src_url" | sed -E 's#^https://github\.com/([^/]+)/.*#\1#')
    if [ -n "$src" ] && [ "$src" != "$url_owner" ]; then
      fail "source_author（$src）与项目页 owner（$url_owner）不一致"
    fi
    if grep -E '^desc[[:space:]]*=' "$DIR/manifest" | head -1 | grep -qF "$src_url"; then
      pass "desc 里带源作者链接（应用中心可见）"
    else
      fail "desc 里没有源作者链接 $src_url（用户在应用中心看不到源作者）"
    fi
  else
    fail "source_author_url 必须是上游项目主页 https://github.com/<owner>/<repo>，实际 ${src_url:-缺失}"
  fi
fi

echo
if [ "$FAIL" -eq 0 ]; then echo "== 规范检查通过"; else echo "== 规范检查失败：$FAIL 项"; exit 1; fi
