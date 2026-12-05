# SOMNIUM — a deterministic hypothesis-dreaming campaign engine

> Dream candidate hypotheses against your own test battery. Let a
> **computed** novelty contract — never an assertion — decide when the
> campaign has earned a report.

SOMNIUM is a small, dependency-free Python engine for running
**falsification-disciplined discovery campaigns**: you supply hypothesis
cards (a claim, a measurable coordinate, a test function, and a kill
contract); the engine dreams over each card's parameter grid with a
seeded RNG, adjudicates every candidate against your evidence, and
assembles a machine-synthesized report **from the certificates** — every
number citing the card that produced it.

It is a public, domain-agnostic extraction of an in-house campaign
architecture. **No domain data, no measured constants, and no strategy
surface ship in this repository** — you bring the battery; the engine
brings the discipline.

## Core ideas

1. **A card is a falsifiable hypothesis, not a hope.** Every card carries
   a `kill_contract`: a predicate over the measured evidence that, when
   true, rejects the candidate permanently and pins the evidence.
2. **Verdicts are computed, never asserted.**
   - `SURVIVED` — support meets the floor and the kill contract stayed
     silent;
   - `REJECTED` — the kill contract fired on real evidence;
   - `INCONCLUSIVE` — support below the floor: a *real state*, re-tested
     as data grows, never fabricated into a verdict;
   - `NO-EVIDENCE` — the test returned nothing usable: excluded from
     every statistic. A verdict without measurement is a fabrication.
3. **Four-corner (tetralemma) classification.** Every adjudicated
   candidate lands in exactly one articulate corner — `TRUE`, `FALSE`,
   `BOTH` (contested evidence, surfaced never averaged away), `NEITHER`
   (the honest blind-instrument corner). Missing evidence is `None`,
   never imputed.
4. **Novelty is a five-condition contract (N1–N5), computed over the
   campaign's own records:** enough distinct law families, enough
   non-overlapping cells, full classification, at least one
   **out-of-sample demonstration** (fail-closed), and a clean
   banned-shape scan (no guarantee language anywhere).
5. **The plateau is a designed success state.** Budget exhausted with
   the contract unmet terminates `PRE-NOVELTY`: the report states
   exactly what was measured and what remains open. Stagnation emits
   one notice per plateau — never spam.
6. **Determinism.** Same seed → same campaign → byte-identical report.
   Idempotent replay: an adjudicated (card, params) pair is never
   re-litigated.

## Install

```bash
pip install -e .            # from the repo root
pip install -e ".[dev]"     # with pytest
```

Requires Python ≥ 3.10. No runtime dependencies.

## Quickstart

Run the bundled toy campaign (pure synthetic mathematics — cancellation,
decay, periodicity of seeded signals):

```bash
python -m somnium --seed 0 --budget 60 --out somnium_state
```

Outputs:

- `somnium_state/REPORT.md` — the machine-synthesized report;
- `somnium_state/campaign_state.json` — the full adjudicated record.

## Bring your own battery

```python
from somnium import Campaign, CampaignConfig, HypothesisCard, NoveltyContract

def my_test(params):
    # YOUR measurement over YOUR data — deterministic, please.
    rows = measure(params["window"])
    return {"support": len(rows), "effect": statistic(rows),
            "positive": statistic(rows) > 0, "negative": statistic(rows) <= 0}

card = HypothesisCard(
    card_id="my-bound", family="bounds",
    claim="The statistic stays positive under the stated bound.",
    coordinate="my_statistic", template="T1-bound-transfer",
    grid={"window": [8, 16, 32]},
    test=my_test,
    kill_contract=lambda e: e["effect"] <= 0,   # what would KILL this claim
    min_support=30,
    demonstration=False,   # True if the test includes a hold-out check
)

result = Campaign([card], NoveltyContract(), CampaignConfig(seed=0)).run()
print(result["terminal"])   # NOVELTY or PRE-NOVELTY — computed, never asserted
```

See [`examples/toy_campaign.py`](examples/toy_campaign.py) for a complete
six-card battery, including a hold-out demonstration card.

## How it works

```
cards ──▶ seeded grid sampling ──▶ YOUR test ──▶ evidence
                                                   │
                     support floor ──▶ INCONCLUSIVE│
                     kill contract ──▶ REJECTED    ▼
                                          four-corner classify
                                                   │
                                                   ▼
                              N1–N5 computed contract ──▶ NOVELTY?
                                                   │ no
                                                   ▼
                              budget / plateau ──▶ PRE-NOVELTY (honest)
                                                   │
                                                   ▼
                              report assembled FROM certificates
```

Module map:

| file | role |
|---|---|
| `somnium/cards.py` | the hypothesis-card schema + fail-closed admission |
| `somnium/fde.py` | the four-corner evidence algebra |
| `somnium/novelty.py` | the N1–N5 contract + banned-shape scan |
| `somnium/engine.py` | the campaign loop, terminals, report assembly |
| `somnium/cli.py` | `python -m somnium` |

## Tests

```bash
python -m pytest tests -q
```

The gates pin the discipline itself: fail-closed verdicts, idempotent
replay, determinism, the N4 demonstration requirement, the banned-shape
block, and once-per-plateau notices.

## What this repo is NOT

- It is **not** the in-house domain campaign it was extracted from; the
  measured laws, datasets, and domain transpositions stay private.
- It makes **no guarantee** of discovering anything true about your
  domain — it guarantees only that whatever it reports was measured,
  cited, and falsifiable.
- `SURVIVED` is a dated measurement over your battery, never a law of
  nature.

## License

MIT — see [LICENSE](LICENSE).