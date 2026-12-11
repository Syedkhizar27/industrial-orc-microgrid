"""Hourly optimal dispatch of the multi-energy microgrid as a linear programme (HiGHS).

The problem is solved as independent 24-h blocks with cyclic storage (SOC_end = SOC_start), which
makes the full year an exactly separable LP: 365 blocks, or ~30 representative days with weights.
Everything is convex (no on/off decisions), so it is an LP and not a MILP.

Variables per hour (kW or kWh):
 0 pv used | 1 orc | 2 grid import | 3 grid export | 4 bess charge | 5 bess discharge | 6 bess SOC (end of hour)
 7 heat pump thermal output | 8 boiler thermal | 9 tes charge | 10 tes discharge | 11 tes SOC | 12 heat dump
"""
from dataclasses import dataclass
import numpy as np
import scipy.sparse as sp
from scipy.optimize import linprog

NV = 13
PV, ORC, IMP, EXP, BCH, BDIS, SB, HP, BOIL, TCH, TDIS, ST, DUMP = range(NV)


def cop_hp(T_amb, p):
    """Air-source heat-pump COP: fraction of Carnot between ambient and supply temperature."""
    Ts = p.hp_t_sup + 273.15
    cop = p.hp_carnot_frac * Ts / (p.hp_t_sup - np.asarray(T_amb, float))
    return np.clip(cop, 1.5, p.hp_cop_max)


@dataclass
class Inputs:
    """Hourly arrays of length 8760 (or any multiple of 24)."""
    pv_cf: np.ndarray       # kW per kWp
    orc_avail: np.ndarray   # kW available from the ORC surrogate
    L_el: np.ndarray
    Q_th: np.ndarray
    T_amb: np.ndarray
    hour: np.ndarray        # hour of day 0..23


class DispatchLP:
    def __init__(self, inp: Inputs, p, days):
        self.p, self.days = p, np.asarray(days, int)
        D = len(self.days)
        sel = (self.days[:, None] * 24 + np.arange(24)[None, :])
        self.sel = sel
        self.D = D
        self.pv_cf = inp.pv_cf[sel]; self.orc_av = inp.orc_avail[sel]
        self.L = inp.L_el[sel]; self.Q = inp.Q_th[sel]; self.T = inp.T_amb[sel]
        self.hour = inp.hour[sel]
        self.cop = cop_hp(self.T, p)
        self._build_matrices()

    def _vid(self, d, t, k):
        return (d * 24 + t) * NV + k

    def _build_matrices(self):
        p, D = self.p, self.D
        d, t = np.meshgrid(np.arange(D), np.arange(24), indexing="ij")
        d, t = d.ravel(), t.ravel()
        tp = (t - 1) % 24                                          # previous hour, cyclic within the day
        r0 = (d * 24 + t) * 4
        rows, cols, vals = [], [], []

        def add(r, c, v):
            rows.append(np.broadcast_to(r, d.shape).copy()); cols.append(c)
            vals.append(np.broadcast_to(np.asarray(v, float), d.shape).copy())
        V = lambda tt, k: self._vid(d, tt, k)
        copf = self.cop.ravel()
        # E1 electrical balance
        for k, v in ((PV, 1), (ORC, 1), (IMP, 1), (BDIS, 1), (EXP, -1), (BCH, -1)):
            add(r0, V(t, k), v)
        add(r0, V(t, HP), -1.0 / copf)
        # E2 thermal balance
        for k, v in ((HP, 1), (BOIL, 1), (TDIS, 1), (TCH, -1), (DUMP, -1)):
            add(r0 + 1, V(t, k), v)
        # E3 battery
        add(r0 + 2, V(t, SB), 1); add(r0 + 2, V(tp, SB), -1)
        add(r0 + 2, V(t, BCH), -p.bess_eta_c); add(r0 + 2, V(t, BDIS), 1.0 / p.bess_eta_d)
        # E4 tank
        add(r0 + 3, V(t, ST), 1); add(r0 + 3, V(tp, ST), -(1 - p.tes_loss_h))
        add(r0 + 3, V(t, TCH), -p.tes_eta); add(r0 + 3, V(t, TDIS), 1.0 / p.tes_eta)
        n = D * 24 * NV
        self.A_eq = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                                  shape=(D * 24 * 4, n))
        self.b_eq = np.stack([self.L, self.Q, np.zeros_like(self.L), np.zeros_like(self.L)], axis=-1).ravel()
        # ramp rows (within the day, t = 1..23): ORC up-ramp, HP up and down
        dd, tt = np.meshgrid(np.arange(D), np.arange(1, 24), indexing="ij")
        dd, tt = dd.ravel(), tt.ravel()
        m = len(dd)
        ri = np.arange(m)
        R, C, Vv = [], [], []
        for blk, (k, sign) in enumerate(((ORC, 1), (HP, 1), (HP, -1))):
            R += [ri + blk * m, ri + blk * m]
            C += [self._vid(dd, tt, k), self._vid(dd, tt - 1, k)]
            Vv += [np.full(m, float(sign)), np.full(m, -float(sign))]
        self.A_ub = sp.csr_matrix((np.concatenate(Vv), (np.concatenate(R), np.concatenate(C))), shape=(3 * m, n))
        self.b_ub = np.concatenate([np.full(m, p.orc_ramp * p.orc_rated), np.full(m, p.hp_ramp * p.hp_cap_th),
                                    np.full(m, p.hp_ramp * p.hp_cap_th)])

    def solve(self, kwp, bess_kwh, tes_kwh, with_orc=True, with_hp=True, fixed=None, weights=None, carbon_price=0.0):
        """fixed: dict {var_index: array (D,24)} pins variables (used for forecast-error execution)."""
        p, D = self.p, self.D
        w = np.ones(D) if weights is None else np.asarray(weights, float)
        lb = np.zeros((D, 24, NV)); ub = np.full((D, 24, NV), np.inf)
        ub[..., PV] = kwp * self.pv_cf
        ub[..., ORC] = self.orc_av if with_orc else 0.0
        ub[..., IMP] = p.grid_import_cap; ub[..., EXP] = p.grid_export_cap
        pb = p.bess_c_rate * bess_kwh
        ub[..., BCH] = pb; ub[..., BDIS] = pb
        lb[..., SB] = p.bess_soc_min * bess_kwh; ub[..., SB] = p.bess_soc_max * bess_kwh
        ub[..., HP] = p.hp_cap_th if with_hp else 0.0
        ub[..., BOIL] = p.boiler_cap_th
        pt = tes_kwh / p.tes_hours
        ub[..., TCH] = pt; ub[..., TDIS] = pt
        ub[..., ST] = tes_kwh
        if fixed:
            for k, arr in fixed.items():
                lb[..., k] = arr; ub[..., k] = arr
        price = p.price_el(self.hour)
        c = np.zeros((D, 24, NV))
        cc = carbon_price / 1000.0
        c[..., IMP] = price + cc * p.ef_grid
        c[..., EXP] = -p.sell_price
        c[..., BOIL] = p.gas_price / p.boiler_eff + cc * p.ef_gas / p.boiler_eff
        c[..., BDIS] = p.bess_deg_usd_kwh
        c *= w[:, None, None]
        res = linprog(c.ravel(), A_ub=self.A_ub, b_ub=self.b_ub, A_eq=self.A_eq, b_eq=self.b_eq,
                      bounds=np.stack([lb.ravel(), ub.ravel()], axis=1), method="highs")
        if res.status != 0:
            return None
        x = res.x.reshape(D, 24, NV)
        return Solution(x, w, self, res.fun, dict(kwp=kwp, bess=bess_kwh, tes=tes_kwh, with_orc=with_orc,
                                                  with_hp=with_hp))


