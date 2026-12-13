"""Phase B receipt reuse, admission and process supervision for the progressive panel."""
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone
from multiprocessing import get_context
import json
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile
from time import perf_counter
from uuid import uuid4

import psutil
from afs_rgmnb.experiments.checkpoints import Checkpoints, run_lock, fingerprint, canonical
from afs_rgmnb.experiments.resource_limits import admit, MIB
from .design import estimate, require, PINS


def now():
    return datetime.now(timezone.utc).isoformat()


def output(cfg):
    return Path(cfg["output"])


def folders(cfg):
    for k in ("output","scratch"):
        path=Path(cfg[k])
        path.mkdir(parents=True,exist_ok=True)
        with NamedTemporaryFile(dir=path) as f:
            f.write(b"permission check")
            f.flush()


def active(cfg):
    try:
        with run_lock(output(cfg)):
            return False
    except OSError:
        return True


def threads(cfg):
    for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS",
              "NUMEXPR_NUM_THREADS","BLIS_NUM_THREADS"):
        os.environ[k]=str(cfg["threads"])
    require(cfg["workers"]*cfg["threads"]<=(psutil.cpu_count(logical=False) or 1),
            "workers * threads exceeds physical cores")


def capacity(cfg,amount,disk,workers,deadline=None):
    if deadline is not None and perf_counter()>=deadline:
        raise TimeoutError("Optional invocation limit reached at a safe boundary")
    root=output(cfg)
    free=psutil.virtual_memory().available
    space=shutil.disk_usage(root).free
    required=(disk+cfg["min_disk_mib"])*MIB
    require(shutil.disk_usage(cfg["scratch"]).free>=cfg["min_disk_mib"]*MIB,"Low scratch space")
    admit(amount*MIB,workers=workers,limit=cfg["max_memory_mib"]*MIB,directory=root,
          free_disk=required,available=free-max(0,cfg["min_free_mib"]-512)*MIB,disk=space)
    return dict(available_mib=free//MIB,disk_mib=space//MIB,estimate_mib=amount,
                system_cpu_pct=psutil.cpu_percent(),rss_mib=psutil.Process().memory_info().rss//MIB)


def preflight(cfg,env):
    from .inputs import load
    folders(cfg)
    threads(cfg)
    require(not active(cfg),"Output is locked by another scheduler")
    require(env["python"].startswith("3.10.") and env["arch"].lower() in ("amd64","x86_64"),"Use x64 Python 3.10")
    expected={"numpy":"1.26.4","scipy":"1.11.4","scikit-learn":"1.4.2","psutil":"7.2.2","threadpoolctl":"3.6.0"}
    require(env["deps"]==expected,"Install requirements-lab-server.txt")
    psutil.cpu_percent(.15)
    resources=capacity(cfg,1180,32,cfg["workers"])
    for name in PINS:
        for unit in (101,102):
            load(cfg,name,unit)
    return dict(env=env,resources=resources,partitions_checked=4,workers=cfg["workers"],
                physical=psutil.cpu_count(False),logical=psutil.cpu_count(),status="READY")


def case_path(cfg,job):
    return output(cfg)/"cases"/job["id"][:24]


def shared(cfg,job):
    return output(cfg)/"shared"/job["shared"][:24]


def check(job,record):
    require(fingerprint({k:v for k,v in job.items() if k not in ("id","shared")})==job["id"],
            "Case specification mismatch")
    require(record["id"]==job["id"] and record["status"]=="complete","Incorrect completion")
    z=record["result"]
    x=job["values"]
    feat=z["feature"]
    require(len(z["groups"])==x["G"] and 1<=feat["rounds"]<=x["Tmax"] and
            feat["candidates"]==feat["rounds"]*x["G"]*x["L"],"Invalid feature records")
    require(set(z["outcomes"])==set(job["arms"]),"Missing classification method")
    for arm,v in z["outcomes"].items():
        require(0<=v["accuracy"]<=1 and 0<=v["search"]<=1 and v["build_s"]>0 and
                v["predict_s"]>=0 and len(v["member_accuracy"])==v["G"] and
                v["n"]==PINS[job["dataset"]]["units"][str(job["unit"])]["roles"]["rows"][2],
                "Invalid measurement")
    if "P05" in job["arms"]:
        total=0
        for g in z["groups"]:
            a=g["traces"]["P05"]
            total+=a["evaluations"]
            require(a["moves"]==a["resets"]+a["accepted"] and a["redraws"]==a["low"]+a["high"]
                    and a["evaluations"]==x["Np"]*(a["iterations"]+1)
                    and a["coords"]==a["moves"]*a["dimension"]
                    and a["dimension"]==PINS[job["dataset"]]["classes"]+2*x["m"]
                    and len(set(a["layout"]["pair"]))==2,"Invalid PSO evidence")
            if "P06" in job["arms"]:
                b=g["traces"]["P06"]
                require(all(a[k]==b[k] for k in ("seed","initial_sha","layout","evaluations")),
                        "Unmatched inertia")
        for arm in ("P02","P04","P05","P06"):
            if arm in job["arms"]:
                require(z["outcomes"][arm]["evaluations"]==total,"Unmatched search")
        require(z["outcomes"]["P03"]["evaluations"]==x["G"]*x["Np"],"Initial budget")


def receipt(cfg,job):
    cp=Checkpoints(case_path(cfg,job),job)
    row=cp.read("done")
    if row is not None:
        check(job,row)
        obj=Checkpoints(shared(cfg,job),job["shared"]).read("complete")
        require(obj and fingerprint(obj)==row["component_sha"] and
                obj["result"]==row["result"],"Inconsistent component receipt")
    return row


def status(cfg,job,locked):
    folder=case_path(cfg,job)
    row=receipt(cfg,job)
    event=Checkpoints(folder,job).read("state") or {}
    state=event.get("state","pending")
    if state=="running" and not locked:
        state="interrupted"
    if row:
        state="complete"
    return dict(id=job["id"],stage=job["stage"],dataset=job["dataset"],unit=job["unit"],
                seed=job["seed"],level=job["level"],status=state,
                seconds=row["wall_s"] if row else event.get("elapsed_s",0),
                checkpoint=shared(cfg,job).is_dir(),step=event.get("step"),member=event.get("member"))


def worker(cfg,job,deadline):
    threads(cfg)
    from threadpoolctl import threadpool_limits
    from afs_rgmnb.utils.reproducibility import peak_rss_bytes
    from .inputs import load
    from .engine import compute
    start=perf_counter()
    folder=case_path(cfg,job)
    cp=Checkpoints(folder,job)
    cache=Checkpoints(shared(cfg,job),job["shared"])
    cost=estimate(job)
    started=now()
    attempt=uuid4().hex
    previous=cp.read("state") or {}
    spent=previous.get("elapsed_s",0.)
    cpu=psutil.Process()
    cpu.cpu_percent()
    def log(state,step,member=None,evals=None,**fields):
        item=dict(time=now(),attempt=attempt,id=job["id"],dataset=job["dataset"],stage=job["stage"],
                  unit=job["unit"],seed=job["seed"],level=job["level"],state=state,step=step,
                  member=member,evaluations=evals,elapsed_s=spent+perf_counter()-start,
                  process_cpu_pct=cpu.cpu_percent(),**fields)
        cp.write("state",item)
        with (folder/"events.jsonl").open("ab") as f:
            f.write(canonical(item)+b"\n")
    def guard(step,member=None,evals=None):
        info=capacity(cfg,cost["memory_mib"],cost["disk_mib"],1,deadline)
        log("running",step,member,evals,**info)
        return info
    try:
        with run_lock(cache.directory), threadpool_limits(limits=cfg["threads"]):
            resources=guard("admitted")
            saved=cache.read("complete")
            reused=saved is not None
            if not reused:
                partial=cache.read("round") is not None or cache.read("B01") is not None
                tic=perf_counter()
                prepared=load(cfg,job["dataset"],job["unit"])
                preparation=perf_counter()-tic
                result=compute(job,prepared,cache,guard)
                saved=dict(result=result,owner=job["id"],resumed=partial,preparation_s=preparation,
                    peak_mib=peak_rss_bytes()/MIB,admission=resources)
                cache.write("complete",saved)
            record=dict(**saved,id=job["id"],component_sha=fingerprint(saved),status="complete",
                        started=started,ended=now(),reused=reused,wall_s=spent+perf_counter()-start)
            check(job,record)
            cp.write("done",record)
            log("complete","verified",evals=sum(t["evaluations"] for g in saved["result"]["groups"]
                                               for t in g["traces"].values()))
            return job["id"]
    except BaseException as exc:
        log("interrupted" if isinstance(exc,(KeyboardInterrupt,TimeoutError)) else "failed",
            type(exc).__name__,available_mib=psutil.virtual_memory().available//MIB)
        raise


def run(cfg,panel):
    folders(cfg)
    threads(cfg)
    limit=cfg["max_seconds"]
    deadline=perf_counter()+limit if limit else None
    root=output(cfg)
    with run_lock(root):
        pending=[j for j in panel if receipt(cfg,j) is None]
        if not pending:
            print("All selected cases already verified")
            return
        env=pending[0]["env"]
        Checkpoints(root,env).read("environment")
        Checkpoints(root,env).write("environment",env)
        workers=min(cfg["workers"],len(pending))
        cost=[estimate(j) for j in pending]
        mem=max(x["memory_mib"] for x in cost)
        resources=capacity(cfg,mem,sum(x["disk_mib"] for x in cost),workers,deadline)
        print("Admitted",resources,flush=True)
        if workers==1:
            for job in pending:
                print("Starting",job["stage"],job["level"],job["dataset"],job["unit"],job["seed"],flush=True)
                worker(cfg,job,deadline)
            return
        queue=iter(pending)
        with ProcessPoolExecutor(workers,mp_context=get_context("spawn")) as pool:
            live=set()
            while True:
                while len(live)<workers:
                    job=next(queue,None)
                    if not job:
                        break
                    capacity(cfg,mem,estimate(job)["disk_mib"],1,deadline)
                    live.add(pool.submit(worker,cfg,job,deadline))
                if not live:
                    break
                done,live=wait(live,return_when=FIRST_COMPLETED)
                for f in done:
                    print("Completed",f.result(),flush=True)
