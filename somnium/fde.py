"""Four-corner (tetralemma) evidence classification.

Every adjudicated candidate lands in exactly one articulate corner:

* TRUE    — positive evidence, no negative evidence;
* FALSE   — negative evidence, no positive evidence;
* BOTH    — positive AND negative evidence (contested — surfaced, never
            averaged away);
* NEITHER — no usable evidence either way (the honest fourth corner;
            a blind instrument speaks with its reason, never a shrug).

Uncertainty is a coordinate, not a residue. Missing evidence is None,
never imputed to False.
"""
from __future__ import annotations

from typing import Optional

CORNERS = ("TRUE", "FALSE", "BOTH", "NEITHER")


def classify(positive: Optional[bool], negative: Optional[bool]) -> str:
    """Map (positive, negative) evidence flags to a corner.

    None means "not measured" and forces NEITHER — an unmeasured axis is
    never silently treated as a measured negative.
    """
    if positive is None or negative is None:
        return "NEITHER"
    if positive and negative:
        return "BOTH"
    if positive:
        return "TRUE"
    if negative:
        return "FALSE"
    return "NEITHER"