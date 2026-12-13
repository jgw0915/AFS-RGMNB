"""Export audited paired development receipts. No fitting or source data access."""
import csv
from hashlib import sha256
import json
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
    for i, group in enumerate(d["swarms"]):
        key = f"swarm_{i:04d}"
        work = verified(path/"work"/(key+".json"), key, dict(identity, roles=d["roles"]))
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
                            for c,r in zip(d["classes"],val["recall"],strict=True):
                                recalls.append(dict(**key, method=method_id, label=c, validation_recall=r))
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
    print(len(times), "jobs verified,",len(results),"measurements,", len(recalls),"recalls")


if __name__ == "__main__":
    main()
