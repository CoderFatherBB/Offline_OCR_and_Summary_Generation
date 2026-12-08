import io
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

from app import app, process_ocr_to_general_structure


class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_home_uses_local_assets(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'/static/styles.css', response.data)
        self.assertIn(b'/static/script.js', response.data)
        self.assertNotIn(b'https://', response.data)

    def test_extract_text_file(self):
        response = self.client.post("/process", data={"file": (io.BytesIO(b"Status: Open"), "notice.txt")})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["extracted_text"], "Status: Open")

    @unittest.skipUnless(shutil.which("tesseract"), "Tesseract is not installed")
    def test_ocr_on_synthetic_notice(self):
        path = Path(__file__).resolve().parents[1] / "docs" / "demo-notice.png"
        with path.open("rb") as image:
            response = self.client.post("/process", data={"file": (image, path.name)})
        self.assertEqual(response.status_code, 200)
        self.assertIn("quiet reading room", response.json["extracted_text"])

    def test_rejects_unsupported_extension(self):
        response = self.client.post("/process", data={"file": (io.BytesIO(b"test"), "file.bin")})
        self.assertEqual(response.status_code, 400)

    def test_rejects_blank_summary_input(self):
        response = self.client.post("/summarize", json={"ocr_text": "  "})
        self.assertEqual(response.status_code, 400)

    @patch("app.analyze_sentiment", return_value=(0.0, 0.0))
    @patch("app.summarize_text", return_value="The library is open on weekdays.")
    def test_summarize_passes_text_and_context_to_model(self, summarize, _sentiment):
        response = self.client.post("/summarize", json={"ocr_text": "Library notice", "context": "Hours"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["summary"], "The library is open on weekdays.")
        summarize.assert_called_once_with("Library notice", "Hours")

    def test_key_value_followup_stays_with_current_key(self):
        result = process_ocr_to_general_structure("Title: A\nStatus: Open\ntoday")
        self.assertIn('"Status": "Open today"', result)


if __name__ == "__main__":
    unittest.main()
