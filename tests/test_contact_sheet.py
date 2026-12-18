"""Regression tests for scripts/contact_sheet.py. Needs pymupdf (see requirements.txt)."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "contact_sheet.py"


class ContactSheet(unittest.TestCase):
    def test_render_to_non_ascii_folder_on_any_code_page(self):  # ISS-16
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Nguyễn Nghĩa 日本"
            root.mkdir()
            pdf = root / "bài giảng 講義.pdf"
            doc = pymupdf.open()
            for _ in range(6):
                doc.new_page()  # blank pages are flagged, so all six are rendered
            doc.save(pdf)
            doc.close()
            for enc in (None, "cp1252", "cp1258"):
                with self.subTest(encoding=enc):
                    out = root / f"sheets {enc}"
                    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
                    if enc:
                        env["PYTHONIOENCODING"] = enc
                    p = subprocess.run([sys.executable, "-B", str(SCRIPT), str(pdf), "--render", str(out)],
                                       capture_output=True, env=env, timeout=60)
                    self.assertEqual(p.returncode, 0, p.stderr.decode(errors="replace")[-400:])
                    self.assertEqual(sorted(f.name for f in out.iterdir()),
                                     ["sheet_p001-p004.png", "sheet_p005-p006.png"])
                    self.assertIn(str(out), p.stdout.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
