"""ADB 设备桥接工具箱。"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QPlainTextEdit, QPushButton, QSlider, QTabWidget,
    QVBoxLayout, QWidget,
)

from ..core import device_bridge as bridge
from .share_dialog import AdbWorker


class DeviceBridgeDialog(QDialog):
    def __init__(self, serial: str, parent=None) -> None:
        super().__init__(parent)
        self.serial = serial
        self._worker = None
        self.setWindowTitle(f"设备桥接工具 - {serial}")
        self.setMinimumSize(680, 560)

        root = QVBoxLayout(self)
        root.addWidget(QLabel(
            "<b>ADB 设备桥接</b><br>"
            "代理、电量、文本和端口映射使用公开 ADB 能力；剪贴板/定位注入需要客户机 Helper。"
        ))
        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        self._build_network_tab()
        self._build_input_battery_tab()
        self._build_helper_tab()

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(150)
        root.addWidget(self.log_view)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _row_widget(self, widgets):
        row = QHBoxLayout()
        for widget in widgets:
            if isinstance(widget, str):
                row.addWidget(QLabel(widget))
            else:
                row.addWidget(widget)
        row.addStretch(1)
        widget = QWidget()
        widget.setLayout(row)
        return widget

    def _build_network_tab(self):
        page = QWidget()
        form = QFormLayout(page)
        self.proxy_host = QLineEdit(bridge.HOST_GUEST_GATEWAY)
        self.proxy_port = QLineEdit("8080")
        form.addRow("HTTP 代理", self._row_widget([self.proxy_host, ":", self.proxy_port]))

        btn_set_proxy = QPushButton("设置代理")
        btn_clear_proxy = QPushButton("清除代理")
        btn_set_proxy.clicked.connect(self.set_proxy)
        btn_clear_proxy.clicked.connect(self.clear_proxy)
        form.addRow(self._row_widget([btn_set_proxy, btn_clear_proxy]))

        self.host_port = QLineEdit("18080")
        self.guest_port = QLineEdit("8080")
        form.addRow("forward 主机→客户机", self._row_widget([self.host_port, "→", self.guest_port]))

        btn_forward = QPushButton("添加 forward")
        btn_forward_remove = QPushButton("移除 forward")
        btn_reverse = QPushButton("添加 reverse")
        btn_forward.clicked.connect(self.add_forward)
        btn_forward_remove.clicked.connect(self.remove_forward)
        btn_reverse.clicked.connect(self.add_reverse)
        form.addRow(self._row_widget([btn_forward, btn_forward_remove, btn_reverse]))

        note = QLabel(f"客户机访问宿主机通常使用 <code>{bridge.HOST_GUEST_GATEWAY}</code>，代理软件需允许虚拟网卡连接。")
        note.setWordWrap(True)
        form.addRow(note)
        self.tabs.addTab(page, "网络与端口")

    def _build_input_battery_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(QLabel("文本输入（中文剪贴板建议使用 scrcpy 或 Helper）"))
        self.input_text = QLineEdit()
        layout.addWidget(self.input_text)
        btn_text = QPushButton("发送文本")
        btn_text.clicked.connect(self.send_text)
        layout.addWidget(btn_text)

        layout.addSpacing(12)
        self.battery_slider = QSlider(Qt.Horizontal)
        self.battery_slider.setRange(0, 100)
        self.battery_slider.setValue(80)
        self.battery_value = QLabel("80%")
        self.battery_slider.valueChanged.connect(lambda v: self.battery_value.setText(f"{v}%"))
        layout.addWidget(self._row_widget([self.battery_slider, self.battery_value]))

        self.battery_status = QComboBox()
        for key in bridge.BATTERY_STATUS:
            self.battery_status.addItem(key, key)
        layout.addWidget(self.battery_status)
        self.ac_check = QCheckBox("连接交流电源")
        self.ac_check.setChecked(True)
        layout.addWidget(self.ac_check)

        btn_level = QPushButton("设置电量")
        btn_status = QPushButton("设置状态/电源")
        btn_reset = QPushButton("恢复真实电量")
        btn_level.clicked.connect(self.set_battery_level)
        btn_status.clicked.connect(self.set_battery_status)
        btn_reset.clicked.connect(self.reset_battery)
        layout.addWidget(self._row_widget([btn_level, btn_status, btn_reset]))
        layout.addStretch(1)
        self.tabs.addTab(page, "输入与电量")

    def _build_helper_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        warning = QLabel(
            "<b>需要 AndVM Helper 客户机应用</b><br>"
            "普通 ADB 不能在 Android 10+ 后台静默写剪贴板，也不能直接注入 GPS/传感器。"
            "以下为社区 Helper 广播协议，未安装授权时不会生效。"
        )
        warning.setWordWrap(True)
        layout.addWidget(warning)
        self.clipboard_text = QPlainTextEdit()
        self.clipboard_text.setMaximumHeight(90)
        layout.addWidget(self.clipboard_text)
        btn_clip = QPushButton("通过 Helper 写入剪贴板")
        btn_clip.clicked.connect(self.set_helper_clipboard)
        layout.addWidget(btn_clip)

        self.lat_input = QLineEdit("23.1291")
        self.lng_input = QLineEdit("113.2644")
        layout.addWidget(self._row_widget(["纬度", self.lat_input, "经度", self.lng_input]))
        btn_location = QPushButton("发送模拟位置广播")
        btn_location.clicked.connect(self.send_helper_location)
        layout.addWidget(btn_location)
        layout.addStretch(1)
        self.tabs.addTab(page, "Helper/传感器")

    def _run(self, function, *args):
        if self._worker is not None and self._worker.isRunning():
            return
        self.log_view.appendPlainText("[andvm] 执行中…")
        worker = AdbWorker(function, *args, parent=self)
        self._worker = worker

        def done(result):
            output = getattr(result, "output", str(result))
            self.log_view.appendPlainText(output)
            if not getattr(result, "ok", True):
                self.log_view.appendPlainText("[andvm] 命令返回非零。")

        def failed(message):
            self.log_view.appendPlainText(f"[andvm] 失败：{message}")

        worker.succeeded.connect(done)
        worker.failed.connect(failed)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _shell(self, commands):
        self._run(bridge.run_shell_commands, self.serial, commands)

    def set_proxy(self):
        try:
            self._shell([bridge.set_proxy_command(self.proxy_host.text(), self.proxy_port.text())])
        except bridge.BridgeError as exc:
            self.log_view.appendPlainText(str(exc))

    def clear_proxy(self):
        self._shell(bridge.clear_proxy_commands())

    def add_forward(self):
        self._run(bridge.run_adb_args, bridge.forward_args(self.serial, self.host_port.text(), self.guest_port.text()))

    def remove_forward(self):
        self._run(bridge.run_adb_args, bridge.remove_forward_args(self.serial, self.host_port.text()))

    def add_reverse(self):
        self._run(bridge.run_adb_args, bridge.reverse_args(self.serial, self.guest_port.text(), self.host_port.text()))

    def send_text(self):
        try:
            self._shell([bridge.input_text_command(self.input_text.text())])
        except bridge.BridgeError as exc:
            self.log_view.appendPlainText(str(exc))

    def set_battery_level(self):
        self._shell([bridge.battery_level_command(self.battery_slider.value())])

    def set_battery_status(self):
        self._shell([
            bridge.battery_status_command(self.battery_status.currentData()),
            bridge.battery_ac_command(self.ac_check.isChecked()),
        ])

    def reset_battery(self):
        self._shell([bridge.reset_battery_command()])

    def set_helper_clipboard(self):
        self._shell([bridge.helper_clipboard_command(self.clipboard_text.toPlainText())])

    def send_helper_location(self):
        try:
            self._shell([bridge.helper_location_command(self.lat_input.text(), self.lng_input.text())])
        except bridge.BridgeError as exc:
            self.log_view.appendPlainText(str(exc))

    def reject(self):
        if self._worker is not None and self._worker.isRunning():
            return
        super().reject()
