"""运行中虚拟机的 QMP 内部快照对话框。"""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QInputDialog, QLabel, QListWidget,
    QMessageBox, QPushButton, QVBoxLayout,
)

from ..core.qmp import QmpClient
from ..core.store import VMProfile


class QmpWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, qmp_port: int, method: str, *args, parent=None) -> None:
        super().__init__(parent)
        self.qmp_port = qmp_port
        self.method = method
        self.args = args

    def run(self) -> None:
        try:
            with QmpClient(self.qmp_port) as client:
                result = getattr(client, self.method)(*self.args)
            self.succeeded.emit(result)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


class LiveSnapshotDialog(QDialog):
    """通过 QMP savevm/loadvm/delvm 管理运行中快照。"""

    def __init__(self, vm: VMProfile, qmp_port: int, parent=None) -> None:
        super().__init__(parent)
        self.vm = vm
        self.qmp_port = qmp_port
        self._worker: QmpWorker | None = None
        self.setWindowTitle(f"运行快照 - {vm.name}")
        self.setMinimumSize(580, 430)

        layout = QVBoxLayout(self)
        warning = (
            "<b>运行中整机快照</b><br>"
            "通过 QEMU QMP 保存 CPU、内存和可写 qcow2 磁盘状态。"
            "当前系统 ISO 为只读介质，快照主要包含数据盘与运行状态；"
            "若系统改动位于只读系统层，请先使用可写 qcow2 系统盘或覆盖层。"
        )
        if vm.snapshot:
            warning += "<br><b>注意：</b>当前启用了“临时还原模式(-snapshot)”，QEMU 可能拒绝持久化内部快照。"
        layout.addWidget(QLabel(warning))

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget, 1)

        row = QHBoxLayout()
        self.btn_refresh = QPushButton("刷新列表")
        self.btn_create = QPushButton("保存当前状态")
        self.btn_restore = QPushButton("恢复选中")
        self.btn_delete = QPushButton("删除选中")
        for button in (self.btn_refresh, self.btn_create, self.btn_restore, self.btn_delete):
            row.addWidget(button)
        row.addStretch(1)
        layout.addLayout(row)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.btn_refresh.clicked.connect(self.refresh)
        self.btn_create.clicked.connect(self.create_snapshot)
        self.btn_restore.clicked.connect(self.restore_snapshot)
        self.btn_delete.clicked.connect(self.delete_snapshot)
        self.refresh()

    def _selected_tag(self) -> str | None:
        item = self.list_widget.currentItem()
        if item is None:
            return None
        tag = item.text().strip()
        return tag if tag and not tag.startswith("（") else None

    def _set_busy(self, busy: bool, text: str = "") -> None:
        for button in (self.btn_refresh, self.btn_create, self.btn_restore, self.btn_delete):
            button.setEnabled(not busy)
        self.status_label.setText(text)

    def _run(self, method: str, *args, on_success=None,
             busy_text: str = "正在通过 QMP 执行操作…", reload_after: bool = True) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        self._set_busy(True, busy_text)
        worker = QmpWorker(self.qmp_port, method, *args, parent=self)
        self._worker = worker

        def ok(result) -> None:
            self._set_busy(False, "")
            if on_success is not None:
                on_success(result)
            if reload_after:
                self.refresh()

        def fail(message: str) -> None:
            self._set_busy(False, "")
            QMessageBox.critical(self, "QMP 操作失败", message)

        worker.succeeded.connect(ok)
        worker.failed.connect(fail)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def refresh(self) -> None:
        self.list_widget.clear()
        self.list_widget.addItem("正在读取…")
        self._run("list_snapshots", busy_text="正在读取 QEMU 快照列表…",
                 on_success=self._show_tags, reload_after=False)

    def _show_tags(self, result) -> None:
        tags = list(result or [])
        self.list_widget.clear()
        if tags:
            self.list_widget.addItems(tags)
        else:
            self.list_widget.addItem("（暂无运行快照）")

    def create_snapshot(self) -> None:
        name, accepted = QInputDialog.getText(
            self, "保存运行快照", "快照名称（例如 game-login、dev-env）：")
        if not accepted:
            return
        self._run("save_snapshot", name.strip(),
                 busy_text="正在保存内存和磁盘状态，虚拟机可能短暂卡顿…")

    def restore_snapshot(self) -> None:
        tag = self._selected_tag()
        if not tag:
            QMessageBox.information(self, "提示", "请先选择一个快照")
            return
        if QMessageBox.question(
            self, "恢复运行快照",
            f"确定恢复到「{tag}」吗？当前运行状态会被快照替换。") != QMessageBox.Yes:
            return
        self._run("load_snapshot", tag, busy_text="正在恢复快照…")

    def delete_snapshot(self) -> None:
        tag = self._selected_tag()
        if not tag:
            QMessageBox.information(self, "提示", "请先选择一个快照")
            return
        if QMessageBox.question(self, "删除运行快照", f"确定删除「{tag}」吗？") != QMessageBox.Yes:
            return
        self._run("delete_snapshot", tag, busy_text="正在删除快照…")
