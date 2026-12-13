"""Enumerate the frozen default design and estimate serial desktop work, without training."""
import argparse
import csv
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.progressive import design as d
from scripts.phase_c_report import unpack

STUDY=ROOT/"reports/phase-c-progressive-scale-up"


def seconds(job,cal):
    dataset=job["dataset"]
    if job["stage"]=="S0":
        return cal[(dataset,"S0")]["wall_s"]
    ref=cal[(dataset,"S5")]
    arms=ref["result"]["outcomes"]
    kernels=ref["result"]["feature"]["kernels"]
    features=sum(kernels[k] for k in ("candidate_fit","candidate_score","sampling"))
    bags=sum(arms[k]["build_s"] for k in ("B01","B02","B01F","B02F"))
    guided=arms["P05"]["pso_s"]+arms["P04"]["random_s"]+arms["P02"]["random_s"]
    inertia=arms["P06"]["pso_s"]
    overhead=ref["wall_s"]-features-bags-guided-inertia
    x=job["values"]
    volume=x["m"]/128*x["G"]/3
    search=guided+(inertia if job["stage"]=="S5" else 0.)
    return (overhead+bags*x["G"]/3+features*volume*x["L"]/4*x["Tmax"]/4
            +search*volume*x["Np"]/50*(x["Imax"]+1)/6)


def schedule():
    data=unpack(STUDY/"smoke/manifest.json")
    cal={(x["job"]["dataset"],x["job"]["stage"]):x["record"] for x in data["records"]}
    cfg=d.settings(ROOT/"configs/deployment/lab_server.example.json")
    for stage in d.STAGES:
        for j in d.jobs(cfg,{},stage,"full"):
            x=j["values"]
            cost=d.estimate(j)
            repeated=x["G"]*x["Np"] if stage=="S5" else 0
            yield dict(stage=stage,level=j["level"],dataset=j["dataset"],unit=j["unit"],seed=j["seed"],
                       screening=int(j["seed"]==42),**x,methods=" ".join(j["arms"]),
                       partition=j["partition"],**cost,calls_max=cost["unique_max"]+repeated,
                       desktop_est_s=round(seconds(j,cal),3))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--destination",required=True,type=Path)
    args=p.parse_args()
    rows=list(schedule())
    with args.destination.open("x",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("stage levels screen full max_MiB disk_MiB feature_max pso_max unique_max calls_max minutes")
    for stage in d.STAGES:
        items=[r for r in rows if r["stage"]==stage]
        def total(k):
            return sum(r[k] for r in items)
        print(stage,len(d.variants(stage)),total("screening"),len(items),max(r["memory_mib"] for r in items),
              total("disk_mib"),total("candidates_max"),total("pso_max"),total("unique_max"),
              total("calls_max"),round(total("desktop_est_s")/60,1))


if __name__=="__main__":
    main()
