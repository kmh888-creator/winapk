from __future__ import annotations

import unittest

from winapk.core.hardware import (
    HostHardware,
    classify_cpu,
    classify_gpu,
    recommend_profile,
    recommend_resources,
)


class HardwareProfileTest(unittest.TestCase):
    def test_cpu_vendors(self):
        self.assertEqual(classify_cpu("13th Gen Intel(R) Core(TM) i7-13700H"), "Intel")
        self.assertEqual(classify_cpu("AMD Ryzen 7 7840HS"), "AMD")
        self.assertEqual(classify_cpu("Apple M3 Pro"), "Apple Silicon")

    def test_gpu_vendors(self):
        self.assertEqual(classify_gpu("NVIDIA GeForce RTX 4060 Laptop GPU"), "NVIDIA")
        self.assertEqual(classify_gpu("AMD Radeon RX 7800 XT"), "AMD")
        self.assertEqual(classify_gpu("Intel(R) Arc(TM) A750 Graphics"), "Intel")
        self.assertEqual(classify_gpu("llvmpipe (LLVM 15.0.7)"), "Software Renderer")

    def test_resource_limits_are_conservative(self):
        self.assertEqual(recommend_resources(4, 8192), (2, 3072))
        self.assertEqual(recommend_resources(8, 16384), (4, 6144))
        self.assertEqual(recommend_resources(16, 32768), (6, 8192))
        cores, ram = recommend_resources(128, 131072)
        self.assertEqual(cores, 8)
        self.assertEqual(ram, 12288)

    def test_profile_contains_gpu_notes_and_auto_mode(self):
        host = HostHardware(
            cpu_name="AMD Ryzen 9 7950X",
            physical_cores=16,
            logical_cores=32,
            ram_mb=65536,
            gpu_names=["NVIDIA GeForce RTX 4090"],
        )
        profile = recommend_profile(host)
        self.assertEqual(profile["cpu_vendor"], "AMD")
        self.assertEqual(profile["gpu_vendors"], ["NVIDIA"])
        self.assertEqual(profile["cpu_cores"], 8)
        self.assertEqual(profile["ram_mb"], 12288)
        self.assertEqual(profile["gpu_mode"], "auto")
        self.assertTrue(any("WHPX" in note for note in profile["notes"]))
        self.assertTrue(any("virtio-gl" in note for note in profile["notes"]))


if __name__ == "__main__":
    unittest.main()
