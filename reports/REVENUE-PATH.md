# CAIN-42 Revenue Path (live numbers, not a forecast)

Generated: 2026-11-14T23:52:11Z
Target: $1,000,000

## Where the business actually is
- Paying keys: **1** (estimated ARR $237)
- Real accounts: **6** of 76 rows
- Human visitors (7d, bots excluded): **50**
- Outbound: **7933** leads, **4649** scanned, **60** drafted, **0** approved, **0** sent, **0** replies
- URL-only pipeline: **2860** leads, **0** contactable; nominal $6,504,000, risk-weighted contactable $0

## Binding constraint
**no_contactable_buyers** — Nobody can be contacted, so the $6.5M nominal pipeline converts at 0%.

## What has to be true for the target

- **Fixed-scope audit / Trust Pack**: 200/yr → 1,000 calls → 4,000 replies → 50,000 sends (200.0/working day; 1250 days at 40/day)
- **Trust Desk retainer**: 56/yr → 280 calls → 1,120 replies → 14,000 sends (56.0/working day; 350 days at 40/day)
- **Self-serve subscription**: 1,676 subscriptions → 83,800 signups → 2,793,334 visitors (7,653/day)
- **Enterprise appliance / annual contract**: 20/yr → 100 calls → 400 replies → 5,000 sends (20.0/working day; 125 days at 40/day)

## Blockers

- **CRITICAL · no_contactable_buyers** — 2860 leads, 0 with an email. Nobody can be contacted, so the $6.5M nominal pipeline converts at 0%. Fix: Enrich from public commit metadata (the PROOFLOOP office already does) and import company CSVs.
- **CRITICAL · drafts_not_approved** — 60 drafted, 0 approved. Nothing can be sent until a person approves each draft. Fix: Review and approve the drafts in the office dashboard or CLI.
- **CRITICAL · no_send_credentials** — SMTP/Resend credentials are not configured. The send path exists but cannot authenticate, so approved mail still does not leave. Fix: Add SMTP_HOST/SMTP_USERNAME/SMTP_PASSWORD to artifacts/proofloop-sales/mail.env (or RESEND_API_KEY), then run the send command with --execute --yes.
- **HIGH · no_inbound_traffic** — 50 human visitors in 7 days (bots excluded). At ~50 visitors/week, a $1M SaaS path would take centuries; inbound is not a channel yet. Fix: Ship a free, public, useful scanner/report that ranks for a real query and captures email.
- **HIGH · no_revenue_base** — 1 paying key, ~$237 estimated ARR. There is no repeatable conversion to compound; every dollar is still a first sale. Fix: Close 3 paid audits and convert 1 to a retainer before adding products.
- **HIGH · no_third_party_assurance** — No third-party audit, SOC 2, or independent reproduction on record. Enterprise buyers of a trust product cannot accept a self-signed trust claim. Fix: Commission a scoped third-party review of the evidence spine and publish the letter.
- **HIGH · no_named_case_study** — 0 paid deliveries with a customer reference in the office ledger. Cold claims convert poorly; one named, verifiable outcome converts the next ten. Fix: Deliver 3 paid audits; publish one anonymized, verifiable before/after with permission.
- **MEDIUM · product_sprawl** — 75 Agentic-75 SKUs, 7 priced products. A buyer cannot tell what to buy; sales time is spread across 75 stories. Fix: Lead with one offer (Trust Pack / Fix+Prove) and treat the rest as expand-only.

## Honesty rules

- Prices are proposed list prices, not validated market rates.
- Assumptions are explicit and editable; they are not a forecast.
- Revenue and customers are founder-attested unless an invoice is attached.
- No code change can create demand. This plan measures the demand gap; a person must sell.
