"""One worker, private atomic swarm checkpoints, fixed paired development schedule."""
import argparse
import csv
from datetime import datetime, timezone
import json
import platform
import shutil
import subprocess
from time import perf_counter

from scripts import run_phase_b as b
from scripts.run_partial_panel import PINS, phase_a
from tools.report_partial_panel import read
from afs_rgmnb.experiments.scalable import compact_swarm, position_to_parameters, search_subspaces
import numpy as np
import psutil

R = b.ROOT/"reports/partial-random-mnb-velocity-study"
OUT = b.ROOT/"outputs/velocity"
CONFIG = b.ROOT/"configs/experiments/velocity.json"
C = json.loads(CONFIG.read_bytes())
SCHEDULE = R/"experiment_schedule.csv"
ROWS = list(csv.DictReader(SCHEDULE.read_text().splitlines()))


def now():
    return datetime.now(timezone.utc).isoformat()


def environment():
    e = b.environment_record()
    e["code_sha256"] = {k:v for k,v in e["code_sha256"].items()
                        if k.startswith("src/") or k in ("scripts/run_phase_b.py",
                        "scripts/run_partial_panel.py","scripts/run_velocity.py")}
    for k in ("timestamp_utc","source_worktree_dirty","source_commit"):
        e.pop(k)
    commit = subprocess.check_output(["git","log","-1","--format=%H","--","src",
                                     "scripts/run_velocity.py","scripts/run_phase_b.py",
                                     "scripts/run_partial_panel.py",str(CONFIG),str(SCHEDULE)],text=True).strip()
    return dict(e, commit=commit, cpu=platform.processor(), cores=psutil.cpu_count(False),
                ram=psutil.virtual_memory().total, psutil=psutil.__version__,
                pools=[{k:t.get(k) for k in ("internal_api","version","num_threads","architecture")}
                       for t in b.threadpool_info()], config=b.file_sha256(CONFIG),
                schedule=b.file_sha256(SCHEDULE))


def score(models, classes, X, y):
    votes = np.zeros((len(y),len(classes)),dtype=int)
    for m in models:
        votes[np.arange(len(y)),m.predict_log_scores(X).argmax(1)] += 1
    return dict(accuracy=float(np.mean(classes[votes.argmax(1)]==y)),
                ties=int(((votes==votes.max(1,keepdims=True)).sum(1)>1).sum()))


