"""WhatsApp bot webhook for SachCheck.

User forwards a message/photo to the WhatsApp number, the bot replies
with the verdict (FALSE / UNKNOWN + source link).

Supports both ways of receiving WhatsApp messages:
  1. Twilio WhatsApp Sandbox / Twilio API — form-encoded POST.
     Reply is TwiML XML; Twilio delivers it back to the user.
  2. Meta WhatsApp Cloud API — JSON POST + GET verification handshake.
     Reply is sent with a Graph API call (needs WHATSAPP_TOKEN).

Setup (both providers): see docs/whatsapp-setup.md.
No account, phone number or server is created by this code — it only
handles the webhook once you point Twilio/Meta at your server.
"""

import os
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from flask import Blueprint, request

from sachcheck import image_check, text_check

whatsapp_bp = Blueprint("whatsapp", __name__)

_GRAPH_VERSION = "v19.0"


def _verdict_text(res: dict, kind: str) -> str:
    if res["verdict"] == "false":
        lines = ["❌ *FALSE* — ye daava pehle se debunk ho chuka hai."]
        for m in res.get("matches", []):
            lines.append(f"Daava: {m['claim']}")
            lines.append(f"Source: {m['source']}")
            if m.get("url"):
                lines.append(f"Link: {m['url']}")
        if kind == "image":
            lines.append(f"(Photo match, distance {res.get('distance')})")
        return "\n".join(lines)
    return (
        "❓ *UNKNOWN* — is daave ke baare me database me kuchh nahi mila.\n"
        "Iska matlab ye nahi ki ye sach hai. Kripya forward karne se pehle "
        "kisi bharosemand source se jaanch lein."
    )


def _check_text(text: str) -> str:
    try:
        checker = text_check.default_checker()
    except FileNotFoundError:
        return "⚠️ SachCheck ka database abhi taiyaar nahi hai. Admin se sampark karein."
    return _verdict_text(checker.check(text), "text")


def _check_image_file(path: str) -> str:
    db = image_check.ImageHashDB()
    if not db.entries:
        return (
            "❓ *UNKNOWN* — photo hash database abhi khaali hai, isliye photo "
            "check nahi ho payi. Text wale forward bhejkar dekho."
        )
    return _verdict_text(db.check(path), "image")


# ---------------------------------------------------------------- Twilio
def _twilio_download(url: str) -> str:
    """Download Twilio media (needs account SID + auth token). Returns temp path."""
    sid = os.environ.get("TWILIO_ACCOUNT_SID", "")
    token = os.environ.get("TWILIO_AUTH_TOKEN", "")
    req = urllib.request.Request(url)
    if sid and token:
        import base64

        creds = base64.b64encode(f"{sid}:{token}".encode()).decode()
        req.add_header("Authorization", f"Basic {creds}")
    suffix = Path(urllib.parse.urlparse(url).path).suffix or ".jpg"
    fd, tmp = tempfile.mkstemp(suffix=suffix)
    with urllib.request.urlopen(req, timeout=30) as resp, os.fdopen(fd, "wb") as out:
        out.write(resp.read())
    return tmp


def _handle_twilio() -> tuple[str, int]:
    body = (request.form.get("Body") or "").strip()
    media_url = request.form.get("MediaUrl0", "")
    if media_url:
        try:
            tmp = _twilio_download(media_url)
            try:
                reply = _check_image_file(tmp)
            finally:
                os.unlink(tmp)
        except Exception as e:  # noqa: BLE001 - user-facing error, keep the bot alive
            reply = f"⚠️ Photo download nahi ho payi: {e}"
    elif body:
        reply = _check_text(body)
    else:
        reply = "Namaste! SachCheck par forward bhejo — main batata hoon ki ye pehle debunk hua hai ya nahi."
    twiml = f'<?xml version="1.0" encoding="UTF-8"?><Response><Message>{_xml_escape(reply)}</Message></Response>'
    return twiml, 200


def _xml_escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# ------------------------------------------------------- Meta Cloud API
def _meta_download(media_id: str) -> str:
    token = os.environ.get("WHATSAPP_TOKEN", "")
    headers = {"Authorization": f"Bearer {token}"}
    meta_url = f"https://graph.facebook.com/{_GRAPH_VERSION}/{media_id}"
    req = urllib.request.Request(meta_url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        import json

        media_url = json.load(resp)["url"]
    req = urllib.request.Request(media_url, headers=headers)
    fd, tmp = tempfile.mkstemp(suffix=".jpg")
    with urllib.request.urlopen(req, timeout=30) as resp, os.fdopen(fd, "wb") as out:
        out.write(resp.read())
    return tmp


def _meta_send(to: str, text: str) -> None:
    token = os.environ.get("WHATSAPP_TOKEN", "")
    phone_id = os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "")
    if not token or not phone_id:
        raise ValueError("WHATSAPP_TOKEN / WHATSAPP_PHONE_NUMBER_ID env var nahi mile.")
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text},
    }
    req = urllib.request.Request(
        f"https://graph.facebook.com/{_GRAPH_VERSION}/{phone_id}/messages",
        data=__import__("json").dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        resp.read()


def _handle_meta() -> tuple[str, int]:
    data = request.get_json(force=True, silent=True) or {}
    try:
        value = data["entry"][0]["changes"][0]["value"]
        msg = value["messages"][0]
        sender = msg["from"]
        if msg.get("type") == "text":
            reply = _check_text(msg["text"]["body"])
        elif msg.get("type") == "image":
            tmp = _meta_download(msg["image"]["id"])
            try:
                reply = _check_image_file(tmp)
            finally:
                os.unlink(tmp)
        else:
            reply = "Sirf text ya photo wale forward check kar sakta hoon."
        _meta_send(sender, reply)
    except (KeyError, IndexError, ValueError, urllib.error.URLError) as e:
        # Bad payload / missing token / Meta API error — acknowledge so
        # Meta stops retrying; the failure is visible in server logs.
        print(f"SachCheck WhatsApp error: {e}")
    return "ok", 200


@whatsapp_bp.route("/whatsapp", methods=["GET", "POST"])
def whatsapp_webhook():
    # Meta verification handshake (GET with hub.* params).
    if request.method == "GET":
        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge", "")
        if mode == "subscribe" and token == os.environ.get("WHATSAPP_VERIFY_TOKEN", ""):
            return challenge, 200
        return "verification failed", 403
    # Twilio sends form data; Meta sends JSON.
    if request.is_json:
        return _handle_meta()
    return _handle_twilio()
