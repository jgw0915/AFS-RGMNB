"""Sanitized Phase C evidence exchange and paired summaries, no private paths or models."""
import csv
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean, pstdev
from afs_rgmnb.experiments.checkpoints import fingerprint, canonical
from scripts.progressive import design as d, scheduler as s


def package(cfg,panel,states,profile):
    records=[]
    for job,state in zip(panel,states,strict=True):
        row=s.receipt(cfg,job) if state["status"]=="complete" else None
        engineering={}
        if row:
            for g in row["result"]["groups"]:
                for t in g["traces"].values():
                    t["layout"].pop("selected_classes",None)
            events=(s.case_path(cfg,job)/"events.jsonl")
            if events.exists():
                logs=[]
                for line in events.read_bytes().splitlines():
                    try:
                        logs.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
                samples=[x["process_cpu_pct"] for x in logs if x.get("state")=="running"]
                if samples:
                    engineering["cpu_sample_pct"]=mean(samples)
            engineering["receipt_sha"]=s.fingerprint(row)
        records.append(dict(job=job,state=state,record=row,engineering=engineering))
    return dict(schema=1,profile=profile,records=records)


def validate(payload):
    d.require(payload["schema"]==1 and payload["records"],"No panel")
    ids=set()
    for item in payload["records"]:
        job,row=item["job"],item["record"]
        d.require(job["id"] not in ids and job["id"]==item["state"]["id"],"Duplicate or wrong case")
        ids.add(job["id"])
        d.require((item["state"]["status"]=="complete")==bool(row),"Wrong case status")
        pin=d.PINS[job["dataset"]]
        d.require(job["dataset_sha"]==pin["sha256"] and job["partition"]==pin["units"][str(job["unit"])]["partition"],
                  "Wrong dataset or partition")
        if row:
            s.check(job,row)
            d.require(fingerprint(row)==item["engineering"]["receipt_sha"],"Changed measurement")


def recommend(payload,level,destination):
    validate(payload)
    records=payload["records"]
    first=records[0]["job"]
    stage=first["stage"]
    d.require(stage in d.STAGES[1:-1],"Use the fixed S1 start after S0. S8 is terminal.")
    group=[x for x in records if x["job"]["level"]==level]
    d.require(group,"Unknown --pick")
    for name in sorted({x["job"]["dataset"] for x in records}):
        for key in sorted({x["job"]["level"] for x in records}):
            cases=[x["record"] for x in records if x["job"]["dataset"]==name and x["job"]["level"]==key]
            arm=[x["result"]["outcomes"]["P05"] for x in cases]
            traces=[g["traces"]["P05"] for x in cases for g in x["result"]["groups"]]
            times=[x["result"]["outcomes"]["P05"]["build_s"] for x in cases if not x["resumed"]]
            print(name,key,"n",len(cases),"validation",mean(x["accuracy"] for x in arm),
                  "build_s",mean(times) if times else None,"resets",sum(x["resets"] for x in traces),
                  "moves",sum(x["moves"] for x in traces),"peak_mib",max(x["peak_mib"] for x in cases))
    obj=dict(from_stage=stage,next_stage=d.STAGES[d.STAGES.index(stage)+1],values=group[0]["job"]["values"],
             combined=d.PLAN["combined"],parent_ids=[x["job"]["id"] for x in group],
             evidence_sha=fingerprint(payload),level=level)
    with destination.open("x",encoding="utf8") as f:
        json.dump(obj,f,indent=2)
    print("Review paired gains, time, resets and peak memory. Proposal only. No execution.")


def stats(values):
    return (mean(values),pstdev(values)) if values else (None,None)


def ratio(a,b):
    return a/b if b else None


