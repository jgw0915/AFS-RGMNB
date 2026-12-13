"""Apply the same small host benchmark and sample process-tree resource use."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter, sleep

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.run_phase_b import aggregate_completed, fingerprint

SCHEDULE = ROOT/"reports/phase-c-controlled-scale-up/desktop_server_benchmark_schedule.csv"


def monitor(command):
    before = psutil.virtual_memory().available
    low, peak, cpu = before,0,{}
    start = perf_counter()
    with subprocess.Popen(command,cwd=ROOT) as child:
        root = psutil.Process(child.pid)
        while child.poll() is None:
            low = min(low,psutil.virtual_memory().available)
            rss = 0
            try:
                descendants = root.children(recursive=True)
            except psutil.NoSuchProcess:
                descendants = []
            for process in [root,*descendants]:
                try:
                    rss += process.memory_info().rss
                    times = process.cpu_times()
                    cpu[process.pid] = times.user+times.system
                except psutil.NoSuchProcess:
                    continue
            peak = max(peak,rss)
            sleep(.12)
        status = child.returncode
    seconds = perf_counter()-start
    return dict(exit_code=status,wall_seconds=seconds,available_before_mib=before/2**20,
                available_low_mib=low/2**20,peak_sampled_process_tree_mib=peak/2**20,
                sampled_cpu_core_equivalents=sum(cpu.values())/seconds,
                sampled_host_cpu_percent=100*sum(cpu.values())/(seconds*psutil.cpu_count()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--data-root",type=Path,default=ROOT)
    parser.add_argument("--dataset",choices=("20news","lsu"),nargs="+",default=["20news","lsu"])
    parser.add_argument("--workers",type=int,choices=(1,2,4),nargs="+",default=[1,2,4])
    parser.add_argument("--repeats",type=int,choices=(1,2,3),default=1)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT/"outputs"):
        parser.error("Use a fresh path below outputs/")
    output.mkdir(parents=True,exist_ok=False)
    rows, expected = [],{}
    for dataset in args.dataset:
        for setting in ("bench-swarm","bench-ensemble"):
            for count in args.workers:
                for repeat in range(1,args.repeats+1):
                    case_dir = output/f"{dataset}-{setting}-{count}-{repeat}"
                    command = [sys.executable,str(ROOT/"scripts/run_phase_b.py"),"execute","--dataset",dataset,
                               "--phase-c-pools","--units","102","103","202","203","--schedule",str(SCHEDULE),
                               "--select",setting,"--data-root",str(args.data_root.resolve()),
                               "--memory-mib","4096","--minutes","3","--workers",str(count),
                               "--output",str(case_dir)]
                    sample = monitor(command)
                    records = list(aggregate_completed(case_dir))
                    result = {"dataset":dataset,"setting":setting,"workers":count,"repeat":repeat,**sample,
                              "status":"incomplete","reason":"","experiment_id":"","peak_worker_mib":"",
                              "fitness_evaluations":"","candidate_evaluations":"","fitness_per_wall_second":"",
                              "candidates_per_wall_second":"","prediction_hashes_match":"",
                              "prediction_digest":""}
                    if records:
                        directory,_,units = records[0]
                        identity = [(u["unit"],u["prediction_sha256"]) for u in units]
                        matches = expected.setdefault((dataset,setting),identity)==identity
                        fitness = sum(w["evaluations"] for u in units for w in u["swarms"])
                        candidates = sum(u["candidate_evaluations"] for u in units)
                        result.update(status="complete",experiment_id=directory.name,
                                      peak_worker_mib=max(u["peak_process_bytes"] for u in units)/2**20,
                                      fitness_evaluations=fitness,candidate_evaluations=candidates,
                                      fitness_per_wall_second=fitness/sample["wall_seconds"],
                                      candidates_per_wall_second=candidates/sample["wall_seconds"],
                                      prediction_hashes_match=matches,prediction_digest=fingerprint(identity))
                    else:
                        failure = next(case_dir.glob("*/failure.json"),None)
                        if failure:
                            result["reason"] = json.loads(failure.read_bytes())["body"]["payload"]["message"]
                    rows.append(result)
                    tmp = output/"host-benchmark.tmp"
                    with tmp.open("w",encoding="utf-8-sig",newline="") as stream:
                        writer = csv.DictWriter(stream,list(result))
                        writer.writeheader()
                        writer.writerows(rows)
                    tmp.replace(output/"host-benchmark.csv")


if __name__ == "__main__":
    main()
