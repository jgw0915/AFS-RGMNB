"""Frozen Phase A development comparison. Run as a module, one child at a time."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/partial-random-mnb"
PLAN = json.loads((ROOT/"configs/experiments/partial_random_panel.json").read_bytes())
PINS = {"20news": "9fc17bfb7325c8805dd7410ac295b4ddaf0aa11ce2ecc310244f190cebc4f851",
        "lsu": "73227d8a7df033598eb92a41019563c5535e6ba7b9528ee928caf063e6177319"}


def phase_a(name, unit, root):
    key = f"AB_{name}_{unit}_{root}_50_5_1e-05.json"
    raw = (ROOT/"outputs/pso-effectiveness-phase-a"/key).read_bytes()
    if sha256(raw).hexdigest() != PLAN["phase_a_sha256"][key]:
        raise ValueError("Phase A receipt changed")
    return json.loads(raw)


def prior_only(model, X, y, n, seed):
    """Diagnostic only. Independent normalized-uniform priors and fitted Dsearch rows."""
    import numpy as np
    from afs_rgmnb.methods.mnb import MNBParameters, SubspaceMNB, _counts
    from afs_rgmnb.methods.random_generation import _open_uniform
    rng = np.random.default_rng(np.random.SeedSequence([seed, 373]))
    p = model.parameters_
    scores = _counts(X[:, p.feature_indices]) @ np.log(p.feature_prob).T
    best = -1
    for _ in range(n):
        priors = _open_uniform(rng, len(p.classes))
        priors /= priors.sum()
        correct = int(np.sum(p.classes[(scores + np.log(priors)).argmax(1)] == y))
        if correct > best:
            best, winner = correct, priors
    return SubspaceMNB.from_parameters(MNBParameters(
        p.classes, p.feature_indices, winner, p.feature_prob, p.n_features_in))


def evaluate(ensemble, data, X, y):
    from afs_rgmnb.experiments.test_controls import _vote_metrics
    result = {}
    for role, matrix, truth in (("search", data.X_search, data.y_search), ("validation", X, y)):
        metrics = _vote_metrics(ensemble, matrix, truth)
        result[role] = {key: metrics[key] for key in
                        ("accuracy", "macro_f1", "balanced_accuracy", "recall", "n", "voting_ties")}
    return result


def full_fitted(stats, data, X, y, alpha):
    """Exact full-vocabulary MNB in class blocks without retaining dense model copies."""
    import numpy as np
    from afs_rgmnb.experiments.test_controls import _metrics
    result = {}
    for role, matrix, truth in (("search", data.X_search, data.y_search), ("validation", X, y)):
        scores = np.empty((len(truth), len(stats.classes)))
        for start in range(0, len(stats.classes), 16):
            part = slice(start, start+16)
            theta = stats.feature_counts[part].toarray() + alpha
            theta /= theta.sum(axis=1, keepdims=True)
            scores[:, part] = matrix @ np.log(theta).T + np.log(stats.class_counts[part]/stats.n_samples)
        pred = stats.classes[scores.argmax(1)]
        metrics = _metrics(truth, pred, stats.classes)
        result[role] = {k: metrics[k] for k in ("accuracy","macro_f1","balanced_accuracy","recall","n")}
        result[role]["voting_ties"] = 0
    return result


def check_total(old, swarms, scores):
    for archived, current in zip(old["members"], swarms, strict=True):
        for key in ("initial_sha", "seed", "resets", "redraws", "winner", "evaluations"):
            if archived[key] != current[key]:
                raise ValueError(f"Total replay mismatch for {key}")
        if archived["final"] != current["best_fitness"]:
            raise ValueError("Total winner fitness changed")
    for method, pair in old["votes"].items():
        for role, past in zip(("search", "validation"), pair, strict=True):
            now = scores[method][role]
            if (past["accuracy"], past["ties"]) != (now["accuracy"], now["voting_ties"]):
                raise ValueError(f"Phase A mismatch for {method} {role}")


def execute(name, unit, root, variant, deadline):
    import numpy as np
    import psutil
    from threadpoolctl import threadpool_info
    from scripts import run_phase_b as b
    from afs_rgmnb.methods.mnb import SubspaceMNB, class_statistics
    from afs_rgmnb.methods.ensemble import VotingEnsemble
    from afs_rgmnb.experiments.scalable import Checkpoints, fit_compact

    old = phase_a(name, unit, root)
    settings, config_hash = b.settings_for(name, None, {})
    if config_hash != PINS[name]:
        raise ValueError("Base configuration changed")
    adaptive = b.AdaptiveConfig(**settings["adaptive"])
    pso = b.PSOConfig(**settings["pso"], method_variant=variant)
    hashes = dict(settings.get("fingerprints", {}), source=settings["source_fingerprint_sha256"],
                  training_index_archive=b.FILES[name][2])
    env = b.environment_record()
    for k in ("timestamp_utc", "source_worktree_dirty", "source_commit"):
        env.pop(k)
    env["threadpools"] = [{k: t.get(k) for k in ("internal_api","version","num_threads","architecture")}
                          for t in threadpool_info()]
    env["psutil"] = psutil.__version__
    if old["identity"]["packages"] != [env[k] for k in ("python","numpy","scipy","scikit_learn")]:
        raise ValueError("Phase A stack mismatch")
    folder = OUT/f"{name}-{unit}-{root}-{variant}"
    identity = dict(dataset=name, unit=unit, seed=root, method_variant=variant,
                    config=config_hash, sources=hashes, plan=PLAN, environment=env)
    cp = Checkpoints(folder, identity)
    # 1,505,793 entries at 12 bytes per entry plus row pointers fit in 24 MiB.
    required = b.estimate_bytes(classes=20, features=128, particles=50, groups=3,
                                search_rows=3800, source_bytes=24*b.MIB, controls=True,
                                feature_rounds=4, candidates=4, method_variant=variant)
    # Only this bounded LSU loader batches the list-to-CSR conversion. The five
    # input allowances cover packed matrices and temporaries, separately from
    # Phase B's base, population, full models, history, score and cache terms.
    if name == "lsu":
        required = b.estimate_bytes(classes=169, features=128, particles=50, groups=3,
                                    search_rows=3400, source_bytes=72*b.MIB, controls=True,
                                    feature_rounds=4, candidates=4, method_variant=variant)
    # The 16-class fitted diagnostic runs after releasing active swarms.
    required = max(required, 512*b.MIB + 4*8*16*83635)
    limit = PLAN["limit_mib"] * b.MIB
    def guard():
        if perf_counter() >= deadline:
            raise TimeoutError("Stopped at safe boundary")
        # Credit only this worker's already resident private pages within
        # the base allowance. Preserve the full 512 MiB free reserve.
        resident = min(384*b.MIB, psutil.Process().memory_full_info().uss)
        b.admit(required, workers=1, limit=limit, directory=OUT,
                available=psutil.virtual_memory().available + resident)

    b.verify_inputs(name, settings, "training", hashes)
    done = cp.read("done")
    if done is not None:
        work = Checkpoints(folder/"work", dict(identity, roles=done["roles"]))
        for group, summary in enumerate(done["swarms"]):
            saved = work.read(f"swarm_{group:04d}")
            if not saved or saved["contract"] != summary["contract"]:
                raise ValueError("Completed swarm receipt mismatch")
        if b.file_sha256(folder/"ensemble.npz") != done["ensemble_sha256"]:
            raise ValueError("Completed ensemble changed")
        return
    available = psutil.virtual_memory().available
    print(folder.name, "free/required MiB", int(available/b.MIB), int(required/b.MIB), flush=True)
    guard()
    data, X, y, roles, _, columns = b.prepare(name, settings, "training", unit, return_columns=True,
                                                         batch_rows=128)
    archived = old["partition"]
    if (roles["hashes"] != archived["role_sha"] or roles["vocabulary"] != archived["vocabulary"]
            or roles["rows"] != archived["role_rows"]):
        raise ValueError("Training partition mismatch")
    guard()
    work = Checkpoints(folder/"work", dict(identity, roles=roles))
    seeds = [b.group_seed(root, g) for g in range(adaptive.n_groups)]
    resumed = work.read("features") is not None
    before = perf_counter()
    ensemble, selected, initial, independent, swarms, times = fit_compact(
        data, adaptive, pso, PLAN["feature_seed"], root, work, sampler=PLAN["sampler"],
        prepared=PLAN["fitness"] == "prepared", controls=True, guard=guard, seeds=seeds)
    elapsed = perf_counter()-before
    peak = b.peak_rss_bytes()
    features = [b.digest(columns[idx]) for idx in selected.selected_subspaces]
    if features != archived["features"] or len(selected.history) != archived["selection_iterations"]:
        raise ValueError("Ordered subspaces differ from Phase A")
    guard()
    scores = {k:evaluate(m, data, X, y) for k,m in (
        ("pso",ensemble), ("initial",VotingEnsemble(initial)), ("random",VotingEnsemble(independent)))}
    for model, r in zip(ensemble.members, swarms, strict=True):
        if float(np.mean(model.predict(data.X_search) == data.y_search)) != r["best_fitness"]:
            raise ValueError("Decoded fitness mismatch")
    if variant == "total_random":
        stats = class_statistics(data.X_fit, data.y_fit)
        fitted = [SubspaceMNB.from_statistics(stats, s, alpha=adaptive.alpha)
                  for s in selected.selected_subspaces]
        scores["fitted"] = evaluate(VotingEnsemble(fitted), data, X, y)
        check_total(old["result"], swarms, scores)
        scores["full"] = full_fitted(stats, data, X, y, adaptive.alpha)
    else:
        stats = class_statistics(data.X_search, data.y_search, class_order=selected.classes)
        fitted = [SubspaceMNB.from_statistics(stats, s, alpha=adaptive.alpha)
                  for s in selected.selected_subspaces]
        priors = []
        for g, model in enumerate(fitted):
            guard()
            meta = ensemble.layouts[g]
            fixed = np.delete(np.arange(len(selected.classes)), meta["pair"])
            for members in (ensemble.members, initial, independent):
                if not np.array_equal(members[g].feature_prob_[fixed], model.feature_prob_[fixed]):
                    raise ValueError("Fixed conditional drift")
            priors.append(prior_only(model, data.X_search, data.y_search,
                                     swarms[g]["evaluations"], seeds[g]))
        scores["search_fitted"] = evaluate(VotingEnsemble(fitted), data, X, y)
        scores["prior_only"] = evaluate(VotingEnsemble(priors), data, X, y)
    ensemble.save(folder/"ensemble.npz")
    record = dict(ensemble_sha256=b.file_sha256(folder/"ensemble.npz"),
                  name=name, unit=unit, seed=root, variant=variant, roles=roles,
                  identity=identity, features=features, classes=selected.classes.tolist(),
                  swarms=swarms, scores=scores, times=times, resumed=resumed,
                  build_and_controls_wall_s=elapsed, peak_bytes=peak, final_peak_bytes=b.peak_rss_bytes(),
                  available_bytes=available, required_bytes=required, pso=asdict(pso))
    cp.write("done", record)
    print("verified", scores["pso"]["validation"]["accuracy"], flush=True)


def schedule(action):
    import psutil
    free = psutil.virtual_memory().available / 2**20
    if free < 1065:
        raise SystemExit(f"Admission deferred: {free:.0f} MiB free before imports. "
                         "Waiting for 1065 MiB before imports and live admission.")
    from afs_rgmnb.experiments.checkpoints import Checkpoints, run_lock
    with run_lock(OUT):
        ledger = Checkpoints(OUT, PLAN)
        spent = ledger.read("seconds") or 0.
        deadline = perf_counter() + PLAN["minutes"]*60 - spent
        jobs = [(n,u,s,v) for u in PLAN["units"] for s in PLAN["seeds"]
                for n in PINS for v in PLAN["variants"]]
        blocked = []
        for i, (name, unit, root, variant) in enumerate(jobs):
            if action == "smoke" and i >= 4:
                break
            if perf_counter() >= deadline:
                raise TimeoutError("Cumulative limit")
            started = perf_counter()
            try:
                subprocess.run([sys.executable,"-m","scripts.run_partial_panel","worker",
                                name,str(unit),str(root),variant,str(deadline)], check=True, cwd=ROOT)
            except subprocess.CalledProcessError as exc:
                if exc.returncode != 75:
                    raise
                blocked.append((name, unit, root, variant))
            finally:
                spent += perf_counter()-started
                ledger.write("seconds", spent)
                print(f"Cumulative {spent:.1f}s, free {psutil.virtual_memory().available/2**20:.0f} MiB",
                      flush=True)
        if blocked:
            raise SystemExit(f"Pending admission: {blocked}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("smoke","panel","worker"))
    parser.add_argument("job", nargs="*")
    args = parser.parse_args()
    if args.action == "worker":
        dataset, unit, seed, variant, stop = args.job
        try:
            execute(dataset, int(unit), int(seed), variant, float(stop))
        except MemoryError as exc:
            print(exc, flush=True)
            raise SystemExit(75)
    else:
        schedule(args.action)
