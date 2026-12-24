"""本机网络端口工具，用于避免多台虚拟机 ADB 端口冲突。"""

from __future__ import annotations

import socket


def is_tcp_port_free(port: int, host: str = "127.0.0.1") -> bool:
    """判断本机 TCP 端口是否可绑定。

    这里同时尝试连接和绑定：某些已被占用的端口可能因地址复用策略无法仅靠 bind 发现，
    而 QEMU 的 hostfwd 通常已经在监听，connect_ex 可以稳定识别这种冲突。
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.2)
        if probe.connect_ex((host, port)) == 0:
            return False

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as binder:
        try:
            binder.bind((host, port))
        except OSError:
            return False
    return True


def find_free_port(start: int = 5555, end: int = 5999) -> int | None:
    """在指定范围内寻找可用 TCP 端口。"""
    for port in range(start, end + 1):
        if is_tcp_port_free(port):
            return port
    return None
