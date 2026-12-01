"""Bounded, isolated desktop measurement and archived baseline replay."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

try:
    from . import run_phase_b as runner
except ImportError:
    import run_phase_b as runner

import numpy as np
import psutil

from afs_rgmnb.experiments.datasets import load_dataset
from afs_rgmnb.experiments.diagnostics import SearchData
from afs_rgmnb.experiments.resource_limits import MIB, admit
from afs_rgmnb.experiments.scalable import compact_swarm, seed_children, fingerprint
from afs_rgmnb.methods.adaptive_sampling import update_probabilities
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig, search_subspaces
from afs_rgmnb.methods.ensemble import VotingEnsemble
from afs_rgmnb.methods.mnb import SubspaceMNB
from afs_rgmnb.methods.pso import PSOConfig, optimize_mnb
from afs_rgmnb.methods.random_generation import position_to_parameters
from afs_rgmnb.methods.random_subspace import sample_subspace, sample_subspace_race
from afs_rgmnb.utils.reproducibility import environment_record, peak_rss_bytes

ROOT = runner.ROOT
OUT = ROOT / "outputs/phase-b-benchmarks"
REPORT = ROOT / "reports/phase-b-scalability-readiness"


def replay(name):
    cfg, _ = runner.settings_for(name, None, {})
    admit(runner.estimate(name, AdaptiveConfig(**cfg["adaptive"]), PSOConfig(**cfg["pso"]), False),
          workers=1,limit=3328*MIB,directory=ROOT)
    dataset = load_dataset(cfg, ROOT/cfg["source_path"], root=ROOT)
    X, y = dataset.X, dataset.y
    base = ROOT/f"outputs/reproduction-20261130-corrected-a860eb6/{name}"
    output = []
    for index in range(5):
        fold = base/f"fold_{index:02d}"
        metrics = json.loads((fold/"metrics.json").read_bytes())
        with np.load(fold/"fold.npz") as saved:
            fit, search, test = (saved[key] for key in ("fit","search","test"))
            cols = saved["fit_columns"]
            q = saved["initial_weights"]
            expected = saved["predictions"]
            next_weights = saved["next_weights"]
        start = perf_counter()
        data = SearchData(X[fit][:,cols], y[fit], X[search][:,cols], y[search])
        adaptive = AdaptiveConfig(**cfg["adaptive"])
        pso = PSOConfig(**cfg["pso"])
        chosen = search_subspaces(data.X_fit,data.y_fit,data.X_search,data.y_search,config=adaptive,
                                  rng=np.random.default_rng(metrics["search_seed"]),retain_draws=True)
        rng = np.random.default_rng(metrics["search_seed"])
        draws = 0
        for step, expected_step in zip(chosen.history,metrics["weight_history"],strict=True):
            for group, expected_group, ordered in zip(
                step["groups"], expected_step["groups"], step["draws"], strict=True
            ):
                reference_draws = [sample_subspace(q,adaptive.subspace_size,rng=rng).tolist()
                                   for _ in range(adaptive.candidates_per_group)]
                if (ordered != reference_draws or group["accuracies"] != expected_group["accuracies"]
                        or group["selected_fit_columns"] != expected_group["selected_fit_columns"]):
                    raise ValueError("Archived adaptive stage mismatch")
                draws += len(ordered)
            q = update_probabilities([g["selected_fit_columns"] for g in expected_step["groups"]],
                                     n_features=len(q), c0=adaptive.c0)
        np.testing.assert_array_equal(q, next_weights)
        archive = VotingEnsemble.load(fold/"ensemble.npz")
        models = []
        seeds = seed_children(metrics["pso_seed"], adaptive.n_groups)
        for features, seed, winner, prior in zip(
            chosen.selected_subspaces,seeds,archive.members,metrics["pso"],strict=True
        ):
            record = compact_swarm(data, chosen.classes, features, pso, seed, controls=False)
            params = position_to_parameters(record["model"], chosen.classes,features,len(cols))
            np.testing.assert_array_equal(params.class_prior,winner.class_prior_)
            np.testing.assert_array_equal(params.feature_prob,winner.feature_prob_)
            np.testing.assert_array_equal(features,winner.feature_indices_)
            for actual, old in zip(record["history"],prior["history"],strict=True):
                for key in ("best_fitness","best_particle_index","fitness_evaluation_count",
                            "particle_reset_count","velocity_redraw_count","positions_identical"):
                    if actual[key] != old[key]:
                        raise ValueError("Archived trajectory summary mismatch")
            models.append(SubspaceMNB.from_parameters(params))
        np.testing.assert_array_equal(VotingEnsemble(models).predict(X[test][:,cols]),expected)
        output.append(dict(dataset=name, fold=index, draws=draws, models=len(models),
                           predictions=len(expected), seconds=perf_counter()-start))
    return output


def trial(name, backend, n, m, g, iters, tmax):
    cfg, config_hash = runner.settings_for(name,None,{})
    a = AdaptiveConfig(**dict(cfg["adaptive"],n_groups=g,subspace_size=m,tmax=max(2,tmax)))
    pso = PSOConfig(n,iters,1.4,1.4,1e-5)
    env = environment_record()
    result = dict(dataset=name, backend=backend, Np=n, m=m, G=g, Imax=iters, Tmax=tmax,
                  workers=1, revision=env["source_commit"], code_sha=fingerprint(env["code_sha256"]),
                  config_sha=config_hash, status="complete", seed=42,
                  source_sha=cfg.get("fingerprints",{}).get("source",cfg.get("source_fingerprint_sha256")))
    required = runner.estimate(name,a,pso,False)
    if backend == "retained":
        required += g*n*runner.FILES[name][1]*(1+m)*8*4
    result["estimated_bytes"] = required
    process = psutil.Process()
    try:
        admit(required,workers=1,limit=3328*MIB,directory=ROOT)
    except MemoryError as exc:
        return dict(result,status="skipped",reason=str(exc))
    start = perf_counter()
    data, X_eval, y_eval, _, timing = runner.prepare(name,cfg,"training",101)
    fit_start = perf_counter()
    classes = np.unique(data.y_fit)
    if tmax:
        selected = search_subspaces(data.X_fit,data.y_fit,data.X_search,data.y_search,
                                     config=a,rng=np.random.default_rng(42),timings=timing,
                                     sampler=sample_subspace)
        subspaces = selected.selected_subspaces
        rounds = len(selected.history)
    else:
        rng = np.random.default_rng(42)
        subspaces = [rng.choice(data.X_fit.shape[1],m,replace=False) for _ in range(g)]
        rounds = 0
    result.update(actual_rounds=rounds,candidates=rounds*g*a.candidates_per_group,
                  feature_seconds=perf_counter()-fit_start,
                  search_nnz=int(data.X_search.nnz), search_rows=len(data.y_search),
                  classes=len(classes), baseline_rss_bytes=process.memory_info().rss)
    counts = Counter()
    retained, models, timings, gains = [], [], Counter(), []
    start_pso = perf_counter()
    for indices, seed in zip(subspaces,seed_children(42,g),strict=True):
        if backend == "retained":
            swarm = optimize_mnb(data.X_search,data.y_search,classes=classes,
                                 feature_indices=indices,n_features_in=data.X_fit.shape[1],
                                 config=pso,seed=seed,diagnostics=True)
            retained.append(swarm)
            models.append(swarm.model)
            counts.update(evaluations=swarm.fitness_evaluation_count,resets=swarm.particle_reset_count,
                          redraws=swarm.velocity_redraw_count,updates=swarm.iterations)
            gains.append(swarm.best_fitness-swarm.history[0].best_fitness)
        else:
            compact = compact_swarm(data,classes,indices,pso,seed,controls=False,
                                    prepared=backend=="prepared")
            counts.update({key:compact[key] for key in ("evaluations","resets","redraws")})
            counts.update(updates=compact["iterations"])
            counts.update({compact["winner"]+"_winners":1})
            timings.update(compact["seconds"])
            gains.append(compact["best_fitness"]-compact["initial_fitness"])
            models.append(SubspaceMNB.from_parameters(position_to_parameters(
                compact["model"],classes,indices,data.X_fit.shape[1])))
    result.update(counts, gain=float(np.mean(gains)), swarm_wall_seconds=perf_counter()-start_pso,
                  retained_rss_bytes=process.memory_info().rss,
                  retained_population_bytes=sum(s.positions.nbytes+s.velocities.nbytes
                                                +s.personal_best_positions.nbytes
                                                +s.diagnostics.initial_positions.nbytes for s in retained))
    ensemble_start = perf_counter()
    ensemble = VotingEnsemble(models)
    timing["ensemble_construction"] = perf_counter()-ensemble_start
    prediction_start = perf_counter()
    hit = float(np.mean(ensemble.predict(X_eval)==y_eval))
    timing["prediction"] = perf_counter()-prediction_start
    return dict(result, **timing, **timings, validation_accuracy=hit,
                total_seconds=perf_counter()-start, peak_bytes=peak_rss_bytes())


def sampler_trial(d, m):
    weights = np.linspace(1.,4.,d)
    weights /= weights.sum()
    row = dict(dataset="synthetic_weights",features=d,m=m,status="complete")
    for label, sampler in (("reference",sample_subspace),("race",sample_subspace_race)):
        rng = np.random.default_rng(42)
        start = perf_counter()
        for _ in range(6):
            sampler(weights,m,rng=rng)
        row[label+"_seconds_per_draw"] = (perf_counter()-start)/6
    return row


def write_csv(path, rows):
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,fields)
        writer.writeheader()
        writer.writerows(rows)


def parallel_trials():
    """Measure four matching engineering tasks, including process startup."""
    rows = []
    for name in runner.FILES:
        cfg, _ = runner.settings_for(name,None,{})
        adaptive = AdaptiveConfig(**dict(cfg["adaptive"],n_groups=1,tmax=2))
        pso = PSOConfig(100,2,1.4,1.4,1e-5)
        required = runner.estimate(name,adaptive,pso,False)
        for workers in (1,2,4):
            row = dict(dataset=name,workers=workers,estimated_concurrent_bytes=required*workers,
                       jobs=4,Np=100,m=128,G=1,Imax=2,Tmax=0)
            try:
                admit(required,workers=workers,limit=4096*MIB,directory=ROOT)
            except MemoryError as exc:
                rows.append(dict(row,status="skipped",reason=str(exc)))
                continue
            cmd = [sys.executable,__file__,"--trial",name,"prepared","100","128","1","2","0"]
            start = perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                results = list(pool.map(lambda _: subprocess.run(cmd,capture_output=True,text=True,
                                                                check=True),range(4)))
            cases = [json.loads(r.stdout) for r in results]
            if any(case["status"]!="complete" for case in cases):
                rows.append(dict(row,status="skipped",reason="Worker admission refused"))
                continue
            for key in ("evaluations","resets","redraws","validation_accuracy","gain"):
                if len({r[key] for r in cases})!=1:
                    raise ValueError(f"Worker disagreement: {key}")
            rows.append(dict(row,status="complete",seconds=perf_counter()-start,
                             max_worker_peak_bytes=max(r["peak_bytes"] for r in cases),
                             summed_worker_peaks_bytes=sum(r["peak_bytes"] for r in cases),
                             evaluations=cases[0]["evaluations"],code_sha=cases[0]["code_sha"]))
    path = OUT/"parallel.json"
    path.write_text(json.dumps(rows),encoding="utf-8")
    print(json.dumps(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay",choices=tuple(runner.FILES))
    parser.add_argument("--trial",nargs=7)
    parser.add_argument("--parallel",action="store_true")
    parser.add_argument("--minutes",type=float,default=15)
    args = parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    REPORT.mkdir(parents=True,exist_ok=True)
    if args.parallel:
        parallel_trials()
        return
    if args.replay:
        file = OUT/f"replay_{args.replay}.json"
        rows = replay(args.replay)
        file.write_text(json.dumps(rows),encoding="utf-8")
        print(rows)
        return
    if args.trial:
        name, backend, *numeric = args.trial
        print(json.dumps(trial(name,backend,*map(int,numeric))))
        return
    deadline = perf_counter()+args.minutes*60
    rows = []
    for name in runner.FILES:
        ladder = [("retained",50,128,3,5,4),("prepared",50,128,3,5,4),
                  ("retained",50,128,10,2,0),("reference",50,128,10,2,0),
                  ("prepared",50,128,10,2,0),("prepared",50,128,3,2,8)]
        ladder += [("prepared",n,128,1,1,0) for n in (50,100,200,400,800)]
        ladder += [("prepared",50,m,1,1,0) for m in (256,512,1024)]
        ladder += [("prepared",5,128,g,1,0) for g in (3,10,50,100)]
        ladder += [("prepared",50,128,1,10,0),("prepared",800,1024,100,1,0)]
        for entry in ladder:
            if perf_counter() >= deadline:
                break
            checkpoint = OUT/("_".join(map(str,(name,*entry)))+".json")
            if checkpoint.exists():
                row = json.loads(checkpoint.read_bytes())
            else:
                cmd = [sys.executable,__file__,"--trial",name,*map(str,entry)]
                proc = subprocess.run(cmd,capture_output=True,text=True)
                row = (json.loads(proc.stdout) if proc.returncode==0
                       else dict(dataset=name,backend=entry[0],Np=entry[1],m=entry[2],G=entry[3],
                                 Imax=entry[4],Tmax=entry[5],status="failed",reason=proc.stderr[-550:]))
                temp = checkpoint.with_suffix(".tmp")
                temp.write_text(json.dumps(row),encoding="utf-8")
                temp.replace(checkpoint)
            row["checkpoint"] = str(checkpoint.relative_to(ROOT))
            rows.append(row)
            print(name,entry,row["status"],flush=True)
    write_csv(REPORT/"memory_optimization_results.csv",
              [r for r in rows if r["G"] in (3,10,50,100)])
    rows.extend(sampler_trial(d,m) for d in (58000,83415) for m in (128,1024))
    write_csv(REPORT/"runtime_benchmarks.csv",rows)


if __name__ == "__main__":
    main()
