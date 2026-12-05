"""Hermetic gates for the SOMNIUM engine — the discipline is the product."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from somnium import (Campaign, CampaignConfig, HypothesisCard,
                     NoveltyContract, classify, scan_banned_shapes)


def _card(card_id="c1", family="f", coordinate="x", support=100,
          positive=True, negative=False, kill=False, demo=False,
          claim="A measured bound holds."):
    return HypothesisCard(
        card_id=card_id, family=family, claim=claim, coordinate=coordinate,
        template="T3-invariant-test", grid={"p": [1]},
        test=lambda params: {"support": support, "effect": 0.1,
                             "positive": positive, "negative": negative},
        kill_contract=lambda e: kill,
        min_support=30, demonstration=demo)


def _cfg(tmp_path, budget=3):
    return CampaignConfig(seed=0, cycle_budget=budget, out_dir=tmp_path)


# ---- the four-corner algebra ------------------------------------------------

def test_fde_corners_exhaustive():
    assert classify(True, False) == "TRUE"
    assert classify(False, True) == "FALSE"
    assert classify(True, True) == "BOTH"
    assert classify(False, False) == "NEITHER"


def test_fde_missing_evidence_is_neither_never_imputed():
    assert classify(None, False) == "NEITHER"
    assert classify(True, None) == "NEITHER"
    assert classify(None, None) == "NEITHER"


# ---- verdict discipline ------------------------------------------------------

def test_low_support_is_inconclusive_never_survived(tmp_path):
    r = Campaign([_card(support=5)], config=_cfg(tmp_path)).run()
    assert all(x["verdict"] == "INCONCLUSIVE" for x in r["records"])


def test_kill_contract_rejects_and_pins_evidence(tmp_path):
    r = Campaign([_card(kill=True)], config=_cfg(tmp_path)).run()
    assert r["records"][0]["verdict"] == "REJECTED"
    assert r["records"][0]["evidence"]["support"] == 100


def test_no_evidence_is_excluded_not_fabricated(tmp_path):
    bad = _card()
    bad.test = lambda params: None  # type: ignore[assignment]
    r = Campaign([bad], config=_cfg(tmp_path)).run()
    assert r["records"][0]["verdict"] == "NO-EVIDENCE"
    assert r["novelty"]["conditions"]["N1"]["measured"] == 0


def test_test_exception_fails_closed_per_row(tmp_path):
    boom = _card()

    def _explode(params):
        raise RuntimeError("battery broke")

    boom.test = _explode  # type: ignore[assignment]
    r = Campaign([boom, _card(card_id="c2")], config=_cfg(tmp_path)).run()
    verdicts = {x["card_id"]: x["verdict"] for x in r["records"]}
    assert verdicts["c1"] == "NO-EVIDENCE"
    assert verdicts["c2"] == "SURVIVED"


def test_idempotent_replay_adjudicates_once(tmp_path):
    r = Campaign([_card()], config=_cfg(tmp_path, budget=10)).run()
    assert len(r["records"]) == 1  # one (card, params) pair, one verdict


# ---- determinism -------------------------------------------------------------

def test_same_seed_byte_identical_report(tmp_path):
    a = Campaign([_card()], config=_cfg(tmp_path / "a")).run()
    b = Campaign([_card()], config=_cfg(tmp_path / "b")).run()
    assert a["report"] == b["report"]
    assert json.dumps(a["records"], sort_keys=True) == \
        json.dumps(b["records"], sort_keys=True)


# ---- the novelty contract is computed, never asserted ------------------------

def test_novelty_requires_all_five_conditions(tmp_path):
    cards = [_card(card_id=f"c{i}", family=f"f{i}", coordinate=f"x{i}",
                   demo=(i == 0)) for i in range(5)]
    r = Campaign(cards, NoveltyContract(min_families=3, min_cells=5,
                                        min_demonstrations=1),
                 config=_cfg(tmp_path)).run()
    assert r["terminal"] == "NOVELTY"
    assert all(c["met"] for c in r["novelty"]["conditions"].values())


def test_n4_fail_closed_without_demonstration(tmp_path):
    cards = [_card(card_id=f"c{i}", family=f"f{i}", coordinate=f"x{i}")
             for i in range(5)]
    r = Campaign(cards, config=_cfg(tmp_path, budget=4)).run()
    assert r["terminal"] == "PRE-NOVELTY"
    assert r["novelty"]["conditions"]["N4"]["met"] is False


def test_banned_shape_blocks_graduation(tmp_path):
    cards = [_card(card_id=f"c{i}", family=f"f{i}", coordinate=f"x{i}",
                   demo=(i == 0),
                   claim="A guaranteed bound holds." if i == 0
                   else "A measured bound holds.")
             for i in range(5)]
    r = Campaign(cards, config=_cfg(tmp_path, budget=4)).run()
    assert r["terminal"] == "PRE-NOVELTY"
    assert "guaranteed" in r["novelty"]["banned_hits"]


def test_banned_scan_is_case_insensitive():
    assert scan_banned_shapes(["This is a SURE THING"]) == ["sure thing"]


# ---- plateau honesty ----------------------------------------------------------

def test_plateau_notice_once_per_plateau(tmp_path):
    r = Campaign([_card(kill=True)],
                 config=CampaignConfig(seed=0, cycle_budget=12,
                                       plateau_notice_after=3,
                                       out_dir=tmp_path)).run()
    assert r["terminal"] == "PRE-NOVELTY"
    assert len(r["notices"]) == 1
    assert r["notices"][0]["kind"] == "STAGNATION-NOTICE"


def test_plateau_is_a_designed_success_state(tmp_path):
    r = Campaign([_card(support=1)], config=_cfg(tmp_path, budget=2)).run()
    assert r["terminal"] == "PRE-NOVELTY"
    assert "designed success state" in r["report"]


# ---- report integrity ----------------------------------------------------------

def test_report_cites_cards_and_never_pads(tmp_path):
    r = Campaign([_card(kill=True)], config=_cfg(tmp_path)).run()
    assert "c1" in r["report"]
    assert "(none — the honest empty set, never padded)" in r["report"]


def test_state_and_report_written(tmp_path):
    Campaign([_card()], config=_cfg(tmp_path)).run()
    assert (tmp_path / "campaign_state.json").exists()
    assert (tmp_path / "REPORT.md").exists()
    state = json.loads((tmp_path / "campaign_state.json").read_text())
    assert state["schema"] == "somnium.campaign.v1"


# ---- admission gates ------------------------------------------------------------

def test_malformed_card_never_dreams():
    bad = _card()
    bad.template = "T9-unknown"
    with pytest.raises(ValueError):
        Campaign([bad])


def test_duplicate_card_ids_refused():
    with pytest.raises(ValueError):
        Campaign([_card(), _card()])


def test_empty_campaign_refused():
    with pytest.raises(ValueError):
        Campaign([])