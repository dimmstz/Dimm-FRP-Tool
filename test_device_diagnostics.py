import unittest

from device_diagnostics import parse_battery, parse_storage, classify_adb_state


class TestBatteryParser(unittest.TestCase):
    def test_parses_common_dumpsys_fields(self):
        result = parse_battery("""Current Battery Service state:
  AC powered: false
  USB powered: true
  status: 2
  health: 2
  level: 87
  voltage: 4180
  temperature: 325
  technology: Li-ion
""")
        self.assertEqual(result["level_percent"], 87)
        self.assertEqual(result["voltage_mv"], 4180)
        self.assertEqual(result["temperature_c"], 32.5)
        self.assertEqual(result["status"], "carregando")
        self.assertEqual(result["health"], "boa")
        self.assertEqual(result["technology"], "Li-ion")

    def test_missing_or_invalid_values_remain_unknown(self):
        result = parse_battery("level: 140\ntemperature: invalid")
        self.assertIsNone(result["level_percent"])
        self.assertIsNone(result["temperature_c"])
        self.assertEqual(result["status"], "não informado")


class TestStorageParser(unittest.TestCase):
    def test_parses_data_mount(self):
        result = parse_storage("Filesystem Size Used Avail Use% Mounted on\n/dev/block/dm-5 110G 62G 48G 57% /data")
        self.assertEqual(result["size"], "110G")
        self.assertEqual(result["use_percent"], "57%")
        self.assertEqual(result["mount"], "/data")

    def test_missing_mount_is_unknown(self):
        result = parse_storage("Filesystem Size Used Avail Use% Mounted on\n/dev/root 2G 1G 1G 50% /")
        self.assertIsNone(result["size"])


class TestAdbState(unittest.TestCase):
    def test_authorized_state(self):
        self.assertEqual(classify_adb_state("device"), "autorizado")

    def test_unauthorized_state_is_not_connected(self):
        self.assertIn("não autorizado", classify_adb_state("unauthorized"))

    def test_offline_state_is_not_connected(self):
        self.assertIn("offline", classify_adb_state("offline"))


if __name__ == "__main__":
    unittest.main()
