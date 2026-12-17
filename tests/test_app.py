from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pandas as pd
from PIL import Image

from app import app


class AppTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        config = patch.dict(
            app.config,
            TESTING=True,
            UPLOAD_FOLDER=root / "exports",
            WORDCLOUD_FOLDER=root / "images",
        )
        config.start()
        self.addCleanup(config.stop)
        self.client = app.test_client()

    def generated_files(self, response):
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        image_url = re.search(r'src="(/wordcloud/[^"]+)"', body).group(1)
        excel_url = re.search(r'href="(/download/[^"]+)"', body).group(1)
        with self.client.get(image_url) as image:
            self.assertEqual(image.status_code, 200)
            self.assertEqual(Image.open(BytesIO(image.data)).format, "PNG")
        with self.client.get(excel_url) as excel:
            self.assertEqual(excel.status_code, 200)
            self.assertIn("attachment", excel.headers["content-disposition"])
            return pd.read_excel(BytesIO(excel.data), sheet_name=None)

    def test_demo_completes_without_fetch_and_exports_both_files(self):
        with patch("app.requests.get", side_effect=AssertionError("demo contacted the network")):
            self.assertEqual(self.client.get("/").status_code, 200)
            response = self.client.post("/", data={"source": "demo"})
        sheets = self.generated_files(response)
        self.assertIn("naturen", set(sheets["Ordfrekvens"]["Ord"]))

    def test_webpage_path_with_fictional_html_keeps_exclusion_metadata(self):
        html = "<p>skog skog fjell eng innsjø</p><script>hemmelig</script>"
        with patch("app.requests.get") as fetch:
            fetch.return_value.text = html
            response = self.client.post(
                "/", data={"url": "https://example.test", "exclude_words": "fjell,eng,innsjø"}
            )
            fetch.assert_called_once_with("https://example.test", timeout=12)
            fetch.return_value.raise_for_status.assert_called_once()
        sheets = self.generated_files(response)
        self.assertEqual(sheets["Ordfrekvens"].to_dict("records"), [{"Ord": "skog", "Frekvens": 2}])
        self.assertEqual(set(sheets["Metadata"]["Ekskluderte ord"]), {"eng", "fjell", "innsjø"})

    def test_empty_words_returns_clear_validation_error(self):
        with patch("app.fetch_webpage_text", return_value="the and på"):
            response = self.client.post("/", data={"url": "https://example.test"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Fant ingen ord", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
