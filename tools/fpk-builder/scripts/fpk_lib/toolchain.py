"""Verified fnpack discovery and installation.

Local adaptations are marked with `Local:` comments and are documented in
`LOCAL-PATCHES.md` at the skill root.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .report import OperationError, Report, UsageError


FNPACK_VERSION = "1.3.3"
BASE_URL = "https://static2.fnnas.com/fnpack"
DOWNLOADS = {
    "windows-amd64": {
        "filename": "fnpack-1.3.3-windows-amd64",
        "sha256": "4f00ce8d2b503229bd109a25ff0247254a45b1b9b436f063c2f26d73ad8a8a02",
    },
    "linux-amd64": {
        "filename": "fnpack-1.3.3-linux-amd64",
        "sha256": "1464d6aa9b995ebecb263c5ec60f0f4a7cbf45e0ce887836755fd65abd647d1e",
    },
    "linux-arm64": {
        # Local: 1.3.3 起官方 ARM 资产名是 linux-arm，不再是 linux-arm64
        "filename": "fnpack-1.3.3-linux-arm",
        "sha256": "213c05a3df07ff881110d9f227926cd2d19601fc4f621815e673bd9ec0ff9373",
    },
    "darwin-amd64": {
        "filename": "fnpack-1.3.3-darwin-amd64",
        "sha256": "f7e0e9875952eacaf1274a21dc7fd8ebfde7f7fc5c4c50933380af62db801b70",
    },
    "darwin-arm64": {
        "filename": "fnpack-1.3.3-darwin-arm64",
        "sha256": "2f933c55ec1bdd1f18aa175ce916cb571ae021f18a6d137edfdd7e8333877648",
    },
}
VERSION_RE = re.compile(r"\b(\d+\.\d+\.\d+)\b")

# Local: hash-pinned binaries vendored next to their ledger, so a host whose
# official fnpack download is missing or returns 404 (linux-arm64) still works.
SKILL_ROOT = Path(__file__).resolve().parents[2]
BUNDLED_LEDGER_NAME = "ledger.json"


@dataclass(frozen=True)
class FnpackInfo:
    path: Path
    version: str | None
    sha256: str
    verified: bool
    host: str
    verified_by: str | None = None
    pinned_version: str | None = None

    @property
    def version_is_pinned(self) -> bool:
        return self.version is None or self.version == FNPACK_VERSION


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def host_key() -> str:
    system = platform.system().lower()
    if system == "macos":
        system = "darwin"
    machine = platform.machine().lower()
    arch = {
        "x86_64": "amd64",
        "amd64": "amd64",
        "aarch64": "arm64",
        "arm64": "arm64",
    }.get(machine, machine)
    return f"{system}-{arch}"


def default_cache_dir() -> Path:
    override = os.environ.get("FNPACK_CACHE_DIR")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".cache" / "fnos-fpk-builder" / "fnpack"


def cached_fnpack_path(cache_dir: str | Path | None = None) -> Path:
    base = Path(cache_dir).expanduser() if cache_dir else default_cache_dir()
    return base / FNPACK_VERSION / host_key() / "fnpack"


def bundled_dir() -> Path:
    """Directory holding the vendored fnpack binaries and their ledger."""
    override = os.environ.get("FNPACK_BUNDLED_DIR")
    if override:
        return Path(override).expanduser()
    return SKILL_ROOT / "bin"


def bundled_ledger() -> dict[str, dict[str, object]]:
    path = bundled_dir() / BUNDLED_LEDGER_NAME
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    binaries = data.get("binaries")
    if not isinstance(binaries, dict):
        return {}
    return {key: value for key, value in binaries.items() if isinstance(value, dict)}


def bundled_spec(key: str | None = None) -> dict[str, object] | None:
    return bundled_ledger().get(key or host_key())


def bundled_fnpack_path(key: str | None = None) -> Path | None:
    spec = bundled_spec(key)
    if not spec:
        return None
    filename = spec.get("filename")
    if not isinstance(filename, str):
        return None
    candidate = bundled_dir() / filename
    return candidate if candidate.is_file() else None


def _run_version(path: Path) -> str | None:
    # Local: fnpack has no --version flag and no `version` subcommand; the banner
    # ("... for fnOS. Version 1.2.4") is printed by a bare invocation, so probe it too.
    for args in ([str(path), "--version"], [str(path), "version"], [str(path)]):
        try:
            result = subprocess.run(
                args,
                check=False,
                capture_output=True,
                text=True,
                timeout=10,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        output = f"{result.stdout}\n{result.stderr}"
        match = VERSION_RE.search(output)
        if match:
            return match.group(1)
    return None


def inspect_fnpack(path: str | Path) -> FnpackInfo:
    binary = Path(path).expanduser().resolve()
    if not binary.is_file():
        raise UsageError(f"fnpack binary does not exist: {binary}")
    digest = file_sha256(binary)
    key = host_key()
    official = DOWNLOADS.get(key, {}).get("sha256")
    bundled = bundled_spec(key) or {}
    bundled_digest = bundled.get("sha256")
    if official and digest == official:
        verified_by: str | None = "official-download"
        declared: str | None = FNPACK_VERSION
    elif isinstance(bundled_digest, str) and digest == bundled_digest:
        verified_by = "bundled"
        recorded = bundled.get("version")
        declared = recorded if isinstance(recorded, str) else None
    else:
        verified_by = None
        declared = None
    # The reported version wins; a hash-verified build that prints nothing falls
    # back to its ledger entry if the binary reports no version.
    version = _run_version(binary) or declared
    return FnpackInfo(
        path=binary,
        version=version,
        sha256=digest,
        verified=verified_by is not None,
        host=key,
        verified_by=verified_by,
        pinned_version=declared,
    )


def resolve_fnpack(
    explicit: str | Path | None = None,
    *,
    cache_dir: str | Path | None = None,
    allow_unverified: bool = False,
) -> FnpackInfo:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    elif os.environ.get("FNPACK_BIN"):
        candidates.append(Path(os.environ["FNPACK_BIN"]))
    else:
        bundled = bundled_fnpack_path()
        if bundled is not None:
            candidates.append(bundled)
        candidates.append(cached_fnpack_path(cache_dir))
        located = shutil.which("fnpack")
        if located:
            candidates.append(Path(located))

    existing = next((item for item in candidates if item.expanduser().is_file()), None)
    if existing is None:
        raise UsageError(
            "no usable fnpack was found; this skill ships one in bin/ for supported "
            "hosts, otherwise run `fpk.py toolchain --install` or pass --fnpack/FNPACK_BIN"
        )
    info = inspect_fnpack(existing)
    # Local: upstream rejected any binary whose reported version was not exactly
    # 1.2.3, which made an official newer build unusable. Trust now comes
    # from the digest (official download ledger or bundled ledger), and the
    # version is reported as a warning instead of being enforced.
    if not info.verified and not allow_unverified:
        official = DOWNLOADS.get(info.host, {}).get("sha256")
        if official:
            raise UsageError(
                f"fnpack SHA-256 mismatch for {info.host}: got {info.sha256}, expected {official}"
            )
        raise UsageError(
            f"fnpack at {info.path} matches neither the official {info.host} digest nor the "
            "bundled ledger; pass --allow-unverified-fnpack only for an explicitly trusted tool"
        )
    return info


def install_fnpack(cache_dir: str | Path | None = None) -> FnpackInfo:
    key = host_key()
    if key.startswith("windows-"):
        raise UsageError("Windows is documentation/diagnostics-only for this skill")
    spec = DOWNLOADS.get(key)
    if spec is None:
        raise UsageError(f"fnpack {FNPACK_VERSION} is not supported on host {key}")
    expected = spec.get("sha256")
    if not expected:
        # Local: no published, hash-verified artifact for this host (linux-arm64).
        # Fall back to the vendored binary instead of refusing to install.
        bundled = bundled_fnpack_path(key)
        if bundled is None:
            raise UsageError(
                f"the documented {key} fnpack download has no verified available artifact "
                "and no bundled binary is present; provide an explicitly trusted binary instead"
            )
        destination = cached_fnpack_path(cache_dir)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(bundled, destination)
        destination.chmod(
            destination.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
        )
        return inspect_fnpack(destination)
    destination = cached_fnpack_path(cache_dir)
    destination.parent.mkdir(parents=True, exist_ok=True)
    url = f"{BASE_URL}/{spec['filename']}"

    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            with tempfile.NamedTemporaryFile(
                prefix="fnpack-download-",
                dir=destination.parent,
                delete=False,
            ) as stream:
                temporary = Path(stream.name)
                shutil.copyfileobj(response, stream)
    except (OSError, urllib.error.URLError) as exc:
        raise OperationError(f"failed to download {url}: {exc}") from exc

    try:
        actual = file_sha256(temporary)
        if actual != expected:
            raise OperationError(
                f"downloaded fnpack checksum mismatch: got {actual}, expected {expected}"
            )
        temporary.chmod(
            temporary.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
        )
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return inspect_fnpack(destination)


def toolchain_report(
    *,
    explicit: str | Path | None = None,
    cache_dir: str | Path | None = None,
    install: bool = False,
    allow_unverified: bool = False,
) -> Report:
    report = Report()
    report.details["host"] = host_key()
    report.details["required_version"] = FNPACK_VERSION
    report.details["cache_path"] = str(cached_fnpack_path(cache_dir))
    report.details["bundled_ledger"] = str(bundled_dir() / BUNDLED_LEDGER_NAME)
    try:
        info = (
            install_fnpack(cache_dir)
            if install
            else resolve_fnpack(
                explicit,
                cache_dir=cache_dir,
                allow_unverified=allow_unverified,
            )
        )
    except (OperationError, UsageError) as exc:
        report.error(str(exc))
        return report
    report.details["fnpack"] = {
        "path": str(info.path),
        "version": info.version,
        "sha256": info.sha256,
        "verified": info.verified,
        "verified_by": info.verified_by,
        "version_pin": FNPACK_VERSION,
    }
    report.artifact(info.path, kind="tool", sha256=info.sha256, version=info.version)
    if not info.verified:
        report.warn(
            "fnpack was accepted explicitly but matches neither an official nor a bundled hash"
        )
    elif not info.version_is_pinned:
        # Local: version pin relaxed; the digest is the integrity anchor.
        report.warn(
            f"fnpack {info.version} is in use instead of the pinned {FNPACK_VERSION} "
            f"(trusted via {info.verified_by}, sha256 {info.sha256[:12]}…)"
        )
    return report


def load_provenance(skill_root: str | Path) -> dict[str, object]:
    path = Path(skill_root) / "references" / "provenance.json"
    return json.loads(path.read_text(encoding="utf-8"))
