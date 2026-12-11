"""Representative days, design evaluation and NSGA-II sizing."""
import numpy as np
from sklearn.cluster import KMeans
from .dispatch import DispatchLP, Inputs


def day_features(inp: Inputs, u, nd=365):
    """Per-day features used to pick representative days."""
    def d(a):
        return np.asarray(a)[: nd * 24].reshape(nd, 24)
    cf, T, L, Q, orc = d(inp.pv_cf), d(inp.T_amb), d(inp.L_el), d(inp.Q_th), d(inp.orc_avail)
    return np.column_stack([cf.mean(1), cf.max(1), T.mean(1), T.max(1), L.mean(1), L.max(1), Q.mean(1), orc.mean(1),
                            d(u).min(1)])


def select_days(feat, k=30, seed=0):
    """K-means on standardised daily features; the day nearest each centroid represents its cluster."""
    z = (feat - feat.mean(0)) / (feat.std(0) + 1e-9)
    km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(z)
    days, weights = [], []
    for c in range(k):
        members = np.where(km.labels_ == c)[0]
        dist = ((z[members] - km.cluster_centers_[c]) ** 2).sum(1)
        days.append(members[dist.argmin()]); weights.append(len(members))
    return np.array(days), np.array(weights, float)


class Designer:
    """Evaluate (PV kWp, BESS kWh, TES kWh_th) designs on representative days or on the full year."""

    def __init__(self, inp, p, u, k=30):
        self.inp, self.p = inp, p
        self.days, self.w = select_days(day_features(inp, u), k)
        self.lp_rep = DispatchLP(inp, p, self.days)
        self._lp_full = None

    @property
    def lp_full(self):
        if self._lp_full is None:
            self._lp_full = DispatchLP(self.inp, self.p, np.arange(365))
        return self._lp_full

    def evaluate(self, kwp, bess, tes, with_orc=True, with_hp=True, full=False):
        lp = self.lp_full if full else self.lp_rep
        s = lp.solve(kwp, bess, tes, with_orc, with_hp, weights=None if full else self.w)
        return s.summary() if s is not None else None
