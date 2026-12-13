"""Plan workflow cost for the frozen Phase B tables and proposed follow-up."""
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from scripts.run_phase_b import estimate, settings_for
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig
from afs_rgmnb.methods.pso import PSOConfig

B = ROOT/"reports/phase-b-scalability-readiness"
C = ROOT/"reports/phase-c-controlled-scale-up"
POINTS = [
    ("next-001",50,3,4,10,128,42,"Review ten-update provenance with matched random search"),
    ("next-002",50,3,4,10,128,43,"Check paired seed sensitivity"),
    ("next-003",50,3,4,10,128,44,"Check paired seed sensitivity"),
    ("next-004",50,3,4,5,128,42,"Matched baseline in a newly approved pool"),
    ("next-005",50,10,4,5,128,42,"Prespecified G contrast if voting analysis justifies replication"),
    ("next-006",50,3,50,5,128,42,"Adaptive cap contrast if selection evidence warrants it"),
]
# A linear planning model, not an extrapolated recommendation. Use nominal caps.
# Per candidate seconds at m=128, and prepared PSO plus independent-control
# seconds per nominal evaluation. The fixed term includes load and JMH.
COST = {"20news":(2.0,.050,.00075),"lsu":(6.0,.075,.0065)}


def read(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def estimate_point(dataset,row):
    settings,_ = settings_for(dataset,None,row)
    a,p = AdaptiveConfig(**settings["adaptive"]),PSOConfig(**settings["pso"])
    fixed,candidate,fitness = COST[dataset]
    m = a.subspace_size/128
    seconds = (fixed + candidate*m*a.n_groups*a.candidates_per_group*a.tmax
               + fitness*m*a.n_groups*p.n_particles*(1+p.max_iterations))
    return seconds,estimate(dataset,a,p,True)/2**20


def main():
    fieldnames = "id Np G Tmax Imax m seed reason".split()
    planned = [dict(zip(fieldnames,point)) for point in POINTS]
    for row in planned:
        row.update(L=4,vmax=1e-5,status="pending approval",scope="per development unit")
        for dataset in COST:
            seconds,memory = estimate_point(dataset,row)
            row[dataset+"_estimated_seconds"] = round(seconds,2)
            row[dataset+"_admission_mib"] = round(memory,1)
    with (C/"future_scale_up_schedule.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,list(planned[0]))
        writer.writeheader()
        writer.writerows(planned)
    for schedule in ("ofat_schedule","interaction_study_schedule","parameter_grid_inventory"):
        rows = read(B/(schedule+".csv"))
        for dataset in COST:
            estimates = [estimate_point(dataset,row) for row in rows]
            hours = sum(seconds for seconds,_ in estimates)/3600
            print(schedule,dataset,"nominal hours per unit",round(hours,2),
                  "points above 3072 MiB",sum(memory>3072 for _,memory in estimates))
    for dataset in COST:
        print("staged follow-up",dataset,"seconds per unit",
              round(sum(row[dataset+"_estimated_seconds"] for row in planned),2))


if __name__ == "__main__":
    main()
