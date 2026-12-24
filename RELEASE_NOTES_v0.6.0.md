# AndVM Windows Community v0.6.0

## 新增

- 接入官方 scrcpy：自动探测或下载 Windows 版，提供投屏控制、双向剪贴板、文件拖拽和 APK 拖装入口。
- 新增设备桥接工具箱：
  - 全局 HTTP 代理设置与清除；
  - `adb forward/reverse` 端口映射；
  - 文本输入；
  - 模拟电量、充电状态并恢复真实电池；
  - 预留 AndVM Helper 剪贴板和模拟位置广播协议。
- 新增 Windows Release 工作流，自动运行测试、PyInstaller 打包并上传 exe/zip。

## 仍需系统权限或镜像适配的能力

实时 virtiofs 共享目录、完整 GPS/传感器/HAL 注入、虚拟 SIM/电话、摄像头/蓝牙硬件映射、Magisk/KernelSU 引导链和 ARM64 GSI 兼容，不能仅靠主机端 ADB 或普通 QEMU 参数完整实现；README 已标明所需客户机 Helper、驱动、硬件透传或镜像适配条件。

## 校验

- 11 个离线单元测试全部通过。
- PySide6 offscreen 主窗口冒烟通过。
- Windows 安装包由 GitHub Actions 的 windows-latest Runner 构建。
