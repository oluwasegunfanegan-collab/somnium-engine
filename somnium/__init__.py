"""SOMNIUM — a deterministic hypothesis-dreaming campaign engine.

Dream candidate hypotheses against your own test battery, classify the
evidence through a four-corner (tetralemma) algebra, and let a COMPUTED
novelty contract — never an assertion — decide when the campaign has
earned a report. Kill contracts, honest INCONCLUSIVE states, and the
plateau as a designed success state are first-class.

Public, domain-agnostic extraction of an in-house campaign architecture.
No domain data, no measured constants, no strategy surface ships here.
"""
from .cards import HypothesisCard, TEMPLATES
from .fde import classify, CORNERS
from .novelty import NoveltyContract, score_novelty, scan_banned_shapes
from .engine import Campaign, CampaignConfig

__version__ = "0.1.0"
__all__ = [
    "HypothesisCard", "TEMPLATES",
    "classify", "CORNERS",
    "NoveltyContract", "score_novelty", "scan_banned_shapes",
    "Campaign", "CampaignConfig",
]