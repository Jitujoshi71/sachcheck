"""Build the seed database of debunked (False) claims.

Reads data/train.json (BharatGather) and keeps only REAL, scraped
records labelled False (label == 0). Synthetic records whose source
starts with 'Generated_' and 'youtube transcript' rows are excluded —
a truth-checker must not treat generated text as ground truth.

Output: data/false_claims.json — one record per claim:
    {id, claim (headline), text, source, url, language}
"""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"


def build() -> list[dict]:
    with open(DATA / "train.json", encoding="utf-8") as f:
        records = json.load(f)

    seen: set[str] = set()
    claims: list[dict] = []
    skipped_synthetic = 0
    for r in records:
        if r.get("label") != 0:
            continue
        src = str(r.get("src", ""))
        if src.startswith("Generated_") or src == "youtube transcript":
            skipped_synthetic += 1
            continue
        headline = str(r.get("headline", "")).strip()
        if not headline:
            continue
        key = headline.lower()
        if key in seen:
            continue
        seen.add(key)
        claims.append(
            {
                "id": r.get("id"),
                "claim": headline,
                "text": str(r.get("training_text", "")).strip(),
                "source": src,
                "url": r.get("url", ""),
                "language": r.get("language", ""),
            }
        )

    out = DATA / "false_claims.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(claims, f, ensure_ascii=False, indent=1)
    print(f"kul False records: {sum(1 for r in records if r.get('label') == 0)}")
    print(f"synthetic (hata diye): {skipped_synthetic}")
    print(f"seed claims likhe: {len(claims)} -> {out} ({out.stat().st_size // 1024} KB)")
    return claims


if __name__ == "__main__":
    build()
