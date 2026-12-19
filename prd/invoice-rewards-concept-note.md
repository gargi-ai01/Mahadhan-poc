# Concept Note & BRD

**AI invoice validation and influencer referral management**
Mahadhan | Deepak Fertilisers
Status: concept for development · 17 December 2026 · v0.1

## 1. Objective

Give farmers a simple way to submit a fertilizer purchase invoice, have it checked, and receive reward points on the Mahadhan account registered to their mobile number.

WhatsApp is the first door, in the same spirit as Pune Metro ticket booking: the farmer sends **Hi**, receives a link, and completes the task on a website. The website is a separate product. It also opens from influencer posts, QR codes, and later campaigns. Every submission is stored on an admin dashboard, with the source attached, so Deepak Fertilisers can see which influencer produced the most valid invoices and the most points.

## 2. Product principle

There is one claim website. WhatsApp, Instagram, YouTube, Facebook, and QR codes only deliver a URL. Opening the link inside WhatsApp or in the phone browser is the same journey.

Every URL carries its source:

| Arrival | URL shape | What is stored |
| --- | --- | --- |
| WhatsApp reply to Hi | `/claim?source=whatsapp` | Channel = WhatsApp |
| Influencer A | `/claim?ref=INF001` | Channel = influencer, referral = INF001 |
| Influencer B | `/claim?ref=INF002` | Channel = influencer, referral = INF002 |
| QR or later campaign | `/claim?source=qr&campaign=...` | Channel and campaign id |

The farmer does not type the influencer’s code when the link already contains `ref`. A typed referral code is used only when the link has none.

## 3. What the farmer does

1. Sends **Hi** on the Mahadhan / Deepak Fertilisers WhatsApp number, or taps an influencer’s bio link.
2. Opens the claim page.
3. Enters name and PIN code, verifies mobile number, uploads the invoice, and submits.
4. The system reads the invoice and checks that the product, quantity, and amount are acceptable and that this invoice has not been claimed before.
5. A valid invoice is visible on the admin dashboard. The website tells the farmer that the points are credited to the Mahadhan account on that same mobile number.
6. A confirmation is also sent on the WhatsApp chat once a message template is approved.

A website opened from a chat link does not receive the sender’s phone number from WhatsApp. The farmer verifies the mobile with an OTP on the claim page. Points are credited only to a Mahadhan account on that verified number.

```mermaid
flowchart TD
  hi[Farmer sends Hi on WhatsApp]
  bio[Farmer opens an influencer link]
  web[Claim website]
  form[Name, PIN code, mobile OTP, invoice]
  ref{Link already has a referral id?}
  auto[Attach that influencer]
  manual[Optional typed referral code]
  ai[Read invoice and run checks]
  ok{Valid, eligible, and unique?}
  points[Credit points to the Mahadhan account]
  review[Reject or queue for manual review]
  msg[Show the result on the website]
  wa[Send WhatsApp confirmation when allowed]
  dash[Store the case on the admin dashboard]

  hi --> web
  bio --> web
  web --> form
  form --> ref
  ref -->|Yes| auto
  ref -->|No| manual
  auto --> ai
  manual --> ai
  ai --> ok
  ok -->|Yes| points
  ok -->|No or uncertain| review
  points --> msg
  msg --> wa
  wa --> dash
  review --> dash
```

## 4. Business requirements

| ID | Module | Requirement |
| --- | --- | --- |
| BR01 | WhatsApp | Reply to Hi with the claim link. Ignore unrelated chatter in v1, or reply with the same link. |
| BR02 | Website | One mobile-friendly claim page. It works inside the WhatsApp browser and in a normal browser. |
| BR03 | Farmer | Capture name, PIN code, and mobile. Verify the mobile with OTP before submission is accepted. |
| BR04 | Invoice | Farmer uploads a photo or PDF of the purchase invoice. |
| BR05 | Referral | Read `ref` from the URL. If absent, accept an optional typed referral code. One submission has one referral. |
| BR06 | AI read | Extract invoice number, date, dealer, product names, quantity, and amount. Store the confidence of the read. |
| BR07 | Checks | Confirm an eligible Mahadhan / Deepak product, that quantity and amount agree with the invoice, and that the invoice is not a duplicate. |
| BR08 | Duplicates | Block a second reward for the same invoice across WhatsApp, influencer links, and every other channel. |
| BR09 | Points | Calculate points from the reward rules supplied by the business. |
| BR10 | Mahadhan | Credit those points to the Mahadhan account of the verified mobile, through the Mahadhan API. |
| BR11 | Result | Show success, rejection, or “under review” on the website. On success, show points and a transaction id. |
| BR12 | WhatsApp confirmation | After a successful credit, send a confirmation on WhatsApp using an approved template. |
| BR13 | Influencers | Create a unique link per influencer. About 15 links at launch, with room for more. |
| BR14 | Attribution | A submission opened from an influencer link is attributed to that influencer automatically. |
| BR15 | Dashboard | Admins see submissions, extracted fields, check results, points, and influencer totals. |
| BR16 | Manual review | Low confidence, failed checks, or suspicious invoices wait for an admin. Points are not credited until approved. |
| BR17 | Audit | Keep the file, the extracted fields, each check, the referral, the reviewer action, and the credit result. |

