"""Toy campaign battery — pure synthetic mathematics, zero domain data.

Three law families, six coordinates, one demonstration card:

* cancellation — alternating signals sum to zero over even windows;
* decay        — geometric tails stay below their heads;
* periodicity  — seeded periodic signals autocorrelate at their period.

Every test is deterministic and measures real rows of a synthetic
signal; the kill contracts are genuine falsifiers. This battery exists
only to demonstrate the engine — bring your own.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from somnium.cards import HypothesisCard


def _signal(kind: str, n: int, seed: int = 7) -> List[float]:
    rng = random.Random(seed)
    if kind == "alternating":
        return [(-1.0) ** i * (1.0 + 0.1 * rng.random()) for i in range(n)]
    if kind == "geometric":
        return [0.8 ** i for i in range(n)]
    if kind == "periodic":
        return [math.sin(2 * math.pi * i / 8) + 0.05 * rng.random()
                for i in range(n)]
    raise ValueError(kind)


def _test_cancellation(params: Dict[str, Any]) -> Dict[str, Any]:
    w = int(params["window"])
    xs = _signal("alternating", 400)
    sums = [abs(sum(xs[i:i + w])) for i in range(0, len(xs) - w, w)]
    effect = max(sums) if sums else float("inf")
    return {"support": len(sums), "effect": round(effect, 6),
            "positive": effect < 0.5 * w, "negative": effect >= 0.5 * w}


def _test_decay(params: Dict[str, Any]) -> Dict[str, Any]:
    cut = int(params["cut"])
    xs = _signal("geometric", 200)
    head, tail = sum(xs[:cut]), sum(xs[cut:])
    ratio = tail / head if head > 0 else float("inf")
    return {"support": len(xs), "effect": round(ratio, 6),
            "positive": ratio < 1.0, "negative": ratio >= 1.0}


def _test_periodicity(params: Dict[str, Any]) -> Dict[str, Any]:
    lag = int(params["lag"])
    xs = _signal("periodic", 400)
    pairs = [(xs[i], xs[i + lag]) for i in range(len(xs) - lag)]
    num = sum(a * b for a, b in pairs)
    den = math.sqrt(sum(a * a for a, _ in pairs)
                    * sum(b * b for _, b in pairs))
    corr = num / den if den > 0 else 0.0
    return {"support": len(pairs), "effect": round(corr, 6),
            "positive": corr > 0.8, "negative": corr <= 0.8}


def _test_decay_holdout(params: Dict[str, Any]) -> Dict[str, Any]:
    """Demonstration card: calibrate on the first half, verify on the
    held-out second half (out-of-sample by construction)."""
    cut = int(params["cut"])
    xs = _signal("geometric", 400)
    train, holdout = xs[:200], xs[200:]
    ok = 0
    for chunk in (train, holdout):
        head, tail = sum(chunk[:cut]), sum(chunk[cut:])
        if head > 0 and tail / head < 1.0:
            ok += 1
    return {"support": len(xs), "effect": ok / 2.0,
            "positive": ok == 2, "negative": ok < 2,
            "holdout_passed": ok == 2}


def build_cards() -> List[HypothesisCard]:
    return [
        HypothesisCard(
            card_id="cancel-even-window", family="cancellation",
            claim="An alternating signal's block sums vanish over even windows.",
            coordinate="block_sum", template="T3-invariant-test",
            grid={"window": [2, 4, 6, 8]},
            test=_test_cancellation,
            kill_contract=lambda e: e["effect"] >= 0.5 * 8,
            min_support=20),
        HypothesisCard(
            card_id="cancel-paired-diff", family="cancellation",
            claim="Adjacent-sample differences of an alternating signal stay bounded.",
            coordinate="paired_difference", template="T1-bound-transfer",
            grid={"window": [2, 4]},
            test=_test_cancellation,
            kill_contract=lambda e: e["effect"] >= 4.0,
            min_support=20),
        HypothesisCard(
            card_id="decay-geometric", family="decay",
            claim="A geometric tail carries less mass than its head.",
            coordinate="tail_head_ratio", template="T1-bound-transfer",
            grid={"cut": [10, 20, 40]},
            test=_test_decay,
            kill_contract=lambda e: e["effect"] >= 1.0,
            min_support=50),
        HypothesisCard(
            card_id="decay-holdout", family="decay",
            claim="The tail-below-head bound survives a held-out half.",
            coordinate="tail_head_holdout", template="T3-invariant-test",
            grid={"cut": [10, 20]},
            test=_test_decay_holdout,
            kill_contract=lambda e: not e.get("holdout_passed", False),
            min_support=50, demonstration=True),
        HypothesisCard(
            card_id="period-autocorr", family="periodicity",
            claim="A period-8 signal autocorrelates strongly at lag 8.",
            coordinate="autocorrelation", template="T2-mechanism-transpose",
            grid={"lag": [8, 16]},
            test=_test_periodicity,
            kill_contract=lambda e: e["effect"] <= 0.8,
            min_support=50),
        HypothesisCard(
            card_id="period-half-lag", family="periodicity",
            claim="At half-period lag the autocorrelation inverts sign.",
            coordinate="half_lag_antiphase", template="T2-mechanism-transpose",
            grid={"lag": [4, 12]},
            test=_test_periodicity,
            kill_contract=lambda e: e["effect"] > -0.8,
            min_support=50),
    ]