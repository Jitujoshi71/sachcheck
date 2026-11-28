# SachCheck — सच चेक ✅

**WhatsApp forward par bharosa karne se pehle, use check karo.**

SachCheck ek free, open-source tool hai jo batata hai ki koi message, photo ya video **pehle se debunk (jhooth sabit) ho chuka hai ya nahi** — Hindi aur Hinglish me.

> ⚠️ Imaandaari se: ye tool misinformation ki samasya ko poori tarah khatm nahi karta — aisa koi tool aaj tak nahi bana. Ye ek practical madad hai: jo jhooth pehle pakda ja chuka hai, use dobara failne se rokna.

## Samasya

- India me WhatsApp ke **53.5 crore users** hain; sirf political communication ke liye **50 lakh se zyada groups** chalte hain.
- World Economic Forum ki 2024 report me India ko duniya bhar me misinformation ka **sabse zyada risk** wala desh bataya gaya.
- BBC ki analysis ke mutabiq 2017–18 me social media ki afwaahon se kam se kam **31 hatyaayein** hui.
- WhatsApp ke messages end-to-end encrypted hain — khud WhatsApp bhi unhe dekh nahi sakta. Isliye rokne ka ek hi tareeka hai: **user khud check kare, forward karne se pehle.**

## Kaise kaam karta hai

1. **Text check (offline, bina API key)** — Tumhara message Bharat ke fact-checkers (Alt News, BOOM, Factly, The Quint/WebQoof, NewsMeter) ke debunk kiye hue daavon se milaya jata hai. Match mile to verdict **FALSE** + source link.
2. **Image check (offline)** — Photo ka perceptual hash (aHash + dHash) nikaal kar dekha jata hai ki ye photo pehle kisi galat context me use hui thi ya nahi. Zyadaatar viral fake photos purani hoti hain, nayi nahi.
3. **Live check (Google Fact Check API)** — Duniya bhar ke 100+ fact-checkers ke published fact-checks me search. Free hai (10,000 queries/day) — bas ek free API key chahiye.

**Important:** Database me na milna ka matlab ye **nahi** ki khabar sach hai. Matlab sirf itna hai ki ye daava abhi tak debunk nahi hua. "Unknown" ko "True" mat samajhna.

## Data sources

- **BharatGather dataset** (Hugging Face: `l3cube-pune/BharatGather`) — Bharat ke 5 fact-checking platforms se 10,626 records. Is repo me sirf **asli (non-synthetic), label=0 (False)** wale records seed data ke roop me hain.
- **Google Fact Check Tools API** — live lookups ke liye (`factchecktools.googleapis.com`).

## Setup

```bash
git clone https://github.com/Jitujoshi71/sachcheck.git
cd sachcheck
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Seed database banao (BharatGather dataset download hota hai, ~75 MB)
python -m sachcheck.download_data
python -m sachcheck.build_seed
```

## Usage

### Command line

```bash
# Text check karo
python sachcheck.py "सरकार ने सभी के खाते में 15 लाख भेजने का ऐलान किया"

# Photo check karo
python sachcheck.py --image photo.jpg

# Live check (Google Fact Check API — FACTCHECK_API_KEY env var chahiye)
FACTCHECK_API_KEY=AIza... python sachcheck.py --live "claim text here"
```

### Web app

```bash
python app.py
# phir browser me kholo: http://127.0.0.1:5000
```

Text paste karo ya photo upload karo — verdict, match score, source aur link milega.

## WhatsApp bot

Bot ka code taiyaar hai — user number par forward bheje, bot verdict bhejega.
Setup (Twilio Sandbox ya Meta Cloud API + free hosting): [docs/whatsapp-setup.md](docs/whatsapp-setup.md)

```bash
# Local test — Twilio jaisa message simulate karo
curl -X POST http://127.0.0.1:5000/whatsapp \
  -d "Body=Government Announces Nationwide Crackdown on Fraudulent Hindu Godmen"
```

Account (Twilio/Meta) aur server deploy tumhe karna hoga — code kuchh bhi
khud se create nahi karta.

## Google Fact Check API key (free, 2 minute)

1. https://console.cloud.google.com/apis/credentials par jao
2. Apna project chuno (ya naya banao) → **Create Credentials → API key**
3. **Fact Check Tools API** ko enable karo
4. Key ko `.env` file me rakho (kabhi repo me commit mat karo):
   ```
   FACTCHECK_API_KEY=AIza...
   ```

## Roadmap

- [x] WhatsApp bot (code + setup guide taiyaar — Twilio/Meta account aur deploy tumhe karna hai)
- [ ] Hindi/Hinglish coverage badhao (abhi seed data me sirf ~286 Hindi records hain)
- [ ] Fact-check articles se fake-image hash database banao
- [ ] Browser extension — kisi bhi page par claim select karke check karo
- [ ] Community reporting — users naye debunked claims submit kar sakein

## Limitations

- Local database sirf wahi daave jaanta hai jo pehle debunk hue hain. Naya jhooth pehli baar hamesha "unknown" aayega.
- Text matching paraphrase par kaam karta hai, lekin bahut chhote ya bahut badle hue messages par chook sakta hai.
- Image check ke liye hash database abhi khaali hai — mechanism taiyaar hai, data bharna baaki hai.
- Ye tool kisi bhi fact-checker ya sarkar se judaa nahi hai; verdict hamesha source link ke saath aata hai, khud bhi padh lo.

## License

MIT License — see [LICENSE](LICENSE).
