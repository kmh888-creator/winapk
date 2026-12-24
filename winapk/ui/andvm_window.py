"""AndVM Windows 社区版增强窗口。

通过子类扩展上游 WinApk 主窗口，避免大范围改写上游 UI，便于后续同步修复。
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QMessageBox, QPushButton

from ..core import adb, file_sync
from ..core.netutils import find_free_port, is_tcp_port_free
from ..core.qmp import extract_qmp_port
from ..core.store import VMProfile
from .live_snapshot_dialog import LiveSnapshotDialog
from .main_window import MainWindow
from .share_dialog import ShareDialog
from .snapshot_dialog import SnapshotDialog


class AndVMMainWindow(MainWindow):
    """增加快照、文件互传和多实例 ADB 端口避让。"""

    def __init__(self) -> None:
        super().__init__()
        self.btn_live_snapshot = self._insert_toolbar_button("运行快照", self._on_live_snapshots)
        self.btn_snapshot = self._insert_toolbar_button("磁盘快照", self._on_snapshots)
        self.btn_share = self._insert_toolbar_button("共享文件", self._on_share_files)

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
            QMessageBox.warning(self, "请先关机", "离线磁盘快照只能在虚拟机关机后操作；运行中状态请使用“运行快照”。")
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
            QMessageBox.warning(self, "需要 ADB", "未找到 platform-tools。请先使用“安装 APK”按钮触发自动下载。")
            return None
        serial = f"127.0.0.1:{vm.adb_host_port}"
        ok, output = adb.connect(port=vm.adb_host_port)
        if not ok:
            QMessageBox.warning(
                self,
                "无法连接 ADB",
                f"连接 {serial} 失败：\n{output}\n\n请确认虚拟机已开机，且客户机内 ADB 已启用。",
            )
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
        host_dir = file_sync.host_share_dir(vm.id)
        ShareDialog(serial, host_dir, self).exec()

    def _launch(self, vm: VMProfile, prepared_image: str) -> None:
        if self.app_settings.settings.backend == "qemu" and not is_tcp_port_free(vm.adb_host_port):
            new_port = find_free_port(max(5555, vm.adb_host_port + 1), 5999)
            if new_port is None:
                QMessageBox.critical(self, "没有可用 ADB 端口", "5555-5999 范围内没有可用端口，请关闭部分虚拟机后重试。")
                return
            self.log_view.appendPlainText(
                f"[andvm] ADB 端口 {vm.adb_host_port} 被占用，已自动改为 {new_port}"
            )
            vm.adb_host_port = new_port
            self.store.update(vm)
            self._refresh_vm_list()

        super()._launch(vm, prepared_image)
