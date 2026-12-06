import unittest

from maintenance import build_adb_reboot_args, build_fastboot_reboot_args


class MaintenanceCommandTests(unittest.TestCase):
    def test_adb_reboot_targets_are_allowlisted(self):
        self.assertEqual(build_adb_reboot_args("adb", "SERIAL", "recovery"),
                         ["adb", "-s", "SERIAL", "reboot", "recovery"])
        self.assertEqual(build_adb_reboot_args("adb", "SERIAL", "download"),
                         ["adb", "-s", "SERIAL", "reboot", "download"])

    def test_adb_rejects_unlisted_or_empty_targets(self):
        for target in ("sideload", "edl", "wipe-data", "", None):
            with self.assertRaises(ValueError):
                build_adb_reboot_args("adb", "SERIAL", target)
        with self.assertRaises(ValueError):
            build_adb_reboot_args("adb", "", "recovery")

    def test_fastboot_reboot_targets_are_allowlisted(self):
        self.assertEqual(build_fastboot_reboot_args("fastboot", "SERIAL", "bootloader"),
                         ["fastboot", "-s", "SERIAL", "reboot-bootloader"])
        self.assertEqual(build_fastboot_reboot_args("fastboot", "SERIAL", "system"),
                         ["fastboot", "-s", "SERIAL", "reboot"])

    def test_fastboot_rejects_arbitrary_targets(self):
        with self.assertRaises(ValueError):
            build_fastboot_reboot_args("fastboot", "SERIAL", "flash")


if __name__ == "__main__":
    unittest.main()
