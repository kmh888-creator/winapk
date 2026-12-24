"""宿主机 CPU/GPU 识别与保守的虚拟机资源画像。

这里不做超频、功耗墙或显卡 BIOS 修改；只根据主流 CPU 核数、内存和 GPU 厂商
给出可回退的 QEMU/Android 虚拟机配置建议。
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
from dataclasses import dataclass, field


@dataclass
class HostHardware:
    cpu_name: str = "Unknown CPU"
    physical_cores: int = 0
    logical_cores: int = 0
    ram_mb: int = 0
    gpu_names: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "cpu_name": self.cpu_name,
            "physical_cores": self.physical_cores,
            "logical_cores": self.logical_cores,
            "ram_mb": self.ram_mb,
            "gpu_names": list(self.gpu_names),
        }


def classify_cpu(name: str) -> str:
    text = (name or "").lower()
    if "intel" in text or "core" in text or "xeon" in text or "pentium" in text or "celeron" in text:
        return "Intel"
    if "amd" in text or "ryzen" in text or "epyc" in text or "threadripper" in text:
        return "AMD"
    if "apple" in text or "m1" in text or "m2" in text or "m3" in text or "m4" in text:
        return "Apple Silicon"
    if "qualcomm" in text or "snapdragon" in text:
        return "Qualcomm"
    return "Unknown"


def classify_gpu(name: str) -> str:
    text = (name or "").lower()
    if any(k in text for k in ("nvidia", "geforce", "rtx", "gtx", "quadro", "tesla")):
        return "NVIDIA"
    if any(k in text for k in ("amd", "radeon", "rx ", "vega", "firepro")):
        return "AMD"
    if any(k in text for k in ("intel", "iris", "uhd graphics", "hd graphics", "arc")):
        return "Intel"
    if "adreno" in text:
        return "Qualcomm Adreno"
    if "mali" in text:
        return "ARM Mali"
    if "powervr" in text:
        return "PowerVR"
    if any(k in text for k in ("llvmpipe", "swiftshader", "softpipe", "microsoft basic render")):
        return "Software Renderer"
    return "Unknown"


def _read_linux_memory_mb() -> int:
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    kb = int(line.split()[1])
                    return kb // 1024
    except (OSError, ValueError, IndexError):
        pass
    return 0


def detect_host(timeout: int = 20) -> HostHardware:
    """识别宿主机硬件。非 Windows 或命令失败时返回可用于测试的保守回退值。"""
    fallback = HostHardware(
        cpu_name=platform.processor() or platform.machine() or "Unknown CPU",
        logical_cores=os.cpu_count() or 0,
        ram_mb=_read_linux_memory_mb(),
    )

    if os.name != "nt":
        return fallback

    script = (
        "$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1;"
        "$cs = Get-CimInstance Win32_ComputerSystem;"
        "$gpus = @(Get-CimInstance Win32_VideoController | "
        "Select-Object -ExpandProperty Name);"
        "[pscustomobject]@{"
        "cpu_name=$cpu.Name;"
        "physical_cores=[int]$cpu.NumberOfCores;"
        "logical_cores=[int]$cpu.NumberOfLogicalProcessors;"
        "ram_bytes=[int64]$cs.TotalPhysicalMemory;"
        "gpu_names=$gpus"
        "} | ConvertTo-Json -Compress"
    )
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if result.returncode != 0 or not result.stdout.strip():
            return fallback
        raw = json.loads(result.stdout.strip())
        gpus = raw.get("gpu_names") or []
        if isinstance(gpus, str):
            gpus = [gpus]
        return HostHardware(
            cpu_name=str(raw.get("cpu_name") or fallback.cpu_name).strip(),
            physical_cores=int(raw.get("physical_cores") or 0),
            logical_cores=int(raw.get("logical_cores") or 0),
            ram_mb=int(int(raw.get("ram_bytes") or 0) / 1024 / 1024),
            gpu_names=[str(x).strip() for x in gpus if str(x).strip()],
        )
    except (OSError, ValueError, json.JSONDecodeError, subprocess.SubprocessError):
        return fallback


def recommend_resources(logical_cores: int, ram_mb: int) -> tuple[int, int]:
    """返回保守的 vCPU 和客户机内存 MB。"""
    cores = max(1, int(logical_cores or os.cpu_count() or 2))
    if cores <= 4:
        vcpu = 2
    elif cores <= 8:
        vcpu = min(4, max(2, cores - 2))
    elif cores <= 16:
        vcpu = min(6, cores - 4)
    else:
        vcpu = 8
    vcpu = min(vcpu, 8)

    ram_gb = int(ram_mb or 0) / 1024
    if ram_gb <= 0:
        ram = 4096
    elif ram_gb <= 8:
        ram = 3072
    elif ram_gb <= 16:
        ram = 6144
    elif ram_gb <= 32:
        ram = 8192
    else:
        ram = 12288
    return vcpu, ram


def recommend_profile(host: HostHardware | None = None) -> dict:
    host = host or detect_host()
    vcpu, ram = recommend_resources(host.logical_cores, host.ram_mb)
    vendors = [classify_gpu(name) for name in host.gpu_names]
    cpu_vendor = classify_cpu(host.cpu_name)

    notes: list[str] = []
    if cpu_vendor in {"Intel", "AMD"}:
        notes.append(
            f"{cpu_vendor} 平台优先启用 WHPX/虚拟机监控程序平台；若 QEMU 回退 TCG，性能会显著下降。"
        )
    elif cpu_vendor == "Apple Silicon":
        notes.append("Apple Silicon 上应使用 ARM64 客户机与原生虚拟化，不建议依赖 x86 模拟。")
    else:
        notes.append("无法确认 CPU 厂商，保持 WHPX/自动加速检测。")

    if not vendors or all(v == "Unknown" for v in vendors):
        notes.append("未识别到独立 GPU 信息；显卡模式保持 auto，先确认 Android-x86/Bliss 镜像自带 virtio-gpu 驱动。")
    else:
        unique = []
        for vendor in vendors:
            if vendor not in unique:
                unique.append(vendor)
        notes.append("GPU 识别结果：" + "、".join(unique) + "。")
        if "Software Renderer" in unique:
            notes.append("宿主机或当前会话可能是基础显示适配器/远程桌面；建议降低客户机分辨率和 DPI。")
        if any(v in {"NVIDIA", "AMD", "Intel"} for v in unique):
            notes.append("主流独显/核显均先使用 auto；virtio-gl 仅在 QEMU 与客户机驱动均支持时尝试，黑屏就回退。")

    notes.append("不提供无 root/内核支持的 CPU 超频、GPU 功耗墙修改或“一键满血”参数，避免不稳定和误报。")

    return {
        "cpu_vendor": cpu_vendor,
        "gpu_vendors": vendors,
        "cpu_cores": vcpu,
        "ram_mb": ram,
        "gpu_mode": "auto",
        "notes": notes,
        "host": host.to_dict(),
    }
