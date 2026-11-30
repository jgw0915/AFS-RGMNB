"""Read frozen inputs and fitted checkpoints. Verify q ratios, finalists and votes.

Uses production dataset readers only. No fitter, swarm, predictor or splitter is called.
"""
from decimal import Decimal, localcontext
import json
from pathlib import Path

import numpy as np

from afs_rgmnb.experiments.datasets import load_dataset


def weight_panel(X, y, classes, columns, saved, epsilon):
    # Endpoints and spaced physical columns, plus both saved-weight extremes.
    panel = np.unique(np.r_[np.linspace(0, len(columns)-1, 7, dtype=int),
                            np.argmin(saved), np.argmax(saved)])
    totals, counts, sizes = [], [], []
    for c in classes:
        part = X[y == c]
        sizes.append(part.shape[0])
        totals.append(int(part.sum()))
        counts.append(np.asarray(part[:, columns[panel]].sum(axis=0)).ravel().astype(int))
    scores = []
    with localcontext() as ctx:
        ctx.prec = 60
        for events in zip(*counts):
            probs = [Decimal(int(t)+1)/(total+len(columns)) for t, total in zip(events, totals)]
            score = Decimal(0)
            for i, p in enumerate(probs):
                q = sum(v*n for k,(v,n) in enumerate(zip(probs,sizes)) if k != i)/(len(y)-sizes[i])
                score += p*(p/q).ln() + (1-p)*((1-p)/(1-q)).ln()
            scores.append(float(score))
    # Eliminate the unknown full-d score sum by conditioning on this panel.
    mass = saved[panel] - epsilon/len(columns)
    return len(panel), np.abs(mass/mass.sum() - np.array(scores)/sum(scores)).max()


def votes(X, classes, parameters, cols):
    predictions = []
    for subset, prior, rows in zip(parameters["features"], parameters["priors"],
                                   parameters["conditionals"], strict=True):
        counts = X[:, cols[subset]].toarray()
        scores = np.log(prior) + counts @ np.log(rows).T
        predictions.append(scores.argmax(axis=1))
    ballots = np.stack([(np.array(predictions) == i).sum(axis=0) for i in range(len(classes))], axis=1)
    ties = (ballots == ballots.max(axis=1)[:, None]).sum(axis=1) > 1
    return classes[ballots.argmax(axis=1)], classes[np.asarray(predictions)], int(ties.sum())


if __name__ == "__main__":
    root = Path(".")
    for dataset, config_name, dirs in [
        ("20News", "20news", ["20news-controls"]),
        ("LSU", "ncbi_lsu_family", ["lsu-fold0", "lsu-fold1to4"]),
    ]:
        cfg = json.loads((root / f"configs/experiments/{config_name}_20261130_v1.json").read_text("utf-8-sig"))
        assert cfg["adaptive"]["alpha"] == 1
        data = load_dataset(cfg, cfg["source_path"], root=root)
        total_ties = records = total_features = 0
        largest_error = 0.
        folds = []
        test_visits = np.zeros(len(data.y), dtype=int)
        for name in dirs:
            for path in sorted((root / "outputs/2026-11-30" / name).glob("fold_*")):
                metrics = json.loads((path / "metrics.json").read_text(encoding="utf-8"))
                folds.append(metrics["fold"])
                with np.load(path / "fold.npz") as fold, np.load(path / "ensemble.npz") as params:
                    cls, cols = params["classes"], fold["fit_columns"]
                    fit, search, test = (fold[k] for k in ("fit","search","test"))
                    assert len(set(np.concatenate((fit,search,test)))) == len(fit)+len(search)+len(test) == len(data.y)
                    test_visits[test] += 1
                    for parameter in ("priors", "conditionals"):
                        probabilities = params[parameter]
                        assert np.all((probabilities > 0) & (probabilities < 1))
                        np.testing.assert_allclose(probabilities.sum(axis=-1), 1., rtol=0, atol=1e-14)
                    np.testing.assert_array_equal(np.unique(data.X[fit].indices), cols)
                    n, error = weight_panel(data.X[fit], data.y[fit], cls, cols, fold["initial_weights"],
                                            cfg["adaptive"]["epsilon"])
                    total_features += n
                    largest_error = max(largest_error, error)
                    _, members, _ = votes(data.X[search], cls, params, cols)
                    for predictions, s in zip(members, metrics["pso"], strict=True):
                        assert np.mean(predictions == data.y[search]) == s["best_search_accuracy"]
                    predicted, _, ties = votes(data.X[test], cls, params, cols)
                    np.testing.assert_array_equal(predicted, fold["predictions"])
                    assert ties == metrics["test_metrics"]["afs_rgmnb"]["voting_ties"]
                    total_ties += ties
                    records += len(test)
        assert sorted(folds) == list(range(5))
        np.testing.assert_array_equal(test_visits, np.ones_like(test_visits))
        print(dataset, "records", records, "ties", total_ties, "panel entries", total_features,
              "max absolute panel weight-share error", largest_error)
