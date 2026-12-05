"""Independently replay and score frozen symmetry-control predictions."""

import argparse
import gzip
import itertools
import json
import math
import statistics
import sys
from collections import Counter, deque
from hashlib import sha256
from pathlib import Path

from cohort import catalog, digest


def same(a,b):
    return json.dumps(a,sort_keys=True) == json.dumps(b,sort_keys=True)


def reference(model,Reference):
    ref=Reference(model)
    for actor,row in ref.initial.items():
        row["active_player"]=actor
    return ref


def view(ref, position, expression):
    model=ref.model
    return {actor:{"state":{k:row[k] for k in model["state"]},
                   "contribution":{k:row[k] for k in model["contribution"]},
                   "reward":row["reward"],"terminal":bool(expression(model.get("terminal",False),row))}
            for actor,row in position.items()}


def condition(w,before,after,move,allowed,expression):
    prop=w["condition"]
    if (prop["action"] != move["action"] or prop.get("actor") not in (None,move["actor"])
        or any(move["params"].get(k)!=v for k,v in prop.get("params",{}).items())):
        return None
    old=before[move["actor"]]
    pre=old | {"pre_"+n:v for n,v in old.items()} | move["params"]
    if not expression(prop.get("when",True),pre) or expression(prop.get("exempt_when",False),pre):
        return None
    if prop["kind"]=="permission":
        return bool(expression(prop["expect"],pre)),allowed
    if prop["kind"]=="transition" and allowed:
        new=after[move["actor"]]
        post=pre | new | {"post_"+n:v for n,v in new.items()} | move["params"]
        return True,bool(expression(prop["expect"],post))
    return None


def replay(ref,w,expression):
    word=w.get("moves",[])
    if (not word or len(word)!=len(w["trace"]) or w["actor"]!=word[-1]["actor"]
        or not same(w["initial"],view(ref,ref.initial,expression))):
        return None
    states,decisions=ref.replay(word)
    if not all(decisions[:-1]):
        return None
    observations=w.get("observed",{})
    if "peer_action" not in observations:
        return None
    observed=[]
    for i,m in enumerate(word):
        frm=w["trace"][i]
        if (not same(frm["allowed"],decisions[i])
            or not same(frm["before"],view(ref,states[i],expression))
            or not same(frm["after"],view(ref,states[i+1],expression))):
            return None
        witness_pair=condition(w,states[i],states[i+1],m,decisions[i],expression)
        if witness_pair is None or witness_pair[0]==witness_pair[1]:
            continue
        parent=states[i]
        peer={"actor":m["actor"],"action":observations["peer_action"],
              "params":{k.removeprefix("peer_param."):v for k,v in observations.items()
                        if k.startswith("peer_param.")}}
        if peer["action"]==m["action"] or peer["action"] not in ref.actions:
            return None
        sibling,peer_allowed=ref.step(parent,peer)
        other_guard=ref.actions[peer["action"]].get("guard",True)
        peer_reason="ALLOWED" if peer_allowed else ("GUARD_FALSE" if not expression(
            other_guard,parent[m["actor"]]|peer["params"]) else "OUT_OF_RANGE")
        if i==len(word)-1 and (not same(observations["peer_allowed"],peer_allowed)
            or observations["peer_reason"]!=peer_reason or observations["step_reason"]!=frm["reason"]):
            return None
        if w["condition"]["kind"]=="permission":
            pair=(peer_allowed,decisions[i])
            if pair[0]!=witness_pair[0]:
                continue
        else:
            field,peer_field=observations["field"],observations["peer_field"]
            if not peer_allowed or not same(parent[m["actor"]][field],parent[m["actor"]][peer_field]):
                continue
            pair=(sibling[m["actor"]][peer_field],states[i+1][m["actor"]][field])
            if i==len(word)-1 and not same(observations["before"],parent[m["actor"]][field]):
                return None
        if not same(*pair):
            observed.append((i+1,pair))
    if (not observed or observed[-1][0]!=len(word) or observed[0][0]!=w.get("first_violation_step")
        or not same(list(observed[-1][1]),[w["expected"],w["actual"]])):
        return None
    return states[-2],states[-1],decisions[-1]


def differs(target,actor,after,allowed,expected,should_allow):
    if target["kind"]=="guard":
        return allowed!=should_allow
    return allowed and should_allow and not same(after[actor][target["field"]],expected[actor][target["field"]])


