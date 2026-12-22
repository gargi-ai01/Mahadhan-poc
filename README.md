# Mahadhan Invoice Rewards

Phase 1 of the WhatsApp-enabled invoice claim platform for Mahadhan / Deepak Fertilisers.
Spec: [prd/invoice-rewards-concept-note.md](prd/invoice-rewards-concept-note.md).

FastAPI + SQLAlchemy + SQLite on the backend; server-rendered Jinja pages with plain
JavaScript on the frontend.

## Layout

```
backend/
  app/
    main.py          app factory: lifespan, error mapping, routers, static files
    api/             HTTP layer only: validate → call service → typed response
      deps.py        injected settings, DB session, clients, admin guards
      routers/       health, pages, otp, claims, admin, uploads, whatsapp
    services/        business logic (claims pipeline, validation, fraud, review, …)
    clients/         external services with timeouts/retries (Gemini, SMS, Mahadhan)
    prompts/         OCR prompt builders
    schemas/         Pydantic request/response and OCR models
    models/          SQLAlchemy ORM entities
    core/            settings, database, errors, security, templating, clock
    seed.py          schema + reference data (influencers, products)
  tests/             regression tests (stdlib unittest, in-process)
  scripts/           smoke_test.py against a running server
  run.py             dev server
  requirements.txt
  .env.example
frontend/
  templates/         Jinja pages (claim, home, admin dashboard, case page, sign-in)
  static/            styles.css, font.css (Figtree, embedded, OFL.txt), claim.js,
                     admin.js (status filter), review.js (approve / reject)
```

## Frontend

- One stylesheet, no build step, no external font or CDN requests. Figtree is
  embedded in `font.css` under the SIL Open Font License (`OFL.txt`).
- Direction from the taste-skill "audit" style: the case page puts the bill as
  uploaded beside the decision and the checks, so an admin can verify a reading
  against its source.
- Status is shown as a shape plus a word (circle credited, half ring needs review,
  triangle credit failed, square rejected), never by colour alone.
- Template filters live in `backend/app/core/templating.py`: `status_class`,
  `status_label`, `channel_label`, `is_image`, `inr`, `dt`, `ocr_provider`, `upload_url`.
- Checked at 1440, 1024, 768, 390 and 320 px, with reduced motion and 32 px text.

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
cd backend
copy .env.example .env
python run.py
```

Open http://localhost:8000, `/claim?source=whatsapp`, `/claim?ref=INF001`, and
`/admin/login` (dev password `mahadhan-admin`).

## Checks

```bash
cd backend
python -m unittest discover -s tests -v   # in-process, throwaway DB
python scripts/smoke_test.py              # needs `python run.py` running
```

## API (all JSON under `/api/v1`)

| Method | Path | Notes |
|---|---|---|
| POST | `/otp/send`, `/otp/verify` | send / check a mobile OTP |
| POST | `/claims` | multipart claim; returns status, points, transaction id |
| POST | `/admin/login`, `/admin/logout` | admin session cookie |
| POST | `/admin/submissions/{id}/review` | approve or reject a review or credit-failed case |
| GET | `/uploads/{name}` | invoice file, admin only |
| GET/POST | `/whatsapp/webhook` | Meta verification and "Hi" → claim link |
| GET | `/health` | liveness (no `/api/v1` prefix) |

## How a claim is decided

1. Mobile number is collected on the claim form (OTP is currently skipped — scoped
   exception vs PRD BR03; `/api/v1/otp/*` remains available).
2. Invoice stored under a random name; read by Gemini, or by the stub without a key.
3. No eligible product, or a duplicate invoice number → **REJECTED**.
4. Any hard fraud signal (bad PIN, zero amount) → **REJECTED**.
5. Low OCR confidence **or any review signal** (small file, unusual PIN region,
   rapid resubmits, high amount, line totals ≠ invoice total) → **MANUAL_REVIEW**.
6. Otherwise **APPROVED** → credited → **CREDITED**, or **CREDIT_FAILED** if the
   Mahadhan API fails (an admin can retry).

## Demo tips (stub OCR)

- File name containing `blurry` or `review` → manual review.
- File name containing `reject` or `invalid` → rejected (no eligible product).
- Same file name and size twice → duplicate rejected.
- Set `GEMINI_API_KEY` in `backend/.env` to read real invoices. Without it the case
  page warns "Test reader"; if Gemini fails it warns "Automatic reading failed".

## Production guard

With `APP_ENV=production` the app refuses to start unless `ADMIN_PASSWORD` and
`ADMIN_SESSION_SECRET` are changed and long enough, `OTP_DEV_MODE=false`,
`MAHADHAN_API_MOCK=false`, and `WHATSAPP_APP_SECRET` is set.
