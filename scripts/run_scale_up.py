"""Standalone Windows entry point. Run python scripts/run_scale_up.py --help."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.progressive import design as d, scheduler as s
from afs_rgmnb.experiments.checkpoints import fingerprint,canonical,Checkpoints


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["preflight","plan","run","resume","status","verify","report",
                                    "recommend","export","import"])
    p.add_argument("--config",required=True,type=Path)
    p.add_argument("--stage",choices=d.STAGES)
    p.add_argument("--profile",choices=("screening","full"),default="screening")
    p.add_argument("--dataset",choices=tuple(d.PINS))
    p.add_argument("--unit",type=int,choices=(101,102))
    p.add_argument("--level")
    p.add_argument("--workers",type=int)
    p.add_argument("--threads",type=int)
    p.add_argument("--max-seconds",type=int)
    p.add_argument("--selection",type=Path)
    p.add_argument("--confirm",action="store_true")
    p.add_argument("--pick")
    p.add_argument("--destination",type=Path)
    p.add_argument("--package",type=Path)
    return p


def emit(value):
    print(json.dumps(value,ensure_ascii=False,indent=2))


def plan(panel,cfg):
    rows=[]
    for job in panel:
        cost=d.estimate(job)
        rows.append(dict(**{k:job[k] for k in ("id","dataset","unit","seed","stage","level","values","arms")},
                         **cost))
    return dict(cases=len(rows),workers=cfg["workers"],bag_reference=cfg["bag"],
                required_mib=max(r["memory_mib"] for r in rows)*min(len(rows),cfg["workers"]),
                storage_mib=sum(r["disk_mib"] for r in rows),unique_max=sum(r["unique_max"] for r in rows),
                schedule=rows)


def main(argv=None):
    p=parser()
    a=p.parse_args(argv)
    cfg=d.settings(a.config)
    for k in ("workers","threads","max_seconds"):
        value=getattr(a,k)
        if value is not None:
            d.require(value>0 and (k!="workers" or value<=cfg["workers"]),"Invalid limit or above worker maximum")
            cfg[k]=value
    s.threads(cfg)
    if a.action=="import":
        from scripts.phase_c_report import import_package
        d.require(a.package and a.destination,"Specify --package and a new --destination")
        import_package(a.package,a.destination)
        return
    env=d.environment(cfg["threads"])
    if a.action=="preflight":
        Checkpoints(s.output(cfg),env).read("environment")
        emit(s.preflight(cfg,env))
        return
    if not a.stage:
        p.error("Specify --stage")
    proposal=None
    if a.selection:
        proposal=json.loads(a.selection.read_text("utf-8-sig"))
        d.require(set(proposal)=={"from_stage","next_stage","values","combined","parent_ids","evidence_sha","level"}
                  and proposal["from_stage"]==d.STAGES[d.STAGES.index(a.stage)-1],"Bad lineage")
        if a.action in ("run","resume"):
            d.require(a.confirm,"Review plan before passing --confirm")
    panel=list(d.jobs(cfg,env,a.stage,a.profile,a.dataset,a.level,a.unit,proposal))
    if a.action=="plan":
        report=plan(panel,dict(cfg,bag=cfg["bag_reference"]))
        if a.destination:
            with a.destination.open("xb") as f:
                f.write(canonical(report))
        emit(report)
        return
    root=s.output(cfg)
    binding=Checkpoints(root,env)
    if a.action in ("run","resume"):
        binding.read("environment")
        # Full preflight before launching expensive computations, even for subsets.
        s.preflight(cfg,env)
        panel_sha=fingerprint(panel)
        Checkpoints(root/"plans",panel_sha).write(panel_sha[:24],panel)
        s.run(cfg,panel)
        return
    binding.read("environment")
    locked=s.active(cfg)
    states=[s.status(cfg,j,locked) for j in panel]
    counts=Counter(x["status"] for x in states)
    if a.action in ("status","verify"):
        if a.action=="verify":
            from scripts.progressive.inputs import load
            for name,unit in sorted({(j["dataset"],j["unit"]) for j in panel}):
                load(cfg,name,unit)
        emit(dict(stage=a.stage,profile=a.profile,planned=len(panel),counts=dict(counts),locked=locked,
                  seconds=sum(x["seconds"] for x in states),cases=states))
        if a.action=="verify":
            d.require(counts["complete"]==len(panel),"Incomplete panel")
        return
    from scripts.phase_c_report import package, write_report, recommend
    payload=package(cfg,panel,states,a.profile)
    d.require(a.destination,"Choose a new --destination")
    if a.action=="recommend":
        d.require(a.pick and counts["complete"]==len(panel),"Select --pick after reviewing complete results")
        recommend(payload,a.pick,a.destination)
    elif a.action=="export":
        with a.destination.open("xb") as f:
            f.write(canonical(dict(payload=payload,sha256=fingerprint(payload))))
    else:
        write_report(payload,a.destination,excel=True)


if __name__=="__main__":
    main()