def sound_permission(ref,norm,w,expression):
    """For this warning direction, compare the submitted assumption with the registered guard on all reachable contexts."""
    move=w["moves"][-1]
    intended_guard=norm.actions[move["action"]].get("guard",True)
    pending=deque([ref.initial])
    seen={digest(ref.initial)}
    choices=list(ref.grounded())
    while pending:
        parent=pending.popleft()
        check=condition(w,parent,parent,move,False,expression)
        env=parent[move["actor"]] | move["params"]
        if check is not None and check[0]==w["expected"] and check[0]!=bool(expression(intended_guard,env)):
            return False
        for other in choices:
            child,allowed=ref.step(parent,other)
            key=digest(child)
            if allowed and key not in seen:
                seen.add(key)
                pending.append(child)
    return True


def targets_for(case,ref,norm,w,expression):
    checked=replay(ref,w,expression)
    if checked is None:
        return False,[],[]
    before,after,allowed=checked
    m=w["moves"][-1]
    expected,should_allow=norm.step(before,m)
    found=[]
    exact=[]
    for i,t in enumerate(case["targets"]):
        if (m["action"]!=t["action"] or w["condition"]["kind"]!=
            ("permission" if t["kind"]=="guard" else "transition")
            or not differs(t,m["actor"],after,allowed,expected,should_allow)):
            continue
        if t["kind"]=="guard" and not sound_permission(ref,norm,w,expression):
            continue
        corrected=condition(w,before,expected,m,should_allow,expression)
        if corrected is None or not same(*corrected):
            continue
        # Changing only the labelled field must eliminate the observed difference.
        if t["kind"]=="effect":
            changed={k:v.copy() for k,v in after.items()}
            field=t["field"]
            shared=ref.model["state"][field].get("scope")=="shared"
            for actor,row in changed.items():
                if actor==m["actor"] or shared:
                    row[field]=expected[actor][field]
            correction=condition(w,before,changed,m,True,expression)
            if correction is None or not same(*correction):
                continue
        found.append(i)
        if {tuple(x["path"]) for x in w["causes"] if x["side"]=="candidate"}=={tuple(t["cause"])} and all(
                x["side"]=="candidate" for x in w["causes"]):
            exact.append(i)
    return True,found,exact


def verify_registered(case,ref,norm):
    """Find every labelled target on the candidate's reachable graph, independently of product paths."""
    witness={}
    initial=ref.initial
    pending=deque([(initial,[])])
    seen={digest(initial)}
    moves=list(ref.grounded())
    while pending:
        parent,word=pending.popleft()
        for m in moves:
            child,legal=ref.step(parent,m)
            for i,t in enumerate(case["targets"]):
                if t["action"]!=m["action"] or i in witness:
                    continue
                intended,accepted=norm.step(parent,m)
                if differs(t,m["actor"],child,legal,intended,accepted):
                    witness[i]=word+[m]
            if legal and digest(child) not in seen:
                seen.add(digest(child))
                pending.append((child,word+[m]))
    if len(witness)!=len(case["targets"]):
        raise ValueError("A registered supplementary target is unreachable")
    return len(seen)


def pairset(families):
    return {tuple(sorted(p)) for group in families for p in itertools.combinations(set(group),2)}


