"""Verify completed Phase C receipts and emit aggregate-only research tables."""
from collections import Counter
import csv
import json
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from scripts.run_phase_b import aggregate_completed

REPORT = ROOT/"reports/phase-c-controlled-scale-up"


def write_csv(name, rows):
    if not rows:
        raise ValueError(f"No completed data for {name}")
    path = REPORT/name
    tmp = path.with_suffix(".tmp")
    with tmp.open("w",encoding="utf-8-sig",newline="") as file:
        writer = csv.DictWriter(file,list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def rows_for(phase):
    base = ROOT/f"outputs/phase-c-{phase}"
    for directory, complete, records in aggregate_completed(base):
        identity = complete["identity"]
        a, p = identity["adaptive"], identity["pso"]
        if identity["mode"]!="training" or identity["sampler"]!="reference" or not identity["controls"]:
            raise ValueError("Unexpected Phase C execution protocol")
        for r in records:
            ev, times, swarms = (r[k] for k in ("evaluation","timings","swarms"))
            n, g, m = p["n_particles"],a["n_groups"],a["subspace_size"]
            classes = r["roles"]["classes"]
            updates = sum(w["iterations"] for w in swarms)
            evaluations = sum(w["evaluations"] for w in swarms)
            shared = n*g
            extra = sum(w["control_additional_evaluations"] for w in swarms)
            if evaluations != shared+extra or extra != n*updates or len(swarms)!=g:
                raise ValueError("Control budgets or group count disagree")
            reset, redraw = (sum(w[key] for w in swarms) for key in ("resets","redraws"))
            winner = Counter(w["winner"] for w in swarms)
            global_gains = Counter(step["winner"] for w in swarms for step in w["history"][1:]
                                   if step["global_improved"])
            feature = sum(times.get(key,0.) for key in ("class_statistics","jmh_and_initial_weights",
                                                        "sampling","candidate_fit","candidate_score"))
            pso = sum(w["seconds"]["pso"] for w in swarms)
            independent = sum(w["seconds"]["independent_random"] for w in swarms)
            proposed = ev["proposed"]
            comparison = ev["independent_random"]
            key = dict(dataset=identity["dataset"],unit=r["unit"],outer_pool=r["roles"]["pool"],
                       seed=identity["seed"],G=g,Np=n,Imax=p["max_iterations"],Tmax=a["tmax"],
                       m=m,L=a["candidates_per_group"],vmax=p["vmax"],experiment_id=directory.name)
            scores = dict(search_accuracy=ev["proposed_search"]["accuracy"],
                          random_search_accuracy=ev["independent_random_search"]["accuracy"],
                          validation_accuracy=proposed["accuracy"],
                          macro_f1=proposed["macro_f1"],balanced_accuracy=proposed["balanced_accuracy"],
                          fitted_accuracy=ev["fitted"]["accuracy"],initial_accuracy=ev["initial"]["accuracy"],
                          random_accuracy=comparison["accuracy"],
                          majority_accuracy=ev["majority"]["accuracy"],full_fitted_accuracy=ev["full_mnb"]["accuracy"],
                          paired_difference_pp=100*(proposed["accuracy"]-comparison["accuracy"]),
                          validation_n=proposed["n"],voting_tie_rate=proposed["voting_ties"]/proposed["n"],
                          mean_member_disagreement=mean(proposed["pair_disagreement"]) if g>1 else "")
            counts = dict(feature_rounds=r["feature_rounds"],feature_stop=r["feature_stop"],
                          candidate_evaluations=r["candidate_evaluations"],pso_swarm_updates=updates,
                          fitness_evaluations=evaluations,shared_initial=shared,random_additional=extra,
                          whole_resets=reset,reset_rate=reset/extra if extra else "",
                          coordinate_redraws=redraw,redraw_rate=redraw/(extra*classes*(1+m)) if extra else "",
                          initial_winners=winner["initial"],reset_winners=winner["reset"],
                          accepted_winners=winner["accepted"],strict_global_reset=global_gains["reset"],
                          strict_global_accepted=global_gains["accepted"])
            runtime = dict(feature_kernel_seconds=feature,pso_seconds=pso,independent_random_seconds=independent,
                           control_evaluation_seconds=times.get("control_prediction_and_metrics",0.),
                           model_building_stage_sum=feature+pso+times["ensemble_construction"],
                           end_to_end_seconds_this_invocation=times["unit_this_invocation"],
                           peak_rss_mib=r["peak_process_bytes"]/2**20,
                           workers=complete["requested_workers"],status=complete["status"])
            summary = dict(**key,**scores,**counts,**runtime,
                           alpha=a["alpha"],epsilon=a["epsilon"],c0=a["c0"],delta_q=a["delta_q"],rq=a["rq"],
                           c1=p["c1"],c2=p["c2"],w=.9,revision=r["revision"],
                           code_sha256=identity["code_digest"],feature_deltas=json.dumps(r["feature_deltas"]),
                           ordered_subspace_hashes="|".join(r["ordered_subspace_sha256"]))
            controls = dict(**key,**scores,shared_initial=shared,random_additional=extra,
                            pso_evaluations=evaluations)
            provenance = []
            for idx, w in enumerate(swarms):
                steps = w["history"]
                provenance.append(dict(**key,group=idx,swarm_seed=w["seed"],winner=w["winner"],
                                       initial_fitness=w["initial_fitness"],final_fitness=w["best_fitness"],
                                       best_fitness_progression=json.dumps([s["best_fitness"] for s in steps]),
                                       strict_global_origins="|".join(s["winner"] for s in steps[1:] if s["global_improved"]),
                                       pbest_reset=sum(s["pbest_reset"] for s in steps[1:]),
                                       pbest_accepted=sum(s["pbest_accepted"] for s in steps[1:]),
                                       resets=w["resets"],redraws=w["redraws"],updates=w["iterations"]))
            yield summary,controls,provenance


def main():
    controls, provenance, seen = [],[],set()
    panels = {}
    revisions = set()
    for phase in ("replication","controlled_pilot"):
        summaries = []
        for summary,control,swarms in rows_for(phase):
            key = tuple(summary[k] for k in ("dataset","unit","seed","G","Np","Imax","Tmax","m","L","vmax"))
            if key in seen:
                raise ValueError("Duplicate result across schedules")
            seen.add(key)
            revisions.add((summary["revision"],summary["code_sha256"]))
            panel_key = (summary["dataset"],summary["unit"],summary["G"],summary["Tmax"])
            subspaces = summary["ordered_subspace_hashes"]
            if panels.setdefault(panel_key,subspaces) != subspaces:
                raise ValueError("Identical feature settings yielded different ordered subspaces")
            summaries.append(summary)
            controls.append(dict(phase=phase,**control))
            provenance.extend(dict(phase=phase,**swarm) for swarm in swarms)
        write_csv(phase+"_results.csv",sorted(summaries,key=lambda s:(s["dataset"],s["G"],s["Tmax"],s["Np"],s["Imax"],s["seed"],s["unit"])))
        print(phase,len(summaries))
    if len(revisions)!=1:
        raise ValueError("Mixed Phase C scientific revisions")
    write_csv("equal_budget_comparison.csv",controls)
    write_csv("winner_provenance.csv",provenance)


if __name__ == "__main__":
    main()
