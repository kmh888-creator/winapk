"""关机状态下的 qcow2 数据盘快照管理对话框。"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QInputDialog, QLabel, QListWidget,
    QMessageBox, QPushButton, QVBoxLayout,
)

from ..core import snapshots
from ..core.qemu import QemuBackend
from ..core.store import VMProfile


class SnapshotDialog(QDialog):
    def __init__(self, vm: VMProfile, backend: QemuBackend, parent=None) -> None:
        super().__init__(parent)
        self.vm = vm
        self.backend = backend
        self.setWindowTitle(f"数据盘快照 - {vm.name}")
        self.setMinimumSize(560, 420)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            "<b>离线磁盘快照</b><br>"
            "仅保存 qcow2 数据盘中的应用与文件状态，不能保存正在运行的系统内存和当前页面。"
            "操作前请先完全关闭虚拟机。"
        ))

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget, 1)

        row = QHBoxLayout()
        self.btn_refresh = QPushButton("刷新")
        self.btn_create = QPushButton("新建快照")
        self.btn_restore = QPushButton("恢复选中")
        self.btn_delete = QPushButton("删除选中")
        for btn in (self.btn_refresh, self.btn_create, self.btn_restore, self.btn_delete):
            row.addWidget(btn)
        row.addStretch(1)
        layout.addLayout(row)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

        self.btn_refresh.clicked.connect(self.refresh)
        self.btn_create.clicked.connect(self.create_snapshot)
        self.btn_restore.clicked.connect(self.restore_snapshot)
        self.btn_delete.clicked.connect(self.delete_snapshot)

        self.refresh()

    def _selected_tag(self) -> str | None:
        item = self.list_widget.currentItem()
        return item.text() if item else None

    def refresh(self) -> None:
        self.list_widget.clear()
        try:
            tags = snapshots.list_snapshot_tags(self.backend.qemu_img, self.vm.data_disk)
            self.list_widget.addItems(tags)
            if not tags:
                self.list_widget.addItem("（暂无快照）")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "读取快照失败", str(exc))

    def create_snapshot(self) -> None:
        name, ok = QInputDialog.getText(self, "新建快照", "快照名称（如 clean-root）：")
        if not ok:
            return
        try:
            snapshots.create_snapshot(self.backend.qemu_img, self.vm.data_disk, name)
            self.refresh()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "创建失败", str(exc))

    def restore_snapshot(self) -> None:
        tag = self._selected_tag()
        if not tag or tag.startswith("（"):
            return
        if QMessageBox.question(
            self, "恢复快照",
            f"确定将数据盘恢复到快照「{tag}」吗？当前未快照的数据会丢失。",
        ) != QMessageBox.Yes:
            return
        try:
            snapshots.restore_snapshot(self.backend.qemu_img, self.vm.data_disk, tag)
            QMessageBox.information(self, "完成", f"已恢复到快照「{tag}」。")
            self.refresh()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "恢复失败", str(exc))

    def delete_snapshot(self) -> None:
        tag = self._selected_tag()
        if not tag or tag.startswith("（"):
            return
        if QMessageBox.question(self, "删除快照", f"确定删除快照「{tag}」吗？") != QMessageBox.Yes:
            return
        try:
            snapshots.delete_snapshot(self.backend.qemu_img, self.vm.data_disk, tag)
            self.refresh()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "删除失败", str(exc))
