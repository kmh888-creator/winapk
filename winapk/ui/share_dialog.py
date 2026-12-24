"""ADB 共享文件传输对话框。"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThread, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLabel, QListWidget,
    QMessageBox, QPlainTextEdit, QPushButton, QVBoxLayout,
)

from ..core import file_sync


class AdbWorker(QThread):
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, function, *args, parent=None) -> None:
        super().__init__(parent)
        self.function = function
        self.args = args

    def run(self) -> None:
        try:
            self.succeeded.emit(self.function(*self.args))
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


class ShareDialog(QDialog):
    """在主机目录与 /sdcard/Download/AndVMShare 之间传输文件。"""

    def __init__(self, serial: str, host_dir: Path, parent=None) -> None:
        super().__init__(parent)
        self.serial = serial
        self.host_dir = Path(host_dir)
        self.host_dir.mkdir(parents=True, exist_ok=True)
        self._worker: AdbWorker | None = None

        self.setWindowTitle("共享文件 - ADB 传输")
        self.setMinimumSize(640, 500)
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel(
            "<b>共享目录（ADB 传输模式）</b><br>"
            f"主机目录：<code>{self.host_dir}</code><br>"
            f"虚拟机目录：<code>{file_sync.GUEST_SHARE_DIR}</code><br>"
            "这是一键推送/拉取，不是实时挂载；传输完成后可在 Download/AndVMShare 中查看。"
        ))

        self.guest_list = QListWidget()
        layout.addWidget(QLabel("虚拟机共享目录内容："))
        layout.addWidget(self.guest_list, 1)

        row1 = QHBoxLayout()
        self.btn_open_host = QPushButton("打开主机目录")
        self.btn_refresh = QPushButton("刷新虚拟机列表")
        self.btn_push_files = QPushButton("选择文件推送")
        self.btn_push_dir = QPushButton("推送整个主机目录")
        for button in (self.btn_open_host, self.btn_refresh, self.btn_push_files, self.btn_push_dir):
            row1.addWidget(button)
        row1.addStretch(1)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        self.btn_pull = QPushButton("拉取整个虚拟机目录")
        row2.addWidget(self.btn_pull)
        row2.addStretch(1)
        layout.addLayout(row2)

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setPlaceholderText("传输日志…")
        self.log_view.setMaximumHeight(150)
        layout.addWidget(self.log_view)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.btn_open_host.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.host_dir))))
        self.btn_refresh.clicked.connect(self.refresh_guest)
        self.btn_push_files.clicked.connect(self.push_selected_files)
        self.btn_push_dir.clicked.connect(self.push_host_dir)
        self.btn_pull.clicked.connect(self.pull_guest_dir)
        self.refresh_guest()

    def _set_busy(self, busy: bool) -> None:
        for button in (self.btn_open_host, self.btn_refresh, self.btn_push_files,
                       self.btn_push_dir, self.btn_pull):
            button.setEnabled(not busy)

    def _run(self, function, *args, on_success=None, refresh_after: bool = False) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        self._set_busy(True)
        self.log_view.appendPlainText("[andvm] 开始执行…")
        worker = AdbWorker(function, *args, parent=self)
        self._worker = worker

        def done(result) -> None:
            self._set_busy(False)
            ok, output = result if isinstance(result, tuple) else (True, str(result))
            if output:
                self.log_view.appendPlainText(str(output))
            if not ok:
                QMessageBox.warning(self, "操作未完全成功", str(output))
            if on_success is not None:
                on_success(result)
            if refresh_after:
                self.refresh_guest()

        def failed(message: str) -> None:
            self._set_busy(False)
            self.log_view.appendPlainText(f"[andvm] 失败：{message}")
            QMessageBox.critical(self, "传输失败", message)

        worker.succeeded.connect(done)
        worker.failed.connect(failed)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def refresh_guest(self) -> None:
        self.guest_list.clear()
        self.guest_list.addItem("正在读取…")

        def show(result) -> None:
            ok, files_or_error = result
            self.guest_list.clear()
            if not ok:
                self.guest_list.addItem("（读取失败，请确认虚拟机已开机并连接 ADB）")
                self.log_view.appendPlainText(str(files_or_error))
                return
            files = list(files_or_error)
            if files:
                self.guest_list.addItems(files)
            else:
                self.guest_list.addItem("（共享目录为空）")

        self._run(file_sync.list_guest_files, self.serial, on_success=show)

    def push_selected_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "选择要推送到虚拟机的文件")
        if paths:
            self._run(file_sync.push_many, self.serial, paths, refresh_after=True)

    def push_host_dir(self) -> None:
        self._run(file_sync.push_path, self.serial, self.host_dir, refresh_after=True)

    def pull_guest_dir(self) -> None:
        target = QFileDialog.getExistingDirectory(
            self, "选择拉取到的主机目录", str(self.host_dir.parent))
        if not target:
            return
        safe_serial = self.serial.replace(":", "_").replace("/", "_")
        destination = Path(target) / f"{safe_serial}_AndVMShare"
        self._run(file_sync.pull_guest_dir, self.serial, destination)