def summary(raw,Reference,expression):
    cohort=catalog(raw["split"])
    if raw["catalog_sha256"] != digest(cohort) or len(raw["rows"])!=len(cohort):
        raise ValueError("Invalid raw catalog")
    c=Counter()
    risks_by_model=[]
    worker_ms=[]
    process_ms=[]
    rss=[]
    detail=[]
    for i,(case,pred) in enumerate(zip(cohort,raw["rows"],strict=True)):
        if pred["row"]!=i or pred["input_sha256"]!=digest(case["candidate"]):
            raise ValueError("Invalid input pairing")
        targets=case["targets"]
        c["models"]+=1
        positive=bool(targets)
        c["positive" if positive else "normal"]+=1
        for t in targets:
            c[t["kind"]+"_total"]+=1
        ref=reference(case["candidate"],Reference)
        norm=reference(case["intended"],Reference)
        c["oracle_states"]+=verify_registered(case,ref,norm)
        if "result" not in pred:
            c["errors"]+=1
            c["missing_normal"]+=int(not positive)
            detail.append({"label":case["label"],"error":pred.get("error")})
            continue
        res=pred["result"]
        if res["search_extent"] in ("invalid_input","evaluation_error") or res["reason"] in ("cancelled","timeout"):
            c["partial_or_error"]+=1
        p=pairset(pred["families"])
        truth=pairset(case["families"])
        universe=pairset([[x["id"] for x in case["candidate"]["actions"]]])
        if not p<=universe:
            raise ValueError("Unknown predicted action")
        c["pair_tp"]+=len(p&truth)
        c["pair_fp"]+=len(p-truth)
        c["pair_fn"]+=len(truth-p)
        c["pair_tn"]+=len(universe-(p|truth))
        c["family_exact"]+=int(p==truth)
        found=set()
        exact=set()
        allw=res["findings"]
        c["confirmed"]+=sum(w["certainty"]=="CONFIRMED" for w in allw)
        unique={}
        for w in allw:
            if w["certainty"]=="POTENTIAL_RISK":
                c["raw_warnings"]+=1
                unique.setdefault(digest(w),w)
        row_replay=0
        for w in unique.values():
            try:
                replayed,hit,minimum=targets_for(case,ref,norm,w,expression)
            except (KeyError,TypeError,ValueError,IndexError,SyntaxError):
                replayed,hit,minimum=False,[],[]
            c["replayed"]+=int(replayed)
            row_replay+=int(replayed)
            c["correct_warnings"]+=int(bool(hit))
            found.update(hit)
            exact.update(minimum)
        c["warnings"]+=len(unique)
        c["normal_warned"]+=int(not positive and bool(unique))
        c["all_positive_hits"]+=int(positive and len(found)==len(targets))
        c["all_exact_causes"]+=int(positive and len(exact)==len(targets))
        c["exact_causes"]+=len(exact)
        for j in found:
            c[targets[j]["kind"]+"_hits"]+=1
        risks_by_model.append(len(unique))
        worker_ms.append(pred["worker_ms"])
        process_ms.append(pred["elapsed_ms"])
        rss.append(pred["rss_mib"])
        detail.append({"label":case["label"],"warnings":len(unique),"replayed":row_replay,
                       "hits":sorted(found),"exact_causes":sorted(exact),"exact_family":p==truth,
                       "status":res["status"],"reason":res["reason"]})
    def ratio(n,d):
        return n/d if d else None
    def latency(xs):
        return {"median":statistics.median(xs),"p95":sorted(xs)[math.ceil(len(xs)*.95)-1],"max":max(xs)} if xs else {}
    tp,tn,fp,fn=(c["pair_"+k] for k in ("tp","tn","fp","fn"))
    return {"strategy":raw["strategy"],"split":raw["split"],"counts":dict(c),
            "family_accuracy":ratio(tp+tn,tp+tn+fp+fn),"family_f1":ratio(2*tp,2*tp+fp+fn),
            "guard_recall":ratio(c["guard_hits"],c["guard_total"]),"effect_recall":ratio(c["effect_hits"],c["effect_total"]),
            "risk_precision":ratio(c["correct_warnings"],c["warnings"]),"replay_rate":ratio(c["replayed"],c["warnings"]),
            "normal_warning_rate":ratio(c["normal_warned"],c["normal"]),"normal_warning_upper":ratio(c["normal_warned"]+c["missing_normal"],c["normal"]),
            "warnings_mean":ratio(c["warnings"],c["models"]),"warnings_per_model":latency(risks_by_model),
            "worker_ms":latency(worker_ms),"process_ms":latency(process_ms),"rss_mib":latency(rss),
            "elapsed_ms":raw["elapsed_ms"],"details":detail}


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("raw",type=Path)
    ap.add_argument("--sha256",required=True)
    ap.add_argument("--reference-dir",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    args=ap.parse_args()
    sys.path.insert(0,str(args.reference_dir.resolve()))
    from oracle import Reference,expression

    wire=args.raw.read_bytes()
    if sha256(wire).hexdigest()!=args.sha256:
        raise ValueError("Raw hash mismatch")
    result=summary(json.loads(gzip.decompress(wire)),Reference,expression)
    result["raw_sha256"]=args.sha256
    with args.out.open("x") as f:
        json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!="details"},indent=2))
