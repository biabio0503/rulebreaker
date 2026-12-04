"""Validation substitutes for two shared mutation templates, on the frozen Coup model."""

from .economy import change, mut, put


def replacement_mutants():
    """Return Coup-specific reachable defects keyed by their archived family."""
    return {
        "confirmed-assassin-fee": mut(
            "Uncontested bluff is secretly penalized",
            [
                (
                    "actions.respect_block.effects",
                    [put("phase", 6), put("other", "other - 1", "not contessa")],
                )
            ],
            "D",
            4,
            "The defender has no Contessa, claims to block, and the attacker explicitly accepts.",
            "The arbiter looks at a hidden hand and penalizes a bluff although nobody challenged it.",
            "claim_assassin waive_challenge block respect_block",
            "allowed and not contessa and other == 1 and phase == 6",
            "Leave an accepted role claim unresolved with respect to the target's private cards.",
            "uncontested-private-claim-adjudication",
        ),
        "mandatory-coup-at-ten": mut(
            "Withdrawn assassination outlives its claimant's concession",
            change("withdraw_claim", 1, 3),
            "G",
            4,
            "The initial Assassin claim is challenged and surrendered while the target declines to block.",
            "The failed initial claim still opens an Assassinate window and removes a target influence.",
            "claim_assassin challenge withdraw_claim accept_hit",
            "allowed and own == 1 and other == 1 and coins == 9",
            "Cancel the underlying action on a lost initial challenge, before the counter-action window.",
            "conceded-role-action-survives-challenge",
        ),
    }
