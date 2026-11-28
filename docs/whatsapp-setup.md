# SachCheck WhatsApp bot — setup guide

Bot ka code taiyaar hai (`sachcheck/whatsapp_bot.py`, webhook `/whatsapp`) — ye
Twilio aur Meta Cloud API, dono tareekon se kaam karta hai. Account aur
server tumhe banana hoga; code kuchh bhi khud se create nahi karta.

## Option A — Twilio WhatsApp Sandbox (sabse jaldi, testing ke liye)

1. https://www.twilio.com/try-twilio par free account banao (phone verification lagta hai).
2. Console → **Messaging → Try it out → Send a WhatsApp message** → sandbox number milega (jaise `+1 415 523 8886`) aur ek join code (jaise `join <word>`).
3. Apne phone se sandbox number par `join <word>` bhejo — tumhara number sandbox se jud jayega.
4. Server deploy karo (neeche dekho) aur Twilio Console me **Sandbox Settings → WHEN A MESSAGE COMES IN** me apna webhook URL daalo:
   `https://tumhara-server/whatsapp`
5. `.env` me ye daalo (Twilio Console → Account Info se):
   ```
   TWILIO_ACCOUNT_SID=AC...
   TWILIO_AUTH_TOKEN=...
   ```
6. Test: sandbox number par koi forward bhejo — bot verdict bhejega.

Limits: sandbox sirf un numbers ko jawab deta hai jo join kar chuke hain;
production (sabko jawab) ke liye Twilio WhatsApp Sender + Meta approval chahiye.

## Option B — Meta WhatsApp Cloud API (production, free tier)

1. https://developers.facebook.com par app banao → **WhatsApp** product add karo.
2. **API Setup** me ek test phone number milega; **App Settings → WhatsApp →
   API Setup → Webhook** me apna URL daalo: `https://tumhara-server/whatsapp`
   aur ek verify token chuno (koi bhi secret string).
3. `.env` me ye daalo:
   ```
   WHATSAPP_TOKEN=EAA...        # Temporary access token (24 ghante) ya permanent System User token
   WHATSAPP_PHONE_NUMBER_ID=...  # API Setup page par dikhta hai
   WHATSAPP_VERIFY_TOKEN=...    # wahi token jo webhook me daala tha
   ```
4. Test number par message bhejo (pehle **API Setup → Send message** se apna
   number add karna hoga). Production ke liye apna khud ka number add karo aur
   Meta se approval lo.

## Server deploy (koi bhi ek)

Bot ko public URL chahiye (Twilio/Meta tumhare server ko call karte hain).
Sabse aasan free tareeke:

- **Railway** (railway.app): repo connect karo → `python app.py` chalao → public domain milega.
- **Render** (render.com): Web Service → repo → Start Command `python app.py`.
- **PythonAnywhere** (pythonanywhere.com): free tier par Flask app.

Env vars (`.env` ya host ke dashboard me):
```
FACTCHECK_API_KEY=AIza...   # live check ke liye (optional)
WHATSAPP_TOKEN=...          # Meta ke liye
WHATSAPP_PHONE_NUMBER_ID=...
WHATSAPP_VERIFY_TOKEN=...
TWILIO_ACCOUNT_SID=...      # Twilio ke liye
TWILIO_AUTH_TOKEN=...
```

## Local test (bina WhatsApp ke)

```bash
# Twilio jaisa message simulate karo
curl -X POST http://127.0.0.1:5000/whatsapp \
  -d "Body=Government Announces Nationwide Crackdown on Fraudulent Hindu Godmen"
# jawab me TwiML XML me FALSE verdict aayega

# Meta verification simulate karo
curl "http://127.0.0.1:5000/whatsapp?hub.mode=subscribe&hub.verify_token=TEST&hub.challenge=123"
```

## Kya bot nahi karta

- Bot kisi group ko khud se join nahi karta — user ko khud message bhejna padta hai (WhatsApp ki policy).
- End-to-end encryption nahi tootta — bot sirf wahi dekhta hai jo user use bhejta hai.
- Image hash database abhi khaali hai — photo check tabhi kaam karega jab database bharega (roadmap dekho).
