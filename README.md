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
- scrcpy 投屏控制入口：自动探测/下载官方 scrcpy，支持键鼠控制、双向剪贴板、文件拖拽和 APK 拖装。
- 设备桥接：全局 HTTP 代理、`adb forward/reverse`、文本输入、模拟电量和 Helper 广播协议。
- AndVM Helper Tools APK：剪贴板、Unicode IME 文本提交、模拟位置和客户机 CPU/GPU 画像。
- 性能优化向导：识别 Intel/AMD/Apple Silicon 与 NVIDIA/AMD/Intel/软件渲染 GPU，给出保守 vCPU/内存建议。
- ADB 端口冲突时自动选择新端口。
- 镜像下载器、ROM 源目录、国内镜像站导航、Windows 本地打包脚本和 GitHub Actions Release 打包。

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
| 共享文件夹 | ADB 推送/拉取到 Download 目录；scrcpy 拖拽推送 | 已提供基础版 |
| 剪贴板/投屏/APK 拖装 | 外部开源 scrcpy + ADB | 已提供入口 |
| 代理/端口映射/文本/电量 | ADB settings、forward/reverse、input、dumpsys | 已提供基础版 |
| 实时共享目录 | virtiofs / SMB / QEMU Guest Agent | 待客户机驱动验证 |
| 定位/GPS | AndVM Helper Test Provider 广播 | Helper APK 已提供单次注入 |
| Unicode 文本/剪贴板 | Helper APK + 可选 IME | 已提供基础版 |
| 传感器/震动 | 客户机系统权限/HAL/root 模块 | Helper 不能无签名伪造 |
| 摄像头/麦克风 | QEMU 音频、USB 摄像头/蓝牙透传 | 部分可用，虚拟摄像头待实现 |
| 虚拟 SIM/基站/电话 | Android 电话框架/HAL/基带模拟 | Windows 主机端无法等价实现 |
| Wi-Fi/蓝牙 | 用户态 NAT、USB 网卡/蓝牙透传 | 部分可用 |
| Magisk/KernelSU/OTA | 客户机 Recovery/root 引导链 | 需按具体镜像适配 |
| ROM 市场 | 可引导镜像源 + 国内镜像导航 + 自定义下载 | 基础版本 |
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

## AndVM Helper Tools

`helper-android/` 是可选的客户机辅助 APK，Release 资产名为 `AndVM-Helper.apk`。它提供：

- ADB 广播写剪贴板；
- 可选 AndVM Unicode IME，用于提交中文等 `input text` 不稳定的文本；
- GPS/网络位置 Test Provider 注入；
- 客户机 ABI、内存、屏幕和 GPU 渲染器识别；
- 仅接受 shell/root/system UID 的广播入口。

安装和命令见 [`helper-android/README.md`](helper-android/README.md)。模拟位置需要先在开发者选项中把“模拟位置信息应用”设为 AndVM Helper Tools。

Helper 不是系统签名服务，不能直接伪造传感器、虚拟 SIM/电话、摄像头 HAL，也不能在无 root/内核模块时修改 CPU/GPU 功耗策略。

## 性能优化向导

主窗口“性能优化”会在 Windows 上读取 CPU 型号、逻辑线程、内存和显卡名称，并按保守上限推荐 vCPU/内存：

- 4 线程/8GB 级机器默认 2 vCPU、3GB；
- 8 线程/16GB 级默认 4 vCPU、6GB；
- 16 线程/32GB 级默认 6 vCPU、8GB；
- 更高配置最多 8 vCPU、12GB。

显卡模式保持 `auto`。只有 Android-x86/Bliss OS 镜像和 QEMU 构建都支持 VirGL 时才建议尝试 `virtio-gl`，花屏或黑屏时回退。该向导不提供超频、功耗墙破解或无验证的“满血参数”。

## ROM 市场与国内镜像

“镜像市场”包含：

- **可启动镜像**：内置 Android-x86、Bliss OS 官方 SourceForge 条目；
- **国内镜像/下载加速**：教育网联合镜像站 Android-x86 聚合页、BFSU OSDN 目录、Android-x86/Bliss 官方入口，以及中科大、网易、华为云、腾讯软件源等通用镜像导航；
- **真机固件**：RomCloud 品牌固件网页入口，仅用于对应真机刷机；
- **自定义链接**：粘贴 `.iso`、`.img`、`.img.xz`、`.img.gz` 或 `.zip` 直链下载。

高校/云厂商镜像站的目录结构和同步状态可能变化，因此当前版本只收录经过访问检查的门户页，不伪造不存在的固定直链。浏览器中拿到具体镜像 URL 后，可复制到“自定义链接”继续使用内置下载器。真机固件与 x86 虚拟机镜像严格分开展示，避免误刷或误导入。

## 测试

```bash
python -m compileall -q winapk run.py
python -m unittest discover -s tests -v
```

当前自动化测试覆盖 QEMU 命令构造、QMP 端口与快照文本解析、ADB 共享目录、代理/电量/端口映射/Helper 协议、ROM 镜像导航和 scrcpy 命令构造；WHPX、VirtualBox、Hyper-V、scrcpy 下载和真实 Android 客户机引导需要 Windows 实机验证。

## 打包

本地打包：

```powershell
.\build.bat
```

产物位于 `dist\AndVM-Windows.exe`。

推送 `v*` 标签或在 GitHub Actions 手动运行 **Build Windows and Helper Release** 后，Windows Runner 会执行测试、PyInstaller 单文件打包、生成 zip，Ubuntu Runner 会构建 Helper APK，并统一上传到 GitHub Release：

- `AndVM-Windows.exe`
- `AndVM-Windows-x64.zip`
- `AndVM-Helper.apk`

PyInstaller 产物未做代码签名，Windows SmartScreen 首次运行可能提示未知发布者。

## 许可证

本项目基于 MIT 协议发布。上游 `winapk` 的版权和许可证见 [LICENSE](LICENSE)。
AndVM 名称、Logo、ROM 和官方服务的相关权利归原权利人所有；本仓库不声称获得官方授权。
