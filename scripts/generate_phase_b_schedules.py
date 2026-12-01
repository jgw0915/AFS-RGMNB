"""Generate review inventories only. This command has no execution path."""
from itertools import product
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT/"reports/phase-b-scalability-readiness"
AXES = dict(Np=range(100,801,100), G=range(10,101,10), Tmax=range(50,201,50),
            Imax=range(50,201,50), m=range(128,1025,128))
FIXED = dict(Np=50,G=3,Tmax=4,Imax=5,m=128,L=4,vmax=1e-5)


def schedule(filename, tag, points):
    seen = set()
    with (REPORT/filename).open("w",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,["id","status",*FIXED,"seed","purpose"])
        writer.writeheader()
        for point, seed, note in points:
            params = dict(FIXED,**point)
            key = tuple(params.values())+(seed,)
            if key in seen:
                continue
            seen.add(key)
            writer.writerow(dict(id=f"{tag}-{len(seen):05d}",status="candidate",
                                 **params,seed=seed,purpose=note))
    return len(seen)


def main():
    REPORT.mkdir(parents=True,exist_ok=True)
    schedules = [
        ("parameter_grid_inventory.csv","grid",(
            (dict(zip(AXES, values)),42,"Full inventory, pending approval")
            for values in product(*AXES.values()))),
        ("ofat_schedule.csv","ofat",iter([({},42,"Historical anchor")]+[
            ({name:value},42,f"Isolate {name}") for name,values in AXES.items() for value in values])),
        ("interaction_study_schedule.csv","interaction",(
            (dict(m=m,vmax=bound,Np=n),42,"Subspace size by velocity and particle count")
            for m,bound,n in product((128,256),(1e-6,1e-5),(50,100)))),
        ("approved_pilot_candidates.csv","pilot",iter([
            (dict(Np=5,Imax=1,Tmax=2),42,"Desktop or lab engineering smoke"),
            (dict(Np=50,Imax=2,m=512,G=3,Tmax=2),42,"Engineering dimension pilot"),
            *((dict(Np=n,Imax=i),seed,"Training-side replication, pending scientific approval")
              for n,i,seed in product((50,100),(5,10),(42,43,44)))])),
    ]
    for filename, tag, points in schedules:
        print(filename,schedule(filename,tag,points))


if __name__ == "__main__":
    main()
