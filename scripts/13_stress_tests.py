"""Microgrid step 4: stress tests on the Pareto designs.

A. Hot-climate penalty: ambient shifted by +0, +2, +4 K (summer peaks up to ~51 degC). Cooling load rises, PV derates,
   the dry-cooled ORC loses output; compare designs with and without storage.
B1. Price / resource uncertainty: 60 Monte-Carlo scenarios (tariff, buy-back, gas price, PV resource, flue-gas availability).
B2. Forecast error: day-ahead plan on noisy PV / load / flue-gas forecasts; storage and heat-pump schedule is then
    frozen, the grid and boiler absorb the deviations. Cost gap vs perfect foresight.
Run:  python scripts/13_stress_tests.py        (needs results/microgrid/pareto_with_orc.csv)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dataclasses import replace
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from microgrid.params import Params
from microgrid.setup import build_inputs
from microgrid.dispatch import *
from microgrid.sizing import Designer, select_days, day_features

RES = os.path.join(os.path.dirname(__file__), "..", "results", "microgrid")
p = Params()
pf = pd.read_csv(os.path.join(RES, "pareto_with_orc.csv"))


def knee(df):
    z = (df[["total", "co2_t"]] - df[["total", "co2_t"]].min()) / (df[["total", "co2_t"]].max() - df[["total", "co2_t"]].min())
    return int(np.sqrt((z ** 2).sum(axis=1)).values.argmin())


K = pf.iloc[knee(pf)]
KNEE = (K.kwp, K.bess_kwh, K.tes_kwh)
print(f"Knee design: PV {K.kwp:.0f} kWp, BESS {K.bess_kwh:.0f} kWh, TES {K.tes_kwh:.0f} kWh_th")

# ============================== A. hot climate ==============================================================
designs = {"knee (PV+BESS+TES)": dict(kwp=K.kwp, bess_kwh=K.bess_kwh, tes_kwh=K.tes_kwh),
           "knee PV only": dict(kwp=K.kwp, bess_kwh=0, tes_kwh=0),
           "no PV, no storage": dict(kwp=0, bess_kwh=0, tes_kwh=0)}
rowsA = []
for dT in (0.0, 2.0, 4.0):
    inp, w, u, g = build_inputs(p, dT_shift=dT)
    inp_flat, *_ = build_inputs(p, dT_shift=dT, orc_flat_T=35.0)           # ORC evaluated as if the climate were 35 degC
    lp = DispatchLP(inp, p, np.arange(365))
    hot = inp.T_amb > 40
    run = g["f"] >= 0.3
    for name, a in designs.items():
        s = lp.solve(**a, with_orc=True, with_hp=True); m = s.summary()
        peak_hrs = np.isin(inp.hour, p.peak_hours)
        imp_peak = float((s.x[..., IMP].reshape(-1) * peak_hrs).sum())
        rowsA.append(dict(dT=dT, T_max=inp.T_amb.max(), hours_above_40=int(hot.sum()), design=name, total=m["total"], opex=m["opex"],
                          co2_t=m["co2_t"], orc_kwh=m["orc_kwh"], orc_kwh_if_35C_rating=float(inp_flat.orc_avail.sum()),
                          orc_mean_kw_hot_running=float(inp.orc_avail[hot & run].mean()) if (hot & run).any() else np.nan,
                          mean_L_el=float(inp.L_el.mean()), import_kwh=m["import_kwh"], import_peak_kwh=imp_peak,
                          peak_import_kw=m["peak_import_kw"], pv_kwh=m["pv_kwh"]))
A = pd.DataFrame(rowsA)
A.to_csv(os.path.join(RES, "stress_hot_climate.csv"), index=False)
print(A[["dT", "T_max", "hours_above_40", "design", "total", "co2_t", "orc_kwh", "orc_kwh_if_35C_rating", "orc_mean_kw_hot_running", "import_peak_kwh"]].round(1).to_string(index=False))

# ============================== B1. Monte-Carlo prices ======================================================
inp0, w0, u0, g0 = build_inputs(p)
D0 = Designer(inp0, p, u0, k=30)
rng = np.random.default_rng(7)
idx = np.unique(np.round(np.linspace(0, len(pf) - 1, 7)).astype(int))
cand = {f"P{j}": (pf.kwp[j], pf.bess_kwh[j], pf.tes_kwh[j]) for j in idx}
cand["S0 baseline"] = (0, 0, 0)
N = 60
rowsB = []
for n in range(N):
    sc = dict(tariff_scale=rng.uniform(0.7, 1.3), buyback_scale=rng.uniform(0.0, 2.0), gas_scale=rng.uniform(0.7, 1.4))
    pv_s, orc_s = rng.normal(1.0, 0.05), rng.normal(1.0, 0.08)
    ps = replace(p, **sc)
    inp_s = replace(inp0, pv_cf=inp0.pv_cf * pv_s, orc_avail=inp0.orc_avail * orc_s)
    lp = DispatchLP(inp_s, ps, D0.days)
    for name, (kwp, b, t) in cand.items():
        base = name == "S0 baseline"
        s = lp.solve(kwp, b, t, with_orc=not base, with_hp=not base, weights=D0.w)
        m = s.summary()
        rowsB.append(dict(scenario=n, design=name, total=m["total"], co2_t=m["co2_t"], **sc, pv_scale=pv_s, orc_scale=orc_s))
B = pd.DataFrame(rowsB)
piv = B.pivot(index="scenario", columns="design", values="total")
regret = piv.drop(columns="S0 baseline").sub(piv.drop(columns="S0 baseline").min(axis=1), axis=0)
sumB = pd.DataFrame({"mean_cost": piv.mean(), "p5": piv.quantile(.05), "p95": piv.quantile(.95), "std": piv.std()})
sumB["mean_regret"] = regret.mean(); sumB["max_regret"] = regret.max()
sumB["P(beats baseline)"] = (piv.drop(columns="S0 baseline").lt(piv["S0 baseline"], axis=0)).mean()
sumB["co2_t"] = pd.Series({n: B[B.design == n].co2_t.mean() for n in piv.columns})
sumB.to_csv(os.path.join(RES, "stress_price_montecarlo.csv"))
B.to_csv(os.path.join(RES, "stress_price_montecarlo_raw.csv"), index=False)
print("\nMonte-Carlo (N=60) design robustness:\n", sumB.round(2).to_string())

# ============================== B2. forecast error ==========================================================
lp_act = DispatchLP(inp0, p, np.arange(365))
perfect = lp_act.solve(*KNEE).summary()
rowsC = []
for sig in (0.0, 0.1, 0.2, 0.3):
    for seed in range(3):
        r = np.random.default_rng(100 * seed + int(sig * 100))
        dayerr = np.repeat(r.normal(0, sig, 365), 24)
        pv_f = inp0.pv_cf * np.clip(1 + dayerr + r.normal(0, sig / 2, 8760), 0, 1.6) if sig > 0 else inp0.pv_cf
        L_f = inp0.L_el * (1 + r.normal(0, sig / 4, 8760)) if sig > 0 else inp0.L_el
        orc_f = inp0.orc_avail * np.clip(1 + np.repeat(r.normal(0, sig / 2, 365), 24), 0, 1.5) if sig > 0 else inp0.orc_avail
        inp_f = replace(inp0, pv_cf=pv_f, L_el=L_f, orc_avail=orc_f)
        plan = DispatchLP(inp_f, p, np.arange(365)).solve(*KNEE)
        fixed = {k: plan.x[..., k] for k in (HP, BCH, BDIS, TCH, TDIS)}
        act = lp_act.solve(*KNEE, fixed=fixed)
        if act is None:
            print("infeasible execution at sigma", sig, seed); continue
        m = act.summary()
        rowsC.append(dict(sigma=sig, seed=seed, total=m["total"], opex=m["opex"], co2_t=m["co2_t"],
                          gap_pct=100 * (m["total"] / perfect["total"] - 1), opex_gap_pct=100 * (m["opex"] / perfect["opex"] - 1)))
C = pd.DataFrame(rowsC)
C.to_csv(os.path.join(RES, "stress_forecast_error.csv"), index=False)
print("\nForecast-error gap vs perfect foresight (knee design):\n", C.groupby("sigma")[["gap_pct", "opex_gap_pct"]].agg(["mean", "max"]).round(2).to_string())

# ============================== figures =====================================================================
fig, ax = plt.subplots(1, 3, figsize=(14, 4.2))
for name, c in zip(designs, ("#009E73", "#E69F00", "#7F7F7F")):
    d = A[A.design == name]
    ax[0].plot(d.dT, d.total / 1e3, "o-", color=c, label=name)
ax[0].set_xlabel("Ambient shift (K)"); ax[0].set_ylabel("Total annualised cost (kUSD/yr)"); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
d = A[A.design == list(designs)[0]]
ax[1].plot(d.dT, d.orc_kwh / 1e3, "o-", color="#009E73", label="ORC output (climate-aware)")
ax[1].plot(d.dT, d.orc_kwh_if_35C_rating / 1e3, "s--", color="k", label="if rated at 35 °C all year")
ax[1].set_xlabel("Ambient shift (K)"); ax[1].set_ylabel("ORC energy (MWh/yr)"); ax[1].legend(fontsize=8); ax[1].grid(alpha=.3)
for name, c in zip(designs, ("#009E73", "#E69F00", "#7F7F7F")):
    d = A[A.design == name]
    ax[2].plot(d.dT, d.import_peak_kwh / 1e3, "o-", color=c, label=name)
ax[2].set_xlabel("Ambient shift (K)"); ax[2].set_ylabel("Grid import in peak hours (MWh/yr)"); ax[2].grid(alpha=.3)
fig.suptitle("Stress test A: hot-climate penalty"); fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_stress_hot.png"), dpi=150)

fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
order = [c for c in piv.columns if c != "S0 baseline"] + ["S0 baseline"]
ax[0].boxplot([piv[c] / 1e3 for c in order], tick_labels=[c.replace(" baseline", "\nbase") for c in order], showfliers=False)
ax[0].set_ylabel("Total annualised cost (kUSD/yr)"); ax[0].set_title("Cost spread over 60 scenarios (P0 = min-CO$_2$ end)"); ax[0].grid(alpha=.3)
Cg = C.groupby("sigma").gap_pct.agg(["mean", "max"])
ax[1].bar(np.arange(len(Cg)) - .17, Cg["mean"], .34, label="mean of 3 seeds", color="#0072B2")
ax[1].bar(np.arange(len(Cg)) + .17, Cg["max"], .34, label="worst seed", color="#D55E00")
ax[1].set_xticks(np.arange(len(Cg))); ax[1].set_xticklabels([f"{s:.0%}" for s in Cg.index])
ax[1].set_xlabel("Day-ahead PV forecast error (σ, daily)"); ax[1].set_ylabel("Cost above perfect foresight (%)"); ax[1].legend(fontsize=8)
ax[1].grid(alpha=.3); ax[1].set_title("Forecast-error cost, knee design")
fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_stress_uncertainty.png"), dpi=150)
