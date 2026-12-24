"""AndVM Windows 社区版增强窗口。"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QProcess
from PySide6.QtWidgets import QMessageBox, QPushButton

from ..core import adb, file_sync, scrcpy
from ..core.netutils import find_free_port, is_tcp_port_free
from ..core.qmp import extract_qmp_port
from ..core.store import VMProfile
from .device_bridge_dialog import DeviceBridgeDialog
from .live_snapshot_dialog import LiveSnapshotDialog
from .main_window import MainWindow
from .share_dialog import AdbWorker, ShareDialog
from .snapshot_dialog import SnapshotDialog


class AndVMMainWindow(MainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.btn_scrcpy = self._insert_toolbar_button("投屏控制", self._on_scrcpy)
        self.btn_bridge = self._insert_toolbar_button("设备桥接", self._on_device_bridge)
        self.btn_live_snapshot = self._insert_toolbar_button("运行快照", self._on_live_snapshots)
        self.btn_snapshot = self._insert_toolbar_button("磁盘快照", self._on_snapshots)
        self.btn_share = self._insert_toolbar_button("共享文件", self._on_share_files)
        self._scrcpy_worker = None

    def _find_layout_containing(self, target, layout):
        if layout is None:
            return None
        if layout.indexOf(target) >= 0:
            return layout
        for index in range(layout.count()):
            found = self._find_layout_containing(target, layout.itemAt(index).layout())
            if found is not None:
                return found
        return None

    def _insert_toolbar_button(self, text, slot):
        button = QPushButton(text)
        root_layout = self.centralWidget().layout()
        layout = self._find_layout_containing(self.btn_apk, root_layout) or root_layout
        index = layout.indexOf(self.btn_apk)
        if index >= 0:
            layout.insertWidget(index, button)
        else:
            layout.addWidget(button)
        button.clicked.connect(slot)
        return button

    def _current_serial(self, vm):
        if adb.find_adb() is None:
            QMessageBox.warning(self, "需要 ADB", "请先使用“安装 APK”下载 platform-tools。")
            return None
        serial = f"127.0.0.1:{vm.adb_host_port}"
        ok, output = adb.connect(port=vm.adb_host_port)
        if not ok:
            QMessageBox.warning(self, "无法连接 ADB", f"{serial}\n{output}")
            return None
        return serial

    def _on_snapshots(self):
        vm = self._current_vm()
        if not vm:
            return QMessageBox.information(self, "提示", "请先选择虚拟机")
        if self.runtimes.is_running(vm.id):
            return QMessageBox.warning(self, "请先关机", "运行中状态请使用“运行快照”。")
        if not vm.data_disk or not Path(vm.data_disk).exists():
            return QMessageBox.information(self, "没有数据盘", "请先创建 qcow2 数据盘。")
        SnapshotDialog(vm, self.backend, self).exec()

    def _qmp_port(self, vm):
        try:
            runtime = self.runtimes.runtime(vm.id)
        except KeyError:
            return 0
        port = getattr(runtime, "qmp_port", 0)
        if not port and getattr(runtime, "process", None) is not None:
            process = runtime.process
            port = extract_qmp_port([process.program(), *process.arguments()]) or 0
        return port

    def _on_live_snapshots(self):
        vm = self._current_vm()
        if not vm:
            return QMessageBox.information(self, "提示", "请先选择虚拟机")
        if not self.runtimes.is_running(vm.id):
            return QMessageBox.information(self, "虚拟机未运行", "请先启动虚拟机。")
        port = self._qmp_port(vm)
        if not port:
            return QMessageBox.warning(self, "不支持", "未找到 QMP 控制通道。")
        LiveSnapshotDialog(vm, port, self).exec()

    def _on_share_files(self):
        vm = self._current_vm()
        if not vm:
            return QMessageBox.information(self, "提示", "请先选择虚拟机")
        if not self.runtimes.is_running(vm.id):
            return QMessageBox.information(self, "虚拟机未运行", "请先启动虚拟机。")
        serial = self._current_serial(vm)
        if serial:
            ShareDialog(serial, file_sync.host_share_dir(vm.id), self).exec()

    def _on_device_bridge(self):
        vm = self._current_vm()
        if not vm:
            return QMessageBox.information(self, "提示", "请先选择虚拟机")
        if not self.runtimes.is_running(vm.id):
            return QMessageBox.information(self, "虚拟机未运行", "请先启动虚拟机。")
        serial = self._current_serial(vm)
        if serial:
            DeviceBridgeDialog(serial, self).exec()

    def _launch_scrcpy(self, executable, serial):
        cmd = scrcpy.build_command(executable, serial)
        if not QProcess.startDetached(cmd[0], cmd[1:]):
            QMessageBox.warning(self, "启动失败", str(executable))

    def _install_scrcpy(self, serial):
        if self._scrcpy_worker and self._scrcpy_worker.isRunning():
            return

        def install():
            info = scrcpy.latest_windows_release()
            return scrcpy.download_and_install(info["url"], info["name"])

        worker = AdbWorker(install, parent=self)
        self._scrcpy_worker = worker
        worker.succeeded.connect(lambda path: self._launch_scrcpy(Path(path), serial))
        worker.failed.connect(lambda msg: QMessageBox.critical(self, "scrcpy 下载失败", msg))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _on_scrcpy(self):
        vm = self._current_vm()
        if not vm:
            return QMessageBox.information(self, "提示", "请先选择虚拟机")
        if not self.runtimes.is_running(vm.id):
            return QMessageBox.information(self, "虚拟机未运行", "请先启动虚拟机。")
        serial = self._current_serial(vm)
        if not serial:
            return
        executable = scrcpy.find_scrcpy()
        if executable:
            self._launch_scrcpy(executable, serial)
        elif QMessageBox.question(self, "下载 scrcpy", "未找到 scrcpy，是否从官方 GitHub Release 自动下载？") == QMessageBox.Yes:
            self._install_scrcpy(serial)

    def _launch(self, vm: VMProfile, prepared_image: str) -> None:
        if self.app_settings.settings.backend == "qemu" and not is_tcp_port_free(vm.adb_host_port):
            new_port = find_free_port(max(5555, vm.adb_host_port + 1), 5999)
            if new_port is None:
                QMessageBox.critical(self, "端口不足", "没有可用 ADB 端口。")
                return
            vm.adb_host_port = new_port
            self.store.update(vm)
            self._refresh_vm_list()
        super()._launch(vm, prepared_image)
