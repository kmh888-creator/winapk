"""AndVM Windows 社区版增强窗口。

通过子类扩展上游 WinApk 主窗口，避免大范围改写上游 UI，便于后续同步修复。
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QProcess
from PySide6.QtWidgets import QMessageBox, QPushButton

from ..core import adb, file_sync, hardware, scrcpy
from ..core.netutils import find_free_port, is_tcp_port_free
from ..core.qmp import extract_qmp_port
from ..core.store import VMProfile
from .device_bridge_dialog import DeviceBridgeDialog
from .live_snapshot_dialog import LiveSnapshotDialog
from .main_window import MainWindow
from .share_dialog import AdbWorker, ShareDialog
from .snapshot_dialog import SnapshotDialog


class AndVMMainWindow(MainWindow):
    """增加快照、文件互传、性能画像和多实例 ADB 端口避让。"""

    def __init__(self) -> None:
        super().__init__()
        self.btn_scrcpy = self._insert_toolbar_button("投屏控制", self._on_scrcpy)
        self.btn_bridge = self._insert_toolbar_button("设备桥接", self._on_device_bridge)
        self.btn_optimize = self._insert_toolbar_button("性能优化", self._on_optimize)
        self.btn_live_snapshot = self._insert_toolbar_button("运行快照", self._on_live_snapshots)
        self.btn_snapshot = self._insert_toolbar_button("磁盘快照", self._on_snapshots)
        self.btn_share = self._insert_toolbar_button("共享文件", self._on_share_files)
        self._scrcpy_worker = None
        self._optimizer_worker = None

    def _find_layout_containing(self, target, layout):
        if layout is None:
            return None
        if layout.indexOf(target) >= 0:
            return layout
        for index in range(layout.count()):
            child_layout = layout.itemAt(index).layout()
            found = self._find_layout_containing(target, child_layout)
            if found is not None:
                return found
        return None

    def _insert_toolbar_button(self, text: str, slot) -> QPushButton:
        button = QPushButton(text)
        root_layout = self.centralWidget().layout()
        layout = self._find_layout_containing(self.btn_apk, root_layout)
        if layout is None:
            layout = root_layout
        insert_index = layout.indexOf(self.btn_apk)
        if insert_index >= 0:
            layout.insertWidget(insert_index, button)
        else:
            layout.addWidget(button)
        button.clicked.connect(slot)
        return button

    def _on_snapshots(self) -> None:
        vm = self._current_vm()
        if vm is None:
            QMessageBox.information(self, "提示", "请先选择一台虚拟机")
            return
        if self.runtimes.is_running(vm.id):
            QMessageBox.warning(self, "请先关机", "离线磁盘快照只能在虚拟机完全停止后操作；运行中状态请使用“运行快照”。")
            return
        if not vm.data_disk or not Path(vm.data_disk).exists():
            QMessageBox.information(self, "没有数据盘", "这台虚拟机还没有 qcow2 数据盘；请先在新建向导中创建数据盘。")
            return
        SnapshotDialog(vm, self.backend, self).exec()

    def _on_live_snapshots(self) -> None:
        vm = self._current_vm()
        if vm is None:
            QMessageBox.information(self, "提示", "请先选择一台虚拟机")
            return
        if not self.runtimes.is_running(vm.id):
            QMessageBox.information(self, "虚拟机未运行", "运行快照需要先启动虚拟机，并等待 QEMU QMP 控制通道就绪。")
            return
        try:
            runtime = self.runtimes.runtime(vm.id)
        except KeyError:
            runtime = None
        qmp_port = getattr(runtime, "qmp_port", 0)
        if not qmp_port and getattr(runtime, "process", None) is not None:
            process = runtime.process
            argv = [process.program(), *process.arguments()]
            qmp_port = extract_qmp_port(argv) or 0
        if not qmp_port:
            QMessageBox.warning(self, "不支持", "当前后端没有 QMP 控制通道；运行快照仅支持内置 QEMU 后端。")
            return
        LiveSnapshotDialog(vm, qmp_port, self).exec()

    def _ensure_adb_serial(self, vm: VMProfile) -> str | None:
        if adb.find_adb() is None:
            QMessageBox.warning(self, "需要 ADB", "未找到 platform-tools。请先使用“安装 APK”按钮触发自动下载，或手动安装 Android platform-tools。")
            return None
        serial = f"127.0.0.1:{vm.adb_host_port}"
        ok, output = adb.connect(port=vm.adb_host_port)
        if not ok:
            QMessageBox.warning(self, "无法连接 ADB", f"连接 {serial} 失败：\n{output}\n\n请确认虚拟机已开机，且客户机内 ADB 已启用。")
            return None
        return serial

    def _on_share_files(self) -> None:
        vm = self._current_vm()
        if vm is None:
            QMessageBox.information(self, "提示", "请先选择一台虚拟机")
            return
        if not self.runtimes.is_running(vm.id):
            QMessageBox.information(self, "虚拟机未运行", "请先启动虚拟机，再通过 ADB 传输共享文件。")
            return
        serial = self._ensure_adb_serial(vm)
        if serial is None:
            return
        ShareDialog(serial, file_sync.host_share_dir(vm.id), self).exec()

    def _on_device_bridge(self) -> None:
        vm = self._current_vm()
        if vm is None:
            QMessageBox.information(self, "提示", "请先选择一台虚拟机")
            return
        if not self.runtimes.is_running(vm.id):
            QMessageBox.information(self, "虚拟机未运行", "请先启动虚拟机，再使用 ADB 桥接工具。")
            return
        serial = self._ensure_adb_serial(vm)
        if serial is not None:
            DeviceBridgeDialog(serial, self).exec()

    def _launch_scrcpy(self, executable: Path, serial: str) -> None:
        cmd = scrcpy.build_command(executable, serial)
        if not QProcess.startDetached(cmd[0], cmd[1:]):
            QMessageBox.warning(self, "启动失败", f"无法启动 scrcpy：{executable}")

    def _install_and_launch_scrcpy(self, serial: str) -> None:
        if self._scrcpy_worker is not None and self._scrcpy_worker.isRunning():
            return
        self.log_view.appendPlainText("[andvm] 正在获取官方 scrcpy Windows 版本…")

        def install():
            info = scrcpy.latest_windows_release()
            return scrcpy.download_and_install(info["url"], info["name"])

        worker = AdbWorker(install, parent=self)
        self._scrcpy_worker = worker

        def ok(result) -> None:
            self.log_view.appendPlainText(f"[andvm] scrcpy 已安装：{result}")
            self._launch_scrcpy(Path(result), serial)

        def fail(message: str) -> None:
            self.log_view.appendPlainText(f"[andvm] scrcpy 下载失败：{message}")
            QMessageBox.critical(self, "scrcpy 下载失败", f"{message}\n\n也可以从官方 Release 手动下载并解压到程序数据目录。")

        worker.succeeded.connect(ok)
        worker.failed.connect(fail)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _on_scrcpy(self) -> None:
        vm = self._current_vm()
        if vm is None:
            QMessageBox.information(self, "提示", "请先选择一台虚拟机")
            return
        if not self.runtimes.is_running(vm.id):
            QMessageBox.information(self, "虚拟机未运行", "请先启动虚拟机，再打开投屏控制。")
            return
        serial = self._ensure_adb_serial(vm)
        if serial is None:
            return
        executable = scrcpy.find_scrcpy()
        if executable is not None:
            self._launch_scrcpy(executable, serial)
            return
        if QMessageBox.question(self, "下载 scrcpy", "未找到 scrcpy。是否自动从官方 GitHub Release 下载 Windows 版本？") == QMessageBox.Yes:
            self._install_and_launch_scrcpy(serial)

    def _on_optimize(self) -> None:
        vm = self._current_vm()
        if vm is None:
            QMessageBox.information(self, "提示", "请先选择一台虚拟机")
            return
        if self._optimizer_worker is not None and self._optimizer_worker.isRunning():
            return

        worker = AdbWorker(hardware.recommend_profile, parent=self)
        self._optimizer_worker = worker

        def show(profile) -> None:
            host = profile["host"]
            text = (
                f"CPU：{host['cpu_name']}\n"
                f"逻辑线程：{host['logical_cores']}；内存：{host['ram_mb']} MB\n"
                f"GPU：{', '.join(host['gpu_names']) or '未识别'}\n\n"
                f"建议 vCPU：{profile['cpu_cores']}\n"
                f"建议内存：{profile['ram_mb']} MB\n"
                f"显卡模式：{profile['gpu_mode']}（仅作为排查黑屏时的回退建议）\n\n"
                + "\n".join(f"• {note}" for note in profile["notes"])
            )
            if self.runtimes.is_running(vm.id):
                QMessageBox.information(self, "性能画像（虚拟机运行中）", text + "\n\n请关机后再应用 vCPU/内存调整。")
                return
            if QMessageBox.question(self, "应用性能配置", text + "\n\n是否把建议的 vCPU 和内存应用到当前虚拟机？") == QMessageBox.Yes:
                vm.cpu_cores = profile["cpu_cores"]
                vm.ram_mb = profile["ram_mb"]
                self.store.update(vm)
                self._refresh_vm_list()
                self.log_view.appendPlainText(f"[andvm] 已应用性能配置：{vm.cpu_cores} vCPU / {vm.ram_mb} MB")

        def fail(message: str) -> None:
            QMessageBox.warning(self, "硬件检测失败", message)

        worker.succeeded.connect(show)
        worker.failed.connect(fail)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _launch(self, vm: VMProfile, prepared_image: str) -> None:
        if self.app_settings.settings.backend == "qemu" and not is_tcp_port_free(vm.adb_host_port):
            new_port = find_free_port(max(5555, vm.adb_host_port + 1), 5999)
            if new_port is None:
                QMessageBox.critical(self, "端口不足", "5555-5999 范围内没有可用端口，请关闭部分虚拟机后重试。")
                return
            self.log_view.appendPlainText(f"[andvm] ADB 端口 {vm.adb_host_port} 被占用，已自动改为 {new_port}")
            vm.adb_host_port = new_port
            self.store.update(vm)
            self._refresh_vm_list()
        super()._launch(vm, prepared_image)
