import io
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image

from app import create_app


class BoardTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "board.sqlite"
        self.client = create_app(self.path).test_client()

    def fields(self, **overrides):
        tomorrow = datetime.now(ZoneInfo("Asia/Tokyo")) + timedelta(days=1)
        return {
            "category": "help",
            "title": "看板を運びたい",
            "body": "手伝いをお願いします。",
            "deadline": tomorrow.strftime("%Y-%m-%dT%H:%M"),
            **overrides,
        }

    def test_static_page_and_status(self):
        response = self.client.get("/demo/", buffered=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("文化祭ヘルプボード".encode(), response.data)
        self.assertEqual(self.client.get("/api/posts").json["posts"], [])

    def test_post_survives_a_new_app_instance(self):
        response = self.client.post("/api/posts", data=self.fields())
        self.assertEqual(response.status_code, 201)
        another_client = create_app(self.path).test_client()
        self.assertEqual(another_client.get("/api/posts").json["posts"], [response.json["post"]])

    def test_invalid_category_deadline_and_image(self):
        for extra in (
            {"category": "unknown"},
            {"deadline": "2026-99-99T17:00"},
            {"image": (io.BytesIO(b"not an image"), "bad.png")},
        ):
            response = self.client.post("/api/posts", data=self.fields(**extra))
            self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get("/api/posts").json["posts"], [])

    def test_upload_is_reencoded_and_served_as_webp(self):
        image = io.BytesIO()
        Image.new("RGB", (12, 12), "#f9dc62").save(image, "PNG")
        image.seek(0)
        response = self.client.post("/api/posts", data=self.fields(image=(image, "poster.png")))
        self.assertEqual(response.status_code, 201)
        download = self.client.get(response.json["post"]["imageUrl"], buffered=True)
        self.assertEqual(download.mimetype, "image/webp")
        self.assertEqual(Image.open(io.BytesIO(download.data)).size, (12, 12))


if __name__ == "__main__":
    unittest.main()
