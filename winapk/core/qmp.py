"""QEMU Machine Protocol (QMP) 同步客户端。

当前只封装社区版需要的小集合：

- 从 QEMU 命令行解析 QMP TCP 端口；
- 执行 HMP 兼容命令 ``savevm/loadvm/delvm/info snapshots``；
- 为运行中虚拟机提供内部快照能力。

QMP 是行分隔 JSON 协议。这里使用阻塞 socket，调用方应放在工作线程中，
避免快照保存期间卡住 PySide 界面。
"""

from __future__ import annotations

import json
import re
import socket
import time
from typing import Any


class QmpError(RuntimeError):
    """QMP 连接或命令执行失败。"""


_QMP_PORT_RE = re.compile(r"tcp:[^:]+:(\d+)(?:[,]|$)")


def extract_qmp_port(argv: list[str]) -> int | None:
    """从 ``-qmp tcp:127.0.0.1:PORT,server,nowait`` 参数中提取端口。"""
    for index, arg in enumerate(argv):
        if arg != "-qmp" or index + 1 >= len(argv):
            continue
        match = _QMP_PORT_RE.search(argv[index + 1])
        if match:
            return int(match.group(1))
    return None


def parse_snapshot_list(text: str) -> list[str]:
    """解析 HMP ``info snapshots`` 输出中的快照 TAG。"""
    tags: list[str] = []
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("Snapshot list") or line.startswith("ID"):
            continue
        match = re.match(r"^(\d+)\s+(\S+)", line)
        if match:
            tag = match.group(2)
            if tag and tag != "--":
                tags.append(tag)
    return tags


def validate_snapshot_name(name: str) -> str:
    tag = (name or "").strip()
    if not tag:
        raise QmpError("快照名称不能为空")
    if len(tag) > 64:
        raise QmpError("快照名称最长 64 个字符")
    if not re.fullmatch(r"[A-Za-z0-9_.:-]+", tag):
        raise QmpError("快照名称仅允许字母、数字、下划线、点、冒号和连字符")
    return tag


class QmpClient:
    """短连接 QMP 客户端，适合一次快照操作后立即关闭。"""

    def __init__(self, port: int, host: str = "127.0.0.1", timeout: float = 8.0) -> None:
        self.host = host
        self.port = int(port)
        self.timeout = timeout
        self._sock: socket.socket | None = None
        self._file = None
        self._command_id = 0

    def __enter__(self) -> "QmpClient":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def connect(self) -> None:
        deadline = time.monotonic() + min(self.timeout, 5.0)
        last_error: Exception | None = None
        while time.monotonic() < deadline:
            try:
                self._sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
                self._sock.settimeout(self.timeout)
                self._file = self._sock.makefile("rw", encoding="utf-8", newline="\n")
                greeting = self._read_message()
                if "QMP" not in greeting:
                    raise QmpError(f"QMP 握手失败：{greeting!r}")
                self.command("qmp_capabilities")
                return
            except (OSError, QmpError, json.JSONDecodeError) as exc:
                last_error = exc
                self.close()
                time.sleep(0.2)
        raise QmpError(f"无法连接 QMP 端口 {self.port}：{last_error}")

    def close(self) -> None:
        if self._file is not None:
            try:
                self._file.close()
            except Exception:  # noqa: BLE001
                pass
            self._file = None
        if self._sock is not None:
            try:
                self._sock.close()
            except Exception:  # noqa: BLE001
                pass
            self._sock = None

    def _read_message(self) -> dict[str, Any]:
        if self._file is None:
            raise QmpError("QMP 连接尚未建立")
        while True:
            line = self._file.readline()
            if not line:
                raise QmpError("QEMU 已关闭 QMP 连接")
            try:
                message = json.loads(line)
            except json.JSONDecodeError as exc:
                raise QmpError(f"无法解析 QMP 消息：{line.strip()}") from exc
            if "event" in message and "id" not in message:
                continue
            return message

    def command(self, execute: str, arguments: dict[str, Any] | None = None) -> Any:
        if self._file is None:
            raise QmpError("QMP 连接尚未建立")
        self._command_id += 1
        command_id = self._command_id
        payload: dict[str, Any] = {"execute": execute, "id": command_id}
        if arguments:
            payload["arguments"] = arguments
        try:
            self._file.write(json.dumps(payload, ensure_ascii=False) + "\n")
            self._file.flush()
        except OSError as exc:
            raise QmpError(f"发送 QMP 命令失败：{exc}") from exc

        while True:
            message = self._read_message()
            if message.get("id") != command_id:
                continue
            if "error" in message:
                error = message["error"]
                if isinstance(error, dict):
                    raise QmpError(error.get("desc") or str(error))
                raise QmpError(str(error))
            return message.get("return")

    def human_command(self, command_line: str) -> str:
        result = self.command(
            "human-monitor-command",
            {"command-line": command_line},
        )
        if result is None:
            return ""
        if not isinstance(result, str):
            return json.dumps(result, ensure_ascii=False)
        return result

    def list_snapshots(self) -> list[str]:
        return parse_snapshot_list(self.human_command("info snapshots"))

    def save_snapshot(self, name: str) -> str:
        tag = validate_snapshot_name(name)
        return self.human_command(f"savevm {tag}")

    def load_snapshot(self, name: str) -> str:
        tag = validate_snapshot_name(name)
        return self.human_command(f"loadvm {tag}")

    def delete_snapshot(self, name: str) -> str:
        tag = validate_snapshot_name(name)
        return self.human_command(f"delvm {tag}")
