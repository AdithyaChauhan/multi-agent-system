# 0023. Order facts, brand words and variants come from data, with one clock
- **Status:** Accepted, implemented (Phase 6, PR B)
- **Date:** 2026-11-28
- **Extends:** [0005](0005-structured-product-catalog.md) (facts live in the database), [0018](0018-machine-independent-replays.md).

## Context
The AI judge (2026-11-26) got template answers where the data could have answered. The demo data was frozen in time and duplicated.
- "When was it delivered, am I inside the 30 days?" got "has been delivered" with no date. Orders had no dates of their own, so tracking showed the mock carrier's fixed May 2026 dates.
- "Can I still return my steam iron?" got the generic policy, because the policy was never applied to an order.
- "Does that one have active noise cancellation?" searched again, because "Noise" is a brand (j01).
- The top 3 showed the same watch twice: the catalog has 41 exact duplicates and colour variants.

## Decision
- **Orders have their own dates.** `delivered_at` and `expected_at` (migration `d6b2e8f1a4c7`) sit alongside `created_at`, the date the order was placed.
  - The migration fills existing orders from `created_at`.
  - Demo shoppers get dates relative to when they're created: a delivery inside the return window, one arriving tomorrow, one late, two that can be cancelled.
- **One clock** (`app/core/clock.py`), in India's time zone. `APP_TODAY` freezes it, and every eval mode and the tests set it (2026-11-26), because dates appear in replies and the router reads them.
- **Every order reply carries the order's key date and what it allows now** (`app/core/order_facts.py`): the delivery date and the days left to return it, the expected date and whether it's late, or that it can still be cancelled. The carrier mock adds only where it last scanned the parcel.
- **One status list.** "In Transit", "in transit" and `in_transit` are the same status.
- **A policy question about an order applies the policy to it.** Code finds the order when the message names its product: the shopper's one order of the kind of product the message names ("my steam iron"). Several matches give no guess.
- **A brand word inside a feature name the catalog knows isn't the brand.** The feature names are the multi-word attribute aliases ("noise cancelling", "active noise"), so no word list lives in code.
- **Variant groups** (`products.variant_group`, migration `f2b8d4e6a1c3`, `scripts/group_variants.py`): the same brand and type, with titles equal apart from colour words. That gives 1,297 groups for 1,350 products.
  - Results show one card per group, after ranking, so the ranker's input doesn't change. The card names the other colours ("also in green and silver").
  - Each card has a "Details" view of the product's stored facts. No model writes it.
- **Retrieval is scored by variant group:** a hit on any colour counts.

## Consequences
- Measured (gpt-oss-20b, replay, `multi_agent_baseline`):
  - the judge set went from 8/14 to **14/14**;
  - 51 conversations **48/51** (the three known failures);
  - attack set 14/15 (a12 is routing quality and only reported);
  - Q&A **6/6**;
  - retrieval unchanged, scored by group: recall@5 0.979, precision@3 0.933 (100 queries, ranker off).
- **Fixture dates keep the order the recordings were made with**, because order lists are newest first and the router reads them. Otherwise about 80 router calls would have needed re-recording.
- **Seeded `demo-user-N` orders age.** Their dates come from when they were seeded. The one-click demo shoppers are always fresh.
- **"Boult" vs "Boult Audio"** is a duplicate-brand problem, not an ordinary word. It's left for a brand clean-up.

## Alternatives considered
- **Preferring different brands in the top 3** (the plan's first idea): it lowered precision@3 on the dev queries at every window tried (0.933 → 0.887–0.913) and helped nothing measured. Not kept.
- **Collapsing variants before ranking:** it changes the ranker's input, so every product recording would need re-recording, for the same screen.
- **A list of brand words that are also ordinary words:** a hand list in code (ADR 0005). The catalog's feature names already say it.
- **The carrier mock reading order dates from the database:** a second source of the same date. The order row is the one source.
