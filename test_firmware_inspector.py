import os
import tempfile
import tarfile
import unittest
import zipfile

from firmware_inspector import (classify_firmware_filename, inspect_firmware,
                                parse_samsung_firmware_name, compare_firmware_model, compare_binary_revision)


class FirmwareInspectorTests(unittest.TestCase):
    def test_classifies_samsung_components(self):
        self.assertEqual(classify_firmware_filename("BL_A125F.tar.md5")["component"], "BL")
        self.assertEqual(classify_firmware_filename("AP_A125F.tar.md5")["component"], "AP")
        self.assertEqual(classify_firmware_filename("CP_A125F.tar.md5")["component"], "CP")
        self.assertEqual(classify_firmware_filename("HOME_CSC_OXM.tar.md5")["component"], "HOME_CSC")
        self.assertEqual(classify_firmware_filename("CSC_OXM.tar.md5")["component"], "CSC")

    def test_hashes_and_lists_tar_without_extracting(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "AP_test.tar")
            source = os.path.join(folder, "boot.img")
            with open(source, "wb") as stream:
                stream.write(b"test-image")
            with tarfile.open(path, "w") as archive:
                archive.add(source, arcname="boot.img")
            result = inspect_firmware(path)
            self.assertEqual(result["container"], "TAR / TAR.MD5")
            self.assertIn("boot.img", result["entries"])
            self.assertEqual(len(result["sha256"]), 64)
            self.assertFalse(result["extraction_performed"])
            self.assertFalse(result["device_write_performed"])

    def test_lists_zip_entries(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "package.zip")
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("META-INF/info.txt", "test")
            result = inspect_firmware(path)
            self.assertEqual(result["container"], "ZIP")
            self.assertIn("META-INF/info.txt", result["entries"])

    def test_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            inspect_firmware("missing-firmware-file.tar.md5")

    def test_parses_samsung_model_and_binary_revision(self):
        parsed = parse_samsung_firmware_name("AP_A125FXXU5CWA1_CL123456_REV00_user_low_ship.tar.md5")
        self.assertEqual(parsed["model_code"], "A125F")
        self.assertEqual(parsed["binary_revision"], 5)

    def test_model_comparison_is_conservative(self):
        self.assertEqual(compare_firmware_model("A125F", "SM-A125F")["status"], "match")
        self.assertEqual(compare_firmware_model("A125F", "SM-A127F")["status"], "mismatch")
        self.assertEqual(compare_firmware_model(None, "SM-A125F")["status"], "unknown")

    def test_binary_revision_flags_downgrade(self):
        self.assertEqual(compare_binary_revision(4, "A125FXXU5CWA1")["status"], "downgrade")
        self.assertEqual(compare_binary_revision(5, "A125FXXU5CWA1")["status"], "not_lower")
        self.assertEqual(compare_binary_revision(5, "")["status"], "unknown")


if __name__ == "__main__":
    unittest.main()
