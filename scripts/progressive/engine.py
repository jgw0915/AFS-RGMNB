"""Streaming training and compact per-member prediction checkpoints."""
from dataclasses import dataclass, asdict
from itertools import combinations
from time import perf_counter as clock
from statistics import mean

import numpy as np
from scipy.sparse import vstack
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig, search_subspaces
from afs_rgmnb.methods.mnb import SubspaceMNB, MNBParameters
from afs_rgmnb.methods.pso import PSOConfig
from afs_rgmnb.methods.partial_random import PartialLayout
from afs_rgmnb.methods.random_generation import _open_uniform, position_to_parameters
from afs_rgmnb.experiments.scalable import compact_swarm
from . import bagging as bg
from .design import require
from .inputs import digest


@dataclass(frozen=True)
class InertiaOnly(PSOConfig):
    """Only this diagnostic permits zero coefficients. Validate all other fields."""
    def __post_init__(self):
        require(self.method_variant=="partial_random" and
                all(type(x) in (float,int) and x==0 for x in (self.c1,self.c2)),
                "Inertia-only requires two zeros and Partial")
        checked=PSOConfig(**dict(asdict(self),c1=1.4,c2=1.4))
        for k,v in asdict(checked).items():
            if k not in ("c1","c2"):
                object.__setattr__(self,k,v)


def summarize(pred, truth, nclasses):
    pred=np.asarray(pred)
    labels,ties=bg.vote(pred,nclasses)
    acc=(pred==truth).mean(axis=1)
    disagreement=[float(np.mean(x!=y)) for x,y in combinations(pred,2)]
    return dict(accuracy=float(np.mean(labels==truth)),ties=ties,n=len(truth),
                member_accuracy=acc.tolist(),disagreement=mean(disagreement) if disagreement else None)


def ensemble(members, target, search, classes, width, coverage, overlap, feature_s):
    start=clock()
    models=tuple(members)
    assembly=clock()-start+sum(m.get("decode_s",0) for m in models)
    start=clock()
    predictions,ties=bg.vote([m["val"] for m in models],classes)
    predict_s=clock()-start+sum(m["predict_s"] for m in models)
    val=summarize([m["val"] for m in models],target,classes)
    require(ties==val["ties"] and np.mean(predictions==target)==val["accuracy"],"Voting drift")
    parts={k:sum(m.get(k,0) for m in models) for k in
           ("bootstrap_s","fit_s","init_s","initial_score_s","random_s","pso_s","updates_s")}
    return dict(**val,search=summarize([m["search"] for m in models],search,classes)["accuracy"],
                width=width,G=len(models),union=coverage,overlap=overlap,
                evaluations=sum(m.get("evals",0) for m in models),
                build_s=feature_s+sum(m["train_s"] for m in models)+assembly,
                feature_s=feature_s,assembly_s=assembly,predict_s=predict_s,**parts)


def benchmark(arm,job,data,Xval,yval,classes,guard):
    start=clock()
    fit_only=arm.endswith("F")
    chi=arm in ("B02","B02F","BAG")
    spec=job["bag"] if arm=="BAG" else job["values"]
    G=1 if arm=="B03" else spec["G"]
    train=data.X_fit if fit_only else vstack([data.X_fit,data.X_search],format="csr")
    y=data.y_fit if fit_only else np.concatenate([data.y_fit,data.y_search])
    encoded=np.searchsorted(classes,y)
    train=bg.counts(train)
    cols=bg.rank(train,y,spec["m"]) if chi else np.arange(train.shape[1])
    if chi:
        train=train[:,cols].tocsr()
    feature_s=clock()-start
    members=[]
    for i in range(G):
        guard(arm,i,0)
        start=clock()
        idx=None if arm=="B03" else bg.bootstrap(len(y),job["seed"],i)
        sampled=clock()
        model=bg.log_model(bg.fit(train,encoded,len(classes),idx))
        fitted=clock()
        val=bg.predict(model,Xval[:,cols] if chi else Xval)
        predicted=clock()
        members.append(dict(val=val,search=bg.predict(model,data.X_search[:,cols] if chi else data.X_search),
                    train_s=fitted-start,predict_s=predicted-fitted,bootstrap_s=sampled-start if idx is not None else 0,
                    fit_s=fitted-sampled))
        del model
    result=ensemble(members,np.searchsorted(classes,yval),np.searchsorted(classes,data.y_search),
                    len(classes),len(cols),len(cols),1. if G>1 else None,feature_s)
    result.update(training_rows=len(y),columns_sha=digest(cols.astype("<i8")))
    return result


