# Handover

_Last updated: 2026-12-19_

## Completed

- Split the project into `backend/` (FastAPI app in the api / services / clients /
  prompts / schemas / models / core layout) and `frontend/` (templates, static).
- Fraud routing: review-severity signals now hold a claim in MANUAL_REVIEW
  (`app/services/fraud.py` `decide`). Previously they were logged and the claim
  was auto-credited.
- Line-total check compares all lines with the invoice total, not only eligible ones.
- CREDIT_FAILED state: a failed Mahadhan credit is recorded and an admin can retry.
- Admin decisions use a conditional UPDATE, so a case cannot be credited twice.
- Security: invoice files are admin-only and stored under random names; OTP
  wrong-attempt limit; OTP codes from `secrets`; admin login rate limit (audit
  table); open-redirect guard on `next`; Gemini key sent in a header; optional
  WhatsApp webhook signature check; production refuses dev credentials and mocks;
  mobile numbers masked in logs; upload type and size bounded.
- Claim page has a real OTP step (production mode could not submit before).
- Dashboard adds farmers, PIN spread, invoice value, product mix, reward points by
  state, exceptions, and a leaderboard ranked by points.
- Times shown in IST; lifespan replaces `on_event`; schema created once at startup.
- JSON API moved to `/api/v1`.
- Frontend redesign (taste-skill "audit" direction): new stylesheet and embedded
  Figtree font (no Google Fonts); plain-language claim page with inline OTP and
  per-field errors; admin dashboard opens on a "Needs a decision" queue, then
  pipeline counts, a filterable claims table (`admin.js`, `?status=` in the URL),
  figures, influencers, outbox; case page shows the bill beside the decision and
  a checks list (eligible product, not claimed before, lines add up, read clearly,
  test/fallback reader, referral conflict). `DashboardData.queue` added for the queue.

## In Progress

- Nothing.

## Next

- Business decisions still open (PRD §11): who may approve reviews (individual admin
  accounts instead of one shared password), whether duplicates are keyed by invoice
  number alone or by dealer + number, and the rule for unreadable invoices.
- Replace the hand-rolled column upgrade in `core/database.py` with Alembic before a
  shared or production database exists.
- Connect the real Mahadhan API and WhatsApp sending.

## Watchouts

- `shortcut:` markers: hand-rolled schema upgrade; duplicate check is
  check-then-insert (simultaneous identical claims can both pass); OCR fallback
  reuses stub fields; login rate limit keyed by direct peer IP (wrong behind a proxy).
- Gemini model is `gemini-3.8-flash` (2026-12-19): Google retired `gemini-2.0-flash`
  (HTTP 404, every claim fell back to manual review). Confirmed in the models list
  for the configured key and by one real read of the sample bill (all fields right,
  confidence 0.98). Set `GEMINI_MODEL` in `.env` when Google retires this one too.
- Shell variables beat `backend/.env`. With `python.terminal.useEnvFile`, Cursor
  injects the env file into new terminals; it kept a stale copy of the old root
  `.env` (with `gemini-2.0-flash`) after the move. `.vscode/settings.json` now points
  `python.envFile` at `backend/.env`. The startup log names the model in use.
- Admin sessions issued before this change are invalid (token format changed); sign in again.
- look.mjs reports `.ts-button` contrast as 1.00:1. False positive: the fill is
  drawn on `::before`; white on `--field` is above 4.5:1.
- `uvicorn --reload` once logged "Reloading..." and kept serving old code (500 on
  /admin: "No filter named 'channel_label'"). Restart the server if a new
  template filter seems missing.
- Older cases from tests and smoke runs point at dummy 1,200-byte `.jpg` files, so
  the case page shows a broken image for them. Real uploads render.
- Phones hide the Source, Invoice and Submitted columns of the claims table; the
  case page shows them.
- `.clinerules` and `.windsurfrules` were already deleted in the working tree
  before this session; not restored.

## Verification

- `cd backend && python -m unittest discover -s tests -v` → 18 tests OK.
- The two fraud-routing tests fail when the old `decide` logic is patched back in.
- `python run.py` on the existing `dev.db` (column upgrade applied), then
  `python scripts/smoke_test.py` → PASS, run twice.
- Manual HTTP checks: legacy invoice links open for an admin, 401 anonymously.
- Frontend: taste-skill `look.mjs` in headless Chrome at 1440/1024/768/390/320 px
  on offline copies of every page → no FIX items except the dummy test image;
  remaining REVIEW items are the 7-column influencers table on phones (scrolls
  sideways, name first) and small reflow growth at 32 px text.
- Keyboard tasks (look.mjs `--task`, 1440 and 390): skip link takes focus first;
  claims filter buttons work by tap and by Tab + Enter; Send code with no number
  shows the error beside the field and focuses it; submit with missing name, then
  missing PIN, shows each error under its field and focuses it.
- Not verified: a real screen reader; real phones; real Gemini, SMS, and WhatsApp
  providers.
