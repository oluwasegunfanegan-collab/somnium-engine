"""Hypothesis cards — a claim, a coordinate, a test, and a kill contract.

A card is a FALSIFIABLE hypothesis, not a hope. It carries:

* ``claim``        — the sentence the campaign is testing;
* ``family``       — the law family the claim belongs to;
* ``coordinate``   — the name of the measurable quantity it concerns;
* ``template``     — the transposition class that generated it;
* ``grid``         — the parameter space the engine "dreams" over;
* ``test``         — YOUR function: params -> evidence dict. The evidence
                     must carry an integer ``support`` (how many rows the
                     measurement rests on) and may carry ``positive`` /
                     ``negative`` booleans for the four-corner classifier;
* ``kill_contract``— YOUR predicate: evidence -> bool. True kills the
                     candidate permanently (the evidence is pinned);
* ``min_support``  — below this support the only honest verdict is
                     INCONCLUSIVE, never SURVIVED and never REJECTED;
* ``demonstration``— marks cards whose test includes an out-of-sample /
                     hold-out demonstration (the novelty contract's N4
                     condition is fail-closed on these).

The engine never invents evidence. A test that returns nothing usable
yields NO-EVIDENCE and the candidate is excluded from every statistic.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List

TEMPLATES = (
    "T1-bound-transfer",
    "T2-mechanism-transpose",
    "T3-invariant-test",
)


@dataclass
class HypothesisCard:
    card_id: str
    family: str
    claim: str
    coordinate: str
    template: str
    grid: Dict[str, List[Any]]
    test: Callable[[Dict[str, Any]], Dict[str, Any]]
    kill_contract: Callable[[Dict[str, Any]], bool]
    min_support: int = 30
    demonstration: bool = False

    def validate(self) -> None:
        """Fail-closed card admission — a malformed card never dreams."""
        for field in ("card_id", "family", "claim", "coordinate"):
            if not isinstance(getattr(self, field), str) or not getattr(self, field).strip():
                raise ValueError(f"card {self.card_id!r}: empty {field}")
        if self.template not in TEMPLATES:
            raise ValueError(
                f"card {self.card_id!r}: template {self.template!r} not in {TEMPLATES}")
        if not self.grid:
            raise ValueError(f"card {self.card_id!r}: empty parameter grid")
        for key, values in self.grid.items():
            if not isinstance(values, (list, tuple)) or not values:
                raise ValueError(
                    f"card {self.card_id!r}: grid[{key!r}] must be a non-empty list")
        if not callable(self.test) or not callable(self.kill_contract):
            raise ValueError(f"card {self.card_id!r}: test/kill_contract must be callable")
        if int(self.min_support) < 1:
            raise ValueError(f"card {self.card_id!r}: min_support must be >= 1")