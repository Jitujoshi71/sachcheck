#!/usr/bin/env python3
"""SachCheck CLI — check a WhatsApp forward before you believe it.

Usage:
    python sachcheck.py "message yahan likho"
    python sachcheck.py --image photo.jpg
    python sachcheck.py --live "claim text here"     # Google Fact Check API
    python sachcheck.py --rebuild                    # seed database dobara banao
"""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sachcheck import build_seed, factcheck_api, image_check, text_check  # noqa: E402


def _print_text_result(res: dict) -> None:
    if res["verdict"] == "false":
        print("❌ VERDICT: FALSE — ye daava pehle se debunk ho chuka hai.")
        for m in res["matches"]:
            print(f"\n   Match score: {m['score']}")
            print(f"   Daava: {m['claim']}")
            print(f"   Source: {m['source']}")
            if m["url"]:
                print(f"   Link: {m['url']}")
    else:
        print("❓ VERDICT: UNKNOWN — " + res["reason"])
        print("   Iska matlab ye nahi ki ye sach hai. --live se live check karo.")


def _print_image_result(res: dict) -> None:
    if res["verdict"] == "false":
        print("❌ VERDICT: FALSE — ye photo pehle kisi galat context me use ho chuki hai.")
        m = res["match"]
        print(f"   Distance: {res['distance']} (0 = bilkul wahi photo)")
        print(f"   Label: {m['label']}")
        if m.get("source"):
            print(f"   Source: {m['source']}")
        if m.get("url"):
            print(f"   Link: {m['url']}")
    else:
        print("❓ VERDICT: UNKNOWN — " + res["reason"])


def main() -> int:
    ap = argparse.ArgumentParser(description="SachCheck — forward check karo, phir bharosa karo.")
    ap.add_argument("text", nargs="?", help="check karne wala message")
    ap.add_argument("--image", help="check karne wali photo ka path")
    ap.add_argument("--live", action="store_true", help="Google Fact Check API se live check")
    ap.add_argument("--rebuild", action="store_true", help="seed database dobara banao")
    ap.add_argument("--threshold", type=float, default=0.30, help="text match threshold (default 0.30)")
    args = ap.parse_args()

    if args.rebuild:
        build_seed.build()
        return 0

    if args.image:
        db = image_check.ImageHashDB()
        if not db.entries:
            print("Note: image hash database abhi khaali hai — mechanism taiyaar hai, data bharna baaki hai.")
        _print_image_result(db.check(args.image))
        return 0

    if not args.text:
        ap.print_help()
        return 1

    if args.live:
        key = os.environ.get("FACTCHECK_API_KEY", "")
        try:
            claims = factcheck_api.search_claims(args.text, key)
        except ValueError as e:
            print(f"Live check nahi ho paya: {e}")
            return 1
        if not claims:
            print("❓ LIVE: is daave par koi published fact-check nahi mila.")
            return 0
        print(f"✅ LIVE: {len(claims)} fact-check mile:")
        for c in claims:
            print(f"\n   Daava: {c['text']}")
            for r in c["reviews"]:
                print(f"   - {r['publisher']}: {r['rating']} ({r['url']})")
        return 0

    checker = text_check.default_checker(threshold=args.threshold)
    _print_text_result(checker.check(args.text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
