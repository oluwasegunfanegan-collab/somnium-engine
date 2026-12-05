"""CLI: ``python -m somnium`` runs the bundled toy campaign.

The toy battery is pure synthetic mathematics (cancellation, decay,
periodicity of seeded signals) — it exists to demonstrate the mechanism
end to end. Replace it with your own cards; the engine never changes.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .engine import Campaign, CampaignConfig
from .novelty import NoveltyContract


def main() -> int:
    ap = argparse.ArgumentParser(prog="somnium", description=__doc__)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--budget", type=int, default=60)
    ap.add_argument("--out", type=Path, default=Path("somnium_state"))
    args = ap.parse_args()

    from examples.toy_campaign import build_cards

    campaign = Campaign(
        build_cards(),
        contract=NoveltyContract(min_families=3, min_cells=5,
                                 min_demonstrations=1),
        config=CampaignConfig(seed=args.seed, cycle_budget=args.budget,
                              out_dir=args.out),
    )
    result = campaign.run()
    print(f"terminal: {result['terminal']} · cycles: {result['cycles_run']} "
          f"· records: {len(result['records'])}")
    print(f"report: {args.out / 'REPORT.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())