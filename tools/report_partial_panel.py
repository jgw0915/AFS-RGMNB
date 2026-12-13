"""Export audited paired development receipts. No fitting or source data access."""
import csv
from hashlib import sha256
import json
import math
import struct
from pathlib import Path
from statistics import mean, pstdev

from scripts.run_partial_panel import OUT, PLAN, PINS, ROOT, phase_a

DEST = ROOT/"reports/partial-random-mnb"


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def write(name, rows):
    if not rows:
        return
    with (DEST/(name+".csv")).open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def verified(path, key, identity):
    receipt = json.loads(path.read_bytes())
    body = receipt["body"]
    if (digest(body) != receipt["sha256"] or body["identity"] != digest(identity)
            or body["key"] != key):
        raise ValueError(f"Invalid receipt {path}")
    return body["payload"]


def audit_group(group, d, i, archived):
    contract = group["contract"]
    n = len(d["classes"])
    partial = d["variant"] == "partial_random"
    meta = contract["partial"]
    seed = archived["seed"]
    if (contract["classes"] != d["classes"] or len(set(contract["features"])) != 128
            or contract["method_variant"] != d["variant"] or contract["settings"] != d["pso"]
            or group["seed"] != seed or contract["initialization_seed"] != seed
            or contract["pso_seed"] != seed or contract["random_control_stream"] != [seed,117]
            or group["dimension"] != (n+256 if partial else 129*n)):
        raise ValueError(f"Bad parameter layout for group {i}")
    if partial:
        pair = meta["pair"]
        if (len(set(pair)) != 2 or pair != sorted(pair) or min(pair)<0 or max(pair)>=n
                or [d["classes"][j] for j in pair] != meta["selected_classes"]
                or meta["fixed_conditional_source"] != "Dsearch"
                or contract["selection_stream"] != [seed,271]
                or group["cache_bytes"] != 8*d["roles"]["rows"][1]*(n-2)):
            raise ValueError("Bad fixed class contract")
    elif meta is not None or group["initial_sha"] != archived["initial_sha"]:
        raise ValueError("Legacy initialization mismatch")
    for field in ("model","random","initial"):
        z = group[field]
        rows = [z[start:start+128] for start in range(n,len(z),128)]
        if (len(z) != n*129 or not all(0<x<1 for x in z)
                or any(abs(math.fsum(row)-1)>1e-12 for row in [z[:n],*rows])):
            raise ValueError("Probability constraint failure")
        if partial:
            raw = b"".join(struct.pack("<128d", *row) for j,row in enumerate(rows) if j not in pair)
            if sha256(raw).hexdigest() != meta["fixed_sha256"]:
                raise ValueError("Fixed conditional change")
    curve = [s["best_fitness"] for s in group["history"]]
    if (curve != sorted(curve) or group["best_fitness"] != curve[-1]
            or group["evaluations"] != 50*len(curve)
            or group["resets"] != sum(s["particle_reset_count"] for s in group["history"])
            or group["redraws"] != sum(s["velocity_redraw_count"] for s in group["history"])):
        raise ValueError("Swarm history mismatch")


def read(name, unit, seed, variant, old):
    path = OUT/f"{name}-{unit}-{seed}-{variant}"
    if not (path/"done.json").exists():
        return None
    identity = json.loads((path/"done.json").read_bytes())["body"]["payload"]["identity"]
    if (identity["dataset"], identity["unit"], identity["seed"], identity["method_variant"],
        identity["plan"], identity["config"]) != (name, unit, seed, variant, PLAN, PINS[name]):
        raise ValueError("Wrong case identity")
    d = verified(path/"done.json", "done", identity)
    if (d["roles"]["hashes"] != old["partition"]["role_sha"]
            or d["features"] != old["partition"]["features"]
            or d["ensemble_sha256"] != sha256((path/"ensemble.npz").read_bytes()).hexdigest()):
        raise ValueError("Artifact or partition mismatch")
    if len(d["swarms"]) != 3 or len(d["features"]) != 3:
        raise ValueError("Expected three members")
    for i, group in enumerate(d["swarms"]):
        key = f"swarm_{i:04d}"
        work = verified(path/"work"/(key+".json"), key, dict(identity, roles=d["roles"]))
        audit_group(work, d, i, old["result"]["members"][i])
        if group != {k:v for k,v in work.items() if k not in ("model","initial","random")}:
            raise ValueError("Swarm summary changed")
        if group["evaluations"] != 50 + group["control_additional_evaluations"]:
            raise ValueError("Unmatched evaluations")
    return d


