# -*- coding: utf-8 -*-
"""
Regressionstest für FavExtract.

Bug #1: save_as_files rief write_url_file (os.makedirs + open) in einer Schleife
ohne OSError-Guard auf. Ein schreibgeschuetzter Zielordner ODER ein Windows-
Langpfad (>260 Zeichen, bei tiefen Bookmark-Hierarchien via os.path.join(dest,
*safe_parts)) loeste einen ungefangenen OSError aus -> Abbruch mitten im Export.
Fix: write_url_file pro Eintrag in try/except OSError, fehlerhafte Eintraege
werden als 'skipped' gezaehlt + im Ergebnis-Dialog aufgelistet.

Statische Quelltext-Assertion (App-GUI -> kein Laufzeit-Harness garantiert).
UK_SRC ueberschreibbar fuer Red-on-Revert.
"""
import os
import re
import tempfile
import unittest
from pathlib import Path

from FavoritenExtraktor import write_url_file

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SRC = os.path.join(HERE, "..", "FavoritenExtraktor.py")
SRC = os.environ.get("UK_SRC", DEFAULT_SRC)


def _read_source():
    with open(SRC, "r", encoding="utf-8") as f:
        return f.read()


class TestBugRegressions(unittest.TestCase):
    def setUp(self):
        self.src = _read_source()

    def test_compiles(self):
        import py_compile
        py_compile.compile(SRC, doraise=True)

    def test_bug1_write_url_file_guarded_in_loop(self):
        """Bug #1: der write_url_file-Aufruf in save_as_files muss in einem
        try/except OSError stehen, damit ein Pfad-/Schreibfehler nicht den
        gesamten Export abbricht."""
        m = re.search(r"def save_as_files\(.*?\n(.*?)\n    # -+ Export: Zwischenablage",
                      self.src, re.DOTALL)
        self.assertIsNotNone(m, "save_as_files-Block nicht gefunden")
        body = m.group(1)
        self.assertIsNotNone(
            re.search(r"try:.*?write_url_file\(.*?except\s+OSError", body, re.DOTALL),
            "write_url_file in save_as_files ist nicht gegen OSError abgesichert",
        )

    def test_bug2_url_file_uses_single_crlf_line_endings(self):
        """Bug #2: .url-Export darf keine CRCRLF-Zeilenenden schreiben."""
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(write_url_file(tmp, "Beispiel", "https://example.com"))
            data = out_path.read_bytes()

        self.assertIn(b"[InternetShortcut]\r\nURL=https://example.com\r\n", data)
        self.assertNotIn(b"\r\r\n", data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
