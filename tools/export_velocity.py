"""Reconcile private checkpoints and export only derived measurements."""
import csv
import json
from statistics import mean, pstdev
from scripts.run_velocity import R, OUT, ROWS, C, phase_a, b
from tools.report_partial_panel import audit_group, digest, verified

OLD = R.parent/"partial-random-mnb"


def save(key, rows):
    with (R/(key+".csv")).open("w",newline="",encoding="utf8") as f:
        w = csv.DictWriter(f, list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def group(k,s,a,i,base):
    audit_group(s,dict(classes=a["classes"],variant="partial_random",roles=base["roles"],
                       pso=s["contract"]["settings"]),i,dict(seed=a["initialization_seed"]))
    assert s["initial_sha"]==base["swarms"][i][1]
    assert s["contract"]["partial"]==a["partial"] and s["contract"]["features"]==a["features"]
    assert s["contract"]["bounds"]==C["bounds"][k[-3:]]
    assert s["control_additional_evaluations"]+50==s["evaluations"]
    steps = s["history"][1:]
    fresh = max([s["initial_fitness"]]+[x["best_reset"] for x in steps if x["best_reset"] is not None])
    moved = max((x["best_accepted"] for x in steps if x["best_accepted"] is not None),default=None)
    assert max(fresh,moved or 0)==s["best_fitness"]
    accepted = 50*len(steps)-s["resets"]
    winner = s["winner"]
    if winner=="accepted":
        winner += "_redraw" if steps[-1]["winner_repaired"] else "_clean"
    w = dict(id=k,group=i,seed=s["seed"],pair="|".join(map(str,a["partial"]["pair"])),
             fixed=a["partial"]["fixed_sha256"],initial_sha=s["initial_sha"],winner=winner,
             best_initial=s["initial_fitness"],best_fresh=fresh,best_move=moved,fitness=s["best_fitness"],
             beats_fresh=int(moved is not None and moved>fresh),evaluations=s["evaluations"],
             shared=50,random_extra=s["control_additional_evaluations"],stop=s["stop"])
    blocks = []
    for key in ("all","prior","first","second"):
        values = [x["movement"][key] for x in steps]
        m = {f:sum(x[f] for x in values) for f in ("coords","low","high","nan","intended_l2","repaired_l2","l1","l2")}
        for f in ("repair_cos","actual_cos"):
            for j,suffix in enumerate(("_sum","_n","_undefined")):
                m[f+suffix] = sum(x[f][j] for x in values)
        assert m["actual_cos_n"]+m["actual_cos_undefined"]==accepted
        assert m["repair_cos_n"]+m["repair_cos_undefined"]==50*len(steps)
        blocks.append(dict(id=k,group=i,block=key,moves=50*len(steps),accepted=accepted,**m))
    assert blocks[0]["low"]+blocks[0]["high"]==s["redraws"] and blocks[0]["nan"]==0
    return w,blocks


def export():
    cases,diag,direction,winners,timing,manifest = [],[],[],[],[],[]
    for row in ROWS:
        k = row["id"]
        path = OUT/k
        record = json.loads((path/"done.json").read_bytes())
        base = record["body"]["payload"]["base"]
        d = verified(path/"done.json","done",base)
        assert base["row"]==row
        if manifest:
            assert env==base["env"]
        env = base["env"]
        groups,origins,allblocks = [],[],[]
        for i,(a,_) in enumerate(base["swarms"]):
            p = path/f"g{i}.json"
            assert b.file_sha256(p)==d["receipts"][i]
            s = verified(p,f"g{i}",base)
            groups.append(s)
            w,blocks = group(k,s,a,i,base)
            direction.extend(blocks)
            allblocks.append(blocks[0])
            winners.append(w)
            origins.append(w)
        steps = [x for s in groups for x in s["history"][1:]]
        metrics = {f:sum(x[f] for x in allblocks) for f in list(allblocks[0])[3:]}
        def count(f):
            return sum(x[f] for x in steps)
        counts = {f:sum(w["winner"]==f for w in origins) for f in
                  ("initial","reset","accepted_redraw","accepted_clean")}
        ev = sum(s["evaluations"] for s in groups)
        diag.append(dict(id=k,dimension=s["dimension"],evaluations=ev,**metrics,
                         resets=count("particle_reset_count"),redraws=count("velocity_redraw_count"),
                         accepted_repaired=count("accepted_repaired"),strict_repaired=count("improved_repaired"),
                         strict_personal=count("pbest_accepted"),strict_global=count("gbest_accepted"),
                         beats_fresh=sum(w["beats_fresh"] for w in origins),**counts))
        def seconds(*names):
            return sum(g["seconds"][f] for g in groups for f in names)
        f = d["feature_s"]
        init = seconds("fixed_estimation","cache_setup","initialization","initial_fitness")
        ts = dict(id=k,feature_s=f,feature_run=d["owner"],fixed_s=seconds("fixed_estimation"),
                  cache_s=seconds("cache_setup"),init_s=seconds("initialization"),
                  initial_score_s=seconds("initial_fitness"),updates_s=seconds("updates"),
                  pso_s=seconds("pso"),random_extra_s=seconds("independent_random"),
                  peak_mib=d["peak"]/b.MIB,required_mib=d["required"]/b.MIB,
                  available_mib=d["available"]/b.MIB,cache_bytes=s["cache_bytes"])
        for method,search in (("initial",init),("random",init+ts["random_extra_s"]),("pso",ts["pso_s"])):
            score = d["scores"][method]
            build = f+search+score["assembly"]
            cases.append(dict(**row,method=method,lower=C["bounds"][row["config"]][0],
                              upper=C["bounds"][row["config"]][1],updates=len(steps) if method=="pso" else 0,
                              evaluations=150 if method=="initial" else ev,
                              search=score["search"]["accuracy"],accuracy=score["validation"]["accuracy"],
                              ties=score["validation"]["ties"],n=base["roles"]["rows"][2],
                              build_s=build,assembly_s=score["assembly"],predict_s=score["predict"],
                              status="complete"))
            if method=="pso":
                ts["build_s"]=build
        timing.append(ts)
        ab = phase_a(row["dataset"],int(row["unit"]),int(row["seed"]))
        manifest.append(dict(**row,started=d["started"],ended=d["ended"],status="complete",
                         mode="resumed" if d["resumed"] else "replayed" if k.endswith("V00") else "new",
                         receipt=b.file_sha256(path/"done.json"),groups=d["receipts"],roles=base["roles"],
                         partition=digest(base["roles"]),sources=base["sources"],base_config=base["base"],
                         configuration=digest([C,row["config"]]),class_order=digest(a["classes"]),
                         subspaces=d["features"],swarm_seeds=[x["seed"] for x in groups],
                         minimum_counts=ab["partition"]["role_min_class"],role_groups=ab["partition"]["role_groups"],
                         evaluations=ev,shared=150,extra=ev-150,artifact="experiment_results.csv#"+k))
    ledger = b.Checkpoints(OUT,env).read("seconds")
    assert len({r["id"] for r in cases})==84 and ledger<=C["budget_s"]
    assert not any(r["mode"]=="resumed" for r in manifest)
    lookup = {(r["id"],r["method"]):r for r in cases}
    times = {r["id"]:r for r in timing}
    prior = {tuple(r[j] for j in ("dataset","unit","seed","method")):r
             for r in csv.DictReader((OLD/"experiment_results.csv").open())}
    pairs = []
    for (k,m),x in lookup.items():
        if m!="pso":
            continue
        key = tuple(x[j] for j in ("dataset","unit","seed"))
        for arm in ("initial","random","pso"):
            y = lookup[k[:-3]+"V00",arm]
            archived = prior[key+("partial_"+("independent" if arm=="random" else arm),)]
            assert y["accuracy"]==float(archived["validation_accuracy"])
            assert y["search"]==float(archived["search_accuracy"])
            if arm!="pso":
                assert y["accuracy"]==lookup[k,arm]["accuracy"]
        for ref in ("initial","random","V00","V05","prior_only"):
            other = k[:-3]+ref if ref.startswith("V") else k
            if ref=="prior_only":
                a = prior[key+(ref,)]
                y = dict(search=float(a["search_accuracy"]),accuracy=float(a["validation_accuracy"]))
            else:
                y = lookup[other,"pso" if ref.startswith("V") else ref]
            delta = x["accuracy"]-y["accuracy"]
            pairs.append(dict(id=k,reference=ref,accuracy_pp=100*delta,search_pp=100*(x["search"]-y["search"]),
                              outcome="W" if delta>0 else "L" if delta<0 else "T",
                              build_s=x["build_s"]-y["build_s"] if "build_s" in y else None,
                              pso_s=times[k]["pso_s"]-times[other]["pso_s"] if ref.startswith("V") else None))
    summary = []
    for name in ("20news","lsu"):
        for v in C["bounds"]:
            z = [x for x in cases if x["dataset"]==name and x["config"]==v and x["method"]=="pso"]
            ids = [r["id"] for r in z]
            t = dict(dataset=name,config=v,n=len(z))
            for field in ("accuracy","search","build_s","pso_s"):
                values = [(times[x["id"]] if field=="pso_s" else x)[field] for x in z]
                t[field],t[field+"_sd"]=mean(values),pstdev(values)
            for ref in ("initial","random","V00","V05","prior_only"):
                pp = [x for x in pairs if x["id"] in ids and x["reference"]==ref]
                t[ref+"_pp"]=mean(x["accuracy_pp"] for x in pp)
                t[ref+"_wtl"]="/".join(str(sum(x["outcome"]==q for x in pp)) for q in "WTL")
            summary.append(t)
    for name,data in zip(("experiment_results","velocity_diagnostics","directional_search_diagnostics",
                          "winner_provenance","runtime_memory_comparison","paired_comparisons","summary"),
                         (cases,diag,direction,winners,timing,pairs,summary),strict=True):
        save(name,data)
    history = {}
    for p in sorted((OUT.parent/"partial-random-mnb").glob("*/done.json")):
        obj = json.loads(p.read_bytes())["body"]["payload"]
        old = verified(p,"done",obj["identity"])
        history[p.parent.name.removesuffix("_random")] = dict(receipt=b.file_sha256(p),
            configuration=digest([obj["identity"]["config"],obj["pso"]]),
            vocabulary=obj["roles"]["vocabulary"],commit="818b8750e0054b8e6d5d51cff0cc89f074b417b9")
    assert len(history)==24
    (R/"experiment_manifest.json").write_text(json.dumps(dict(environment=env,settings=C,historical=history,
        config_path="configs/experiments/velocity.json",cpu_model="Intel Core Ultra 5 225",
        elapsed_s=ledger,cases=manifest),indent=2)+"\n","utf8")
    print(len(cases),len(winners),len(pairs),ledger)


if __name__=="__main__":
    export()
