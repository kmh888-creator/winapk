"""ROM / 镜像源目录。

两类资源严格区分：

* bootable  —— 能在 QEMU 虚拟机上直接引导的镜像（Android-x86 / Bliss OS / GSI 可引导包）
* firmware  —— 真机线刷/卡刷固件（如 roms.lian86.top 收录的各品牌官方包），
               与具体 SoC、设备树和 bootloader 签名绑定，**无法在虚拟机中启动**，
               仅供真机刷机使用。

这个区分不能含糊：把手机官方固件当虚拟机镜像用，100% 起不来。
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class RomEntry:
    name: str
    url: str
    android: str = ""
    size_mb: int = 0
    arch: str = "x86_64"
    notes: str = ""
    tags: list[str] = field(default_factory=list)


@dataclass
class RomSource:
    id: str
    name: str
    homepage: str
    kind: str            # bootable | firmware | custom
    desc: str
    entries: list[RomEntry] = field(default_factory=list)
    brand_links: list[tuple[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class MirrorPortal:
    id: str
    name: str
    url: str
    category: str        # android | general | firmware
    desc: str


# ---------------------------------------------------------------- 可启动镜像
BOOTABLE_SOURCES: list[RomSource] = [
    RomSource(
        id="android-x86",
        name="Android-x86（官方）",
        homepage="https://www.android-x86.org/",
        kind="bootable",
        desc="最稳定的 x86 安卓发行版，兼容 QEMU/VirtualBox，适合装 App、跑日常应用。",
        entries=[
            RomEntry(
                name="Android-x86 9.0-r2 (x86_64)",
                url="https://sourceforge.net/projects/android-x86/files/Release%209.0/android-x86_64-9.0-r2.iso/download",
                android="9 (Pie)", size_mb=900,
                notes="最成熟版本，驱动兼容性最好；无 Google 服务",
                tags=["稳定", "轻量"],
            ),
            RomEntry(
                name="Android-x86 8.1-r6 (x86_64)",
                url="https://sourceforge.net/projects/android-x86/files/Release%208.1/android-x86_64-8.1-r6.iso/download",
                android="8.1 (Oreo)", size_mb=800,
                notes="老版本，资源占用低，适合低配机器",
                tags=["轻量"],
            ),
        ],
    ),
    RomSource(
        id="blissos",
        name="Bliss OS（官方）",
        homepage="https://blissos.org/",
        kind="bootable",
        desc="基于 AOSP 的桌面化安卓，版本新、支持 ARM 应用转译，GPU 加速体验更好。",
        entries=[
            RomEntry(
                name="Bliss OS 15.9.2 GApps (x86_64)",
                url="https://sourceforge.net/projects/blissos-x86/files/Official/BlissOS15/Gapps/Generic/Bliss-v15.9.2-x86_64-OFFICIAL-gapps-20241012.iso/download",
                android="12L", size_mb=1700,
                notes="内置 Google 服务，可直接登录 Play 商店装 App；推荐",
                tags=["推荐", "GApps"],
            ),
            RomEntry(
                name="Bliss OS 15.9.2 FOSS (x86_64)",
                url="https://sourceforge.net/projects/blissos-x86/files/Official/BlissOS15/FOSS/Generic/Bliss-v15.9.2-x86_64-OFFICIAL-foss-20241011.iso/download",
                android="12L", size_mb=1600,
                notes="无 Google 服务，纯净版，可自行安装 microG",
                tags=["纯净"],
            ),
            RomEntry(
                name="Bliss OS 14.10.3 FOSS (x86_64)",
                url="https://sourceforge.net/projects/blissos-x86/files/Official/BlissOS14/FOSS/Generic/Bliss-v14.10.3-x86_64-OFFICIAL-foss-20241012.iso/download",
                android="11", size_mb=1500,
                notes="Android 11，兼容性折中之选",
                tags=["稳定"],
            ),
        ],
    ),
]


# ---------------------------------------------------------------- 真机固件
ROMCLOUD_BRANDS = [
    ("Xiaomi 小米", "https://roms.lian86.top/brand/xiaomi"),
    ("Redmi 红米", "https://roms.lian86.top/brand/redmi"),
    ("OnePlus 一加", "https://roms.lian86.top/brand/OnePlus"),
    ("OnePlus Global", "https://roms.lian86.top/brand/oneplus-global"),
    ("OPPO", "https://roms.lian86.top/brand/OPPO"),
    ("Realme", "https://roms.lian86.top/brand/Realme"),
    ("Meizu 魅族", "https://roms.lian86.top/brand/Meizu"),
    ("Lenovo 联想", "https://roms.lian86.top/brand/Lenovo"),
    ("vivo", "https://roms.lian86.top/brand/vivo"),
    ("iQOO", "https://roms.lian86.top/brand/iQOO"),
]

FIRMWARE_SOURCES: list[RomSource] = [
    RomSource(
        id="romcloud",
        name="RomCloud（roms.lian86.top）",
        homepage="https://roms.lian86.top/",
        kind="firmware",
        desc=(
            "各品牌官方 ROM 固件归档（线刷包/卡刷包）。"
            "⚠ 这些固件与具体机型的 SoC、设备树、bootloader 签名绑定，"
            "只能在对应型号的真机上刷入，无法在 QEMU 虚拟机中启动。"
        ),
        brand_links=ROMCLOUD_BRANDS,
    ),
]


# ---------------------------------------------------------------- 国内镜像导航
# 高校/云厂商镜像站主要提供开源软件、Linux ISO 和镜像导航；只有明确收录
# Android-x86 的页面才标记为 android，避免把普通 Linux 镜像误标成安卓 ROM。
MIRROR_PORTALS: list[MirrorPortal] = [
    MirrorPortal(
        id="cernet-android-x86",
        name="教育网联合镜像站 · Android-x86",
        url="https://mirrors.cernet.edu.cn/os/Android-x86",
        category="android",
        desc="教育网联合镜像站的 Android-x86 聚合页，会列出 BFSU、TUNA 等成员站的可用文件与跳转。",
    ),
    MirrorPortal(
        id="bfsu-osdn-android-x86",
        name="北外 BFSU · OSDN/Android-x86 目录",
        url="https://mirrors.bfsu.edu.cn/osdn/android-x86/",
        category="android",
        desc="BFSU 对 OSDN Android-x86 历史发布目录的镜像；若目录同步异常，请改用教育网聚合页。",
    ),
    MirrorPortal(
        id="android-x86-download",
        name="Android-x86 官方下载说明",
        url="https://www.android-x86.org/download.html",
        category="android",
        desc="官方版本说明、校验值和 FossHub/OSDN/SourceForge 下载入口。",
    ),
    MirrorPortal(
        id="blissos-download",
        name="Bliss OS 官方归档下载",
        url="https://blissos.org/download.html",
        category="android",
        desc="Bliss OS 当前公开 ISO 已转为归档版本；页面指向官方 SourceForge 文件。",
    ),
    MirrorPortal(
        id="romcloud",
        name="RomCloud 真机固件库",
        url="https://roms.lian86.top/",
        category="firmware",
        desc="国内可访问的多品牌真机固件归档；只能用于对应手机刷机，不能作为 QEMU 虚拟机镜像。",
    ),
    MirrorPortal(
        id="ustc",
        name="中科大 USTC 开源镜像站",
        url="https://mirrors.ustc.edu.cn/",
        category="general",
        desc="国内常用高校开源镜像站，适合下载 Ubuntu、Debian、Fedora 等通用系统与软件源。",
    ),
    MirrorPortal(
        id="netease",
        name="网易开源镜像站",
        url="https://mirrors.163.com/",
        category="general",
        desc="国内常用开源镜像站，提供常见 Linux 发行版和软件仓库镜像。",
    ),
    MirrorPortal(
        id="huaweicloud",
        name="华为云开源镜像站",
        url="https://mirrors.huaweicloud.com/",
        category="general",
        desc="云厂商镜像站，提供常见操作系统、语言包和开发工具镜像。",
    ),
    MirrorPortal(
        id="tencent",
        name="腾讯软件源",
        url="https://mirrors.cloud.tencent.com/",
        category="general",
        desc="腾讯云维护的开源软件与 Linux 镜像站。",
    ),
]


def mirror_portals(category: str | None = None) -> list[MirrorPortal]:
    if category is None:
        return list(MIRROR_PORTALS)
    return [p for p in MIRROR_PORTALS if p.category == category]


def all_sources() -> list[RomSource]:
    return BOOTABLE_SOURCES + FIRMWARE_SOURCES


def find_entry(name: str) -> RomEntry | None:
    for src in BOOTABLE_SOURCES:
        for e in src.entries:
            if e.name == name:
                return e
    return None
