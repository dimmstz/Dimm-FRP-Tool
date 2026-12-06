import unittest
from galaxy_support import identify_galaxy, classify_device


class GalaxySupportTests(unittest.TestCase):
    def test_m23_is_identified_with_snapdragon_and_adreno(self):
        result = identify_galaxy(model="SM-M236B", manufacturer="samsung",
                                 device="m23xq", hardware="qcom", soc_model="SM7225")
        self.assertEqual(result["family"], "Galaxy M")
        self.assertEqual(result["model_code"], "SM-M236B")
        self.assertEqual(result["soc"], "Qualcomm Snapdragon 750G")
        self.assertEqual(result["gpu"], "Qualcomm Adreno 619")

    def test_galaxy_families(self):
        cases = {"SM-S928B": "Galaxy S", "SM-Z999B": "Galaxy Z",
                 "SM-A556E": "Galaxy A", "SM-M236B": "Galaxy M",
                 "SM-F956B": "Galaxy Z", "SM-E556B": "Galaxy F",
                 "SM-X716B": "Galaxy Tab", "SM-N986B": "Galaxy Note"}
        for model, family in cases.items():
            with self.subTest(model=model):
                self.assertEqual(identify_galaxy(model=model, manufacturer="samsung")["family"], family)

    def test_xcover_uses_reported_product_name(self):
        result = identify_galaxy(model="SM-G525F", manufacturer="samsung", product="xcover5xx")
        self.assertEqual(result["family"], "Galaxy XCover")

    def test_unknown_soc_is_not_guessed(self):
        result = identify_galaxy(model="SM-S999Z", manufacturer="samsung", soc_model="UNKNOWN123")
        self.assertIsNone(result["soc"])
        self.assertIsNone(result["gpu"])
        self.assertIn("SoC não identificado", result["summary"])

    def test_non_samsung_is_not_classified_as_galaxy(self):
        result = identify_galaxy(model="X123", manufacturer="motorola")
        self.assertFalse(result["is_samsung"])
        self.assertIsNone(result["family"])

    def test_known_soc(self):
        self.assertIn("Snapdragon 750G", classify_device("SM-M236B", "samsung", platform="SM7225"))


if __name__ == "__main__":
    unittest.main()
