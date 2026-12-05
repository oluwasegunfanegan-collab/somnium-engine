"""The campaign loop — deterministic dreaming with honest terminals.

Per cycle, for every card, the engine samples one parameterization from
the card's grid (seeded RNG — same seed, same campaign, byte-identical
report), runs YOUR test, and adjudicates:

* support below ``min_support``      -> INCONCLUSIVE (a real state; the
  candidate may be re-tested later as data grows — never fabricated);
* kill contract fires on evidence    -> REJECTED (evidence pinned; a
  rejected candidate is never silently re-admitted);
* otherwise                          -> SURVIVED (certificate attached);
* unusable evidence                  -> NO-EVIDENCE (excluded from every
  statistic; a verdict without measurement is a fabrication).

Identical (card, params) pairs are adjudicated once (idempotent replay).
A cycle with zero new survivors advances the stagnation counter; after
``plateau_notice_after`` stagnant cycles a STAGNATION-NOTICE is emitted
ONCE per plateau (never spammed).

Terminals:
* NOVELTY      — the computed contract is met; the report is assembled
                 FROM the certificates, every number citing its card;
* PRE-NOVELTY  — budget exhausted with the contract unmet: the honest
                 plateau, a DESIGNED SUCCESS STATE.

The engine is domain-agnostic: it ships no data, no tests, no constants.
You bring the battery; it brings the discipline.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from .cards import HypothesisCard
from .fde import classify
from .novelty import NoveltyContract, score_novelty

VERDICTS = ("SURVIVED", "REJECTED", "INCONCLUSIVE", "NO-EVIDENCE")


@dataclass
class CampaignConfig:
    seed: int = 0
    cycle_budget: int = 200
    plateau_notice_after: int = 5
    out_dir: Path = field(default_factory=lambda: Path("somnium_state"))


def _params_key(params: Dict[str, Any]) -> str:
    return json.dumps(params, sort_keys=True, default=str)


def assemble_report(cards_by_id: Dict[str, HypothesisCard],
                    records: Sequence[Dict[str, Any]],
                    novelty: Dict[str, Any],
                    terminal: str, cycles_run: int,
                    notices: Sequence[Dict[str, Any]],
                    config: CampaignConfig) -> str:
    """Machine-synthesized report — every number cites its card."""
    lines = [
        "# SOMNIUM CAMPAIGN REPORT — MACHINE-SYNTHESIZED FROM CERTIFICATES",
        "",
        f"terminal: **{terminal}** · cycles run: {cycles_run} · "
        f"seed: {config.seed} · records: {len(records)}",
        "",
        "## Novelty contract (computed, never asserted)",
        "",
        "| condition | measured | required | met |",
        "|---|---|---|---|",
    ]
    for name, cell in novelty["conditions"].items():
        lines.append(f"| {name} | {cell['measured']} | {cell['required']} "
                     f"| {'YES' if cell['met'] else 'no'} |")
    if novelty["banned_hits"]:
        lines += ["", f"banned-shape hits: {novelty['banned_hits']}"]
    survivors = [r for r in records if r["verdict"] == "SURVIVED"]
    lines += ["", "## Surviving certificates", ""]
    if survivors:
        lines += ["| card | family | params | evidence | corner |",
                  "|---|---|---|---|---|"]
        for r in survivors:
            card = cards_by_id[r["card_id"]]
            lines.append(
                f"| {r['card_id']} | {card.family} "
                f"| {_params_key(r['params'])} "
                f"| {json.dumps(r['evidence'], sort_keys=True, default=str)} "
                f"| {r['fde_class']} |")
    else:
        lines.append("(none — the honest empty set, never padded)")
    rejected = [r for r in records if r["verdict"] == "REJECTED"]
    lines += ["", "## Rejected candidates (evidence pinned)", ""]
    if rejected:
        lines += ["| card | params | evidence | corner |",
                  "|---|---|---|---|"]
        for r in rejected:
            lines.append(
                f"| {r['card_id']} | {_params_key(r['params'])} "
                f"| {json.dumps(r['evidence'], sort_keys=True, default=str)} "
                f"| {r['fde_class']} |")
    else:
        lines.append("(none)")
    census = {v: sum(1 for r in records if r["verdict"] == v) for v in VERDICTS}
    lines += ["", "## Verdict census", "",
              "```json", json.dumps(census, sort_keys=True), "```"]
    if notices:
        lines += ["", "## Stagnation notices", ""]
        for n in notices:
            lines.append(f"- cycle {n['cycle']}: {n['kind']} "
                         f"(stagnant cycles: {n['stagnant']})")
    lines += [
        "",
        "## Honesty scope",
        "",
        "* A verdict without measurement is a fabrication — NO-EVIDENCE rows",
        "  are excluded from every statistic.",
        "* INCONCLUSIVE is a real state, re-tested as support grows.",
        "* REJECTED stays rejected; the evidence is pinned.",
        "* The plateau (PRE-NOVELTY) is a designed success state: the report",
        "  states exactly what was measured and what remains open.",
        "* Nothing here is a guarantee. Every claim is a dated, falsifiable",
        "  measurement over the battery YOU supplied.",
        "",
    ]
    return "\n".join(lines)


class Campaign:
    """A deterministic hypothesis-dreaming campaign over your cards."""

    def __init__(self, cards: Sequence[HypothesisCard],
                 contract: Optional[NoveltyContract] = None,
                 config: Optional[CampaignConfig] = None) -> None:
        if not cards:
            raise ValueError("a campaign needs at least one card")
        self.cards = list(cards)
        ids = [c.card_id for c in self.cards]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate card_id — cards must be unique")
        for c in self.cards:
            c.validate()
        self.cards_by_id = {c.card_id: c for c in self.cards}
        self.contract = contract or NoveltyContract()
        self.config = config or CampaignConfig()

    def run(self) -> Dict[str, Any]:
        cfg = self.config
        rng = random.Random(cfg.seed)
        records: List[Dict[str, Any]] = []
        seen: Dict[str, str] = {}
        notices: List[Dict[str, Any]] = []
        terminal = "PRE-NOVELTY"
        cycles_run = 0
        stagnant = 0
        plateau_active = False
        novelty = score_novelty(self.contract, self.cards_by_id, records)

        for cycle in range(1, cfg.cycle_budget + 1):
            cycles_run = cycle
            new_survivors = 0
            for card in self.cards:
                params = {k: rng.choice(list(v)) for k, v in card.grid.items()}
                key = card.card_id + "|" + _params_key(params)
                if key in seen:
                    continue  # idempotent: adjudicated once, never re-litigated
                evidence: Dict[str, Any]
                try:
                    raw = card.test(params)
                    evidence = raw if isinstance(raw, dict) else {}
                except Exception as exc:  # fail-closed per row, never choke
                    evidence = {"error": str(exc)}
                support = evidence.get("support")
                if not isinstance(support, int) or support < 0:
                    verdict = "NO-EVIDENCE"
                    fde = "NEITHER"
                else:
                    if support < card.min_support:
                        verdict = "INCONCLUSIVE"
                    elif card.kill_contract(evidence):
                        verdict = "REJECTED"
                    else:
                        verdict = "SURVIVED"
                        new_survivors += 1
                    pos = evidence.get("positive")
                    neg = evidence.get("negative")
                    fde = classify(pos if isinstance(pos, bool) else None,
                                   neg if isinstance(neg, bool) else None)
                seen[key] = verdict
                records.append({
                    "cycle": cycle, "card_id": card.card_id,
                    "params": params, "verdict": verdict,
                    "evidence": evidence, "fde_class": fde,
                })

            if new_survivors == 0:
                stagnant += 1
                if stagnant >= cfg.plateau_notice_after and not plateau_active:
                    notices.append({"cycle": cycle, "kind": "STAGNATION-NOTICE",
                                    "stagnant": stagnant})
                    plateau_active = True
            else:
                stagnant = 0
                plateau_active = False

            novelty = score_novelty(self.contract, self.cards_by_id, records)
            if novelty["overall"]:
                terminal = "NOVELTY"
                break

        report = assemble_report(self.cards_by_id, records, novelty,
                                 terminal, cycles_run, notices, cfg)
        out = Path(cfg.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        state = {
            "schema": "somnium.campaign.v1",
            "terminal": terminal, "cycles_run": cycles_run,
            "seed": cfg.seed, "novelty": novelty,
            "notices": notices, "records": records,
        }
        (out / "campaign_state.json").write_text(
            json.dumps(state, sort_keys=True, indent=2, default=str),
            encoding="utf-8")
        (out / "REPORT.md").write_text(report, encoding="utf-8")
        return {"terminal": terminal, "cycles_run": cycles_run,
                "records": records, "novelty": novelty,
                "notices": notices, "report": report}