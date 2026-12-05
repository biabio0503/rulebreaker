"""Independent scorer integrity checks using hand-authored observations; no product imports."""

import argparse
import sys
from copy import deepcopy
from pathlib import Path

from cohort import catalog
from grade_controls import pairset, reference, targets_for, verify_registered, view


def test(refmod):
    Reference, expression = refmod.Reference, refmod.expression
    cases={c["label"]:c for c in catalog("dev")}
    good=cases["missing-guard"]
    def manufactured(case,names,kind,expect):
        r=reference(case["candidate"],Reference)
        actor=r.default
        moves=[{"actor":actor,"action":a,"params":{}} for a in names]
        states,legal=r.replay(moves)
        ends=[view(r,s,expression) for s in states]
        trace=[{"before":ends[i],"after":ends[i+1],"allowed":x,
                "reason":"ALLOWED" if x else "GUARD_FALSE"} for i,x in enumerate(legal)]
        peer={"actor":actor,"action":"draw_indigo","params":{}}
        peer_state,peer_legal=r.step(states[-2],peer)
        evidence={"step_reason":trace[-1]["reason"],"peer_action":peer["action"],
                  "peer_allowed":peer_legal,"peer_reason":"ALLOWED" if peer_legal else "GUARD_FALSE"}
        if kind=="transition":
            evidence.update(field="credit",peer_field="credit",before=states[-2][actor]["credit"])
        return {"observed":evidence,"actor":actor,"moves":moves,"condition":{"action":names[-1],"kind":kind,"expect":expect},
                "property_id":"sample","first_violation_step":len(moves),"initial":ends[0],"trace":trace,
                "expected":peer_legal if kind=="permission" else peer_state[actor]["credit"],
                "actual":legal[-1] if kind=="permission" else states[-1][actor]["credit"],
                "causes":[{"side":"candidate","path":case["targets"][0]["cause"]}]}
    def judge(case,w):
        return targets_for(case,reference(case["candidate"],Reference),reference(case["intended"],Reference),w,expression)
    live=manufactured(good,["draw_teal"],"permission","open_gate")
    assert judge(good,live)==(True,[0],[0])
    assert judge(cases["special-card"],live)==(True,[],[])
    effect=cases["missing-charge"]
    e=manufactured(effect,["prepare","draw_teal"],"transition","post_credit == pre_credit - 1")
    assert judge(effect,e)==(True,[0],[0])
    for change in ("actor","state","expected","cause","formula","first","truncated","peer"):
        w=deepcopy(live)
        if change=="peer": w["observed"]["peer_allowed"]=True
        if change=="actor": w["actor"]="intruder"
        if change=="state": w["trace"][-1]["before"]["seat"]["state"]["amber"]=True
        if change=="expected": w["expected"]=True
        if change=="first": w["first_violation_step"]=0
        if change=="truncated": w["trace"]=[]
        if change=="cause": w["causes"].append({"side":"candidate","path":["state","amber"]})
        if change=="formula": w["condition"]["expect"]=False
        replay,hit,exact=judge(good,w)
        if change=="cause": assert replay and hit and not exact
        elif change=="formula":
            # A permanent ban happens to prefer the intended denial here. It has no matching target
            # constraint on states where the normative move is legal; a local match alone is ambiguous.
            assert replay and not hit
        else: assert not replay,(change,w)
    excessive=cases["excess-guard"]
    rejected=manufactured(excessive,["prepare","draw_teal"],"permission",excessive["intended"]["actions"][2]["guard"])
    assert judge(excessive,rejected)==(True,[0],[0])
    assert pairset([["a","b"],["b","c"]])=={("a","b"),("b","c")}
    for split,states in (("dev",308),("test",236)):
        assert sum(verify_registered(c, reference(c["candidate"],Reference),reference(c["intended"],Reference))
                   for c in catalog(split))==states
    print("Independent replay, attribution, all registered labels and family pair controls passed.")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--reference-dir",type=Path,required=True)
    args=ap.parse_args()
    sys.path.insert(0,str(args.reference_dir.resolve()))
    import oracle

    test(oracle)
