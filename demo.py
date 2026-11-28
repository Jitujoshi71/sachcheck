#!/usr/bin/env python3
"""SachCheck demo — 4 real examples, run:  python demo.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sachcheck import build_seed, text_check  # noqa: E402

ROOT = Path(__file__).resolve().parent


def main() -> None:
    seed = ROOT / "data" / "false_claims.json"
    if not seed.exists():
        print("Seed database ban rahi hai (pehli baar)...")
        build_seed.build()
    checker = text_check.TextChecker(seed)
    print(f"Database me debunked claims: {len(checker.claims)}\n")

    import json

    with open(seed, encoding="utf-8") as f:
        claims = json.load(f)

    examples = [
        ("1. Bilkul wahi jhootha daava (database se)", claims[5]["claim"] + " " + claims[5]["text"][:200]),
        ("2. Wahi daava, thode badle hue shabdon me", " ".join(claims[12]["claim"].split()[1:]) + " " + claims[12]["text"][:150]),
        ("3. Aam baat — is par koi fact-check nahi hai", "Kal subah mere ghar ke paas wali dukaan par taaze samose mil rahe the, bahut swadisht lage."),
        ("4. Hindi me jhootha daava (database se)", claims[100]["claim"]),
    ]
    for title, text in examples:
        print("=" * 70)
        print(title)
        print("Input:", text[:160])
        res = checker.check(text)
        print("Verdict:", res["verdict"].upper(), "| score:", res["score"])
        for m in res["matches"]:
            print(f"  -> {m['claim'][:100]} | {m['source']} | {m['url'][:80]}")
        if not res["matches"]:
            print("  ->", res["reason"])


if __name__ == "__main__":
    main()
