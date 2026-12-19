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
- Gemini model name `gemini-2.0-flash` is unverified as of this date; confirm it is
  still offered before enabling OCR.
- Admin sessions issued before this change are invalid (token format changed); sign in again.
- `.clinerules` and `.windsurfrules` were already deleted in the working tree
  before this session; not restored.

## Verification

- `cd backend && python -m unittest discover -s tests -v` → 18 tests OK.
- The two fraud-routing tests fail when the old `decide` logic is patched back in.
- `python run.py` on the existing `dev.db` (column upgrade applied), then
  `python scripts/smoke_test.py` → PASS, run twice.
- Manual HTTP checks: legacy invoice links open for an admin, 401 anonymously.
- Not verified: browser rendering at mobile/tablet/desktop widths; real Gemini, SMS,
  and WhatsApp providers.
