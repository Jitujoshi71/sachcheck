"""Live check via the Google Fact Check Tools API.

Free tier: 10,000 queries/day. Searches the ClaimReview data of 100+
fact-checking organisations (Alt News, BOOM, AFP, Reuters, etc.).
Needs a free API key — see README. No key = no live check; the
offline text/image checkers still work.
"""

import json
import urllib.parse
import urllib.request

ENDPOINT = "https://factchecktools.googleapis.com/v1alpha1/claims:search"


def search_claims(query: str, api_key: str, language: str = "hi", page_size: int = 10) -> list[dict]:
    """Search published fact checks. Returns [{text, claimant, claim_date, reviews}]."""
    if not api_key:
        raise ValueError("FACTCHECK_API_KEY nahi mila — README me key banane ke steps dekho.")
    params = {
        "query": query,
        "languageCode": language,
        "pageSize": str(page_size),
        "key": api_key,
    }
    url = ENDPOINT + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "SachCheck/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as e:
        if e.code in (400, 403):
            raise ValueError(f"API key galat ya Fact Check API enable nahi hai (HTTP {e.code}).") from e
        raise ValueError(f"Fact Check API error: HTTP {e.code}") from e

    out = []
    for claim in data.get("claims", []):
        reviews = []
        for r in claim.get("claimReview", []):
            reviews.append(
                {
                    "publisher": r.get("publisher", {}).get("name", ""),
                    "url": r.get("url", ""),
                    "title": r.get("title", ""),
                    "rating": r.get("textualRating", ""),
                    "review_date": r.get("reviewDate", ""),
                }
            )
        out.append(
            {
                "text": claim.get("text", ""),
                "claimant": claim.get("claimant", ""),
                "claim_date": claim.get("claimDate", ""),
                "reviews": reviews,
            }
        )
    return out
