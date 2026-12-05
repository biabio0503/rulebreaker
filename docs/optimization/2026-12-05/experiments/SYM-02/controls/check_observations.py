"""Additional metamorphic and independent differential checks outside the frozen score panel."""

import json
from copy import deepcopy

from cohort import boolean, integer, model, put, rule


def run():
    from oracle import Reference, expression
    from rulebreak.dsl.compiler import compile_model
    from rulebreak.dsl.expressions import BOOL, INT, parse_expression
    from rulebreak.verify.semantic_types import SemanticRequest
    from rulebreak.verify.semantic_v2 import replay_semantic_witness, verify_semantic
    from rulebreak.verify.symmetry import shape

    def evaluate(expr,values):
        try:
            return ("value",expr.evaluate(values))
        except ValueError:
            return ("error",)

    exprs=["flag and n + 1 > 0", "n + 1 > 0 and flag",
           "n >= 1 and flag", "flag and 1 <= n",
           "not not flag", "flag", "n - 1 > n", "n > n - 1"]
    nodes=[parse_expression(t,{"flag":BOOL,"n":INT},BOOL) for t in exprs]
    for n in (-(2**31),-1,0,1,2**31-1):
        for flag in (False,True):
            values={"n":n,"flag":flag}
            for i,a in enumerate(nodes):
                for b in nodes[:i]:
                    if shape(a,{})==shape(b,{}):
                        assert evaluate(a,values)==evaluate(b,values)
    assert shape(nodes[0],{})!=shape(nodes[1],{})
    assert shape(nodes[2],{})==shape(nodes[3],{})

    fields={"stock":integer(1,2), **{n:boolean() for n in ("sky","lake","cliff")}}
    actions=[rule("play_"+n, f"not {n} and stock {op} 1",[put(n,True)])
             for n,op in (("sky",">="),("lake",">="),("cliff",">"))]
    model_a=model(fields,actions,("p","q"))
    request=SemanticRequest(mode="rules",symmetry_inference=True)
    for edition in (model_a,deepcopy(model_a)):
        if edition is not model_a:
            edition["actors"].reverse()
            edition["actions"]=[edition["actions"][2],edition["actions"][1],edition["actions"][0]]
            edition["state"]=dict(reversed(edition["state"].items()))
        compiled=compile_model(json.dumps(edition))
        result=verify_semantic(compiled,request,symmetry_strategy="dependency")
        warning=next(w for w in result.findings if w.condition and w.condition.action=="play_cliff")
        assert warning.certainty=="POTENTIAL_RISK" and warning.first_violation_step==1
        observed=warning.observed
        oracle=Reference(edition)
        word=[m.model_dump() for m in warning.moves]
        states,accepted=oracle.replay(word)
        sibling=dict(word[-1],action=observed["peer_action"])
        assert oracle.step(states[-2],sibling)[1] is True and accepted[-1] is False
        assert warning.expected is True and warning.actual is False
        assert replay_semantic_witness(compiled,request,warning)
        assert expression("stock == 1",states[-2][word[-1]["actor"]])
    print("Checked ordered-overflow semantics at both limits and a reachable comparator difference after player/action reordering.")


if __name__=="__main__":
    run()