### Minimum invoice checks

These run on every submission. Exact point slabs and the eligible-product list come from the business.

- The file is a readable invoice image or PDF.
- Invoice number, date, dealer, product, quantity, and amount are extracted.
- At least one line is an eligible Mahadhan / Deepak Fertiliser product.
- Quantities and line amounts are consistent with the invoice total.
- The same invoice number has not already been rewarded. A similar image of an already claimed invoice is flagged.
- Confidence below the agreed threshold goes to manual review. It is not auto-credited.
- The verified mobile has a Mahadhan account before points are credited.

AI reading alone cannot prove a bill is genuine. Auto-approval is safe only where product rules and duplicate checks pass with high confidence. Dealer or sales records, when available, should be added as a further check.

### Referral rule to confirm

If the link has `ref` and the farmer also types a different code, the link wins and the conflict is logged. Change this only if the business wants the typed code to override the link.

## 5. Actors

| Actor | Does |
| --- | --- |
| Farmer | Sends Hi or opens a link, submits name, PIN, mobile, and invoice, sees the result. |
| Influencer | Publishes one personal claim link in a reel, post, or bio. |
| Admin | Reviews uncertain invoices and watches submissions, points, and influencer rank. |
| Mahadhan app | Holds the farmer account and receives the point credit. |
| Platform | Reads the invoice, runs checks, attributes the referral, credits points, and writes the audit. |

```mermaid
sequenceDiagram
  actor Farmer
  participant WA as WhatsApp
  participant Web as Claim website
  participant API as Backend
  participant AI as AI OCR
  participant MD as Mahadhan API
  participant Dash as Admin dashboard

  Farmer->>WA: Hi
  WA-->>Farmer: Claim link
  Farmer->>Web: Open link, verify mobile, upload invoice
  Web->>API: Submission, channel, and referral id
  API->>AI: Read the invoice
  AI-->>API: Fields and confidence
  API->>API: Product, quantity, amount, duplicate
  alt Approved
    API->>MD: Credit points to the verified mobile
    MD-->>API: Points and transaction id
    API-->>Web: Success on the page
    API->>WA: Confirmation in the chat
  else Rejected or uncertain
    API-->>Web: Rejected or under review
  end
  API->>Dash: File, checks, referral, and reward
```

### Submission states

```mermaid
stateDiagram-v2
  [*] --> Submitted
  Submitted --> Extracted
  Extracted --> Approved
  Extracted --> ManualReview
  Extracted --> Rejected
  ManualReview --> Approved
  ManualReview --> Rejected
  Approved --> Credited
  Approved --> CreditFailed
  CreditFailed --> ManualReview
  Credited --> [*]
  Rejected --> [*]
```

## 6. Technical shape

```mermaid
flowchart TB
  subgraph entry [Entry]
    WA[WhatsApp Business API]
    INF[Influencer links]
    QR[QR and later campaigns]
  end
  WEB[Claim website]
  API[Backend API]
  AI[AI OCR]
  RULES[Validation, duplicates, and points]
  REF[Referral attribution]
  DB[(Invoices, submissions, audit)]
  MD[Mahadhan app API]
  DASH[Admin dashboard]

  WA --> WEB
  INF --> WEB
  QR --> WEB
  WEB --> API
  API --> AI
  API --> RULES
  API --> REF
  API --> DB
  RULES --> MD
  DB --> DASH
  MD --> DASH
```

