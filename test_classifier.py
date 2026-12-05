import unittest
from app import classify_a12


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


if __name__ == "__main__":
    unittest.main()
