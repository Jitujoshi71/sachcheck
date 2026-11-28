"""Tests for SachCheck — run:  python -m unittest discover -s tests -v"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw  # noqa: E402

from sachcheck import build_seed, image_check, text_check  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def _ensure_seed():
    seed = ROOT / "data" / "false_claims.json"
    if not seed.exists():
        build_seed.build()
    with open(seed, encoding="utf-8") as f:
        return json.load(f)


class TestTextChecker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.claims = _ensure_seed()
        cls.checker = text_check.TextChecker(ROOT / "data" / "false_claims.json")

    def test_exact_false_claim_matches(self):
        """A known debunked claim, word for word, must be flagged FALSE."""
        claim = self.claims[10]["claim"] + " " + self.claims[10]["text"][:200]
        res = self.checker.check(claim)
        self.assertEqual(res["verdict"], "false")
        self.assertGreaterEqual(res["score"], 0.5)

    def test_paraphrase_matches(self):
        """Same claim, reworded a little, must still be flagged FALSE."""
        claim = self.claims[25]
        words = claim["claim"].split()
        # drop a couple of filler words, keep the core claim
        paraphrase = " ".join(w for w in words if w.lower() not in {"the", "a", "an", "of", "in"})
        res = self.checker.check(paraphrase + " " + claim["text"][:150])
        self.assertEqual(res["verdict"], "false")

    def test_unrelated_returns_unknown(self):
        """A normal, unrelated sentence must NOT be flagged false."""
        res = self.checker.check(
            "Kal subah mere ghar ke paas wali dukaan par taaze samose mil rahe the, bahut swadisht lage."
        )
        self.assertEqual(res["verdict"], "unknown")

    def test_tiny_message_returns_unknown(self):
        res = self.checker.check("Jai Hind")
        self.assertEqual(res["verdict"], "unknown")


class TestImageChecker(unittest.TestCase):
    def setUp(self):
        self.tmp = ROOT / "tests" / "_tmp"
        self.tmp.mkdir(exist_ok=True)
        # Original: red square with a white circle.
        img = Image.new("RGB", (200, 200), "red")
        d = ImageDraw.Draw(img)
        d.ellipse([50, 50, 150, 150], fill="white")
        img.save(self.tmp / "orig.png")
        # Near-duplicate: same picture, resized + re-saved as low-quality
        # JPEG (exactly what happens when a photo is re-forwarded).
        img.resize((120, 120)).save(self.tmp / "copy.jpg", quality=60)
        # Different picture: blue square.
        Image.new("RGB", (200, 200), "blue").save(self.tmp / "other.png")

    def test_near_duplicate_matches(self):
        db = image_check.ImageHashDB(self.tmp / "hashes.json")
        db.add(self.tmp / "orig.png", label="Fake: old photo reused", source="test")
        res = db.check(self.tmp / "copy.jpg")
        self.assertEqual(res["verdict"], "false")
        self.assertLessEqual(res["distance"], 6)

    def test_different_image_no_match(self):
        db = image_check.ImageHashDB(self.tmp / "hashes.json")
        db.add(self.tmp / "orig.png", label="Fake: old photo reused", source="test")
        res = db.check(self.tmp / "other.png")
        self.assertEqual(res["verdict"], "unknown")


class TestWhatsAppWebhook(unittest.TestCase):
    """Webhook tests — no real WhatsApp needed, Flask test client only."""

    @classmethod
    def setUpClass(cls):
        _ensure_seed()
        import app as webapp  # noqa: E402

        cls.client = webapp.app.test_client()

    def test_twilio_false_claim(self):
        claim = _ensure_seed()[10]["claim"]
        res = self.client.post("/whatsapp", data={"Body": claim + " " + _ensure_seed()[10]["text"][:200]})
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"FALSE", res.data)

    def test_twilio_unknown_message(self):
        res = self.client.post(
            "/whatsapp",
            data={"Body": "Kal subah mere ghar ke paas wali dukaan par taaze samose mil rahe the."},
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"UNKNOWN", res.data)

    def test_twilio_empty_body(self):
        res = self.client.post("/whatsapp", data={})
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Namaste", res.data)

    def test_meta_verification_ok(self):
        import os

        os.environ["WHATSAPP_VERIFY_TOKEN"] = "test-token"
        res = self.client.get(
            "/whatsapp?hub.mode=subscribe&hub.verify_token=test-token&hub.challenge=abc123"
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data, b"abc123")

    def test_meta_verification_wrong_token(self):
        res = self.client.get(
            "/whatsapp?hub.mode=subscribe&hub.verify_token=galat&hub.challenge=abc123"
        )
        self.assertEqual(res.status_code, 403)


if __name__ == "__main__":
    unittest.main()
