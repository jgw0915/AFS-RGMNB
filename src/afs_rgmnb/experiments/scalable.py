"""One-swarm retention and verified boundary checkpoints for Chapter 3."""
from dataclasses import asdict
import hashlib
import json
import os
from tempfile import NamedTemporaryFile
from time import perf_counter

import numpy as np

from .diagnostics import SearchData, random_budget_control
from ..methods.adaptive_search import search_subspaces
from ..methods.ensemble import VotingEnsemble
from ..methods.mnb import SubspaceMNB
from ..methods.pso import optimize_mnb
from ..methods.random_generation import parameters_to_position, position_to_parameters
from ..methods.random_subspace import sample_subspace, sample_subspace_race


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fingerprint(value):
    return hashlib.sha256(canonical(value)).hexdigest()


class Checkpoints:
    def __init__(self, directory, identity):
        self.directory = directory
        self.identity = fingerprint(identity)
        self.serialization_seconds = 0.

    def read(self, key):
        path = self.directory / f"{key}.json"
        if not path.exists():
            return None
        record = json.loads(path.read_bytes())
        body = record["body"]
        if (body["identity"] != self.identity or body["key"] != key
                or fingerprint(body) != record["sha256"]):
            raise ValueError(f"Checkpoint integrity or identity mismatch: {path}")
        return body["payload"]

    def write(self, key, payload):
        start = perf_counter()
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / f"{key}.json"
        body = dict(identity=self.identity, key=key, payload=payload)
        with NamedTemporaryFile(dir=self.directory, suffix=".tmp", delete=False) as stream:
            temp = stream.name
            try:
                stream.write(canonical(dict(body=body, sha256=fingerprint(body))))
                stream.flush()
                os.fsync(stream.fileno())
            except BaseException:
                stream.close()
                os.unlink(temp)
                raise
        os.replace(temp, path)
        self.serialization_seconds += perf_counter() - start


def seed_children(seed, count):
    return [int(s.generate_state(1)[0]) for s in np.random.SeedSequence(seed).spawn(count)]


def _model_position(model):
    return np.concatenate((model.class_prior_, model.feature_prob_.ravel())).tolist()


def compact_swarm(data, classes, features, pso, seed, *, controls, prepared=True):
    start = perf_counter()
    dim = data.X_fit.shape[1]
    result = optimize_mnb(data.X_search, data.y_search, classes=classes, feature_indices=features,
                          n_features_in=dim, config=pso, seed=seed, compact=True,
                          prepared_fitness=prepared, keep_initial_population=False)
    elapsed = perf_counter() - start
    trace = result.diagnostics
    initial = trace.initial_positions[0]
    # The control only needs the best of the shared initial draws and its score.
    # Adapt the legacy control with its original population size and seed.
    control_start = perf_counter()
    random = random_budget_control(data, result, compact_initial=True) if controls else None
    control_seconds = perf_counter() - control_start if controls else 0.
    return dict(model=_model_position(result.model), initial=initial.tolist() if controls else None,
                random=None if random is None else _model_position(random), seed=seed,
                stop=result.stop_reason, evaluations=result.fitness_evaluation_count,
                control_additional_evaluations=(result.fitness_evaluation_count-pso.n_particles
                                                if controls else 0),
                resets=result.particle_reset_count, redraws=result.velocity_redraw_count,
                iterations=result.iterations, initial_fitness=result.history[0].best_fitness,
                best_fitness=result.best_fitness,
                winner=trace.steps[-1]["winner"] if trace.steps else "initial",
                accepted_absolute_movement=sum(s["accepted_absolute_movement"] for s in trace.steps),
                history=[dict(asdict(step), **info) for step, info in
                         zip(result.history, [{}]+trace.steps, strict=True)],
                seconds=dict(trace.seconds, pso=elapsed, independent_random=control_seconds))


def fit_compact(data, adaptive, pso, search_seed, pso_seed, checkpoints, *,
                sampler="reference", prepared=True, controls=True, guard=lambda: None,
                seeds=None):
    """Checkpoint after each adaptive round and ordered, independent PSO member."""
    timing = {}

    def save_round(state):
        checkpoints.write("features", state)
        guard()

    selected = search_subspaces(
        data.X_fit, data.y_fit, data.X_search, data.y_search, config=adaptive,
        rng=np.random.default_rng(search_seed), compact=True,
        sampler={"reference":sample_subspace, "race":sample_subspace_race}[sampler],
        resume=checkpoints.read("features"), on_round=save_round, timings=timing)
    ensemble_models, initial_models, random_models, summaries = [], [], [], []
    seeds = seed_children(pso_seed, adaptive.n_groups) if seeds is None else seeds
    for group, (features, seed) in enumerate(zip(selected.selected_subspaces, seeds, strict=True)):
        key = f"swarm_{group:04d}"
        swarm = checkpoints.read(key)
        if swarm is None:
            guard()
            swarm = compact_swarm(data, selected.classes, features, pso, seed,
                                  controls=controls, prepared=prepared)
            checkpoints.write(key, swarm)
        if swarm["seed"] != seed:
            raise ValueError("Checkpoint swarm seed mismatch")
        for field, models in (("model", ensemble_models), ("initial", initial_models),
                              ("random", random_models)):
            position = swarm.pop(field)
            if position is not None:
                models.append(SubspaceMNB.from_parameters(position_to_parameters(
                    position, selected.classes, features, data.X_fit.shape[1])))
        summaries.append(swarm)
    start = perf_counter()
    ensemble = VotingEnsemble(ensemble_models)
    timing["ensemble_construction"] = perf_counter() - start
    return ensemble, selected, initial_models, random_models, summaries, timing