def aggregate(payload):
    validate(payload)
    detail,diagnostics,pairs,resources,states=[],[],[],[],[]
    batches=defaultdict(list)
    matched=defaultdict(list)
    for item in payload["records"]:
        job,z=item["job"],item["record"]
        states.append(item["state"])
        if not z:
            continue
        ds,stage,level=job["dataset"],job["stage"],job["level"]
        key=(ds,stage,level)
        a=z["result"]
        feat=a["feature"]
        base=dict(dataset=ds,stage=stage,level=level,unit=job["unit"],seed=job["seed"],id=job["id"])
        resources.append(dict(**base,peak_mib=z["peak_mib"],cpu_pct=item["engineering"].get("cpu_sample_pct"),
                         **z["admission"],preparation_s=z["preparation_s"],wall_s=z["wall_s"],
                         reused=z["reused"],resumed=z["resumed"]))
        results=a["outcomes"]
        for method,v in sorted(results.items()):
            timing=not z["resumed"]
            row=dict(**base,method=method,**job["values"],actual_m=v["width"],actual_G=v["G"],
                     search=v["search"],accuracy=v["accuracy"],evaluations=v["evaluations"],
                     build_s=v["build_s"],predict_s=v["predict_s"],timing_eligible=timing,
                     feature_s=v["feature_s"],bootstrap_s=v["bootstrap_s"],estimation_s=v["fit_s"],
                     initialization_s=v["init_s"],initial_score_s=v["initial_score_s"],random_s=v["random_s"],
                     pso_s=v["pso_s"],updates_s=v["updates_s"],assembly_s=v["assembly_s"],
                     member_mean=mean(v["member_accuracy"]),disagreement=v["disagreement"],tie_rate=v["ties"]/v["n"],
                     union=v["union"],jaccard=v["overlap"],rounds=feat["rounds"] if method.startswith("P") else None,
                     status="complete",commit=job["env"]["commit"],configuration=fingerprint(job["values"]),
                     dataset_sha=job["dataset_sha"],partition=job["partition"])
            detail.append(row)
            batches[key+(method,)].append(row)
            if method!="P05" and "P05" in results:
                p=results["P05"]
                pair=dict(**base,against=method,delta_pp=100*(p["accuracy"]-v["accuracy"]),
                          delta_s=p["build_s"]-v["build_s"] if timing else None)
                pairs.append(pair)
                matched[key+(method,)].append(pair)
        for code in ("P05","P06"):
            if code not in results:
                continue
            swarm=[g["traces"][code] for g in a["groups"]]
            def total(k):
                return sum(x[k] for x in swarm)
            diagnostics.append(dict(**base,method=code,dimension=swarm[0]["dimension"],
                rounds=feat["rounds"],stop=feat["reason"],delta=feat["delta"],candidates=feat["candidates"],
                selected_search=mean(feat["selected_search"]),union=feat["coverage"],jaccard=feat["overlap"],
                moves=total("moves"),accepted=total("accepted"),resets=total("resets"),
                redraws=total("redraws"),coords=total("coords"),redraw=ratio(total("redraws"),total("coords")),
                reset=ratio(total("resets"),total("moves")),acceptance=ratio(total("accepted"),total("moves")),
                displacement=ratio(total("l2"),total("accepted")),
                alignment=ratio(total("actual_cos_sum"),total("actual_cos_n")),
                repair_cosine=ratio(total("repair_cos_sum"),total("repair_cos_n")),strict=total("strict"),
                initial=sum(t["winner"]=="initial" for t in swarm),
                regenerated=sum(t["winner"]=="reset" for t in swarm),
                moved=sum(t["winner"]=="accepted" for t in swarm),evaluations=total("evaluations")))
    summaries=[]
    for (ds,stage,level,method),group in sorted(batches.items()):
        x=dict(dataset=ds,stage=stage,level=level,method=method,n=len(group))
        for field in ("accuracy","search","build_s","predict_s","member_mean","union","jaccard","tie_rate","disagreement"):
            values=[m[field] for m in group if m[field] is not None and
                    (not field.endswith("_s") or m["timing_eligible"])]
            x[field],x[field+"_sd"]=stats(values)
        x["timed"]=sum(m["timing_eligible"] for m in group)
        summaries.append(x)
    contrasts=[]
    for (ds,stage,level,method),group in sorted(matched.items()):
        pp=[q["delta_pp"] for q in group]
        seconds=[q["delta_s"] for q in group if q["delta_s"] is not None]
        contrasts.append(dict(dataset=ds,stage=stage,level=level,against=method,n=len(group),
            delta_pp=mean(pp),sd_pp=pstdev(pp),wins=sum(x>0 for x in pp),ties=pp.count(0),
            losses=sum(x<0 for x in pp),timed=len(seconds),delta_s=stats(seconds)[0],sd_s=stats(seconds)[1]))
    return dict(results=detail,summary=summaries,paired=pairs,comparisons=contrasts,
                diagnostics=diagnostics,engineering=resources,status=states)


def write_report(payload,folder,excel=True):
    tables=aggregate(payload)
    folder.mkdir(parents=True,exist_ok=False)
    (folder/"manifest.json").write_bytes(canonical(dict(payload=payload,sha256=fingerprint(payload))))
    for key,rows in tables.items():
        if rows:
            with (folder/(key+".csv")).open("w",encoding="utf8",newline="") as f:
                writer=csv.DictWriter(f,list(rows[0]),lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
    if excel:
        from scripts.generate_phase_c_excel import build
        build(payload,tables,folder)
    # Keep progress messages portable to redirected Windows cp1252 streams.
    print("Exported",len(tables["results"]),"measurements")


def unpack(path):
    data=json.loads(path.read_bytes())
    d.require(fingerprint(data["payload"])==data["sha256"],"Package checksum mismatch")
    validate(data["payload"])
    return data["payload"]


def import_package(path,folder):
    write_report(unpack(path),folder,excel=False)
