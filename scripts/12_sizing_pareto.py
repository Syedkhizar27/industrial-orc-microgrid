"""Microgrid step 3: multi-objective sizing (NSGA-II): annualised cost vs annual CO2.

Design variables: PV kWp [0, 6000], BESS kWh [0, 5000], TES kWh_th [0, 8000].
Each candidate is evaluated by a cost-minimising dispatch on 30 representative days (error <0.6 % vs full year),
the final Pareto sets are re-evaluated on all 365 days. Run twice: with and without the ORC.
Run:  python scripts/12_sizing_pareto.py            (~10 min)
"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pymoo.core.problem import ElementwiseProblem
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.optimize import minimize
from pymoo.termination import get_termination
from microgrid.params import Params
from microgrid.setup import build_inputs
from microgrid.sizing import Designer

RES = os.path.join(os.path.dirname(__file__), "..", "results", "microgrid")
p = Params()
inp, w, u, g = build_inputs(p)
D = Designer(inp, p, u, k=30)
XL, XU = np.array([0, 0, 0.0]), np.array([6000, 5000, 8000.0])


class Sizing(ElementwiseProblem):
    def __init__(self, with_orc):
        super().__init__(n_var=3, n_obj=2, xl=XL, xu=XU)
        self.with_orc = with_orc

    def _evaluate(self, x, out, *a, **k):
        m = D.evaluate(*x, with_orc=self.with_orc)
        out["F"] = [m["total"], m["co2_t"]] if m else [1e12, 1e12]


def run(with_orc, seed=1):
    t = time.time()
    algo = NSGA2(pop_size=60, eliminate_duplicates=True)
    res = minimize(Sizing(with_orc), algo, get_termination("n_gen", 50), seed=seed, verbose=False)
    print(f"{'with' if with_orc else 'without'} ORC: {len(res.X)} Pareto points, {time.time()-t:.0f} s", flush=True)
    rows = []
    for x in res.X:                                           # full-year validation
        m = D.evaluate(*x, with_orc=with_orc, full=True)
        rows.append(dict(kwp=x[0], bess_kwh=x[1], tes_kwh=x[2], with_orc=with_orc, **m))
    return pd.DataFrame(rows).sort_values("co2_t").reset_index(drop=True)


if __name__ == "__main__":
    pf_orc, pf_no = run(True), run(False)
    base = D.evaluate(0, 0, 0, with_orc=False, with_hp=False, full=True)
    s2 = D.evaluate(0, 0, 0, with_orc=True, with_hp=True, full=True)
    pf_orc.to_csv(os.path.join(RES, "pareto_with_orc.csv"), index=False)
    pf_no.to_csv(os.path.join(RES, "pareto_without_orc.csv"), index=False)
    pd.Series(base).to_csv(os.path.join(RES, "baseline_S0.csv"))

    def knee(df):                                             # closest to the ideal point in normalised space
        z = (df[["total", "co2_t"]] - df[["total", "co2_t"]].min()) / (df[["total", "co2_t"]].max() - df[["total", "co2_t"]].min())
        return int(np.sqrt((z ** 2).sum(axis=1)).values.argmin())
    for name, df in (("with ORC", pf_orc), ("without ORC", pf_no)):
        k = knee(df)
        print(f"{name}: min-cost {df.total.min():,.0f} USD/yr, min-CO2 {df.co2_t.min():,.0f} t/yr, knee row {k}: "
              f"PV {df.kwp[k]:.0f} kWp, BESS {df.bess_kwh[k]:.0f} kWh, TES {df.tes_kwh[k]:.0f} kWh_th, "
              f"cost {df.total[k]:,.0f}, CO2 {df.co2_t[k]:,.0f}")
    print(f"S0 baseline: {base['total']:,.0f} USD/yr, {base['co2_t']:,.0f} t/yr")

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
    ax[0].plot(pf_no.co2_t, pf_no.total / 1e3, "s-", color="#0072B2", ms=4, label="PV + BESS + TES + HP (no ORC)")
    ax[0].plot(pf_orc.co2_t, pf_orc.total / 1e3, "o-", color="#009E73", ms=4, label="same + waste-heat ORC")
    ax[0].plot(base["co2_t"], base["total"] / 1e3, "k^", ms=9, label="S0 baseline (grid + boiler)")
    ax[0].plot(s2["co2_t"], s2["total"] / 1e3, "D", color="#E69F00", ms=7, label="S2 ORC + HP, no PV/storage")
    ax[0].set_xlabel("Annual CO$_2$ (t/yr)"); ax[0].set_ylabel("Total annualised cost (kUSD/yr)")
    ax[0].legend(fontsize=8); ax[0].grid(alpha=.3); ax[0].set_title("Pareto fronts (365-day validated)")
    for df, ls in ((pf_orc, "-"),):
        ax[1].plot(df.co2_t, df.kwp, ls, color="#E69F00", label="PV (kWp)")
        ax[1].plot(df.co2_t, df.bess_kwh, ls, color="#CC79A7", label="BESS (kWh)")
        ax[1].plot(df.co2_t, df.tes_kwh, ls, color="#56B4E9", label="TES (kWh$_{th}$)")
    ax[1].set_xlabel("Annual CO$_2$ (t/yr)"); ax[1].set_ylabel("Installed size"); ax[1].legend(fontsize=8)
    ax[1].grid(alpha=.3); ax[1].set_title("Design variables along the front (with ORC)")
    fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_pareto.png"), dpi=150)
