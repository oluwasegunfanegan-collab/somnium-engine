"""The novelty contract — COMPUTED, never asserted.

A campaign may claim novelty only when every condition below is measured
true over its own adjudicated records:

* N1 — at least ``min_families`` distinct law families carry SURVIVED
       certificates;
* N2 — at least ``min_cells`` distinct (family, coordinate) cells are
       covered by survivors (non-overlapping coverage, not one lucky
       cell repeated);
* N3 — every adjudicated record carries a four-corner classification
       (full classification; no unclassified residue);
* N4 — at least ``min_demonstrations`` survivors carry an out-of-sample
       demonstration card (FAIL-CLOSED: without one, no novelty);
* N5 — the banned-shape scan is clean (no guarantee language anywhere
       in the corpus of claims).

The honest plateau (budget exhausted with the contract unmet) is a
DESIGNED SUCCESS STATE, not a failure: the report says exactly what was
measured and what remains open.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from .cards import HypothesisCard
from .fde import CORNERS

BANNED_SHAPES: Tuple[str, ...] = (
    "guaranteed", "guarantee", "100%", "absolute certainty",
    "risk-free", "sure thing", "cannot fail",
)


@dataclass
class NoveltyContract:
    min_families: int = 3
    min_cells: int = 5
    min_demonstrations: int = 1
    banned_shapes: Tuple[str, ...] = field(default=BANNED_SHAPES)


def scan_banned_shapes(texts: Iterable[str],
                      shapes: Sequence[str] = BANNED_SHAPES) -> List[str]:
    """Return every banned shape found in any text (case-insensitive)."""
    hits: List[str] = []
    lowered = [t.lower() for t in texts]
    for shape in shapes:
        if any(shape.lower() in t for t in lowered):
            hits.append(shape)
    return hits


def score_novelty(contract: NoveltyContract,
                  cards_by_id: Dict[str, HypothesisCard],
                  records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute the N1-N5 contract over the campaign's own records."""
    survivors = [r for r in records if r.get("verdict") == "SURVIVED"]
    families = sorted({cards_by_id[r["card_id"]].family for r in survivors})
    cells = sorted({(cards_by_id[r["card_id"]].family,
                     cards_by_id[r["card_id"]].coordinate) for r in survivors})
    classified = all(r.get("fde_class") in CORNERS for r in records)
    demos = sum(1 for r in survivors
                if cards_by_id[r["card_id"]].demonstration)
    hits = scan_banned_shapes(
        (c.claim for c in cards_by_id.values()), contract.banned_shapes)

    conditions = {
        "N1": {"met": len(families) >= contract.min_families,
               "measured": len(families), "required": contract.min_families},
        "N2": {"met": len(cells) >= contract.min_cells,
               "measured": len(cells), "required": contract.min_cells},
        "N3": {"met": classified,
               "measured": sum(1 for r in records if r.get("fde_class") in CORNERS),
               "required": len(records)},
        "N4": {"met": demos >= contract.min_demonstrations,
               "measured": demos, "required": contract.min_demonstrations},
        "N5": {"met": not hits, "measured": len(hits), "required": 0},
    }
    return {
        "conditions": conditions,
        "overall": all(c["met"] for c in conditions.values()),
        "families": families,
        "cells": [list(c) for c in cells],
        "banned_hits": hits,
    }