def execute(row, env, deadline, units):
    name,unit,root,v = row["dataset"],int(row["unit"]),int(row["seed"]),row["config"]
    folder = OUT/row["id"]
    started = now()
    cfg, sha = b.settings_for(name,None,{})
    if sha!=PINS[name] or cfg["adaptive"]!=C["adaptive"] or cfg["pso"]!=dict(C["pso"],vmax=1e-5):
        raise ValueError("Base drift")
    old = read(name,unit,root,"partial_random",phase_a(name,unit,root))
    hashes = old["identity"]["sources"]
    base = dict(row=row,env=env,sources=hashes,roles=old["roles"],base=sha,
                swarms=[(s["contract"],s["initial_sha"]) for s in old["swarms"]])
    cp = b.Checkpoints(folder,base)
    if cp.read("done"):
        return
    lsu = name=="lsu"
    required = b.estimate_bytes(classes=169 if lsu else 20, features=128,particles=50,groups=3,
                                search_rows=3800,source_bytes=(72 if lsu else 24)*b.MIB,
                                controls=True,feature_rounds=4,candidates=4,method_variant="partial_random")
    def guard():
        if perf_counter()+15 >= deadline:
            raise TimeoutError("Budget reserve reached")
        b.admit(required, workers=1,limit=3072*b.MIB,directory=OUT)
        if psutil.Process().memory_info().rss+required>3072*b.MIB:
            raise MemoryError("Resident plus admission exceeds cap")
    guard()
    free = psutil.virtual_memory().available
    print(row["id"],"free/required MiB",free//b.MIB,required//b.MIB,flush=True)
    if (name,unit) not in units:
        b.verify_inputs(name,cfg,"training",hashes)
        data,X,y,roles,_,columns = b.prepare(name,cfg,"training",unit,return_columns=True,batch_rows=128)
        if roles!=old["roles"]:
            raise ValueError("Partition drift")
        guard()
        start = perf_counter()
        selected = search_subspaces(data.X_fit,data.y_fit,data.X_search,data.y_search,
                                    config=b.AdaptiveConfig(**C["adaptive"]),
                                    rng=np.random.default_rng(C["feature_seed"]),compact=True)
        units[name,unit] = data,X,y,roles,columns,selected,perf_counter()-start,row["id"]
    data,X,y,roles,columns,sel,feature_s,owner = units[name,unit]
    if (roles!=old["roles"] or [b.digest(columns[s]) for s in sel.selected_subspaces]!=old["features"]
            or sel.classes.tolist()!=old["classes"]):
        raise ValueError("Feature drift")
    lo,hi = C["bounds"][v]
    pso = b.PSOConfig(**C["pso"],method_variant=C["method_variant"],
                      velocity_lower_bound=lo,velocity_upper_bound=hi)
    groups = []
    resumed = False
    for i,f in enumerate(sel.selected_subspaces):
        guard()
        key = f"g{i}"
        s = cp.read(key)
        if s is None:
            s = compact_swarm(data,sel.classes,f,pso,b.group_seed(root,i),controls=True)
            cp.write(key,s)
        else:
            resumed = True
        a = old["swarms"][i]
        if (s["initial_sha"]!=a["initial_sha"] or s["contract"]["partial"]!=a["contract"]["partial"]
                or s["contract"]["bounds"]!=[lo,hi] or s["seed"]!=a["seed"]
                or s["evaluations"]!=50+s["control_additional_evaluations"]):
            raise ValueError("Pairing drift")
        if v=="V00" and any(s[k]!=a[k] for k in ("winner","best_fitness","resets","redraws","evaluations")):
            raise ValueError("Baseline drift")
        groups.append(s)
    scores = {}
    for field,method in (("model","pso"),("initial","initial"),("random","random")):
        start = perf_counter()
        models = [b.SubspaceMNB.from_parameters(position_to_parameters(s[field],sel.classes,
                  f,data.X_fit.shape[1])) for s,f in zip(groups,sel.selected_subspaces,strict=True)]
        assembled = perf_counter()-start
        search = score(models,sel.classes,data.X_search,data.y_search)
        start = perf_counter()
        val = score(models,sel.classes,X,y)
        scores[method] = dict(search=search,validation=val,assembly=assembled,predict=perf_counter()-start)
        if v=="V00" or method=="initial":
            for role in ("validation","search"):
                if scores[method][role]["accuracy"]!=old["scores"][method][role]["accuracy"]:
                    raise ValueError("Vote drift")
    cp.write("done",dict(base=base,started=started,ended=now(),resumed=resumed,feature_s=feature_s,
             owner=owner,features=old["features"],scores=scores,available=free,required=required,
             peak=b.peak_rss_bytes(),receipts=[b.file_sha256(folder/f"g{i}.json") for i in range(3)]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=["smoke","panel"])
    parser.add_argument("--config",choices=list(C["bounds"]))
    args = parser.parse_args()
    env = environment()
    units = {}
    with b.run_lock(OUT):
        print("Disk free MiB",shutil.disk_usage(OUT).free//b.MIB,flush=True)
        ledger = b.Checkpoints(OUT,env)
        spent = ledger.read("seconds") or 0.
        for row in ROWS:
            if args.mode=="smoke" and row["stage"]!="smoke" or args.config and row["config"]!=args.config:
                continue
            start = perf_counter()
            try:
                execute(row,env,start+C["budget_s"]-spent,units)
            finally:
                spent += perf_counter()-start
                ledger.write("seconds",spent)
        print("Cumulative seconds",spent)


if __name__=="__main__":
    main()
