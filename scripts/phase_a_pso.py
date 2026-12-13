"""Training-only Phase A diagnostics. Run sequentially from the repository root."""
import argparse
from contextlib import ExitStack
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

import numpy as np
import scipy
import sklearn

from afs_rgmnb.data.splitting import _coverage_partitions, group_count_vectors, merge_identity_groups
from afs_rgmnb.experiments import diagnostics
from afs_rgmnb.experiments.datasets import file_sha256, load_dataset
from afs_rgmnb.methods import pso
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig, search_subspaces
from afs_rgmnb.methods.mnb import SubspaceMNB, class_statistics
from afs_rgmnb.methods.random_generation import position_to_parameters
from afs_rgmnb.utils.reproducibility import peak_rss_bytes

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/pso-effectiveness-phase-a"
FILES = {"20news": ("20news", 20, "009fb356f88efe908171957ae2bb7ad31397ae9160d0a2eab6c146bf2d37960d"),
         "lsu": ("ncbi_lsu_family", 169, "626488d8c64c63b0df84796f7d22454a95ce1c383767357fe8eb6a6c3107cdbb")}
METHODS = ("fitted", "initial", "random", "pso")


def digest(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def group_seed(seed, member):
    return int(np.random.SeedSequence([seed, member]).generate_state(1)[0])


def training_indices(archive, n):
    rows = np.concatenate((archive["fit"], archive["search"]))
    if (rows.dtype.kind not in "iu" or rows.ndim != 1 or len(np.unique(rows)) != len(rows)
            or rows.min() < 0 or rows.max() >= n):
        raise ValueError("Invalid training allowlist")
    return rows, len(archive["fit"])


def load_training(name, *, batch_rows=None):
    prefix, classes, expected = FILES[name]
    config = ROOT / f"configs/experiments/{prefix}_20261130_v1.json"
    cfg = json.loads(config.read_text(encoding="utf-8-sig"))
    archive = ROOT / f"outputs/reproduction-20261130-corrected-a860eb6/{name}/fold_00/fold.npz"
    if file_sha256(archive) != expected:
        raise ValueError("Unexpected outer partition checkpoint")
    source = load_dataset(cfg, ROOT / cfg["source_path"], root=ROOT, batch_rows=batch_rows)
    with np.load(archive) as saved:
        rows, old_fit = training_indices(saved, source.X.shape[0])
    X, y = source.X[rows], source.y[rows]
    if len(np.unique(y)) != classes:
        raise ValueError("Incomplete training pool")
    groups = group_count_vectors(X)
    if source.identity_groups is not None:
        groups = merge_identity_groups(groups, np.asarray(source.identity_groups)[rows])
    return X, y, groups, rows, old_fit, cfg


def check_roles(roles, groups, labels):
    if not np.array_equal(np.sort(np.concatenate(roles)), np.arange(len(labels))):
        raise ValueError("Incomplete or overlapping training partition")
    seen = set()
    for role in roles:
        current = set(groups[role])
        if seen & current or set(labels[role]) != set(labels):
            raise ValueError("Class coverage or group isolation failure")
        seen.update(current)


@dataclass
class Panel:
    matrices: list
    labels: list
    classes: np.ndarray
    metadata: dict


def prepare(training, partition):
    X, y, groups, rows, old_fit, cfg = training
    fallback = ""
    try:
        roles = _coverage_partitions(y, groups, [.6, .2, .2], partition)
    except ValueError as exc:
        if "class-pure identity groups" not in str(exc):
            raise
        fallback = str(exc)
        roles = [np.arange(old_fit), np.arange(old_fit, len(y))]
    check_roles(roles, groups, y)
    fit, search = roles[:2]
    cols = np.unique(X[fit].indices)
    matrices = [X[idx][:, cols].tocsr() for idx in roles]
    labels = [y[idx] for idx in roles]
    adaptive = AdaptiveConfig(**cfg["adaptive"])
    selected = search_subspaces(matrices[0], labels[0], matrices[1], labels[1],
                                config=adaptive, rng=np.random.default_rng(42))
    subspaces = selected.selected_subspaces
    metadata = dict(role_rows=[len(idx) for idx in roles],
                    role_groups=[len(np.unique(groups[idx])) for idx in roles],
                    role_min_class=[int(np.unique(y[idx], return_counts=True)[1].min()) for idx in roles],
                    role_sha=[digest(rows[idx]) for idx in roles], vocabulary=len(cols),
                    features=[digest(cols[indices]) for indices in subspaces],
                    selection_iterations=len(selected.history), fallback=fallback)
    return Panel([[matrix[:, indices].tocsr() for matrix in matrices] for indices in subspaces],
                 labels, selected.classes, metadata)


def observe_swarm(X, y, classes, cfg, seed):
    """Observe production branch calls, preserving the RNG and synchronous transition."""
    events = []
    initialize = pso._initialize_particle
    normalize = pso.normalize_position

    def init(*args, **kwargs):
        events.append("reset")
        return initialize(*args, **kwargs)

    def accept(*args, **kwargs):
        events.append("accepted")
        return normalize(*args, **kwargs)

    cols = np.arange(X.shape[1])
    with ExitStack() as stack:
        stack.enter_context(patch.object(pso, "_initialize_particle", init))
        stack.enter_context(patch.object(pso, "normalize_position", accept))
        result = pso.optimize_mnb(X, y, classes=classes, feature_indices=cols,
                                  n_features_in=len(cols), config=cfg, seed=seed, diagnostics=True)
    n = cfg.n_particles
    if events[:n] != ["reset"] * n or len(events) != result.fitness_evaluation_count:
        raise ValueError("Event trace lost particle alignment")
    return result, np.array(events[n:]).reshape(result.iterations, n)


def provenance(result, events):
    first = result.history[0]
    n = len(first.fitness_scores)
    dim = result.positions.shape[1]
    origin = np.full(n, "initial", dtype="<U8")
    best = dict(fresh=first.best_fitness, accepted=None)
    counts = dict(pbest_reset=0, pbest_accepted=0, gbest_reset=0, gbest_accepted=0,
                  pbest_ties=0)
    curve = []
    for previous, current, kinds in zip(result.history[:-1], result.history[1:], events, strict=True):
        if np.sum(kinds == "reset") != current.particle_reset_count:
            raise ValueError("Reset trace disagrees with production")
        score = np.array(current.fitness_scores)
        old = np.array(previous.personal_best_scores)
        improves = score > old
        origin[improves] = kinds[improves]
        counts["pbest_ties"] += int(np.sum(score == old))
        for kind, key in (("reset", "fresh"), ("accepted", "accepted")):
            mask = kinds == kind
            counts["pbest_" + kind] += int(np.sum(improves & mask))
            if mask.any():
                value = float(score[mask].max())
                best[key] = value if best[key] is None else max(best[key], value)
        if current.best_fitness > previous.best_fitness:
            counts["gbest_" + origin[current.best_particle_index]] += 1
        curve.append(dict(iteration=current.iteration, evaluations=current.fitness_evaluation_count,
                          best=current.best_fitness, resets=current.particle_reset_count,
                          pbest_reset=int(np.sum(improves & (kinds == "reset"))),
                          pbest_accepted=int(np.sum(improves & (kinds == "accepted")))))
    moves = events.size
    accepted = moves - result.particle_reset_count
    movement = sum(step["accepted_absolute_movement"] for step in result.diagnostics.steps)
    return dict(**counts, winner=str(origin[result.history[-1].best_particle_index]),
                best_fresh=best["fresh"], best_accepted=best["accepted"],
                accepted_beats_fresh=best["accepted"] is not None and best["accepted"] > best["fresh"],
                initial=first.best_fitness, final=result.best_fitness, gain=result.best_fitness-first.best_fitness,
                moves=moves, coordinates=moves*dim, resets=result.particle_reset_count,
                redraws=result.velocity_redraw_count, accepted=accepted, accepted_L1=movement,
                mean_accepted_coordinate_L1=movement/(dim*accepted) if accepted else None,
                evaluations=result.fitness_evaluation_count, iterations=result.iterations,
                stop=result.stop_reason, curve=curve)


def matched_random(data, result):
    """Observe the existing independent-random control at generation-size checkpoints."""
    first = result.history[0]
    n = len(first.fitness_scores)
    best = first.best_fitness
    curve = [best]
    extra = 0
    evaluate = diagnostics._search_fitness

    def record(*args, **kwargs):
        nonlocal best, extra
        fitness = evaluate(*args, **kwargs)
        best = max(best, fitness)
        extra += 1
        if extra % n == 0:
            curve.append(best)
        return fitness

    with patch.object(diagnostics, "_search_fitness", record):
        model = diagnostics.random_budget_control(data, result)
    if n + extra != result.fitness_evaluation_count:
        raise ValueError("Unequal fitness budget")
    return model, curve, extra


def vote_summary(predictions, labels, classes):
    votes = np.zeros((len(labels), len(classes)), dtype=int)
    for indices in predictions:
        votes[np.arange(len(labels)), indices] += 1
    return dict(accuracy=float(np.mean(classes[votes.argmax(axis=1)] == labels)),
                ties=int(((votes == votes.max(axis=1, keepdims=True)).sum(axis=1) > 1).sum()))


def run_case(panel, seed, cfg, deadline):
    import psutil
    start = perf_counter()
    members = []
    predictions = {name: [[] for _ in panel.labels[1:]] for name in METHODS}
    for group, matrices in enumerate(panel.matrices):
        if perf_counter() >= deadline:
            raise TimeoutError
        dimension = len(panel.classes) * (1 + matrices[0].shape[1])
        if psutil.virtual_memory().available < 512*2**20 + 12*8*cfg.n_particles*dimension:
            raise MemoryError("Available memory below diagnostic swarm guard")
        data = diagnostics.SearchData(matrices[0], panel.labels[0], matrices[1], panel.labels[1])
        cols = np.arange(matrices[0].shape[1])
        swarm_seed = group_seed(seed, group)
        result, events = observe_swarm(data.X_search, data.y_search, panel.classes, cfg, swarm_seed)
        record = provenance(result, events)
        initial = result.diagnostics.initial_positions
        pos = initial[result.history[0].best_particle_index]
        initial_model = SubspaceMNB.from_parameters(position_to_parameters(pos, panel.classes, cols, len(cols)))
        fitted = SubspaceMNB.from_statistics(class_statistics(data.X_fit, data.y_fit), cols, alpha=1.)
        random, random_curve, extra = matched_random(data, result)
        record.update(initial_sha=digest(initial), seed=swarm_seed, random_curve=random_curve,
                      random_extra=extra, subspace_sha=panel.metadata["features"][group])
        for name, model in zip(METHODS, (fitted, initial_model, random, result.model), strict=True):
            for role, X in enumerate(matrices[1:]):
                index = np.argmax(model.predict_log_scores(X), axis=1)
                predictions[name][role].append(index)
                record[f"{name}_{('search','validation')[role]}"] = float(np.mean(panel.classes[index] == panel.labels[role+1]))
        if record["pso_search"] != result.best_fitness or record["random_search"] != random_curve[-1]:
            raise ValueError("Selected parameter and history disagree")
        members.append(record)
        del result, initial, pos
    votes = {name: [vote_summary(pred, y, panel.classes) for pred,y in zip(parts,panel.labels[1:],strict=True)]
             for name,parts in predictions.items()}
    return dict(members=members, votes=votes, seconds=perf_counter()-start, peak_process_bytes=peak_rss_bytes())


def completed(path, identity):
    if not path.exists():
        return False
    saved = json.loads(path.read_text(encoding="utf-8"))
    if saved["identity"] != identity or len(saved["result"]["members"]) != 3:
        raise ValueError(f"Checkpoint mismatch: {path}")
    return True


def persist(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, allow_nan=False), encoding="utf-8")
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget-minutes", type=float, default=30)
    args = parser.parse_args()
    if not 0 < args.budget_minutes < float("inf"):
        parser.error("budget must be finite and positive")
    deadline = perf_counter() + args.budget_minutes*60
    packages = [sys.version.split()[0], np.__version__, scipy.__version__, sklearn.__version__]
    modules = sorted((ROOT/"src/afs_rgmnb").rglob("*.py"))
    signature = hashlib.sha256("".join(file_sha256(p) for p in [Path(__file__), *modules]).encode()).hexdigest()
    for stage in ("AB", "C"):
        for dataset, (_, M, _) in FILES.items():
            training = None
            a10 = float(-8*np.log1p(-.1)/(M*(M-1+128*127)))
            cases = ([(50, 5, v) for v in (1e-8, a10, 1e-5, 1e-4)] if stage=="AB"
                     else [(100, 5, 1e-5), (50, 10, 1e-5)])
            for partition in (101,102):
                panel = None
                for n, iters, bound in cases:
                    for seed in (42,43,44):
                        identity = dict(stage=stage, dataset=dataset, partition=partition, seed=seed,
                                        Np=n, Imax=iters, vmax=bound, m=128, signature=signature,
                                        packages=packages, outer_sha=FILES[dataset][2])
                        key = f"{stage}_{dataset}_{partition}_{seed}_{n}_{iters}_{bound:.12g}"
                        path = OUT / (key+".json")
                        if completed(path, identity):
                            continue
                        if perf_counter() >= deadline:
                            raise TimeoutError
                        if training is None:
                            training = load_training(dataset)
                        if panel is None:
                            panel = prepare(training, partition)
                        if panel.metadata["fallback"] and partition == 102:
                            continue
                        result = run_case(panel, seed, pso.PSOConfig(n,iters,1.4,1.4,bound), deadline)
                        persist(path, dict(identity=identity, partition=panel.metadata, result=result))
                        print(key, "complete", flush=True)
            del training, panel


if __name__ == "__main__":
    try:
        main()
    except TimeoutError:
        print("Wall-clock budget reached. Completed cases are reusable.")
