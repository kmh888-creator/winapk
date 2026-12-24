from __future__ import annotations

import unittest

from winapk.core import device_bridge as bridge
from winapk.core.scrcpy import build_command


class DeviceBridgeTest(unittest.TestCase):
    def test_proxy_and_clear_commands(self) -> None:
        self.assertEqual(
            bridge.set_proxy_command("10.0.2.2", 8080),
            "settings put global http_proxy 10.0.2.2:8080",
        )
        commands = bridge.clear_proxy_commands()
        self.assertIn("settings put global http_proxy :0", commands)
        self.assertTrue(any("delete global http_proxy" in c for c in commands))

    def test_battery_commands(self) -> None:
        self.assertEqual(bridge.battery_level_command(80), "dumpsys battery set level 80")
        self.assertEqual(
            bridge.battery_status_command("not-charging"),
            "dumpsys battery set status 4",
        )
        self.assertEqual(bridge.reset_battery_command(), "dumpsys battery reset")

    def test_invalid_values_rejected(self) -> None:
        with self.assertRaises(bridge.BridgeError):
            bridge.battery_level_command(101)
        with self.assertRaises(bridge.BridgeError):
            bridge.validate_port(70000)
        with self.assertRaises(bridge.BridgeError):
            bridge.helper_location_command(100, 0)

    def test_text_and_forward_commands(self) -> None:
        command = bridge.input_text_command("hello world")
        self.assertIn("hello%sworld", command)
        self.assertEqual(
            bridge.forward_args("serial", 18080, 8080),
            ["-s", "serial", "forward", "tcp:18080", "tcp:8080"],
        )
        self.assertEqual(
            bridge.reverse_args("serial", 8080, 18080),
            ["-s", "serial", "reverse", "tcp:8080", "tcp:18080"],
        )

    def test_helper_commands_quote_text(self) -> None:
        command = bridge.helper_clipboard_command("hello 'world'")
        self.assertIn("andvm.intent.SET_CLIPBOARD", command)
        self.assertIn("--es text", command)
        location = bridge.helper_location_command(23.1, 113.2)
        self.assertIn("andvm.intent.MOCK_LOCATION", location)
        self.assertIn("io.github.kmh888.andvmhelper/.CommandReceiver", location)
        self.assertIn("--ed lat 23.100000", location)
        commit = bridge.helper_commit_text_command("你好")
        self.assertIn("andvm.intent.COMMIT_TEXT", commit)
        self.assertIn("--es text", commit)
        self.assertIn("STOP_MOCK_LOCATION", bridge.helper_stop_location_command())


class ScrcpyCommandTest(unittest.TestCase):
    def test_build_command(self) -> None:
        cmd = build_command("scrcpy.exe", "127.0.0.1:5555")
        self.assertEqual(cmd[:4], ["scrcpy.exe", "-s", "127.0.0.1:5555", "--stay-awake"])
        self.assertIn("--push-target", cmd)


if __name__ == "__main__":
    unittest.main()
