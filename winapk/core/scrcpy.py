"""scrcpy 外部开源投屏控制组件集成。"""

from __future__ import annotations

import json
import os
import shutil
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

from .store import data_dir

RELEASE_API = "https://api.github.com/repos/Genymobile/scrcpy/releases/latest"
DOWNLOAD_DIR_NAME = "scrcpy"


def install_dir():
    path = data_dir() / DOWNLOAD_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def find_scrcpy():
    exe_name = "scrcpy.exe" if os.name == "nt" else "scrcpy"
    bundled = install_dir() / exe_name
    if bundled.exists():
        return bundled
    for candidate in install_dir().rglob(exe_name):
        if candidate.is_file():
            return candidate
    found = shutil.which("scrcpy")
    if found:
        return Path(found)
    program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    for candidate in (
        Path(program_files) / "scrcpy" / exe_name,
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "scrcpy" / exe_name,
    ):
        if candidate.exists():
            return candidate
    return None


def latest_windows_release(timeout=30):
    req = Request(RELEASE_API, headers={
        "User-Agent": "AndVM-Windows-Community",
        "Accept": "application/vnd.github+json",
    })
    with urlopen(req, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    preferred = None
    for asset in payload.get("assets", []):
        name = asset.get("name", "")
        if name.startswith("scrcpy-win64") and name.endswith(".zip"):
            preferred = asset
            break
    if preferred is None:
        raise RuntimeError("未在最新 scrcpy Release 中找到 win64 zip")
    return {
        "tag": payload.get("tag_name", ""),
        "name": preferred.get("name", "scrcpy.zip"),
        "url": preferred.get("browser_download_url", ""),
        "size": int(preferred.get("size", 0)),
    }


def download_and_install(url, archive_name="scrcpy.zip", timeout=300):
    target_dir = install_dir()
    archive = target_dir / archive_name
    req = Request(url, headers={"User-Agent": "AndVM-Windows-Community"})
    with urlopen(req, timeout=timeout) as response, open(archive, "wb") as output:
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            output.write(chunk)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(target_dir)
    try:
        archive.unlink()
    except OSError:
        pass
    exe = find_scrcpy()
    if exe is None:
        raise RuntimeError("scrcpy 压缩包已解压，但未找到 scrcpy.exe")
    return exe


def build_command(executable, serial, push_target="/sdcard/Download/AndVMShare", extra_args=None):
    cmd = [str(executable), "-s", serial, "--stay-awake"]
    if push_target:
        cmd += ["--push-target", push_target]
    if extra_args:
        cmd.extend(extra_args)
    return cmd
