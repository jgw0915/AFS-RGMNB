"""Two searchable rows and an immutable Dsearch background per swarm."""
from dataclasses import dataclass
from hashlib import sha256

import numpy as np

from .mnb import (MNBParameters, _alpha, _counts, _validated_parameters,
                  class_log_scores, class_statistics)
from .random_generation import _layout, _open_uniform, normalize_position


@dataclass(frozen=True)
class PartialLayout:
    classes: np.ndarray
    features: np.ndarray
    width: int
    pair: np.ndarray
    fixed: np.ndarray
    theta: np.ndarray

    @classmethod
    def estimate(cls, X_selected, truth, classes, features, width, seed, alpha):
        """Columns of X_selected must already be in the ordered subset."""
        classes, features, width = _layout(classes, features, width)
        if len(classes) <= 2:
            raise ValueError("partial_random requires more than two classes")
        alpha = _alpha(alpha)
        rng = np.random.default_rng(np.random.SeedSequence([seed, 271]))
        pair = np.sort(rng.choice(len(classes), 2, replace=False))
        fixed = np.setdiff1d(np.arange(len(classes)), pair)
        stats = class_statistics(X_selected, truth, class_order=classes)
        if stats.n_features != len(features):
            raise ValueError("Dsearch must be restricted to the ordered subspace")
        counts = stats.feature_counts[fixed].toarray()
        theta = (counts + alpha) / (counts.sum(axis=1, keepdims=True) + len(features)*alpha)
        if not (np.all((theta > 0) & (theta < 1))
                and np.allclose(theta.sum(axis=1), 1., atol=1e-12, rtol=0)):
            raise ValueError("Invalid fixed conditional probabilities")
        for array in (classes, features, pair, fixed, theta):
            array.flags.writeable = False
        return cls(classes, features, width, pair, fixed, theta)

    @property
    def dimension(self):
        return len(self.classes) + 2*len(self.features)

    def metadata(self):
        return dict(pair=self.pair.tolist(), selected_classes=self.classes[self.pair].tolist(),
                    fixed_conditional_source="Dsearch", class_selection="uniform_without_replacement",
                    fixed_sha256=sha256(self.theta.astype("<f8", copy=False)).hexdigest())

    def normalize(self, z):
        value = normalize_position(z, len(self.classes), len(self.features), rows=2)
        if np.any(value >= 1):
            raise ValueError("Normalization rounded a coordinate outside the open interval")
        return value

    def draw(self, rng):
        return self.normalize(_open_uniform(rng, self.dimension))

    def blocks(self, position):
        z = np.asarray(position)
        if z.shape != (self.dimension,) or not np.isrealobj(z):
            raise ValueError("Invalid reduced position")
        n = len(self.classes)
        return z[:n], z[n:].reshape(2, -1)

    def decode(self, position):
        prior, rows = self.blocks(position)
        theta = np.empty((len(self.classes), len(self.features)))
        theta[self.fixed], theta[self.pair] = self.theta, rows
        return _validated_parameters(MNBParameters(
            self.classes, self.features, prior, theta, self.width))

    def encode(self, params):
        p = _validated_parameters(params)
        if (not np.array_equal(p.classes, self.classes) or p.n_features_in != self.width
                or not np.array_equal(p.feature_indices, self.features)
                or not np.array_equal(p.feature_prob[self.fixed], self.theta)):
            raise ValueError("Model does not belong to this partial swarm")
        return np.r_[p.class_prior, p.feature_prob[self.pair].ravel()]


class PartialScorer:
    """One canonical CSR matrix. Cache only the fixed conditional contribution."""

    def __init__(self, layout, X_selected, prepared):
        self.layout = layout
        self.X = _counts(X_selected, n_features=len(layout.features))
        self.cache = self.X @ np.log(layout.theta).T if prepared else None
        if self.cache is not None:
            self.cache.flags.writeable = False

    def scores(self, position):
        layout = self.layout
        if self.cache is None:
            p = layout.decode(position)
            width = self.X.shape[1]
            return class_log_scores(self.X, MNBParameters(
                p.classes, np.arange(width), p.class_prior, p.feature_prob, width))
        prior, rows = layout.blocks(position)
        scores = np.empty((self.X.shape[0], len(prior)))
        scores[:, layout.fixed] = self.cache
        scores[:, layout.pair] = self.X @ np.log(rows).T
        scores += np.log(prior)
        if not np.all(np.isfinite(scores)):
            raise ValueError("Invalid log scores")
        return scores

    def predict(self, position):
        return self.layout.classes[self.scores(position).argmax(axis=1)]
