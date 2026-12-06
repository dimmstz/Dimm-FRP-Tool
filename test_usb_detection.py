import unittest
from usb_detection import parse_pnp_devices


class SamsungUsbDetectionTests(unittest.TestCase):
    def test_detects_samsung_vendor_id_and_hides_serial(self):
        rows = parse_pnp_devices([{
            "FriendlyName": "Samsung Mobile USB CDC Composite Device",
            "Class": "USB", "Status": "OK",
            "InstanceId": r"USB\VID_04E8&PID_685D\SERIAL-PRIVATE"
        }])
        self.assertEqual(len(rows), 1)
        self.assertIn("Samsung Mobile USB", rows[0]["detail"])
        self.assertNotIn("SERIAL-PRIVATE", str(rows))
        self.assertIn("não confirmado", rows[0]["detail"])

    def test_ignores_non_samsung_usb(self):
        self.assertEqual(parse_pnp_devices([{
            "FriendlyName": "Android Device",
            "InstanceId": r"USB\VID_18D1&PID_4EE7\ABC"
        }]), [])

    def test_deduplicates_interfaces_by_visible_identity(self):
        item = {"FriendlyName": "Samsung USB Composite Device", "Class": "USB",
                "Status": "OK", "InstanceId": r"USB\VID_04E8&PID_1234\ONE"}
        other = dict(item, InstanceId=r"USB\VID_04E8&PID_5678\TWO")
        self.assertEqual(len(parse_pnp_devices([item, other])), 1)

    def test_accepts_single_json_object(self):
        self.assertEqual(len(parse_pnp_devices({
            "FriendlyName": "Samsung USB", "InstanceId": r"USB\VID_04E8"
        })), 1)

    def test_rejects_invalid_payload(self):
        self.assertEqual(parse_pnp_devices("not json"), [])


if __name__ == "__main__":
    unittest.main()
