"""Opt-in observer for accepted edges crossing an explicitly declared invariant."""

from functools import lru_cache


class BoundaryCollector:
    def __init__(self, engine, max_states):
        self.engine = engine
        self.violated = lru_cache(maxsize=max_states)(engine.invariants)
        self.witnesses = {}
        self.limit = 64
        self.truncated = False

    def record(self, before, step, prefix):
        after_rules = self.violated(step.after)
        if not after_rules:
            return
        previous = self.violated(before)
        for rule in after_rules:
            if rule in previous:
                continue
            index = int(rule.rsplit(".", 1)[1])
            refs = self.engine.compiled.expressions[("invariants", index)].refs
            sites = []
            for effect in step.effects:
                if not effect.fired:
                    continue
                if (
                    (effect.assignment and effect.assignment[0] in refs)
                    or (effect.reward_delta and "reward" in refs)
                    or any(
                        name in refs and delta
                        for name, delta in effect.contribution_delta
                    )
                ):
                    sites.append(effect.rule_id)
            signature = (rule, step.move.action, tuple(sites))
            if signature in self.witnesses:
                continue
            if len(self.witnesses) >= self.limit:
                self.truncated = True
                return
            self.witnesses[signature] = (*prefix, step.move)

    def extra(self, original):
        return tuple(
            (key[0], word)
            for key, word in self.witnesses.items()
            if original.get(key[0]) != word
        )
