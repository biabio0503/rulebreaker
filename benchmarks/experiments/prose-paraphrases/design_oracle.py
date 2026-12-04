"""Independent functional definition of each bounded tabletop design; no RuleBreak imports."""

INITIAL = {
    "removal": (5,),
    "score": (0,),
    "exchange": (4, 0),
    "overshoot": (0,),
    "alternating": (3,),
    "first_award": (0,),
}
CHOICES = {
    "removal": (1, 2),
    "score": ("flag",),
    "exchange": ("buy",),
    "overshoot": (1, 2, 3),
    "alternating": ("black", "white"),
    "first_award": ("ring",),
}


def terminal(name, state):
    if name in {"removal", "alternating"}:
        return state[0] == 0
    if name in {"score", "first_award"}:
        return state[0] == 9
    if name == "exchange":
        return state[0] < 2
    assert name == "overshoot"
    return state[0] == 4


def transition(name, state, action):
    if terminal(name, state):
        return None
    n = state[0]
    if name == "removal":
        return (n - action,) if n >= action else None
    if name == "score":
        return (n + 3,)
    if name == "exchange":
        return (n - 2, state[1] + 1) if n >= 2 else None
    if name == "overshoot":
        return (n + action if n + action <= 4 else n,)
    if name == "alternating":
        player = "black" if n % 2 else "white"
        return (n - 1,) if action == player else None
    assert name == "first_award"
    return (n + (5 if n == 0 else 2),)
