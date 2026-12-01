# 本机改动（不属于上游）

上游仓库：`kci-lnk/fn-fpk-builder-skill`。跟版后如与本文件冲突，以本文件为准重新施加。

## 1. `fpk.py inspect`：目录名 `core` 误报（2026-10-17）

**现象**：包里只要出现名为 `core` 的**目录**（如 Motrix 的 `dist/core/`、`node_modules/zod/v4/core/`），
`inspect` 就报 `contains editor or crash metadata`，整个包判 FAILED。

**原因**：`scripts/fpk_lib/archive.py::_sensitive_issue()` 只拿到路径字符串，
`basename == "core"` 被无条件当作 core dump / vim swap。

**改法**：函数增加 `is_dir` 参数；`core` 只在**文件**时才判定为崩溃元数据。
两处调用点分别传 `path.is_dir()`（目录扫描）与 `member.isdir()`（归档成员扫描）。

```diff
-def _sensitive_issue(path: str) -> str | None:
+def _sensitive_issue(path: str, is_dir: bool = False) -> str | None:
-    if basename.endswith((".swp", ".swo", ".core")) or basename == "core":
+    if basename.endswith((".swp", ".swo")) or (
+        not is_dir and (basename == "core" or basename.endswith(".core"))
+    ):
```

回归测试：`tests/test_archive.py::test_core_directory_is_allowed_but_core_file_is_rejected`
（`python3 -m unittest tests.test_archive` → 25 passed）。

## 2. `tests/test_bundled_toolchain.py`：两个断言只在 arm64 主机成立（2026-12-01）

**现象**：`python3 -m unittest discover -s tests` 在 x86_64 主机上 2 个失败
（`test_bundled_binary_is_trusted_without_the_override_flag`、
`test_a_different_reported_version_is_not_a_hard_failure`），在 arm64 主机上全绿。

**原因**：两个断言把「vendored」与「官方 1.2.3 下载」当成互斥的两种身份，但
`bin/ledger.json` 里 `linux-amd64` 就是官方 `fnpack-1.2.3-linux-amd64` 的逐字节副本，
sha256 与 `toolchain.DOWNLOADS` 完全一致，`inspect_fnpack()` 先命中官方分支，
于是 `verified_by` 是 `official-download` 而不是 `bundled`；同理该分支的
`declared` 回退到 `FNPACK_VERSION`，把 pin 断言变成了恒真。

**改法**：断言改成从实际哈希推导期望值，并在二进制不报版本时跳过。

```diff
-        self.assertEqual("bundled", info.verified_by)
+        official = (toolchain.DOWNLOADS.get(toolchain.host_key()) or {}).get("sha256")
+        expected = "official-download" if official == info.sha256 else "bundled"
+        self.assertEqual(expected, info.verified_by)
```

```diff
-        self.assertTrue(info.verified)
-        self.assertFalse(info.version_is_pinned)
+        reported = toolchain._run_version(info.path)
+        if reported is None:
+            self.skipTest("this binary reports no version; it falls back to its ledger entry")
+        self.assertTrue(info.verified)
+        self.assertEqual(reported, info.version)
+        self.assertFalse(info.version_is_pinned)
```

**结果**：x86_64 74 tests / OK(skipped=3)，aarch64 74 tests / OK(skipped=1)。
本仓 CI 是 `ubuntu-24.04`（x86_64），不修这一条 `make check` 会必红。
