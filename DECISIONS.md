## 2026-12-21 - Claim path skips OTP (scoped exception)

- Context: Upload page redesign; product asked to drop OTP from the farmer claim
  form for now. PRD BR03 still requires mobile OTP before accept.
- Decision: Scoped exception — remove OTP from the claim UI and stop requiring a
  verified code on `POST /api/v1/claims`. Keep `/api/v1/otp/*` and leave the PRD
  unchanged until a later decision.
- Rationale and tradeoffs: Faster farmer path for demos; mobile is no longer
  proven before credit. Fraud and account-mismatch risk rises until OTP returns.
- Model/version: not recorded
