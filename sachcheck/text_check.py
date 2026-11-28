"""Text checker: match a message against known debunked claims.

Pure standard library (no sklearn). TF-IDF over word unigrams +
bigrams and character 4-grams, cosine similarity. Works for Hindi
(Devanagari), Hinglish (Roman) and English.

Verdicts:
  - "false"   — message closely matches a claim that fact-checkers
                already debunked. Source + link are returned.
  - "unknown" — no match in the local database. This does NOT mean the
                message is true — only that this claim has not been
                debunked yet. Use --live for a live API check.
"""

import json
import math
import re
from collections import Counter
from pathlib import Path

# Words that forwards are padded with; they carry no claim content.
BOILERPLATE = {
    "forwarded", "forward", "share", "please", "plz", "urgent", "breaking",
    "breakingnews", "viral", "sach", "jhooth", "dekho", "suniye", "dosto",
    "friends", "group", "whatsapp", "news", "latest", "today", "aaj",
    "bhai", "bhaiyo", "behno", "sabhi", "kripya", "dhyaan", "se", "share",
    "karo", "karen", "jai", "hind",
}

_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_WORD_RE = re.compile(r"[\w\u0900-\u097f]+", re.UNICODE)


def normalize(text: str) -> str:
    """Lowercase, strip URLs/emoji/punctuation, collapse spaces."""
    text = text.lower()
    text = _URL_RE.sub(" ", text)
    text = re.sub(r"[^\w\u0900-\u097f ]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def _features(text: str) -> Counter:
    """Word unigrams + bigrams and char 4-grams, as one feature Counter."""
    norm = normalize(text)
    words = [w for w in _WORD_RE.findall(norm) if w not in BOILERPLATE]
    feats: Counter = Counter()
    for w in words:
        feats["w:" + w] += 1
    for a, b in zip(words, words[1:]):
        feats["w:" + a + " " + b] += 1
    squashed = norm.replace(" ", "")
    for i in range(max(0, len(squashed) - 3)):
        feats["c:" + squashed[i : i + 4]] += 1
    return feats


def _tfidf_vector(feats: Counter, idf: dict[str, float]) -> dict[str, float]:
    vec: dict[str, float] = {}
    for feat, count in feats.items():
        if feat in idf:
            vec[feat] = (1.0 + math.log(count)) * idf[feat]
    norm = math.sqrt(sum(v * v for v in vec.values()))
    if norm == 0:
        return {}
    return {k: v / norm for k, v in vec.items()}


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(k, 0.0) for k, v in a.items())


class TextChecker:
    def __init__(self, claims_path: str | Path, threshold: float = 0.30):
        with open(claims_path, encoding="utf-8") as f:
            self.claims: list[dict] = json.load(f)
        self.threshold = threshold
        # IDF over claim texts (headline + body).
        doc_feats = [_features(c["claim"] + " " + c.get("text", "")) for c in self.claims]
        n = len(doc_feats)
        df: Counter = Counter()
        for feats in doc_feats:
            for feat in feats:
                df[feat] += 1
        self.idf = {f: math.log((n + 1) / (d + 1)) + 1.0 for f, d in df.items()}
        self.doc_vecs = [_tfidf_vector(feats, self.idf) for feats in doc_feats]

    def check(self, text: str, top_n: int = 3) -> dict:
        """Return verdict + best matching debunked claims (if any)."""
        if len(normalize(text).split()) < 3:
            return {
                "verdict": "unknown",
                "reason": "message bahut chhota hai — check karne ke liye kam se kam 3 shabd chahiye.",
                "score": 0.0,
                "matches": [],
            }
        qvec = _tfidf_vector(_features(text), self.idf)
        if not qvec:
            return {"verdict": "unknown", "reason": "koi pehchanne layak shabd nahi mile.", "score": 0.0, "matches": []}

        scored = sorted(
            ((_cosine(qvec, dv), i) for i, dv in enumerate(self.doc_vecs)),
            reverse=True,
        )
        matches = []
        for score, i in scored[:top_n]:
            if score < self.threshold:
                break
            c = self.claims[i]
            matches.append(
                {
                    "score": round(score, 3),
                    "claim": c["claim"],
                    "source": c["source"],
                    "url": c.get("url", ""),
                }
            )
        if matches:
            return {
                "verdict": "false",
                "reason": "ye daava pehle se debunk ho chuka hai.",
                "score": matches[0]["score"],
                "matches": matches,
            }
        return {
            "verdict": "unknown",
            "reason": "is daave ke baare me database me kuchh nahi mila — iska matlab ye nahi ki ye sach hai.",
            "score": round(scored[0][0], 3) if scored else 0.0,
            "matches": [],
        }


def default_checker(threshold: float = 0.30) -> TextChecker:
    path = Path(__file__).resolve().parent.parent / "data" / "false_claims.json"
    if not path.exists():
        raise FileNotFoundError(
            "Seed database nahi mili. Pehle ye chalao:\n"
            "  python -m sachcheck.download_data\n"
            "  python -m sachcheck.build_seed"
        )
    return TextChecker(path, threshold=threshold)
