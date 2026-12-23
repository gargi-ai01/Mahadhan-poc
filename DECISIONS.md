## 2026-12-21 - Claim path skips OTP (scoped exception)

- Context: Upload page redesign; product asked to drop OTP from the farmer claim
  form for now. PRD BR03 still requires mobile OTP before accept.
- Decision: Scoped exception — remove OTP from the claim UI and stop requiring a
  verified code on `POST /api/v1/claims`. Keep `/api/v1/otp/*` and leave the PRD
  unchanged until a later decision.
- Rationale and tradeoffs: Faster farmer path for demos; mobile is no longer
  proven before credit. Fraud and account-mismatch risk rises until OTP returns.
- Model/version: not recorded

## 2026-12-23 - Interim points for unmatched products; fraud checks restored

- Context: The PRD requires an eligible product, but clear bills with no product
  match are approved at 20 points per unit. PIN, rapid-claim and small-file checks
  existed but were no longer called.
- Decision: Keep the default points until the client supplies the eligibility rule.
  Call the three checks again from `_collect_signals`.
- Rationale and tradeoffs: Non-Mahadhan bills can earn points for now. Genuine
  farmers outside `VALID_PIN_PREFIXES` (e.g. Gujarat) go to manual review; the client
  should confirm the region list.
- Model/version: claude-opus-5-6
