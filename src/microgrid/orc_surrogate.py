"""ORC look-up table (built by scripts/10_build_orc_surrogate.py) as a fast interpolator."""
import os
import numpy as np
from scipy.interpolate import RegularGridInterpolator

_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "results", "microgrid", "orc_surrogate.npz")
F_MIN = 0.30                       # below this gas-flow fraction the ORC is off (min stable load)


class OrcSurrogate:
    def __init__(self, path=_PATH):
        d = np.load(path)
        self.T_amb, self.f_gas, self.T_gas = d["T_amb"], d["f_gas"], d["T_gas"]
        ax = (self.T_amb, self.f_gas, self.T_gas)
        kw = dict(bounds_error=False, fill_value=None, method="linear")   # linear extrapolation outside the grid
        self._W = RegularGridInterpolator(ax, d["W_net"], **kw)
        self._Q = RegularGridInterpolator(ax, d["Q_rej"], **kw)
        self._Tc = RegularGridInterpolator(ax, d["T_cond"], **kw)
        self.W_design = float(d["W_design"])

    def _pts(self, T_amb, f, Tg):
        T = np.clip(np.asarray(T_amb, float), self.T_amb[0], self.T_amb[-1] + 5)   # allows +5 K beyond the grid
        return np.stack([T, np.clip(f, self.f_gas[0], 1.0), np.clip(Tg, self.T_gas[0], self.T_gas[-1])], axis=-1)

    def power(self, T_amb, f, Tg):
        """Net ORC output in kW (after pump and condenser fan); 0 when the furnace is below min flow."""
        w = np.clip(self._W(self._pts(T_amb, f, Tg)), 0, None)
        return np.where(np.asarray(f) >= F_MIN, w, 0.0)

    def heat_rejected(self, T_amb, f, Tg):
        q = np.clip(self._Q(self._pts(T_amb, f, Tg)), 0, None)
        return np.where(np.asarray(f) >= F_MIN, q, 0.0)

    def T_cond(self, T_amb, f, Tg):
        return self._Tc(self._pts(T_amb, f, Tg))
