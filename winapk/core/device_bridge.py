"""通过 ADB 可直接完成的 Android 设备调试桥接。

这里只实现公开 Android shell / settings / dumpsys / adb 协议支持的能力。
需要系统签名、HAL、基站协议或客户机专用服务的功能，不能伪装成普通 ADB 命令；
对应位置使用明确的 AndVM Helper Intent 协议，等待客户机助手 APK 承接。
"""

from __future__ import annotations

import ipaddress
import re
import shlex
from dataclasses import dataclass

from . import adb

HOST_GUEST_GATEWAY = "10.0.2.2"

BATTERY_STATUS = {
    "unknown": 1,
    "charging": 2,
    "discharging": 3,
    "not_charging": 4,
    "full": 5,
}


class BridgeError(ValueError):
    """参数或命令构造错误。"""


def validate_port(port: int | str, field: str = "端口") -> int:
    try:
        value = int(port)
    except (TypeError, ValueError) as exc:
        raise BridgeError(f"{field}必须是 1-65535 的整数") from exc
    if not 1 <= value <= 65535:
        raise BridgeError(f"{field}必须在 1-65535 范围内")
    return value


def validate_proxy_host(host: str) -> str:
    text = (host or "").strip()
    if not text:
        raise BridgeError("代理主机不能为空")
    if text != HOST_GUEST_GATEWAY and not re.fullmatch(r"[A-Za-z0-9_.-]+", text):
        try:
            ipaddress.ip_address(text)
        except ValueError as exc:
            raise BridgeError("代理主机必须是 IP 或域名") from exc
    if ":" in text and not text.startswith("["):
        text = f"[{text}]"
    return text


def set_proxy_command(host: str, port: int | str) -> str:
    clean_host = validate_proxy_host(host)
    clean_port = validate_port(port, "代理端口")
    return f"settings put global http_proxy {clean_host}:{clean_port}"


def clear_proxy_commands() -> list[str]:
    return [
        "settings put global http_proxy :0",
        "settings delete global http_proxy",
        "settings delete global global_http_proxy_host",
        "settings delete global global_http_proxy_port",
        "settings delete global global_http_proxy_username",
        "settings delete global global_http_proxy_password",
        "settings delete global global_http_proxy_exclusion_list",
    ]


def battery_level_command(level: int | str) -> str:
    try:
        value = int(level)
    except (TypeError, ValueError) as exc:
        raise BridgeError("电量必须是 0-100 的整数") from exc
    if not 0 <= value <= 100:
        raise BridgeError("电量必须在 0-100 范围内")
    return f"dumpsys battery set level {value}"


def battery_status_command(status: str) -> str:
    key = (status or "").strip().lower().replace("-", "_")
    if key not in BATTERY_STATUS:
        raise BridgeError(f"不支持的电池状态：{status}")
    return f"dumpsys battery set status {BATTERY_STATUS[key]}"


def battery_ac_command(connected: bool) -> str:
    return f"dumpsys battery set ac {1 if connected else 0}"


def reset_battery_command() -> str:
    return "dumpsys battery reset"


def input_text_command(text: str) -> str:
    value = text or ""
    if not value:
        raise BridgeError("输入文本不能为空")
    if "\n" in value or "\r" in value:
        raise BridgeError("input text 不支持换行，请改用剪贴板或文件传输")
    encoded = value.replace(" ", "%s")
    return "input text " + shlex.quote(encoded)


def forward_args(serial: str, host_port: int, guest_port: int) -> list[str]:
    hp = validate_port(host_port, "主机端口")
    gp = validate_port(guest_port, "客户机端口")
    return ["-s", serial, "forward", f"tcp:{hp}", f"tcp:{gp}"]


def reverse_args(serial: str, guest_port: int, host_port: int) -> list[str]:
    gp = validate_port(guest_port, "客户机端口")
    hp = validate_port(host_port, "主机端口")
    return ["-s", serial, "reverse", f"tcp:{gp}", f"tcp:{hp}"]


def remove_forward_args(serial: str, host_port: int) -> list[str]:
    hp = validate_port(host_port, "主机端口")
    return ["-s", serial, "forward", "--remove", f"tcp:{hp}"]


def remove_reverse_args(serial: str, guest_port: int) -> list[str]:
    gp = validate_port(guest_port, "客户机端口")
    return ["-s", serial, "reverse", "--remove", f"tcp:{gp}"]


def helper_clipboard_command(text: str) -> str:
    if text is None:
        raise BridgeError("剪贴板文本不能为 None")
    return (
        "am broadcast -a andvm.intent.SET_CLIPBOARD "
        "-n io.github.kmh888.andvmhelper/.CommandReceiver "
        "--es text " + shlex.quote(text)
    )


def helper_commit_text_command(text: str) -> str:
    if text is None or text == "":
        raise BridgeError("提交文本不能为空")
    return (
        "am broadcast -a andvm.intent.COMMIT_TEXT "
        "-n io.github.kmh888.andvmhelper/.CommandReceiver "
        "--es text " + shlex.quote(text)
    )


def helper_location_command(latitude: float, longitude: float) -> str:
    try:
        lat = float(latitude)
        lng = float(longitude)
    except (TypeError, ValueError) as exc:
        raise BridgeError("经纬度必须是数字") from exc
    if not -90.0 <= lat <= 90.0:
        raise BridgeError("纬度范围为 -90 到 90")
    if not -180.0 <= lng <= 180.0:
        raise BridgeError("经度范围为 -180 到 180")
    return (
        "am broadcast -a andvm.intent.MOCK_LOCATION "
        "-n io.github.kmh888.andvmhelper/.CommandReceiver "
        f"--ed lat {lat:.7f} --ed lng {lng:.7f}"
    )


def helper_stop_location_command() -> str:
    return (
        "am broadcast -a andvm.intent.STOP_MOCK_LOCATION "
        "-n io.github.kmh888.andvmhelper/.CommandReceiver"
    )


@dataclass
class CommandResult:
    ok: bool
    output: str


def run_shell_commands(serial: str, commands: list[str], timeout: int = 30) -> CommandResult:
    outputs: list[str] = []
    all_ok = True
    for command in commands:
        code, output = adb.shell(serial, command, timeout=timeout)
        outputs.append(f"$ {command}\n{output}".rstrip())
        all_ok = all_ok and code == 0
    return CommandResult(all_ok, "\n\n".join(outputs))


def run_adb_args(args: list[str], timeout: int = 30) -> CommandResult:
    code, output = adb.run(args, timeout=timeout)
    return CommandResult(code == 0, output.strip())
