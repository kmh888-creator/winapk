# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 打包配置：winapk.spec
# 用法: pyinstaller winapk.spec

a = Analysis(
    ["run.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("tools/enable-whpx.cmd", "tools"),
        ("tools/enable-hyperv.cmd", "tools"),
    ],
    hiddenimports=[
        "winapk.core.qemu",
        "winapk.core.qmp",
        "winapk.core.snapshots",
        "winapk.core.netutils",
        "winapk.core.file_sync",
        "winapk.core.scrcpy",
        "winapk.core.device_bridge",
        "winapk.core.helper_app",
        "winapk.core.hardware",
        "winapk.core.store",
        "winapk.core.machine",
        "winapk.core.images",
        "winapk.core.whpx",
        "winapk.core.whpx.vmm",
        "winapk.core.whpx.platform",
        "winapk.core.whpx.devices",
        "winapk.core.whpx.linuxboot",
        "winapk.core.whpx.cpuid",
        "winapk.core.whpx.selftest",
        "winapk.core.whpx.run",
        "winapk.core.backends",
        "winapk.core.backends.base",
        "winapk.core.backends.vbox",
        "winapk.core.backends.hyperv",
        "winapk.ui.andvm_window",
        "winapk.ui.snapshot_dialog",
        "winapk.ui.live_snapshot_dialog",
        "winapk.ui.share_dialog",
        "winapk.ui.device_bridge_dialog",
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="NEXUE-VM",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=None,
)