class Solution:
    def __init__(self, x, w, lp, obj, sizes):
        self.x, self.w, self.lp, self.obj, self.sizes = x, w, lp, obj, sizes

    def annual(self, k):
        return float((self.x[..., k].sum(axis=1) * self.w).sum())

    def summary(self, extra_capex=True):
        p, x, w, lp = self.lp.p, self.x, self.w, self.lp
        price = p.price_el(lp.hour)
        imp = self.annual(IMP); exp = self.annual(EXP)
        boil = self.annual(BOIL)
        import_cost = float(((x[..., IMP] * price).sum(axis=1) * w).sum())
        export_rev = exp * p.sell_price
        gas_cost = boil / p.boiler_eff * p.gas_price
        deg = self.annual(BDIS) * p.bess_deg_usd_kwh
        opex = import_cost - export_rev + gas_cost + deg
        s = self.sizes
        capex = p.annual_capex(s["kwp"], s["bess"], s["tes"], s["with_orc"], s["with_hp"])
        co2 = (imp * p.ef_grid + boil / p.boiler_eff * p.ef_gas) / 1000.0           # t / year, no export credit
        dem_el = float((lp.L.sum(axis=1) * w).sum()); dem_th = float((lp.Q.sum(axis=1) * w).sum())
        peak_import = float(x[..., IMP].max())
        return dict(opex=opex, capex=capex, total=opex + capex, co2_t=co2, import_kwh=imp, export_kwh=exp,
                    pv_kwh=self.annual(PV), orc_kwh=self.annual(ORC), hp_th_kwh=self.annual(HP),
                    boiler_th_kwh=boil, bess_dis_kwh=self.annual(BDIS), tes_dis_kwh=self.annual(TDIS),
                    demand_el_kwh=dem_el, demand_th_kwh=dem_th,
                    lcoe_usd_mwh=(opex + capex) / ((dem_el + dem_th) / 1000.0),
                    grid_dependency=imp / dem_el if dem_el else np.nan,
                    peak_import_kw=peak_import, import_cost=import_cost, gas_cost=gas_cost)

    def balance_residuals(self):
        """Max absolute residual of the electrical, thermal and storage balances (kW or kWh); should be ~1e-6."""
        r = self.lp.A_eq @ self.x.ravel() - self.lp.b_eq
        return float(np.abs(r).max())
