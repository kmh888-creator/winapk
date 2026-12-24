"""qcow2 数据盘离线快照封装。

注意：这不是 AndVM 的“运行中内存快照”。qemu-img 快照只能在虚拟机关机后，
对单块 qcow2 磁盘创建内部快照；它适合保存应用和数据状态，不能恢复 CPU、
内存和当前 Activity 现场。完整运行状态快照需要 QMP + 全磁盘快照，后续再接入。
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path


class SnapshotError(RuntimeError):
    """qemu-img 快照操作失败。"""


def _run(qemu_img: Path, args: list[str]) -> str:
    if qemu_img is None or not Path(qemu_img).exists():
        raise SnapshotError("未找到 qemu-img，无法管理 qcow2 快照")
    proc = subprocess.run(
        [str(qemu_img), *args],
        capture_output=True,
        text=True,
        timeout=120,
        encoding="utf-8",
        errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    output = ((proc.stdout or "") + (proc.stderr or "")).strip()
    if proc.returncode != 0:
        raise SnapshotError(output or f"qemu-img 退出码 {proc.returncode}")
    return output


def ensure_qcow2(image: str | Path) -> Path:
    path = Path(image)
    if not path.exists():
        raise SnapshotError(f"磁盘文件不存在：{path}")
    if path.suffix.lower() != ".qcow2":
        raise SnapshotError("仅 qcow2 数据盘支持内部快照；raw 磁盘请先转换或使用外部覆盖层。")
    return path


def list_snapshot_text(qemu_img: Path, image: str | Path) -> str:
    """返回 qemu-img snapshot -l 的原始文本。"""
    path = ensure_qcow2(image)
    return _run(qemu_img, ["snapshot", "-l", str(path)])


def list_snapshot_tags(qemu_img: Path, image: str | Path) -> list[str]:
    """解析快照 TAG 列表。"""
    text = list_snapshot_text(qemu_img, image)
    tags: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.lower().startswith("snapshot list"):
            continue
        if stripped.startswith("ID") and "TAG" in stripped:
            continue
        parts = re.split(r"\s+", stripped)
        if len(parts) >= 2 and parts[0].isdigit():
            tags.append(parts[1])
    return tags


def create_snapshot(qemu_img: Path, image: str | Path, name: str) -> str:
    path = ensure_qcow2(image)
    tag = _validate_name(name)
    return _run(qemu_img, ["snapshot", "-c", tag, str(path)])


def restore_snapshot(qemu_img: Path, image: str | Path, name: str) -> str:
    path = ensure_qcow2(image)
    tag = _validate_name(name)
    return _run(qemu_img, ["snapshot", "-a", tag, str(path)])


def delete_snapshot(qemu_img: Path, image: str | Path, name: str) -> str:
    path = ensure_qcow2(image)
    tag = _validate_name(name)
    return _run(qemu_img, ["snapshot", "-d", tag, str(path)])


def _validate_name(name: str) -> str:
    tag = (name or "").strip()
    if not tag:
        raise SnapshotError("快照名称不能为空")
    if len(tag) > 64:
        raise SnapshotError("快照名称最长 64 个字符")
    if not re.fullmatch(r"[A-Za-z0-9_.:-]+", tag):
        raise SnapshotError("快照名称仅允许字母、数字、下划线、点、冒号和连字符")
    return tag
