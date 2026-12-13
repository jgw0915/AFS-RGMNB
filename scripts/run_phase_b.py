"""Plan, execute or aggregate bounded Chapter 3 jobs; see the desktop guide."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
import csv
from dataclasses import asdict
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
from threadpoolctl import threadpool_info

from afs_rgmnb.data.splitting import _coverage_partitions, group_aware_splits, prepare_feature_partitions
from afs_rgmnb.experiments.datasets import file_sha256, load_dataset
from afs_rgmnb.experiments.diagnostics import SearchData
from afs_rgmnb.experiments.resource_limits import MIB, admit, estimate_bytes
from afs_rgmnb.experiments.scalable import Checkpoints, fingerprint, fit_compact, seed_children
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig
from afs_rgmnb.methods.ensemble import VotingEnsemble
from afs_rgmnb.methods.mnb import SubspaceMNB, class_statistics
from afs_rgmnb.methods.pso import PSOConfig
from afs_rgmnb.experiments.test_controls import _metrics, _vote_metrics
from afs_rgmnb.utils.reproducibility import environment_record, peak_rss_bytes
from scripts.phase_a_pso import FILES, check_roles, digest, load_training, group_seed
from scripts.phase_c_inputs import MANIFEST, expected_inputs, load_pool


PARAMETERS = {"Np": ("pso", "n_particles"), "G": ("adaptive", "n_groups"),
              "L": ("adaptive", "candidates_per_group"), "Tmax": ("adaptive", "tmax"),
              "Imax": ("pso", "max_iterations"), "m": ("adaptive", "subspace_size")}


def verify_inputs(name, settings, mode, hashes):
    paths = {"source": settings["source_path"]}
    for key in ("metadata", "population", "features"):
        field = "feature_ids_path" if key == "features" else key+"_path"
        if field in settings:
            paths[key] = settings[field]
    if mode == "training":
        paths["training_index_archive"] = f"outputs/reproduction-20261130-corrected-a860eb6/{name}/fold_00/fold.npz"
    for key, path in paths.items():
        if file_sha256(ROOT/path) != hashes.get(key):
            raise ValueError(f"Input fingerprint mismatch for {key}")


@contextmanager
def run_lock(directory):
    """Prevent concurrent schedulers from writing the same output, including after crashes."""
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def settings_for(name, config, row):
    path = config or ROOT / f"configs/experiments/{FILES[name][0]}_20261130_v1.json"
    settings = json.loads(path.read_bytes())
    for column, (section, field) in PARAMETERS.items():
        if row.get(column):
            settings[section][field] = int(row[column])
    if row.get("vmax"):
        settings["pso"]["vmax"] = float(row["vmax"])
    return settings, file_sha256(path)


def validate_frozen_input(name, settings):
    frozen, _ = settings_for(name, None, {})
    fields = set(frozen) - {"adaptive", "pso"}
    if any(settings.get(key) != frozen[key] for key in fields) or set(settings) != set(frozen):
        raise ValueError("The resource model and split support only the frozen dataset contract")


def estimate(name, adaptive, pso, controls):
    classes, rows, source = (20, 3800, 90*MIB) if name == "20news" else (169, 3400, 180*MIB)
    return estimate_bytes(classes=classes, features=adaptive.subspace_size, particles=pso.n_particles,
                          groups=adaptive.n_groups, search_rows=rows, source_bytes=source,
                          controls=controls, feature_rounds=adaptive.tmax,
                          candidates=adaptive.candidates_per_group, method_variant=pso.method_variant)


def prepare(name, settings, mode, unit, *, pool=None, data_root=ROOT, return_columns=False, batch_rows=None):
    start = perf_counter()
    if pool is not None:
        X, y, groups, source_rows = load_pool(name, settings, pool, data_root)
    elif mode == "training":
        X, y, groups, source_rows, _, _ = load_training(name, batch_rows=batch_rows)
    else:
        dataset = load_dataset(settings, ROOT / settings["source_path"], root=ROOT)
        X, y = dataset.X, dataset.y
        source_rows = np.arange(len(y))
    loaded = perf_counter()
    cv = settings["cv"]
    if mode == "training":
        split_seed = unit if pool is None else pool["split_seed"]
        roles = _coverage_partitions(y, groups, [.6,.2,.2], split_seed)
        check_roles(roles, groups, y)
        columns = np.unique(X[roles[0]].indices)
        matrices = [X[index][:, columns].tocsr() for index in roles]
    else:
        split = group_aware_splits(X, y, n_splits=cv["n_splits"], search_fraction=cv["search_fraction"],
                                  seed=cv["seed"], sample_ids=dataset.sample_ids,
                                  identity_groups=dataset.identity_groups,
                                  strategy=cv.get("split_strategy", "sgkf")).folds[unit]
        roles = [split.fit_indices, split.search_indices, split.test_indices]
        mapped = prepare_feature_partitions(X, split, source_feature_ids=dataset.feature_ids)
        columns = mapped.columns
        matrices = [mapped.X_fit, mapped.X_search, mapped.X_test]
    if len(columns) < cv.get("min_fit_features", 0):
        raise ValueError("Too few fit-observed features")
    labels = [y[idx] for idx in roles]
    role_identity = dict(rows=[len(idx) for idx in roles],
                         hashes=[digest(source_rows[idx]) for idx in roles],
                         columns=digest(columns), vocabulary=len(columns))
    if pool is not None:
        role_identity.update(pool=pool["fold"], groups=[len(set(groups[idx])) for idx in roles],
                             classes=len(np.unique(labels[0])))
    seconds = dict(load_and_extract=loaded-start, split_and_matrix=perf_counter()-loaded)
    result = (SearchData(matrices[0], labels[0], matrices[1], labels[1]),
              matrices[2], labels[2], role_identity, seconds)
    return (*result, columns) if return_columns else result


def run_unit(name, settings, identity, unit, directory, *, deadline, limits):
    started = perf_counter()
    required, memory_limit = limits

    def guard():
        if perf_counter() >= deadline:
            raise TimeoutError("Wall-clock limit reached at a checkpoint boundary")
        admit(required, workers=1, limit=memory_limit, directory=directory)

    adaptive, pso = AdaptiveConfig(**settings["adaptive"]), PSOConfig(**settings["pso"])
    mode = identity["mode"]
    base = Checkpoints(directory, dict(identity, unit=unit))
    existing = base.read("done")
    if existing is not None:
        return existing
    guard()
    pools = identity.get("training_pools", {})
    if pools:
        data, X_eval, y_eval, roles, timing = prepare(
            name, settings, mode, unit, pool=pools[str(unit)], data_root=Path(settings["_data_root"]))
    else:
        data, X_eval, y_eval, roles, timing = prepare(name, settings, mode, unit)
    checkpoint = Checkpoints(directory/"work", dict(identity, unit=unit, roles=roles))
    seed = identity["seed"]
    if mode == "training":
        search_seed, pso_seed = 42, seed
        seeds = [group_seed(seed, group) for group in range(adaptive.n_groups)]
    else:
        search_seed, pso_seed = seed_children([seed, unit], 2)
        seeds = None
    ensemble, selected, initial, random, swarms, feature_times = fit_compact(
        data, adaptive, pso, search_seed, pso_seed, checkpoint, sampler=identity["sampler"],
        prepared=identity["fitness"] == "prepared", controls=identity["controls"], guard=guard,
        seeds=seeds)
    guard()
    timing.update(feature_times)
    start = perf_counter()
    prediction = ensemble.predict(X_eval)
    results = {"proposed": _vote_metrics(ensemble, X_eval, y_eval, prediction=prediction)}
    if mode == "training":
        results["proposed_search"] = _metrics(data.y_search, ensemble.predict(data.X_search),
                                             ensemble.classes)
    timing["prediction_and_metrics"] = perf_counter()-start
    if identity["controls"]:
        start = perf_counter()
        stats = class_statistics(data.X_fit, data.y_fit, class_order=ensemble.classes)
        fitted = [SubspaceMNB.from_statistics(stats, cols, alpha=adaptive.alpha)
                  for cols in selected.selected_subspaces]
        full = SubspaceMNB.from_statistics(stats, np.arange(stats.n_features), alpha=adaptive.alpha)
        majority = np.full(len(y_eval), stats.classes[stats.class_counts.argmax()])
        results.update(fitted=_vote_metrics(VotingEnsemble(fitted), X_eval, y_eval),
                       initial=_vote_metrics(VotingEnsemble(initial), X_eval, y_eval),
                       independent_random=_vote_metrics(VotingEnsemble(random), X_eval, y_eval),
                       full_mnb=_metrics(y_eval, full.predict(X_eval), ensemble.classes),
                       majority=_metrics(y_eval, majority, ensemble.classes))
        if mode == "training":
            for name, members in (("fitted", fitted), ("initial", initial), ("independent_random", random)):
                results[name+"_search"] = _metrics(data.y_search, VotingEnsemble(members).predict(data.X_search),
                                                   ensemble.classes)
        timing["control_prediction_and_metrics"] = perf_counter()-start
    timing["checkpoint_serialization_this_invocation"] = checkpoint.serialization_seconds
    timing["unit_this_invocation"] = perf_counter()-started
    record = dict(unit=unit, roles=roles, feature_rounds=len(selected.history),
                  feature_stop=selected.stop_reason,
                  feature_deltas=[r["delta"] for r in selected.history],
                  feature_weights_sha256=[r["sampling_weights_sha256"] for r in selected.history],
                  ordered_subspace_sha256=[digest(v) for v in selected.selected_subspaces],
                  prediction_sha256=digest(prediction),
                  candidate_evaluations=sum(len(group["accuracies"]) for r in selected.history
                                            for group in r["groups"]),
                  search_seed=search_seed, pso_seed=pso_seed, swarms=swarms, timings=timing,
                  evaluation=results, peak_process_bytes=peak_rss_bytes(), checkpoint=str(directory),
                  revision=subprocess.check_output(["git","rev-parse","HEAD"], cwd=ROOT,
                                                   text=True).strip())
    base.write("done", record)
    return record


def completed_units(output, identity):
    units = identity["units"]
    if not units or len(units) != len(set(units)):
        raise ValueError("Expected distinct, nonempty units")
    return [Checkpoints(output / f"unit_{unit}", dict(identity, unit=unit)).read("done")
            for unit in units]


def validate_completion(output, identity, complete):
    units = identity["units"]
    records = completed_units(output, identity)
    if complete["units"] != units or any(r is None or r["unit"] != unit
                                        for unit, r in zip(units, records, strict=True)):
        raise ValueError(f"Missing or incorrect completed unit in {output}")
    if complete["accuracy"] != [r["evaluation"]["proposed"]["accuracy"] for r in records]:
        raise ValueError(f"Aggregate accuracy disagrees with its units in {output}")
    return records


def aggregate_completed(output):
    seen = set()
    for path in sorted(output.glob("*/complete.json")):
        payload = json.loads(path.read_bytes())["body"]["payload"]
        identity = payload["identity"]
        if path.parent.name != fingerprint(identity):
            raise ValueError(f"Configuration directory does not match identity: {path}")
        complete = Checkpoints(path.parent, identity).read("complete")
        records = validate_completion(path.parent, identity, complete)
        for record in records:
            unit_key = fingerprint(dict({k: v for k, v in identity.items() if k != "units"},
                                        unit=record["unit"]))
            if unit_key in seen:
                raise ValueError("Duplicate completed unit across configuration receipts")
            seen.add(unit_key)
        yield path.parent, complete, records


def run_configuration(output, identity, settings, required, deadline, limit, workers, worker_fn=run_unit):
    checkpoints = Checkpoints(output, identity)
    complete = checkpoints.read("complete")
    if complete is not None:
        validate_completion(output, identity, complete)
        print(output.name, "already complete")
        return
    tasks = []
    for unit in identity["units"]:
        path = output / f"unit_{unit}"
        path.mkdir(parents=True, exist_ok=True)
        tasks.append((identity["dataset"], settings, identity, unit, path))
    pending = [task for task, record in zip(tasks, completed_units(output, identity), strict=True)
               if record is None]
    if pending:
        count = min(workers, len(pending))
        admit(required, workers=count, limit=limit, directory=output)
        kwargs = dict(deadline=deadline, limits=(required, limit))
        if count == 1:
            for task in pending:
                worker_fn(*task, **kwargs)
        else:
            with ProcessPoolExecutor(max_workers=count) as pool:
                futures = [pool.submit(worker_fn, *task, **kwargs) for task in pending]
                for future in as_completed(futures):
                    future.result()
    records = completed_units(output, identity)
    if any(r is None or r["unit"] != unit for unit, r in zip(identity["units"], records, strict=True)):
        raise ValueError("Missing or duplicate completed units")
    accuracy = [r["evaluation"]["proposed"]["accuracy"] for r in records]
    checkpoints.write("complete", dict(identity=identity, units=identity["units"],
                                      accuracy=accuracy, mean_accuracy=float(np.mean(accuracy)),
                                      status="complete", requested_workers=workers))
    print(output.name, "complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan","execute","aggregate"))
    parser.add_argument("--dataset", choices=tuple(FILES))
    parser.add_argument("--config", type=Path)
    parser.add_argument("--schedule", type=Path)
    parser.add_argument("--select", nargs="+")
    parser.add_argument("--mode", choices=("training","outer"), default="training")
    parser.add_argument("--units", nargs="+", type=int)
    parser.add_argument("--phase-c-pools", action="store_true")
    parser.add_argument("--data-root", type=Path, default=ROOT,
                        help="Root of the private Phase C inputs; excluded from experiment identity")
    parser.add_argument("--seed", type=int)
    parser.add_argument("--output", type=Path, default=ROOT/"outputs/phase-b")
    parser.add_argument("--sampler", choices=("reference","race"), default="reference")
    parser.add_argument("--fitness", choices=("reference","prepared"), default="prepared")
    parser.add_argument("--no-controls", action="store_true")
    parser.add_argument("--minutes", type=float, default=30)
    parser.add_argument("--memory-mib", type=int, default=3072)
    parser.add_argument("--workers", type=int, choices=(1,2,4), default=1)
    args = parser.parse_args()
    output = args.output.resolve()
    if args.action == "aggregate":
        for directory, case, _ in list(aggregate_completed(output)):
            print(json.dumps(dict(id=directory.name, **case)))
        for path in sorted(output.glob("*/failure.json")):
            if not (path.parent/"complete.json").exists():
                record = json.loads(path.read_bytes())
                payload = record["body"]["payload"]
                failed = Checkpoints(path.parent,payload["identity"]).read("failure")
                print(json.dumps(dict(id=path.parent.name, **failed)))
        return
    if args.dataset is None:
        parser.error("--dataset is required")
    if args.phase_c_pools and args.mode != "training":
        parser.error("Phase C pools support training mode only")
    data_root = args.data_root.resolve()
    if data_root != ROOT and not args.phase_c_pools:
        parser.error("--data-root is available for verified Phase C training pools")
    pool_map = json.loads(MANIFEST.read_bytes())[args.dataset] if args.phase_c_pools else {}
    if not math.isfinite(args.minutes) or args.minutes <= 0 or args.memory_mib <= 0:
        parser.error("Use positive finite resource limits")
    if args.schedule:
        with args.schedule.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if len({r["id"] for r in rows}) != len(rows):
            parser.error("Schedule IDs must be unique")
        if args.action == "execute" and not args.select:
            parser.error("Execution of a schedule requires explicit --select IDs")
        if args.select:
            rows = [r for r in rows if r["id"] in args.select]
            if {r["id"] for r in rows} != set(args.select):
                parser.error("Unknown schedule ID")
    else:
        rows = [{"id":"configured"}]
    if args.action == "execute" and not output.is_relative_to(ROOT/"outputs"):
        parser.error("Write experiment receipts only below ignored outputs/")
    env = environment_record()
    env.pop("timestamp_utc")
    env.pop("source_worktree_dirty")
    env.pop("source_commit")
    code = env.pop("code_sha256")
    env.update(threadpools=[{k:entry.get(k) for k in ("internal_api","version","num_threads","architecture")}
                           for entry in threadpool_info()], interpreter=str(Path(sys.executable).resolve()))
    failed = False
    deadline = perf_counter() + args.minutes*60
    verified = set()
    for row in rows:
        settings, config_sha = settings_for(args.dataset, args.config, row)
        try:
            validate_frozen_input(args.dataset, settings)
        except ValueError as exc:
            parser.error(str(exc))
        adaptive, pso = AdaptiveConfig(**settings["adaptive"]), PSOConfig(**settings["pso"])
        units = args.units or ([102,103] if pool_map else [101,102] if args.mode == "training"
                               else list(range(settings["cv"]["n_splits"])))
        allowed = (tuple(map(int,pool_map)) if pool_map else (101,102) if args.mode=="training"
                   else range(settings["cv"]["n_splits"]))
        if len(set(units)) != len(units) or any(unit not in allowed for unit in units):
            parser.error("Invalid or duplicate units")
        seed = args.seed if args.seed is not None else int(row.get("seed") or settings["cv"]["seed"])
        if not 0 <= seed < 2**32 or (args.mode == "outer" and seed != settings["cv"]["seed"]):
            parser.error("Invalid seed or mismatch with the frozen outer split")
        source = dict(settings.get("fingerprints", {}))
        if "source_fingerprint_sha256" in settings:
            source["source"] = settings["source_fingerprint_sha256"]
        if args.mode == "training" and not pool_map:
            source["training_index_archive"] = FILES[args.dataset][2]
        identity = dict(dataset=args.dataset, mode=args.mode, units=units, seed=seed,
                        sampler=args.sampler, fitness=args.fitness, controls=not args.no_controls,
                        config_sha256=config_sha, adaptive=asdict(adaptive), pso=asdict(pso),
                        source=source, environment=env, code_digest=fingerprint(code))
        if pool_map:
            identity["training_pools"] = {str(unit):pool_map[str(unit)] for unit in units}
            settings["_data_root"] = str(data_root)
        required = estimate(args.dataset, adaptive, pso, not args.no_controls)
        case = fingerprint(identity)
        count = min(args.workers,len(units))
        plan = dict(id=row["id"], experiment_id=case, bytes_per_worker=required,
                    concurrent_bytes=required*count,
                    max_candidates=len(units)*adaptive.n_groups*adaptive.candidates_per_group*adaptive.tmax,
                    max_pso_evaluations=len(units)*adaptive.n_groups*pso.n_particles*(1+pso.max_iterations))
        print(json.dumps(plan), flush=True)
        if args.action == "plan":
            continue
        try:
            with run_lock(output/case):
                try:
                    input_key = (config_sha, args.mode)
                    if input_key not in verified:
                        if pool_map:
                            expected_inputs(args.dataset,data_root,identity["training_pools"])
                        else:
                            verify_inputs(args.dataset, settings, args.mode, source)
                        verified.add(input_key)
                    run_configuration(output/case, identity, settings, required, deadline,
                                      args.memory_mib*MIB, args.workers)
                except Exception as exc:
                    Checkpoints(output/case, identity).write("failure", dict(
                        identity=identity, exception=type(exc).__name__,
                        message=str(exc), status="incomplete"))
                    raise
        except (OSError, ValueError, MemoryError, TimeoutError) as exc:
            print(f"{case} incomplete: {exc}", file=sys.stderr)
            failed = True
            if isinstance(exc, TimeoutError):
                break
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
