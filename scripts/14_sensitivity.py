"""Microgrid step 5: one-at-a-time sensitivity with re-optimised sizing, and ORC break-even capex.

For every parameter change the cost-minimising (PV, BESS, TES) is re-found (Powell, started from two designs, 30 representative days),
once with the ORC and once without. Output: optimal cost, PV size, and the ORC's value (cost without - cost with).
Run:  python scripts/14_sensitivity.py       (~10 min)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dataclasses import replace
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import minimize
from microgrid.params import Params
from microgrid.setup import build_inputs
from microgrid.dispatch import DispatchLP
from microgrid.sizing import Designer

RES = os.path.join(os.path.dirname(__file__), "..", "results", "microgrid")
p0 = Params()
inp, w, u, g = build_inputs(p0)
D = Designer(inp, p0, u, k=30)
XU = np.array([6000.0, 5000.0, 8000.0])
STARTS = [np.array([2000.0, 50.0, 100.0]), np.array([3000.0, 3500.0, 800.0])]


def optimum(p, with_orc):
    lp = DispatchLP(inp, p, D.days)

    def f(x):
        x = np.clip(x, 0, XU)
        s = lp.solve(*x, with_orc=with_orc, with_hp=True, weights=D.w)
        return s.summary()["total"] if s else 1e12
    best = None
    for x0 in STARTS:
        r = minimize(f, x0, method="Powell", bounds=list(zip(np.zeros(3), XU)), options=dict(xtol=1e-2, ftol=1e-6, maxfev=250))
        if best is None or r.fun < best.fun:
            best = r
    return best.fun, np.clip(best.x, 0, XU)


cases = [("base", {})]
for name, key, lo, hi in (("Electricity tariff", "tariff_scale", .7, 1.3), ("Export price", "buyback_scale", 0.0, 2.0),
                          ("Gas price", "gas_scale", .7, 1.4), ("PV capex", "pv_capex", 385, 715),
                          ("BESS capex", "bess_capex", 175, 325), ("ORC capex", "orc_capex", 2450, 4550),
                          ("Discount rate", "rate", .06, .10)):
    cases += [(f"{name} low", {key: lo}), (f"{name} high", {key: hi})]
rows = []
for name, ch in cases:
    p = replace(p0, **ch)
    cw, xw = optimum(p, True); cn, xn = optimum(p, False)
    rows.append(dict(case=name, cost_with_orc=cw, cost_without_orc=cn, orc_value=cn - cw, kwp=xw[0], bess_kwh=xw[1], tes_kwh=xw[2]))
    print(f"{name:28s} cost {cw/1e3:7.1f}k  ORC value {(cn-cw)/1e3:6.1f}k  PV {xw[0]:6.0f} BESS {xw[1]:6.0f} TES {xw[2]:5.0f}", flush=True)
S = pd.DataFrame(rows); S.to_csv(os.path.join(RES, "sensitivity_oat.csv"), index=False)

# ORC break-even capex
be = []
for c in (1500, 2500, 3500, 4500, 5500, 6500):
    p = replace(p0, orc_capex=c)
    cw, _ = optimum(p, True); cn, _ = optimum(p, False)
    be.append(dict(orc_capex=c, orc_value=cn - cw)); print("ORC capex", c, "value", round(cn - cw), flush=True)
B = pd.DataFrame(be); B.to_csv(os.path.join(RES, "orc_breakeven.csv"), index=False)
cross = np.interp(0.0, B.orc_value.values[::-1], B.orc_capex.values[::-1]) if B.orc_value.min() < 0 else np.nan
print("ORC break-even capex (USD/kW):", cross)

# tornado on the optimal total cost and on the ORC value
base = S.iloc[0]
names = [n for n in dict.fromkeys(c.rsplit(" ", 1)[0] for c in S.case[1:])]
fig, ax = plt.subplots(1, 2, figsize=(12, 4.4))
for a, col, ttl in ((ax[0], "cost_with_orc", "Optimal total cost (kUSD/yr)"), (ax[1], "orc_value", "ORC value (kUSD/yr)")):
    for i, n in enumerate(names):
        lo = S[S.case == f"{n} low"][col].iloc[0]; hi = S[S.case == f"{n} high"][col].iloc[0]
        a.barh(i, (hi - lo) / 1e3, left=lo / 1e3, color="#0072B2", alpha=.8)
    a.axvline(base[col] / 1e3, color="k", lw=1); a.set_yticks(range(len(names))); a.set_yticklabels(names)
    a.set_xlabel(ttl); a.grid(alpha=.3, axis="x")
fig.suptitle("One-at-a-time sensitivity (sizing re-optimised for each case)"); fig.tight_layout()
fig.savefig(os.path.join(RES, "fig_sensitivity.png"), dpi=150)
