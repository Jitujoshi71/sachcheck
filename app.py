#!/usr/bin/env python3
"""SachCheck web app — paste a forward, upload a photo, get a verdict.

Run:  python app.py   ->  http://127.0.0.1:5000
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from flask import Flask, jsonify, request  # noqa: E402

from sachcheck import factcheck_api, image_check, text_check  # noqa: E402
from sachcheck.whatsapp_bot import whatsapp_bp  # noqa: E402

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB uploads
app.register_blueprint(whatsapp_bp)

PAGE = """<!doctype html>
<html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SachCheck — सच चेक</title>
<style>
body{font-family:system-ui,sans-serif;max-width:640px;margin:40px auto;padding:0 16px;color:#222}
h1{font-size:28px} .sub{color:#666;margin-top:-10px}
textarea{width:100%;height:110px;padding:10px;font-size:16px}
button{padding:10px 22px;font-size:16px;cursor:pointer;margin-top:8px}
.card{border:1px solid #ccc;border-radius:8px;padding:14px;margin-top:16px}
.false{border-color:#c00;background:#fff5f5} .unknown{border-color:#a80;background:#fffdf0}
small{color:#666}
</style></head><body>
<h1>✅ SachCheck</h1>
<p class="sub">WhatsApp forward par bharosa karne se pehle, use check karo.</p>
<form method="post" action="/check" enctype="multipart/form-data">
<textarea name="text" placeholder="Yahan forward wala message paste karo..."></textarea><br>
<input type="file" name="image" accept="image/*">
<label><input type="checkbox" name="live" value="1"> Live check (Google Fact Check API)</label><br>
<button type="submit">Check karo</button>
</form>
{result}
<p><small>Database me na milna ka matlab ye nahi ki khabar sach hai.
Verdict hamesha source link ke saath aata hai — khud bhi padh lo.</small></p>
</body></html>"""

_checker = None


def get_checker():
    global _checker
    if _checker is None:
        _checker = text_check.default_checker()
    return _checker


def _render(res, kind):
    if kind == "text":
        if res["verdict"] == "false":
            rows = "".join(
                f"<p><b>Score:</b> {m['score']}<br><b>Daava:</b> {m['claim']}<br>"
                f"<b>Source:</b> {m['source']}<br>"
                + (f"<a href=\"{m['url']}\" target=\"_blank\">Fact-check padho</a>" if m["url"] else "")
                + "</p>"
                for m in res["matches"]
            )
            return f'<div class="card false"><h2>❌ FALSE</h2><p>{res["reason"]}</p>{rows}</div>'
        return f'<div class="card unknown"><h2>❓ UNKNOWN</h2><p>{res["reason"]}</p></div>'
    if res["verdict"] == "false":
        m = res["match"]
        return (
            f'<div class="card false"><h2>❌ FALSE</h2><p>{res["reason"]}</p>'
            f"<p><b>Distance:</b> {res['distance']} (0 = bilkul wahi photo)<br>"
            f"<b>Label:</b> {m['label']}</p></div>"
        )
    return f'<div class="card unknown"><h2>❓ UNKNOWN</h2><p>{res["reason"]}</p></div>'


@app.route("/", methods=["GET"])
def index():
    return PAGE.replace("{result}", "")


@app.route("/check", methods=["POST"])
def check():
    text = (request.form.get("text") or "").strip()
    live = request.form.get("live") == "1"
    f = request.files.get("image")
    if f and f.filename:
        tmp = Path("/tmp") / ("sachcheck_" + f.filename)
        f.save(tmp)
        try:
            res = image_check.ImageHashDB().check(tmp)
        finally:
            tmp.unlink(missing_ok=True)
        return PAGE.replace("{result}", _render(res, "image"))
    if not text:
        return PAGE.replace("{result}", '<div class="card unknown"><p>Pehle koi message paste karo ya photo upload karo.</p></div>')
    if live:
        try:
            claims = factcheck_api.search_claims(text, os.environ.get("FACTCHECK_API_KEY", ""))
        except ValueError as e:
            return PAGE.replace("{result}", f'<div class="card unknown"><p>Live check nahi ho paya: {e}</p></div>')
        if not claims:
            return PAGE.replace("{result}", '<div class="card unknown"><h2>❓ UNKNOWN</h2><p>Is daave par koi published fact-check nahi mila.</p></div>')
        rows = ""
        for c in claims:
            for r in c["reviews"]:
                rows += f"<p><b>{r['publisher']}:</b> {r['rating']}<br><a href=\"{r['url']}\" target=\"_blank\">{r['title']}</a></p>"
        return PAGE.replace("{result}", f'<div class="card false"><h2>✅ LIVE — {len(claims)} fact-check mile</h2>{rows}</div>')
    return PAGE.replace("{result}", _render(get_checker().check(text), "text"))


@app.route("/api/check", methods=["POST"])
def api_check():
    data = request.get_json(force=True, silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"error": "text chahiye"}), 400
    return jsonify(get_checker().check(text))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