```mermaid
classDiagram
  class Farmer {
    mobile
    name
    pinCode
    mahadhanAccountId
  }
  class Submission {
    channel
    referralId
    status
    submittedAt
  }
  class Invoice {
    invoiceNumber
    invoiceDate
    dealerName
    lines
    amount
    fileUrl
    confidence
  }
  class Influencer {
    referralId
    name
    link
    active
  }
  class Reward {
    points
    transactionId
    creditedAt
  }
  Farmer "1" --> "*" Submission
  Submission "1" --> "1" Invoice
  Influencer "1" --> "*" Submission
  Submission "1" --> "0..1" Reward
```

Build the claim page so a new channel is a new link parameter. Do not create a second form for WhatsApp.

## 7. Influencer links

Each influencer gets one system-generated URL. Illustrative ids:

| Influencer | Link | Referral id |
| --- | --- | --- |
| Influencer A | `/claim?ref=INF001` | INF001 |
| Influencer B | `/claim?ref=INF002` | INF002 |
| Influencer C | `/claim?ref=INF003` | INF003 |
| Influencer 15 | `/claim?ref=INF015` | INF015 |

Dashboard rank for each influencer:

- Link opens
- Invoices submitted
- Approved invoices
- Unique farmers
- Invoice value
- Points credited

That rank answers which influencer brought the most valid bills and the most points.

## 8. Admin dashboard

| View | Shows |
| --- | --- |
| Pipeline | Submitted, approved, rejected, pending review |
| Farmers | Unique farmers, repeat farmers, PIN-code spread |
| Purchases | Invoice value, quantity, product mix |
| Rewards | Points calculated, credited, pending, and failed credits |
| Influencers | Opens, submissions, approvals, farmers, points, leaderboard |
| Exceptions | Duplicates, low confidence, failed checks |

An admin can open the invoice file, see the extracted fields, approve or reject, and leave a note. Every action stays in the audit trail.

## 9. Messages

**Reply to Hi**

> Welcome to Mahadhan.
>
> Earn reward points on your Mahadhan fertilizer purchases.
>
> Open the link, upload your purchase invoice, and submit your details.
>
> [Claim link]

**Success on the website, and on WhatsApp after credit**

> Thank you for choosing Mahadhan.
>
> Your invoice is verified. 250 reward points are credited to your Mahadhan account on this mobile number.
>
> Transaction ID: XXXXX

Point values in the sample are placeholders. The live message uses the points actually credited. Rejection and “under review” need a short line on the website as well. Those lines should be written before build, in the same plain style.

## 10. Delivery phases

| Phase | Ships | Done when |
| --- | --- | --- |
| 1 | Hi reply, claim page, OTP, upload, AI read, product / amount / duplicate checks, result on the page, basic dashboard. Store `source` and `ref` from day one. | A farmer can submit from the WhatsApp link and an admin can see the case and the check result. A duplicate invoice is refused. |
| 2 | Mahadhan account match, point credit, transaction id on the page, WhatsApp confirmation. | A valid invoice credits the verified mobile and both the page and WhatsApp say so. |
| 3 | Influencer records, unique links, attribution, leaderboard. | Fifteen links can be issued. A bio visit is tied to that influencer without a typed code. |
| 4 | Stronger fraud signals, campaign windows, PIN-wise reporting. | Admins can compare campaigns and regions, and see duplicate or suspicious clusters. |

Phase 3 can wait for the influencer admin screens. Phase 1 still saves `ref` on the URL so early links are not lost.

## 11. Needed before production

1. Mahadhan API for account lookup by mobile, point credit, and the transaction response.
2. Reward rules: eligible products, points per unit or per amount, and any caps.
3. Sample invoices, including poor photos and dealer formats the model must read.
4. Product master and, if it exists, dealer or sales data to check a bill against.
5. WhatsApp Business number, API access, and an approved template for the confirmation.
6. Decision on two referrals at once: link wins, as proposed above.
7. Who may approve a manual-review invoice, and the expected turnaround.

## 12. Instruction to the developer

Start with the WhatsApp path and the independent claim website. Treat influencer links as the same page with a different `ref`. Credit points only after the invoice passes the checks and the mobile matches a Mahadhan account. Show the result on the website even when the WhatsApp confirmation is delayed. Put every submission on the dashboard with its channel, so influencer performance can be ranked as soon as those links go out.
