"""AndVM Windows 社区版增强窗口。

通过子类扩展上游 WinApk 主窗口，避免大范围改写上游 UI，便于后续同步修复。
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QMessageBox, QPushButton

from ..core.netutils import find_free_port, is_tcp_port_free
from ..core.store import VMProfile
from .main_window import MainWindow
from .snapshot_dialog import SnapshotDialog


class AndVMMainWindow(MainWindow):
    """增加磁盘快照入口和多实例 ADB 端口自动避让。"""

    def __init__(self) -> None:
        super().__init__()
        self.btn_snapshot = QPushButton("磁盘快照")
        layout = self.btn_apk.parentWidget().layout()
        insert_index = layout.indexOf(self.btn_apk)
        if insert_index >= 0:
            layout.insertWidget(insert_index, self.btn_snapshot)
        else:
            layout.addWidget(self.btn_snapshot)
        self.btn_snapshot.clicked.connect(self._on_snapshots)

    def _on_snapshots(self) -> None:
        vm = self._current_vm()
        if vm is None:
            QMessageBox.information(self, "提示", "请先选择一台虚拟机")
            return
        if self.runtimes.is_running(vm.id):
            QMessageBox.warning(self, "请先关机", "磁盘快照只能在虚拟机完全停止后操作。")
            return
        if not vm.data_disk or not Path(vm.data_disk).exists():
            QMessageBox.information(
                self,
                "没有数据盘",
                "这台虚拟机还没有 qcow2 数据盘；请先在新建向导中创建数据盘。",
            )
            return
        SnapshotDialog(vm, self.backend, self).exec()

    def _launch(self, vm: VMProfile, prepared_image: str) -> None:
        if self.app_settings.settings.backend == "qemu" and not is_tcp_port_free(vm.adb_host_port):
            new_port = find_free_port(max(5555, vm.adb_host_port + 1), 5999)
            if new_port is None:
                QMessageBox.critical(
                    self,
                    "没有可用 ADB 端口",
                    "5555-5999 范围内没有可用端口，请关闭部分虚拟机后重试。",
                )
                return
            self.log_view.appendPlainText(
                f"[andvm] ADB 端口 {vm.adb_host_port} 被占用，已自动改为 {new_port}"
            )
            vm.adb_host_port = new_port
            self.store.update(vm)
            self._refresh_vm_list()

        super()._launch(vm, prepared_image)
