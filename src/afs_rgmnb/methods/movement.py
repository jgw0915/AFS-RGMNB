"""Sufficient statistics for partial-particle velocity experiments."""
import numpy as np


def movement(raw, repaired, displacement, accepted, n, bounds):
    """Velocity summaries include rejected trials. Displacement excludes resets."""
    def block(sl):
        u, v = raw[:, sl], repaired[:, sl]
        a, d = u[accepted], displacement[accepted, sl]
        norm = lambda x: np.linalg.norm(x, axis=1)
        def cosine(x, y):
            den = norm(x)*norm(y)
            keep = np.isfinite(den) & (den > 0)
            values = np.sum(x[keep]*y[keep], axis=1)/den[keep]
            return [float(values.sum()), int(len(values)), int(len(x)-len(values))]
        return dict(coords=int(u.size), low=int((u < bounds[0]).sum()),
                    high=int((u > bounds[1]).sum()), nan=int(np.isnan(u).sum()),
                    intended_l2=float(norm(u).sum()), repaired_l2=float(norm(v).sum()),
                    repair_cos=cosine(u, v), actual_cos=cosine(a, d),
                    l1=float(np.abs(d).sum()), l2=float(norm(d).sum()))
    mid = (raw.shape[1]+n)//2
    return {k:block(s) for k,s in (("all",slice(None)), ("prior",slice(n)),
                                   ("first",slice(n,mid)), ("second",slice(mid,None)))}
