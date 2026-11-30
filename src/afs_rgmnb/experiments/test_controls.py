"""Frozen holdout controls for the revised experiment."""
from itertools import combinations

import numpy as np

from ..methods.ensemble import VotingEnsemble
from ..methods.mnb import SubspaceMNB, class_statistics
from ..methods.random_generation import position_to_parameters
from .diagnostics import SearchData, classification, random_budget_control


def _metrics(y, prediction, classes):
    result = classification(y, prediction, classes)
    matrix = np.asarray(result["confusion"])
    result["macro_f1"] = float(np.mean(2 * matrix.diagonal() / (matrix.sum(0) + matrix.sum(1))))
    result["balanced_accuracy"] = float(np.mean(result["recall"]))
    return result


def _vote_metrics(ensemble, X, y, prediction=None):
    if prediction is None:
        prediction = ensemble.predict(X)
    result = _metrics(y, prediction, ensemble.classes)
    members = [model.predict(X) for model in ensemble.members]
    votes = np.zeros((len(y), len(ensemble.classes)), dtype=int)
    class_index = {label: i for i, label in enumerate(ensemble.classes)}
    for member in members:
        indices = np.fromiter(map(class_index.__getitem__, member), dtype=np.intp, count=len(y))
        votes[np.arange(len(y)), indices] += 1
    result["voting_ties"] = int(np.count_nonzero((votes == votes.max(axis=1, keepdims=True)).sum(1) > 1))
    result["pair_disagreement"] = [float(np.mean(a != b)) for a, b in combinations(members, 2)]
    return result


def evaluate_controls(mapped, labels, split, alpha, ensemble, swarms, predicted, *, random_control):
    data = SearchData(mapped.X_fit, labels[split.fit_indices], mapped.X_search, labels[split.search_indices])
    X, y = mapped.X_test, labels[split.test_indices]
    stats = class_statistics(data.X_fit, data.y_fit)
    classes = stats.classes
    full = SubspaceMNB.from_statistics(stats, np.arange(stats.n_features), alpha=alpha)
    fitted, initial = [], []
    for result in swarms.results:
        model = result.model
        indices = model.feature_indices_
        fitted.append(SubspaceMNB.from_statistics(stats, indices, alpha=alpha))
        first = result.history[0].best_particle_index
        initial.append(SubspaceMNB.from_parameters(position_to_parameters(
            result.diagnostics.initial_positions[first], classes, indices, stats.n_features)))
    metrics = {
        "majority": _metrics(y, np.full(len(y), classes[np.argmax(stats.class_counts)]), classes),
        "full_mnb": _metrics(y, full.predict(X), classes),
        "fitted_subspaces": _vote_metrics(VotingEnsemble(fitted), X, y),
        "initial_random": _vote_metrics(VotingEnsemble(initial), X, y),
        "afs_rgmnb": _vote_metrics(ensemble, X, y, prediction=predicted),
    }
    if random_control:
        random = VotingEnsemble(random_budget_control(data, result) for result in swarms.results)
        metrics["equal_budget_random"] = _vote_metrics(random, X, y)
    return metrics
