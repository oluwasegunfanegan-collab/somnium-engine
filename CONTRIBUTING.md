# Contributing

Thanks for your interest in SOMNIUM.

## Ground rules

1. **The discipline is the product.** Changes that weaken a verdict
   gate, impute missing evidence, or let an asserted (uncomputed)
   novelty claim through will not be accepted.
2. **Every behavior change ships a gate.** Add or extend a test in
   `tests/` that pins the new behavior; run `python -m pytest tests -q`
   before opening a PR.
3. **Determinism is a contract.** Same seed must keep producing
   byte-identical reports. No wall-clock timestamps, no unseeded
   randomness in engine surfaces.
4. **No domain data.** This repo stays domain-agnostic: no datasets, no
   measured constants from any private campaign, no credentials.

## Development setup

```bash
pip install -e ".[dev]"
python -m pytest tests -q
python -m somnium --budget 60
```

## Reporting issues

Include the seed, the card definitions (sanitized), and the
`campaign_state.json` excerpt that reproduces the behavior.