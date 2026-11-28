"""Image checker: perceptual hashing (aHash + dHash) with Pillow only.

Most viral fake photos are NOT new — they are old photos reused in a
wrong context (different place, different year, different event).
A perceptual hash stays nearly the same when an image is resized or
re-compressed, so a photo can be matched against a database of known
fake images even after it has been forwarded and re-encoded many
times. (Note: a heavy crop that changes the composition can change
the hash — that is a known limit of aHash/dHash.)

The hash database (data/image_hashes.json) starts EMPTY — the
mechanism is ready, the data is filled in as fact-check articles are
processed. See README roadmap.
"""

import json
from pathlib import Path

from PIL import Image

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "image_hashes.json"


def _pixels(image: Image.Image, width: int, height: int) -> list[int]:
    gray = image.convert("L").resize((width, height), Image.LANCZOS)
    return list(gray.getdata())


def ahash(image: Image.Image, size: int = 8) -> int:
    """Average hash: 64-bit int from an 8x8 grayscale thumbnail."""
    px = _pixels(image, size, size)
    mean = sum(px) / len(px)
    bits = 0
    for p in px:
        bits = (bits << 1) | (1 if p > mean else 0)
    return bits


def dhash(image: Image.Image, size: int = 8) -> int:
    """Difference hash: 64-bit int from left-right brightness changes."""
    px = _pixels(image, size + 1, size)
    bits = 0
    for row in range(size):
        for col in range(size):
            left = px[row * (size + 1) + col]
            right = px[row * (size + 1) + col + 1]
            bits = (bits << 1) | (1 if left > right else 0)
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


class ImageHashDB:
    """JSON-backed database of perceptual hashes of known fake images."""

    def __init__(self, path: str | Path = DEFAULT_DB):
        self.path = Path(path)
        self.entries: list[dict] = []
        if self.path.exists():
            with open(self.path, encoding="utf-8") as f:
                self.entries = json.load(f)

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.entries, f, ensure_ascii=False, indent=1)

    def add(self, image_path: str | Path, label: str, source: str = "", url: str = "", note: str = "") -> dict:
        with Image.open(image_path) as img:
            entry = {
                "ahash": ahash(img),
                "dhash": dhash(img),
                "label": label,
                "source": source,
                "url": url,
                "note": note,
                "file": str(image_path),
            }
        self.entries.append(entry)
        return entry

    def check(self, image_path: str | Path, max_distance: int = 6) -> dict:
        """Return the closest known fake image, if within max_distance.

        Distance = hamming(aHash) + hamming(dHash); a small distance
        means the photo is (nearly) the same picture.
        """
        with Image.open(image_path) as img:
            a, d = ahash(img), dhash(img)
        best = None
        for e in self.entries:
            dist = hamming(a, e["ahash"]) + hamming(d, e["dhash"])
            if best is None or dist < best["distance"]:
                best = {"distance": dist, "entry": e}
        if best and best["distance"] <= max_distance:
            return {
                "verdict": "false",
                "reason": "ye photo pehle kisi galat context me use ho chuki hai.",
                "distance": best["distance"],
                "match": best["entry"],
            }
        return {
            "verdict": "unknown",
            "reason": "is photo ka hash database me kisi known fake photo se nahi mila.",
            "distance": best["distance"] if best else None,
            "match": None,
        }
