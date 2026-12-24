# AndVM Windows Community Edition

非官方的 Windows 安卓虚拟机管理器，目标是在 PC 上提供接近 AndVM 的虚拟机创建、镜像导入、ADB 调试、磁盘快照和多实例管理体验。

> 本项目不是 `AndVM-Dev/AndVM` 官方移植，也不包含官方 AndVM 的私有引擎、ROM 市场后端或专有代码。
> 当前版本基于 MIT 协议的 [RoutineMiku/winapk](https://github.com/RoutineMiku/winapk) 二次开发，并保留原作者版权与许可声明。

## 当前可用能力

- QEMU 虚拟机启动，支持 WHPX 加速可用时自动使用，否则回退 TCG。
- x86_64 安卓镜像：Android-x86、Bliss OS 等可引导 ISO/raw 镜像。
- 镜像自动处理：`.iso`、`.img`、`.img.xz`、`.img.gz`、`.zip` 和 Android sparse image。
- 创建 qcow2 数据盘，支持多虚拟机和独立 ADB 端口。
- ADB 自动连接、APK 安装、Shell/应用启动封装。
- 用户态 NAT 与 ADB 端口转发。
- 显卡模式切换：自动、标准 VGA、virtio-gpu、virtio-vga-gl。
- 音频、USB 设备透传、临时还原模式。
- VirtualBox / Hyper-V 后端入口与引擎诊断中心。
- qcow2 数据盘离线快照：创建、恢复、删除。
- QMP 运行快照：虚拟机开机时保存/恢复/删除 CPU、内存与可写磁盘状态（实验性）。
- ADB 共享目录：主机与 `/sdcard/Download/AndVMShare` 之间推送、拉取文件。
- ADB 端口冲突时自动选择新端口。
- 镜像下载器、ROM 源目录和 Windows 打包脚本。

## 与手机版 AndVM 的差异

手机版 AndVM 的“宿主内核引擎 / 独立内核引擎”、Android Binder/命名空间/挂载适配、虚拟 SIM/基站/电话服务、传感器/震动/电池映射、悬浮窗和 Recovery 刷入链，均强依赖 Android 宿主系统、ARM64 内核和专有适配代码，不能直接在 Windows 上运行。

因此本项目采用桌面虚拟化路线：

| AndVM 能力 | Windows 社区版方案 | 状态 |
|---|---|---|
| 多虚拟机列表与配置 | PySide6 桌面界面 | 已提供基础版本 |
| Android-x86 / Bliss OS | QEMU + WHPX/TCG | 推荐路径 |
| ARM64 GSI | QEMU aarch64 模拟或 Windows on ARM | 实验性，速度/引导不保证 |
| ADB 安装应用 | NAT 端口转发 + platform-tools | 已提供 |
| 数据快照 | qcow2 离线磁盘快照 | 已提供 |
| 运行中内存快照/暂停恢复 | QMP `savevm/loadvm` + qcow2 可写盘 | 实验性已提供 |
| 共享文件夹 | ADB 推送/拉取到 Download 目录 | 已提供基础版 |
| 实时共享目录/剪贴板 | virtiofs / QEMU Guest Agent / 客户机助手 | 待实现 |
| 摄像头/麦克风/定位 | Windows 设备 API + 虚拟设备转发 | 待实现 |
| GPS 卫星、传感器、震动、电池 | 虚拟设备模拟 | 待实现 |
| 虚拟 SIM/基站/电话/Wi-Fi/蓝牙 | 客户机虚拟硬件或 USB 透传 | 部分只能透传 |
| Magisk/KernelSU/OTA | 客户机 Recovery/root 引导链 | 需按具体镜像适配 |
| ROM 市场 | 可引导镜像源 + 自定义下载 | 基础版本 |
| 手机悬浮窗 | Windows 子窗口/画中画 | 待实现 |

## 运行环境

- Windows 10/11 x64。
- [QEMU for Windows](https://www.qemu.org/download/#windows)；建议安装到默认目录，或将 `qemu-system-x86_64.exe`、`qemu-img.exe` 放入：

```text
%LOCALAPPDATA%\winapk\qemu\
```

- 可选：启用“Windows 虚拟机监控程序平台”和“虚拟机平台”。管理员 PowerShell：

```powershell
Enable-WindowsOptionalFeature -Online -FeatureName HypervisorPlatform -All
Enable-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform -All
bcdedit /set hypervisorlaunchtype auto
```

启用后需要重启。未启用时 QEMU 可能降级为 TCG，性能会明显下降。

## 从源码运行

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

首次安装 APK 时，程序可自动下载 Google 官方 platform-tools。

## 数据目录

虚拟机配置、下载镜像、数据盘、ADB 和日志默认保存在：

```text
%LOCALAPPDATA%\winapk\
```

保留 `winapk` 目录名是为了兼容早期版本配置；后续版本会迁移到 `andvm-windows`。

## 快照与共享文件说明

“磁盘快照”是 **关机状态下的 qcow2 数据盘内部快照**，适合保存应用、账号数据和文件状态。恢复前请确认虚拟机已完全关机。

“运行快照”通过 QEMU QMP 的 `savevm/loadvm/delvm` 保存运行现场。QEMU 要求至少有一块可写 qcow2 磁盘；当前只读 ISO/raw 系统盘不会保存系统层改动，因此它更适合保存 `/data` 数据盘和当前运行状态，不能保证所有 Android-x86/Bliss OS 镜像都能成功恢复。若启用了“临时还原模式”（`-snapshot`），QEMU 可能拒绝持久化运行快照。

“共享文件”当前使用 ADB 文件传输，而不是 virtiofs 实时挂载：主机文件会推送到虚拟机的 `/sdcard/Download/AndVMShare`，也可以把该目录拉回主机。它不依赖特殊内核驱动，但大文件传输速度和体验不如 virtiofs/SMB。实时双向剪贴板、目录挂载和自动同步仍需要客户机内助手应用或 virtio 驱动支持。

## 测试

```bash
python -m compileall -q winapk run.py
python -m unittest discover -s tests -v
```

当前自动化测试覆盖 QEMU 命令构造、QMP 端口与快照文本解析、ADB 共享目录命令和快照名称校验；WHPX、VirtualBox、Hyper-V 和真实 Android 客户机引导需要 Windows 实机验证。

## 打包

```powershell
.\build.bat
```

产物位于 `dist\WinApk.exe`（后续会统一改名为 AndVM-Windows）。

## 许可证

本项目基于 MIT 协议发布。上游 `winapk` 的版权和许可证见 [LICENSE](LICENSE)。
AndVM 名称、Logo、ROM 和官方服务的相关权利归原权利人所有；本仓库不声称获得官方授权。
