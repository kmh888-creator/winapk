"""通过 ADB 在主机共享目录和虚拟机之间传输文件。

这不是 virtiofs 实时挂载，但不依赖特定 Android 内核驱动，也能在 Android-x86、
Bliss OS、ARM 翻译层等环境中工作。共享目录按虚拟机 ID 隔离。
"""

from __future__ import annotations

from pathlib import Path

from . import adb
from .store import data_dir

GUEST_SHARE_DIR = "/sdcard/Download/AndVMShare"


def host_share_dir(vm_id: str) -> Path:
    path = data_dir() / "shared" / vm_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def push_args(serial: str, local_path: str | Path, remote_dir: str = GUEST_SHARE_DIR) -> list[str]:
    return ["-s", serial, "push", str(local_path), remote_dir]


def pull_args(serial: str, remote_path: str, local_path: str | Path) -> list[str]:
    return ["-s", serial, "pull", remote_path, str(local_path)]


def ensure_guest_dir(serial: str, remote_dir: str = GUEST_SHARE_DIR) -> tuple[bool, str]:
    code, output = adb.shell(serial, f"mkdir -p {remote_dir}")
    return code == 0, output


def push_path(serial: str, local_path: str | Path, remote_dir: str = GUEST_SHARE_DIR) -> tuple[bool, str]:
    path = Path(local_path)
    if not path.exists():
        return False, f"本地路径不存在：{path}"
    ok, output = ensure_guest_dir(serial, remote_dir)
    if not ok:
        return False, output
    code, result = adb.run(push_args(serial, path, remote_dir), timeout=1800)
    return code == 0, result


def push_many(
    serial: str,
    local_paths: list[str | Path],
    remote_dir: str = GUEST_SHARE_DIR,
) -> tuple[bool, str]:
    outputs: list[str] = []
    all_ok = True
    for path in local_paths:
        ok, output = push_path(serial, path, remote_dir)
        outputs.append(f"[{'OK' if ok else 'FAIL'}] {path}\n{output}")
        all_ok = all_ok and ok
    return all_ok, "\n\n".join(outputs)


def pull_guest_dir(
    serial: str,
    local_dir: str | Path,
    remote_dir: str = GUEST_SHARE_DIR,
) -> tuple[bool, str]:
    target = Path(local_dir)
    target.mkdir(parents=True, exist_ok=True)
    remote_source = remote_dir.rstrip("/") + "/."
    code, result = adb.run(pull_args(serial, remote_source, target), timeout=1800)
    return code == 0, result


def list_guest_files(serial: str, remote_dir: str = GUEST_SHARE_DIR) -> tuple[bool, list[str] | str]:
    code, output = adb.shell(serial, f"ls -1 {remote_dir}")
    if code != 0:
        return False, output
    files = [line.strip() for line in output.splitlines() if line.strip()]
    return True, files
