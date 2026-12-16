# Licensing review register

**Date:** 2026-12-16. This register records **what each provider's published terms say**, quoted or closely paraphrased from the pages read. It is not a legal opinion. "UNCLEAR" means the published text does not settle the question and written clarification is required.

Legend: ALLOWED (explicit) · PROHIBITED (explicit) · UNCLEAR · NOT REVIEWED

## FNSPID (dataset `Zihan1004/FNSPID`, revision `bf9189c4…`)

| Use | Status | Basis |
|---|---|---|
| Access and download | ALLOWED | Public HF dataset (not gated) |
| Local storage and caching | ALLOWED (non-commercial) | CC BY-NC 4.0 permits copying for non-commercial purposes |
| Model training | ALLOWED (non-commercial), UNCLEAR for third-party article text | The licence covers the authors' rights. Article text belongs to its publishers (Reuters, Bloomberg, Nasdaq/Benzinga contributors and others), whom the dataset licence cannot bind. |
| Private dashboard display | ALLOWED for headline, URL, publisher and date with attribution (non-commercial). Bodies UNCLEAR. | CC BY-NC 4.0 plus third-party copyright |
| Public dashboard display | UNCLEAR. Treat as no bodies or summaries, attribution required, non-commercial only. | |
| Redistribution of raw records | PROHIBITED in this project (policy). Licence allows non-commercial sharing with attribution, but the third-party text risk is unresolved. | |
| Derived features and embeddings | UNCLEAR for public release. Aggregate statistics are OK. | |
| **Conflict** | **UNRESOLVED.** The LICENSE file and HF card say CC BY-NC 4.0 (HF card: "commercial purposes is strictly prohibited without prior authorization"). The GitHub README note of 2025-07-24 says rights "are released". | Operate under CC BY-NC 4.0 (D-025). Ask the authors (contact on the HF card) for written clarification. |

## Massive (individual plans: Basic, Starter, Developer, Advanced)

| Use | Status | Basis (Market Data Terms, last updated 2026-11-03; Individuals ToS) |
|---|---|---|
| API access | ALLOWED, personal and non-business only | Individuals ToS §2: "solely for your own personal, non-commercial, and non-business purposes" |
| Local storage and caching | ALLOWED while licensed. **Delete within 30 days of the licence ending** (backups within 90 days). | MDT §1 "access, download, store and use"; §8 |
| **Model training** | **PROHIBITED unless expressly permitted** | MDT §5(g): may not "Use Information to train, fine-tune or distill an artificial-intelligence or machine-learning model" |
| Private dashboard (owner only) | ALLOWED | KB: "An app that only you use, for your own personal, non-business purposes, is covered by an individual plan" |
| Dashboard seen by anyone else, including testers | PROHIBITED on individual plans; requires Business | KB: "A Business subscription as soon as anyone other than you can see the data" |
| Public dashboard | PROHIBITED on individual plans | MDT §5(c); KB |
| Redistribution of raw records | PROHIBITED | MDT §5(c) "Share, redistribute, publish, sell, sublicense or rebrand Information" |
| Derived features | UNCLEAR. Own results that "do not contain Information" may be kept for personal use (§5(c)). The KB says derived values are fine *within Business*. | |
| News-specific terms | UNCLEAR | MDT §4.5 and §9: third-party provider terms may apply and control conflicts. Not identified. |
| Non-US users | ALLOWED if not in an embargoed country; user responsible for local law | Individuals ToS §3.2 |

**Clarification to request in writing (sales/support):**

1. Does §5(g) prohibit fitting statistical or ML forecasting models (e.g. gradient boosting) on daily aggregates and news metadata for personal, non-commercial research?
2. Which news third-party terms apply?
3. May derived aggregate metrics be shown in a public, non-commercial research demo?

## Tiingo (Starter and Power, individual)

| Use | Status | Basis (pricing page, 2026-12-16) |
|---|---|---|
| API access | ALLOWED, internal use | "Internal Use Only" |
| Storage and caching | NOT REVIEWED (the terms page URL returned 404) | |
| Model training | UNCLEAR / NOT REVIEWED | |
| Private dashboard (self only) | ALLOWED | "you may only use the data for your own personal use" |
| Display or share with others | PROHIBITED | "you may not display or share the data with another person or organization" |
| Redistribution | PROHIBITED without a redistribution licence | Pricing and docs |
| News history | 3 months queryable | Pricing footnote |

## Alpha Vantage

| Use | Status | Basis |
|---|---|---|
| API access | ALLOWED, personal and non-commercial unless agreed in writing | Terms of Service (search summary; full text not read) |
| News & Sentiment | Premium endpoint | Docs |
| Storage, training, display, redistribution | NOT REVIEWED | Full ToS not read. Requires reading the terms and emailing premium@alphavantage.co. |

## Alpaca

**NOT REVIEWED.** Documentation is unreachable from this network (DNS filter). It cannot be evaluated until access is resolved lawfully.

## SEC EDGAR

API access ALLOWED (public; the SEC fair-access policy applies). Not reviewed further in Phase 1.

## Consequences for MarketPulse (PROPOSED)

1. **No source currently permits a public dashboard displaying provider data.** The product must run as a private, owner-only dashboard, or show only FNSPID-derived historical replay with attribution and no article bodies, until business licences or written permissions exist.
2. **No external provider is confirmed to permit model training.** Massive explicitly restricts it. Track R model development on FNSPID (non-commercial) is the only currently permitted training path.
3. Each provider's retention clause (Massive: 30-day deletion after termination) conflicts with long-term reproducibility of snapshots. Record retention deadlines in `configs/sources/`.
