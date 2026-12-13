"""Read-only receipt and accuracy/time cross-check. Run as python -m tools.audit_partial_evidence."""
import csv
from statistics import mean, pstdev
from pathlib import Path
import numpy as np
from scripts.run_partial_panel import PINS, PLAN, phase_a
from scripts import run_phase_b as b
from tools.report_partial_panel import read


def require(ok, message):
    if not ok:
        raise ValueError(message)


def audit():
    report = Path("reports/partial-random-mnb")
    with (report/"method_summary.csv").open() as f:
        table = list(csv.DictReader(f))
    for name in PINS:
        cfg, h = b.settings_for(name, None, {})
        require(h == PINS[name], "configuration bytes")
        rows = []
        for unit in PLAN["units"]:
            for root in PLAN["seeds"]:
                old = phase_a(name, unit, root)
                for variant in PLAN["variants"]:
                    d = read(name, unit, root, variant, old)
                    require(d and d["identity"]["sources"]["training_index_archive"] == b.FILES[name][2],
                            "archive")
                    b.verify_inputs(name, cfg, "training", d["identity"]["sources"])
                    for i, s in enumerate(d["swarms"]):
                        seed = int(np.random.SeedSequence([root,i]).generate_state(1)[0])
                        require(seed == s["seed"] and s["evaluations"] == 300, "seed/budget")
                        meta = s["contract"]["partial"]
                        if meta:
                            rng = np.random.default_rng([seed,271])
                            require(sorted(rng.choice(len(d["classes"]),2,replace=False)) == meta["pair"], "pair")
                        require(s["winner"] == s["history"][-1]["winner"], "origin")
                    rows.append(d)
        for r in table:
            if r["dataset"] != name:
                continue
            method = r["method"].replace("independent","random")
            vals = [d["scores"][method.split("_",1)[1] if method.startswith(("partial_","total_"))
                                 else method]["validation"]["accuracy"] for d in rows
                    if (method.startswith(d["variant"].split("_")[0]+"_") or method in d["scores"])]
            for fn in (mean,pstdev):
                require(len(vals)==6 and abs(fn(vals)-float(r["validation_accuracy_"+fn.__name__]))<1e-12,
                        "accuracy")
            print(name,method,round(mean(vals)*100,4),round(pstdev(vals)*100,4))
        excluded = {(r["unit"],r["seed"]) for r in rows if r["resumed"]}
        for variant in PLAN["variants"]:
            chosen = [r for r in rows if r["variant"]==variant]
            groups = [s for r in chosen for s in r["swarms"]]
            pso, build = [], []
            for r in chosen:
                if (r["unit"],r["seed"]) in excluded:
                    continue
                pso.append(sum(s["seconds"]["pso"] for s in r["swarms"]))
                build.append(pso[-1]+sum(r["times"].values()))
            print(variant,groups[0]["dimension"],sum(g["resets"] for g in groups)/4500,
                  sum(g["redraws"] for g in groups)/(4500*groups[0]["dimension"]),
                  len(build),mean(pso),mean(build))


if __name__ == "__main__":
    audit()
