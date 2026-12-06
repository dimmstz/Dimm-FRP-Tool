import unittest
from app import classify_a12, classify_device, DimmApp


class TestA12Classifier(unittest.TestCase):
    def test_a125m_is_mediatek(self):
        self.assertIn("MediaTek", classify_a12(model="SM-A125M"))

    def test_a125f_is_mediatek(self):
        self.assertIn("MediaTek", classify_a12(model="SM-A125F"))

    def test_a127f_is_exynos(self):
        self.assertIn("Exynos 850", classify_a12(model="SM-A127F"))

    def test_mt6765_is_mediatek(self):
        self.assertIn("MediaTek", classify_a12(board="MT6765"))

    def test_s5e3830_is_exynos(self):
        self.assertIn("Exynos 850", classify_a12(hardware="S5E3830"))

    def test_unknown_is_not_guessed(self):
        self.assertIn("Não identificado", classify_a12(model="SM-G991B"))

    def test_valid_android_package(self):
        self.assertTrue(DimmApp.valid_package_name("com.google.android.gms"))

    def test_rejects_shell_injection_package(self):
        self.assertFalse(DimmApp.valid_package_name("com.example.app; reboot"))

    def test_rejects_single_segment_package(self):
        self.assertFalse(DimmApp.valid_package_name("android"))


    def test_generic_samsung_model_is_identified_without_guessing_chipset(self):
        self.assertEqual(classify_device("SM-S918B", "samsung"), "Samsung Galaxy / modelo SM-S918B")

    def test_unknown_manufacturer_is_not_assumed_samsung(self):
        self.assertIn("fabricante não confirmado", classify_device("X123", ""))

    def test_known_soc_is_reported_from_hardware_property(self):
        self.assertIn("Snapdragon 750G", classify_device("SM-M236B", "samsung", platform="SM7225"))

    def test_unknown_soc_is_not_guessed(self):
        result = classify_device("SM-S918B", "samsung", platform="unknown-platform")
        self.assertIn("SM-S918B", result)
        self.assertNotIn("Snapdragon", result)


if __name__ == "__main__":
    unittest.main()
