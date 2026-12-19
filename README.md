# Mahadhan Invoice Rewards

Phase 1 of the WhatsApp-enabled invoice claim platform for Mahadhan / Deepak Fertilisers.

This project is a Python application (FastAPI, SQLAlchemy, SQLite, Jinja).

## What works now

- Farmer claim page at `/claim` (WhatsApp or influencer `ref`)
- Mobile OTP (dev code `123456`) with SMS provider hook
- Invoice upload + OCR (Gemini when `GEMINI_API_KEY` is set; stub otherwise)
- Fraud signals: bad PIN, tiny file, rapid resubmits, high amount
- Mock Mahadhan point credit with transaction id
- WhatsApp outbox (welcome + credit confirmation logged)
- Admin login (`mahadhan-admin`) with protected dashboard / review
- Influencer leaderboard
- WhatsApp webhook stub at `/api/whatsapp/webhook`

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m app.seed
python run.py
```

Open:

- http://localhost:8000
- http://localhost:8000/claim?source=whatsapp
- http://localhost:8000/claim?ref=INF001
- http://localhost:8000/admin/login (password: `mahadhan-admin`)

## Demo tips

1. Upload any image/PDF. In local dev, OTP `123456` is issued automatically on submit.
2. Name a file with `blurry` or `review` to force manual review (stub mode).
3. Name a file with `reject` or `invalid` to force rejection (stub mode).
4. Submit the same invoice number twice to see duplicate blocking (same file name + size produces the same stub invoice number).
5. Add `GEMINI_API_KEY` to `.env` and restart to read real invoice photos. Admin detail shows `OCR gemini` or `OCR stub`.

## Spec

See `prd/invoice-rewards-concept-note.md`.
