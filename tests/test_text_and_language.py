"""Tests for src/text_utils.py and src/language.py."""

import unittest

from src.language import detect_language
from src.text_utils import fold, normalize, tokenize, turkish_lower


class TextUtilsTests(unittest.TestCase):
    def test_turkish_lower_handles_dotted_and_dotless_i(self):
        self.assertEqual(turkish_lower("IŞIK"), "ışık")
        self.assertEqual(turkish_lower("İSTANBUL"), "istanbul")

    def test_fold_replaces_turkish_letters(self):
        self.assertEqual(fold("Çağrı Öğüş"), "cagri ogus")

    def test_normalize_removes_punctuation_and_extra_spaces(self):
        self.assertEqual(normalize("  KÜTÜPHANE   kaçta açılıyor?!  "), "kutuphane kacta aciliyor")

    def test_with_and_without_turkish_keyboard_give_same_result(self):
        self.assertEqual(normalize("Öğrenci İşleri"), normalize("ogrenci isleri"))

    def test_tokenize_empty_and_symbols_only(self):
        self.assertEqual(tokenize(""), [])
        self.assertEqual(tokenize("?!..."), [])

    def test_tokenize_splits_words(self):
        self.assertEqual(tokenize("Wi-Fi çalışmıyor"), ["wi", "fi", "calismiyor"])


class LanguageTests(unittest.TestCase):
    def test_turkish_letters_mean_turkish(self):
        self.assertEqual(detect_language("Kütüphane nerede", previous="en"), "tr")

    def test_turkish_without_turkish_letters(self):
        self.assertEqual(detect_language("kutuphane kacta acik", previous="en"), "tr")

    def test_english(self):
        self.assertEqual(detect_language("When does the library open?", previous="tr"), "en")

    def test_unclear_message_keeps_previous_language(self):
        self.assertEqual(detect_language("ok", previous="en"), "en")
        self.assertEqual(detect_language("123", previous="tr"), "tr")


if __name__ == "__main__":
    unittest.main()