def adaptive(job,data,cp,guard):
    x=job["values"]
    a=AdaptiveConfig(x["G"],x["L"],x["m"],1.,.05,1.,.01,2,x["Tmax"])
    saved=cp.read("round")
    timing={}
    elapsed=0. if saved is None else saved["active_s"]
    def save(payload):
        nonlocal elapsed,started
        elapsed+=clock()-started
        cp.write("round",dict(payload,active_s=elapsed))
        guard("feature",len(payload["history"]),len(payload["history"])*x["G"]*x["L"])
        started=clock()
    guard("feature",0,0)
    started=clock()
    sel=search_subspaces(data.X_fit,data.y_fit,data.X_search,data.y_search,config=a,
        rng=np.random.default_rng(42),compact=True,resume=saved,on_round=save,timings=timing)
    elapsed+=clock()-started
    sets=[set(f) for f in sel.selected_subspaces]
    overlap=[len(u&v)/len(u|v) for u,v in combinations(sets,2)]
    last=sel.history[-1]
    stats=dict(rounds=len(sel.history),reason=sel.stop_reason,delta=last["delta"],
               deltas=[s["delta"] for s in sel.history],
               candidates=len(sel.history)*x["G"]*x["L"],
               selected_search=[g["accuracies"][g["selected_index"]] for g in last["groups"]],
               coverage=len(set.union(*sets)),overlap=mean(overlap) if overlap else None,
               feature_s=elapsed,kernels=timing)
    return sel,stats


def prior_search(model, X, y, budget, seed):
    rng=np.random.default_rng(np.random.SeedSequence([seed,373]))
    p=model.parameters_
    scores=X[:,p.feature_indices] @ np.log(p.feature_prob).T
    best=-1
    for _ in range(budget):
        priors=_open_uniform(rng,len(p.classes))
        priors/=priors.sum()
        count=int(np.sum(p.classes[(scores+np.log(priors)).argmax(1)]==y))
        if count>best:
            best,winner=count,priors
    return SubspaceMNB.from_parameters(MNBParameters(
        p.classes,p.feature_indices,winner,p.feature_prob,p.n_features_in))


def describe(s):
    steps=s["history"][1:]
    movement=[z["movement"]["all"] for z in steps]
    facts={k:sum(x[k] for x in movement) for k in
           ("coords","low","high","intended_l2","repaired_l2","l1","l2")}
    for k in ("actual_cos","repair_cos"):
        for j,field in enumerate(("sum","n","undefined")):
            facts[k+"_"+field]=sum(x[k][j] for x in movement)
    moves=s["evaluations"]-s["history"][0]["fitness_evaluation_count"]
    require(facts["low"]+facts["high"]==s["redraws"],"Redraw accounting")
    return dict(**facts,moves=moves,accepted=moves-s["resets"],
                strict=sum(z["pbest_accepted"] for z in steps),
                **{k:s[k] for k in ("seed","initial_sha","winner","resets","redraws",
                                    "dimension","iterations","evaluations","best_fitness","stop")})