def summary(row):
    steps = row["history"][1:]
    accepted = max((s["best_accepted"] for s in steps if s["best_accepted"] is not None), default=None)
    fresh = max([row["initial_fitness"]]+[s["best_reset"] for s in steps if s["best_reset"] is not None])
    return dict(row, initial=row["initial_fitness"], final=row["best_fitness"],
                moves=row["iterations"]*50, coordinates=row["iterations"]*50*row["dimension"],
                best_fresh=fresh, best_accepted=accepted, accepted_beats_fresh=accepted is not None and accepted>fresh,
                pbest_accepted=sum(s["pbest_accepted"] for s in steps),
                gbest_accepted=sum(s["gbest_accepted"] for s in steps))


def main():
    results, pairs, pso, times, status, recalls = [], [], [], [], [], []
    for name in PINS:
        for unit in PLAN["units"]:
            for seed in PLAN["seeds"]:
                key = dict(dataset=name, unit=unit, seed=seed)
                old = phase_a(name, unit, seed)
                case = {}
                matched = None
                for variant in PLAN["variants"]:
                    total = variant == "total_random"
                    d = read(name, unit, seed, variant, old)
                    status.append(dict(**key, variant=variant, execution="completed" if d else "pending",
                                       archived_evidence="Phase A" if total else ""))
                    if not d and not total:
                        continue
                    source = "matched_panel" if d else "phase_a_archive"
                    if d:
                        match = digest([d["features"], d["roles"], d["classes"], d["identity"]["environment"]])
                        if matched and matched != match:
                            raise ValueError("Paired inputs or stack differ")
                        matched = match
                        groups = [summary(r) for r in d["swarms"]]
                        scores = d["scores"]
                        t = d["times"]
                        feature = sum(t[k] for k in ("class_statistics","jmh_and_initial_weights",
                                                     "sampling","candidate_fit","candidate_score"))
                        def seconds(metric):
                            return sum(r["seconds"][metric] for r in groups)
                        times.append(dict(**key, variant=variant, resumed=d["resumed"],
                                          feature_s=feature, fixed_s=seconds("fixed_estimation"),
                                          cache_setup_s=seconds("cache_setup"), initialization_s=seconds("initialization"),
                                          update_s=seconds("updates"), pso_inclusive_s=seconds("pso"),
                                          build_s=feature+seconds("pso")+t["ensemble_construction"],
                                          independent_extra_s=seconds("independent_random"),
                                          wall_with_controls_and_io_s=d["build_and_controls_wall_s"],
                                          peak_mib=d["peak_bytes"]/2**20, final_peak_mib=d["final_peak_bytes"]/2**20,
                                          active_cache_bytes=max(r["cache_bytes"] for r in groups),
                                          admission_mib=d["required_bytes"]/2**20, available_mib=d["available_bytes"]/2**20))
                    else:
                        groups = old["result"]["members"]
                        scores = {m:dict(zip(("search","validation"), v, strict=True))
                                  for m,v in old["result"]["votes"].items()}
                    label = "total" if total else "partial"
                    for i, g in enumerate(groups):
                        meta = g.get("contract",{}).get("partial") or {}
                        pso.append(dict(**key, variant=variant, source=source, group=i, swarm_seed=g["seed"],
                                        selected_labels=json.dumps(meta.get("selected_classes", [])),
                                        fixed_sha256=meta.get("fixed_sha256",""), initial_sha256=g["initial_sha"],
                                        dimension=g["coordinates"]//g["moves"], evaluations=g["evaluations"],
                                        shared_initial=50, random_extra=g["evaluations"]-50,
                                        initial=g["initial"], final=g["final"], winner=g["winner"],
                                        moves=g["moves"], resets=g["resets"], reset_rate=g["resets"]/g["moves"],
                                        coords=g["coordinates"], redraws=g["redraws"],
                                        redraw_rate=g["redraws"]/g["coordinates"],
                                        strict_personal_accepted=g["pbest_accepted"],
                                        strict_global_accepted=g["gbest_accepted"], best_fresh=g["best_fresh"],
                                        best_accepted=g["best_accepted"], beats_fresh=int(g["accepted_beats_fresh"])))
                    budget = sum(g["evaluations"] for g in groups)
                    for method, record in scores.items():
                        method_id = label+"_"+method if method in ("initial","pso") else method
                        if method == "random":
                            method_id = label+"_independent"
                        calls = 150 if method == "initial" else budget if method in ("pso","random","prior_only") else 0
                        val = record["validation"]
                        row = dict(**key, method=method_id, source=source, fitness_budget=calls,
                                   search_accuracy=record["search"]["accuracy"], validation_accuracy=val["accuracy"],
                                   macro_f1=val.get("macro_f1"), balanced_accuracy=val.get("balanced_accuracy"),
                                   tie_rate=val.get("voting_ties",val.get("ties"))/old["partition"]["role_rows"][2])
                        results.append(row)
                        case[method_id] = row
                        if d:
                            for c,s,r in zip(d["classes"],record["search"]["recall"],val["recall"],strict=True):
                                recalls.append(dict(**key, method=method_id, label=c,
                                                    search_recall=s, validation_recall=r))
                for a,b in (("total_pso","total_independent"), ("partial_pso","total_pso"),
                            ("partial_initial","total_initial"), ("partial_independent","total_independent"),
                            ("partial_pso","partial_independent"), ("partial_pso","partial_initial"),
                            ("partial_pso","fitted"), ("partial_pso","full"),
                            ("partial_pso","search_fitted"), ("partial_pso","prior_only"),
                            ("prior_only","search_fitted"), ("prior_only","total_independent")):
                    if a not in case or b not in case:
                        continue
                    left,right = case[a],case[b]
                    pairs.append(dict(**key, left=a, right=b, **{
                        metric+"_pp":100*(left[metric]-right[metric])
                        if left[metric] is not None and right[metric] is not None else None
                        for metric in ("search_accuracy","validation_accuracy","macro_f1","balanced_accuracy","tie_rate")}))
    write("case_status", status)
    write("experiment_results", results)
    write("paired_method_comparison", pairs)
    write("pso_diagnostics", pso)
    write("runtime_memory_comparison", times)
    write("per_class_recall", recalls)
    averages = []
    for name in PINS:
        for method in sorted({r["method"] for r in results if r["dataset"] == name}):
            rows = [r for r in results if r["dataset"] == name and r["method"] == method]
            averages.append(dict(dataset=name, method=method, cases=len(rows), **{
                metric+"_"+fn.__name__:fn(r[metric] for r in rows)
                if all(r[metric] is not None for r in rows) else None
                for metric in ("search_accuracy","validation_accuracy","macro_f1","balanced_accuracy","tie_rate")
                for fn in (mean,pstdev)}))
    write("method_summary", averages)
    comparisons = []
    for dataset, left, right in sorted({(r["dataset"],r["left"],r["right"]) for r in pairs}):
        group = [r for r in pairs if (r["dataset"],r["left"],r["right"]) == (dataset,left,right)]
        diffs = [row["validation_accuracy_pp"] for row in group]
        comparisons.append(dict(dataset=dataset, left=left, right=right, cases=len(group),
                                wins=sum(d>0 for d in diffs), ties=sum(d==0 for d in diffs),
                                losses=sum(d<0 for d in diffs), mean_pp=mean(diffs),
                                population_sd_pp=pstdev(diffs), min_pp=min(diffs), max_pp=max(diffs)))
    write("paired_summary", comparisons)
    cost = []
    for i in range(0, len(status), 2):
        key = {k: status[i][k] for k in ("dataset","unit","seed")}
        values = [t for t in times if all(t[k] == v for k,v in key.items())]
        if len(values) != 2:
            continue
        total, partial = values
        diff = {k+"_change":partial[k]-total[k] for k in
                ("feature_s","initialization_s","update_s","pso_inclusive_s","build_s","peak_mib")}
        for field in ("reset_rate","redraw_rate"):
            groups = [g for g in pso if all(g[k]==v for k,v in key.items())]
            vals = [mean(g[field] for g in groups if g["variant"] == v) for v in PLAN["variants"]]
            diff[field+"_change_pp"] = 100*(vals[1]-vals[0])
        cost.append(dict(**key, either_resumed=total["resumed"] or partial["resumed"], **diff))
    write("paired_costs", cost)
    print(len(times), "jobs verified,",len(results),"measurements,", len(recalls),"recalls")


if __name__ == "__main__":
    main()
