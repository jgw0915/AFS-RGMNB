"""Validate aggregate-only case receipts and export the Phase A research tables."""
import csv
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/pso-effectiveness-phase-a"
REPORT = ROOT / "reports/pso-effectiveness-phase-a"


def write(name, rows):
    tmp = REPORT / (name + ".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(REPORT / (name + ".csv"))


def load_cases():
    cases = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(OUT.glob("*.json"))]
    if not cases:
        raise ValueError("No complete cases")
    seen, partitions, initial, paired_random, trajectories = set(), {}, {}, {}, {}
    env = cases[0]["identity"]
    for case in cases:
        i, r, panel = (case[k] for k in ("identity","result","partition"))
        if any(i[k] != env[k] for k in ("packages","signature")):
            raise ValueError("Mixed code or environments")
        key = tuple(i[k] for k in ("dataset","partition","seed","Np","Imax","vmax"))
        if key in seen:
            raise ValueError("Duplicated configuration")
        seen.add(key)
        if partitions.setdefault(key[:2],panel) != panel:
            raise ValueError("Different training roles or selected features")
        if len(r["members"]) != 3:
            raise ValueError("Incomplete ensemble")
        for g, member in enumerate(r["members"]):
            n = i["Np"]
            if member["subspace_sha"] != panel["features"][g]:
                raise ValueError("Feature mismatch")
            swarm = (key[:4],g)
            sha = member["initial_sha"]
            if initial.setdefault(swarm,sha) != sha:
                raise ValueError("Unpaired initialization")
            ev = member["evaluations"]
            if (ev != n + member["moves"] or ev != n + member["random_extra"]
                    or member["moves"] != member["resets"] + member["accepted"]
                    or len(member["curve"]) != member["iterations"]):
                raise ValueError("Inconsistent budget or boundary counts")
            pair = (swarm,ev)
            if paired_random.setdefault(pair,member["random_curve"]) != member["random_curve"]:
                raise ValueError("Independent control not paired across bounds")
            for j, step in enumerate(member["curve"]):
                prefix = (swarm,i["vmax"],j)
                if trajectories.setdefault(prefix,step) != step:
                    raise ValueError("Long trajectory diverges from short prefix")
    return cases


def export(cases):
    velocity, paired, winners, budgets = [], [], [], []
    for case in cases:
        ident, result, panel = (case[key] for key in ("identity","result","partition"))
        key = {k:ident[k] for k in ("dataset","partition","seed","m","Np","Imax","vmax","stage")}
        members = result["members"]
        def total(metric):
            return sum(member[metric] for member in members)
        moves, coords = total("moves"), total("coordinates")
        count = total("accepted")
        initial, final = (statistics.mean(m[field] for m in members) for field in ("initial","final"))
        row = dict(**key, mean_initial=initial, mean_final=final, mean_gain=final-initial,
                   iterations_per_member="|".join(str(m["iterations"]) for m in members),
                   evaluations=total("evaluations"), moves=moves, resets=total("resets"),
                   reset_rate=total("resets")/moves, coordinates=coords, redraws=total("redraws"),
                   redraw_rate=total("redraws")/coords, accepted=count, accepted_L1=total("accepted_L1"),
                   mean_accepted_coordinate_L1=total("accepted_L1")/(coords/moves*count) if count else None,
                   pbest_ties=total("pbest_ties"), pbest_accepted=total("pbest_accepted"),
                   pbest_reset=total("pbest_reset"), gbest_accepted=total("gbest_accepted"),
                   gbest_reset=total("gbest_reset"), seconds_including_controls=result["seconds"],
                   lifetime_peak_bytes=result["peak_process_bytes"])
        for idx,role in enumerate(("search","validation")):
            has = idx < len(result["votes"]["pso"])
            row[f"{role}_pso_accuracy"] = result["votes"]["pso"][idx]["accuracy"] if has else None
            row[f"{role}_pso_ties"] = result["votes"]["pso"][idx]["ties"] if has else None
            if has:
                accuracy = {method: values[idx]["accuracy"] for method,values in result["votes"].items()}
                paired.append(dict(**key,role=role,rows=panel["role_rows"][idx+1],**accuracy,
                                   delta_pso_minus_random=accuracy["pso"]-accuracy["random"],
                                   pso_total_evaluations=row["evaluations"], shared_initial=len(members)*key["Np"],
                                   random_additional=total("random_extra")))
        if key["stage"] == "AB":
            velocity.append(row)
        for g, member in enumerate(members):
            scalar = {k:v for k,v in member.items() if k not in ("curve","random_curve","seed")}
            winners.append(dict(**key,group=g,swarm_seed=member["seed"],**scalar))
            if key["vmax"] == 1e-5:
                zero = dict(iteration=0,evaluations=key["Np"],best=member["initial"],resets=0,
                            pbest_reset=0,pbest_accepted=0)
                for step, control in zip([zero,*member["curve"]], member["random_curve"],strict=True):
                    last = step["iteration"] == member["iterations"]
                    budgets.append(dict(**key,group=g,**step,random_best=control,
                        pso_minus_random_member=step["best"]-control,
                        final_member_origin=member["winner"] if last else "",
                        final_ensemble_search=row["search_pso_accuracy"] if last else "",
                        final_ensemble_validation=row["validation_pso_accuracy"] if last else "",
                        case_seconds=row["seconds_including_controls"] if last else ""))
    for name, rows in (("velocity_bound_sensitivity",velocity),("equal_budget_comparison",paired),
                       ("winner_provenance",winners),("search_budget_sensitivity",budgets)):
        if rows:
            write(name,rows)


if __name__ == "__main__":
    cases = load_cases()
    export(cases)
    print(f"Verified and summarized {len(cases)} completed ensemble configurations.")