def group(job,data,Xval,classes,f,seed,guard,i):
    x=job["values"]
    arms={}
    def score(code,model,**times):
        start=clock()
        val=model.predict_log_scores(Xval).argmax(1)
        elapsed=clock()-start
        search=model.predict_log_scores(data.X_search).argmax(1)
        arms[code]=dict(**times,predict_s=elapsed,val=val.tolist(),search=search.tolist())
    start=clock()
    fitted=SubspaceMNB(alpha=1.,class_order=classes).fit(data.X_fit,data.y_fit,f)
    elapsed=clock()-start
    score("P01",fitted,train_s=elapsed,fit_s=elapsed)
    traces={}
    for code,kind,c in (("P05",PSOConfig,1.4),("P06",InertiaOnly,0.)):
        if code not in job["arms"]:
            continue
        guard(code,i,0)
        config=kind(x["Np"],x["Imax"],c,c,None,"partial_random",1e-10,1.)
        s=compact_swarm(data,classes,f,config,seed,controls=code=="P05")
        t=s["seconds"]
        traces[code]=dict(describe(s),layout=s["contract"]["partial"])
        guard(code,i,s["evaluations"])
        for tag,field in ((code,"model"),("P03","initial"),("P04","random")):
            if s[field] is None:
                continue
            start=clock()
            model=SubspaceMNB.from_parameters(position_to_parameters(s[field],classes,f,data.X_fit.shape[1]))
            decode=clock()-start
            optimizer=field=="model"
            extra=t["independent_random"] if tag=="P04" else 0.
            fixed=t["fixed_estimation"]+t["cache_setup"]
            duration=t["pso"] if optimizer else fixed+t["initialization"]+t["initial_fitness"]+extra
            score(tag,model,train_s=duration,decode_s=decode,fit_s=fixed,init_s=t["initialization"],
                  initial_score_s=t["initial_fitness"],pso_s=t["pso"] if optimizer else 0.,
                  updates_s=t["updates"] if optimizer else 0.,random_s=extra,
                  evals=x["Np"] if tag=="P03" else s["evaluations"])
        if code=="P05":
            start=clock()
            model=SubspaceMNB(alpha=1.,class_order=classes).fit(data.X_search,data.y_search,f)
            fit=clock()-start
            winner=prior_search(model,data.X_search,data.y_search,s["evaluations"],seed)
            total=clock()-start
            score("P02",winner,train_s=total,fit_s=fit,random_s=total-fit,evals=s["evaluations"])
        else:
            for k in ("initial_sha","layout","seed","evaluations"):
                require(traces["P05"][k]==traces[code][k],"Unequal P06 pairing or budget")
    return dict(arms=arms,traces=traces,seed=seed,features=digest(f.astype("<i8")))


def compute(job,prepared,cp,guard):
    data,Xval,yval,columns=prepared
    classes=np.unique(data.y_fit)
    outcomes={}
    for arm in job["arms"]:
        if arm.startswith("B"):
            record=cp.read(arm)
            if record is None:
                record=benchmark(arm,job,data,Xval,yval,classes,guard)
                cp.write(arm,record)
            outcomes[arm]=record
    sel,stats=adaptive(job,data,cp,guard)
    groups=[]
    for i,f in enumerate(sel.selected_subspaces):
        seed=int(np.random.SeedSequence([job["seed"],i]).generate_state(1)[0])
        key=f"member{i}"
        item=cp.read(key)
        if item is None:
            item=group(job,data,Xval,classes,f,seed,guard,i)
            cp.write(key,item)
        require(item["features"]==digest(f.astype("<i8")) and item["seed"]==seed,"Wrong subspace")
        if item["traces"]:
            layout=PartialLayout.estimate(data.X_search[:,f],data.y_search,classes,f,len(columns),seed,1.)
            for trace in item["traces"].values():
                require(trace["layout"]==layout.metadata(),"Wrong pair or fixed parameters")
        groups.append(item)
        guard("member_saved",i,sum(t["evaluations"] for t in item["traces"].values()))
    for arm in groups[0]["arms"]:
        outcomes[arm]=ensemble([g["arms"][arm] for g in groups],np.searchsorted(classes,yval),
            np.searchsorted(classes,data.y_search),len(classes),job["values"]["m"],stats["coverage"],
            stats["overlap"],stats["feature_s"])
    return dict(outcomes=outcomes,feature=stats,class_sha=digest(classes),vocabulary=len(columns),
                groups=[{k:v for k,v in g.items() if k!="arms"} for g in groups])
