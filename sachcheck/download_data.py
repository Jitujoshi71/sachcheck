"""Download the BharatGather fact-check dataset from Hugging Face.

Source: l3cube-pune/BharatGather — 10,626 records scraped from five
Indian fact-checking platforms (Alt News, The Quint/WebQoof, BOOM,
Factly, NewsMeter), labelled True (1) / False (0).
"""

import urllib.request
from pathlib import Path

BASE = "https://huggingface.co/datasets/l3cube-pune/BharatGather/resolve/main/"
FILES = ["train.json", "test.json"]


def main() -> None:
    data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        dest = data_dir / name
        if dest.exists():
            print(f"pehle se hai: {dest} ({dest.stat().st_size // 1024} KB)")
            continue
        print(f"download ho raha hai: {name} ...")
        urllib.request.urlretrieve(BASE + name, dest)
        print(f"ho gaya: {dest} ({dest.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
