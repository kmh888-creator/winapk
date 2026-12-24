from __future__ import annotations

import unittest
from pathlib import Path

from winapk.core.qemu import QemuBackend, VMLaunchConfig, build_command
from winapk.core.snapshots import _validate_name


class QemuCommandTest(unittest.TestCase):
    def _backend(self) -> QemuBackend:
        return QemuBackend(
            system_x86_64=Path("qemu-system-x86_64"),
            qemu_img=Path("qemu-img"),
            accelerators=["whpx", "tcg"],
            audio_drivers=["dsound"],
            devices=["virtio-vga-gl", "usb-host"],
            displays=["gtk", "sdl"],
        )

    def test_build_command_contains_adb_forward_and_disks(self) -> None:
        cfg = VMLaunchConfig(
            name="test-vm",
            system_image="C:/images/android.iso",
            data_disk="C:/vms/data.qcow2",
            adb_host_port=5566,
        )
        cmd = build_command(self._backend(), cfg, qmp_port=4444)
        text = " ".join(cmd)

        self.assertIn("qemu-system-x86_64", cmd[0])
        self.assertIn("whpx:tcg", text)
        self.assertIn("hostfwd=tcp::5566-:5555", text)
        self.assertIn("file=C:/images/android.iso", text)
        self.assertIn("file=C:/vms/data.qcow2", text)
        self.assertIn("gtk,gl=on", text)
        self.assertIn("tcp:127.0.0.1:4444", text)

    def test_invalid_snapshot_name_rejected(self) -> None:
        with self.assertRaises(Exception):
            _validate_name("bad name/with slash")


if __name__ == "__main__":
    unittest.main()
