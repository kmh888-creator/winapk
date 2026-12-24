from __future__ import annotations

import unittest

from winapk.core.file_sync import GUEST_SHARE_DIR, pull_args, push_args
from winapk.core.qmp import extract_qmp_port, parse_snapshot_list


class QmpAndFileSyncTest(unittest.TestCase):
    def test_extract_qmp_port(self) -> None:
        argv = [
            "qemu-system-x86_64",
            "-qmp",
            "tcp:127.0.0.1:43210,server,nowait",
            "-m",
            "4096",
        ]
        self.assertEqual(extract_qmp_port(argv), 43210)
        self.assertIsNone(extract_qmp_port(["qemu", "-m", "2048"]))

    def test_parse_hmp_snapshot_list(self) -> None:
        text = """Snapshot list (from data0):
ID        TAG                 VM SIZE                DATE       VM CLOCK
1         clean               41M 2026-12-24 20:00:00   00:00:14.954
2         login-state         88M 2026-12-24 20:10:00   00:03:11.220
"""
        self.assertEqual(parse_snapshot_list(text), ["clean", "login-state"])

    def test_adb_file_commands_use_remote_shared_directory(self) -> None:
        push = push_args("127.0.0.1:5555", "/tmp/a.apk")
        pull = pull_args("127.0.0.1:5555", f"{GUEST_SHARE_DIR}/a.apk", "/tmp/out")
        self.assertEqual(push[:4], ["-s", "127.0.0.1:5555", "push", "/tmp/a.apk"])
        self.assertIn(GUEST_SHARE_DIR, push[-1])
        self.assertEqual(pull[2:4], ["pull", f"{GUEST_SHARE_DIR}/a.apk"])
        self.assertEqual(pull[-1], "/tmp/out")


if __name__ == "__main__":
    unittest.main()
