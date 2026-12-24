# Handover

_Last updated: 2026-12-23_

## Completed

- Home and claim pages restyled to the supplied mockups.
- Scoped exception: OTP removed from claim UI and submit path; PRD BR03 left as-is.
- Admin dashboard restyled to a Reviews-style layout (left nav, metric cards,
  search + status filters, claims table with confidence bars) in the Mahadhan
  green/orange theme. Case pages use the same shell.
- PIN, rapid-claim and small-file fraud checks are active again; README and smoke
  test match current claim decisions.
- Admins can add influencers from the Influencers view; code and link are generated.
- Recycle bin: deleted claims and influencers can be restored. Deleting a claim takes
  credited points back; restoring credits them again.
- Influencers can be edited, paused and deleted, and have a downloadable QR code.
- Farmer pages in English, Marathi and Hindi, with simpler results and a photo check.
- Admins can correct AI readings, export filtered Excel reports, and manage products.

## In Progress

- Nothing.

## Next

- Decide whether to restore OTP (and amend or keep PRD BR03) before production.
- Optional: true slide-over detail panel on the reviews table (case page is still
  a full page).
- Business decisions still open (PRD §11), including the rule for non-Mahadhan
  products and the list of operating PIN regions.
- Alembic before a shared/production database; real Mahadhan API and WhatsApp send.

- Ask the client whether their API can reverse points, and what happens if the farmer
  has already spent them. Reversal is mocked today.
- Have native speakers check the Marathi and Hindi text (`frontend/i18n`).
- Tune the photo limits in `photo-check.js` with real phone photos; they were set using
  digitally blurred and darkened sample bills.

## Watchouts

- Set `APP_BASE_URL` before printing QR codes; the default points to localhost.
- Interim: clear bills with no product match earn 20 points per unit (see DECISIONS).
- Third claim from one mobile within 15 minutes goes to review; vary it in demos.
- `shortcut:` claim path skips OTP (`_accepted_mobile`).
- Admin mockup items Vendors / Sync / Settings were not added (no product surface).
- List/Grid toggle and Columns button from the mockup were not added (no grid view).
- Orange buttons use `#c2410c` for 4.5:1 contrast with white text.

## Verification

- `cd backend && python -m unittest discover -s tests -v` → 70 tests OK.
- `scripts/smoke_test.py` → PASS (temporary server on port 8765, stub OCR,
  throwaway database).
- Authenticated `GET /admin` returns the new shell (`admin-app`, metrics, search).
