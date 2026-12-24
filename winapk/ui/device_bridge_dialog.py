"""ADB 设备桥接工具箱：代理、端口映射、文本/电量和 Helper 协议。"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QPlainTextEdit, QPushButton, QSlider, QTabWidget,
    QVBoxLayout, QWidget,
)
from PySide6.QtCore import Qt

from ..core import device_bridge as bridge, helper_app
from .share_dialog import AdbWorker


class DeviceBridgeDialog(QDialog):
    def __init__(self, serial: str, parent=None) -> None:
        super().__init__(parent)
        self.serial = serial
        self._worker: AdbWorker | None = None
        self.setWindowTitle(f"设备桥接工具 - {serial}")
        self.setMinimumSize(680, 560)

        root = QVBoxLayout(self)
        root.addWidget(QLabel(
            "<b>ADB 设备桥接</b><br>"
            "代理、电量、文本和端口映射使用公开 ADB 能力；剪贴板/定位注入需要客户机 Helper 配合。"
        ))

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        self._build_network_tab()
        self._build_input_battery_tab()
        self._build_helper_tab()

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(150)
        self.log_view.setPlaceholderText("命令输出…")
        root.addWidget(self.log_view)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _build_network_tab(self) -> None:
        page = QWidget()
        form = QFormLayout(page)

        self.proxy_host = QLineEdit(bridge.HOST_GUEST_GATEWAY)
        self.proxy_port = QLineEdit("8080")
        proxy_row = QHBoxLayout()
        proxy_row.addWidget(self.proxy_host, 2)
        proxy_row.addWidget(QLabel(":"))
        proxy_row.addWidget(self.proxy_port, 1)
        proxy_widget = QWidget()
        proxy_widget.setLayout(proxy_row)
        form.addRow("HTTP 代理", proxy_widget)

        row = QHBoxLayout()
        btn_set_proxy = QPushButton("设置代理")
        btn_clear_proxy = QPushButton("清除代理")
        btn_set_proxy.clicked.connect(self.set_proxy)
        btn_clear_proxy.clicked.connect(self.clear_proxy)
        row.addWidget(btn_set_proxy)
        row.addWidget(btn_clear_proxy)
        row.addStretch(1)
        form.addRow(row)

        self.host_port = QLineEdit("18080")
        self.guest_port = QLineEdit("8080")
        port_row = QHBoxLayout()
        port_row.addWidget(self.host_port)
        port_row.addWidget(QLabel("→"))
        port_row.addWidget(self.guest_port)
        port_widget = QWidget()
        port_widget.setLayout(port_row)
        form.addRow("adb forward 主机→客户机", port_widget)

        fwd_row = QHBoxLayout()
        btn_forward = QPushButton("添加 forward")
        btn_forward_remove = QPushButton("移除 forward")
        btn_reverse = QPushButton("添加 reverse")
        btn_forward.clicked.connect(self.add_forward)
        btn_forward_remove.clicked.connect(self.remove_forward)
        btn_reverse.clicked.connect(self.add_reverse)
        for button in (btn_forward, btn_forward_remove, btn_reverse):
            fwd_row.addWidget(button)
        fwd_row.addStretch(1)
        form.addRow(fwd_row)

        note = QLabel(
            "提示：QEMU 用户态网络中，客户机访问宿主机通常使用 "
            f"<code>{bridge.HOST_GUEST_GATEWAY}</code>；代理软件需允许局域网/虚拟网卡连接。"
        )
        note.setWordWrap(True)
        form.addRow(note)
        self.tabs.addTab(page, "网络与端口")

    def _build_input_battery_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)

        layout.addWidget(QLabel("文本输入（ASCII/空格兼容性最好；中文剪贴板请用 scrcpy 或 Helper）"))
        self.input_text = QLineEdit()
        self.input_text.setPlaceholderText("输入后通过 adb shell input text 发送")
        layout.addWidget(self.input_text)
        btn_text = QPushButton("发送 ASCII 文本")
        btn_text.clicked.connect(self.send_text)
        layout.addWidget(btn_text)

        btn_helper_text = QPushButton("通过 Helper IME 提交中文/Unicode")
        btn_helper_text.clicked.connect(self.send_helper_text)
        layout.addWidget(btn_helper_text)

        layout.addSpacing(12)
        layout.addWidget(QLabel("模拟电量（部分 Android-x86/镜像可能忽略 battery 服务）"))
        self.battery_slider = QSlider(Qt.Horizontal)
        self.battery_slider.setRange(0, 100)
        self.battery_slider.setValue(80)
        self.battery_value = QLabel("80%")
        self.battery_slider.valueChanged.connect(lambda v: self.battery_value.setText(f"{v}%"))
        slider_row = QHBoxLayout()
        slider_row.addWidget(self.battery_slider, 1)
        slider_row.addWidget(self.battery_value)
        layout.addLayout(slider_row)

        self.battery_status = QComboBox()
        for key, label in bridge.BATTERY_STATUS.items():
            self.battery_status.addItem(key, key)
        layout.addWidget(self.battery_status)

        self.ac_check = QCheckBox("连接交流电源")
        self.ac_check.setChecked(True)
        layout.addWidget(self.ac_check)

        battery_row = QHBoxLayout()
        btn_level = QPushButton("设置电量")
        btn_status = QPushButton("设置状态/电源")
        btn_reset = QPushButton("恢复真实电量")
        btn_level.clicked.connect(self.set_battery_level)
        btn_status.clicked.connect(self.set_battery_status)
        btn_reset.clicked.connect(self.reset_battery)
        for button in (btn_level, btn_status, btn_reset):
            battery_row.addWidget(button)
        battery_row.addStretch(1)
        layout.addLayout(battery_row)
        layout.addStretch(1)
        self.tabs.addTab(page, "输入与电量")

    def _build_helper_tab(self) -> None:
        page = QWidget()
        layout = QVBoxLayout(page)
        warning = QLabel(
            "<b>需要 AndVM Helper 客户机应用</b><br>"
            "普通 ADB 不能在 Android 10+ 后台静默写剪贴板，也不能直接注入 GPS/传感器。"
            "下列广播定义为社区 Helper 协议；未安装并授权 Helper 时命令不会产生实际效果。"
        )
        warning.setWordWrap(True)
        layout.addWidget(warning)

        install_row = QHBoxLayout()
        btn_install = QPushButton("安装/更新 Helper APK")
        btn_ime = QPushButton("启用 Helper 输入法")
        btn_install.clicked.connect(self.install_helper)
        btn_ime.clicked.connect(self.enable_ime)
        install_row.addWidget(btn_install)
        install_row.addWidget(btn_ime)
        install_row.addStretch(1)
        layout.addLayout(install_row)

        layout.addWidget(QLabel("剪贴板文本"))
        self.clipboard_text = QPlainTextEdit()
        self.clipboard_text.setMaximumHeight(90)
        layout.addWidget(self.clipboard_text)
        btn_clip = QPushButton("通过 Helper 写入剪贴板")
        btn_clip.clicked.connect(self.set_helper_clipboard)
        layout.addWidget(btn_clip)

        location_row = QHBoxLayout()
        self.lat_input = QLineEdit("23.1291")
        self.lng_input = QLineEdit("113.2644")
        location_row.addWidget(QLabel("纬度"))
        location_row.addWidget(self.lat_input)
        location_row.addWidget(QLabel("经度"))
        location_row.addWidget(self.lng_input)
        location_widget = QWidget()
        location_widget.setLayout(location_row)
        layout.addWidget(location_widget)
        location_button_row = QHBoxLayout()
        btn_location = QPushButton("发送模拟位置广播")
        btn_stop_location = QPushButton("停止模拟")
        btn_location.clicked.connect(self.send_helper_location)
        btn_stop_location.clicked.connect(self.stop_helper_location)
        location_button_row.addWidget(btn_location)
        location_button_row.addWidget(btn_stop_location)
        location_button_row.addStretch(1)
        layout.addLayout(location_button_row)
        layout.addStretch(1)
        self.tabs.addTab(page, "Helper/传感器")

    def _run_shell(self, commands: list[str]) -> None:
        self._run(lambda: bridge.run_shell_commands(self.serial, commands))

    def _run(self, function, *args) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        self.log_view.appendPlainText("[andvm] 执行中…")
        worker = AdbWorker(function, *args, parent=self)
        self._worker = worker

        def done(result) -> None:
            self.log_view.appendPlainText(result.output if hasattr(result, "output") else str(result))
            if not getattr(result, "ok", True):
                self.log_view.appendPlainText("[andvm] 命令返回非零，请检查镜像权限或输出。")

        def failed(message: str) -> None:
            self.log_view.appendPlainText(f"[andvm] 失败：{message}")

        worker.succeeded.connect(done)
        worker.failed.connect(failed)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def set_proxy(self) -> None:
        try:
            command = bridge.set_proxy_command(self.proxy_host.text(), self.proxy_port.text())
        except bridge.BridgeError as exc:
            self.log_view.appendPlainText(str(exc))
            return
        self._run_shell([command])

    def clear_proxy(self) -> None:
        self._run_shell(bridge.clear_proxy_commands())

    def add_forward(self) -> None:
        self._run(bridge.run_adb_args, bridge.forward_args(
            self.serial, self.host_port.text(), self.guest_port.text()))

    def remove_forward(self) -> None:
        self._run(bridge.run_adb_args, bridge.remove_forward_args(self.serial, self.host_port.text()))

    def add_reverse(self) -> None:
        self._run(bridge.run_adb_args, bridge.reverse_args(
            self.serial, self.guest_port.text(), self.host_port.text()))

    def send_text(self) -> None:
        try:
            command = bridge.input_text_command(self.input_text.text())
        except bridge.BridgeError as exc:
            self.log_view.appendPlainText(str(exc))
            return
        self._run_shell([command])

    def set_battery_level(self) -> None:
        self._run_shell([bridge.battery_level_command(self.battery_slider.value())])

    def set_battery_status(self) -> None:
        commands = [
            bridge.battery_status_command(self.battery_status.currentData()),
            bridge.battery_ac_command(self.ac_check.isChecked()),
        ]
        self._run_shell(commands)

    def reset_battery(self) -> None:
        self._run_shell([bridge.reset_battery_command()])

    def send_helper_text(self) -> None:
        try:
            command = bridge.helper_commit_text_command(self.input_text.text())
        except bridge.BridgeError as exc:
            self.log_view.appendPlainText(str(exc))
            return
        self._run_shell([command])

    def install_helper(self) -> None:
        self._run(helper_app.install_latest, self.serial)

    def enable_ime(self) -> None:
        self._run_shell(helper_app.enable_ime_commands())

    def set_helper_clipboard(self) -> None:
        self._run_shell([bridge.helper_clipboard_command(self.clipboard_text.toPlainText())])

    def stop_helper_location(self) -> None:
        self._run_shell([bridge.helper_stop_location_command()])

    def send_helper_location(self) -> None:
        try:
            command = bridge.helper_location_command(self.lat_input.text(), self.lng_input.text())
        except bridge.BridgeError as exc:
            self.log_view.appendPlainText(str(exc))
            return
        self._run_shell([command])

    def reject(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        super().reject()
