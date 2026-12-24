"""NEXUE Helper Android APK 的下载与安装。"""

from __future__ import annotations

from pathlib import Path
from urllib.request import Request, urlopen

from . import adb
from .store import data_dir

PACKAGE = "io.github.kmh888.andvmhelper"
COMPONENT = f"{PACKAGE}/.CommandReceiver"
IME_COMPONENT = f"{PACKAGE}/.AndVmImeService"
LATEST_APK_URL = (
    "https://github.com/kmh888-creator/winapk/releases/latest/download/NEXUE-Helper.apk"
)


def helper_dir() -> Path:
    path = data_dir() / "helper"
    path.mkdir(parents=True, exist_ok=True)
    return path


def download_latest(timeout: int = 180) -> Path:
    target = helper_dir() / "NEXUE-Helper.apk"
    req = Request(LATEST_APK_URL, headers={"User-Agent": "NEXUE-VM-Windows-Community"})
    with urlopen(req, timeout=timeout) as response, open(target, "wb") as output:
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            output.write(chunk)
    if target.stat().st_size < 1024:
        raise RuntimeError("下载到的 Helper APK 过小，可能是发布资源尚未就绪")
    return target


def install_latest(serial: str) -> str:
    apk = download_latest()
    ok, output = adb.install_apk(serial, str(apk))
    if not ok:
        raise RuntimeError(f"Helper APK 安装失败：{output}")
    return f"{apk}\n{output}"


def enable_ime_commands() -> list[str]:
    return [
        f"ime enable {IME_COMPONENT}",
        f"ime set {IME_COMPONENT}",
    ]
