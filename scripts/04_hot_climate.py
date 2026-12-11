"""Phase 3b (OUR OWN EXTENSION): design-for-site analysis, ambient 20-50 degC, air-cooled.

For each design ambient we compare
  (i)  the paper's cycle knobs (PR 9.47, 195 degC, eps 0.863, ITD 15 K) re-sized on the full gas
  (ii) a re-optimised design with the SAME heat-exchanger budget (UA) as (i) at 35 degC
This answers: how much power does a hot site cost, and how much can design re-tuning recover?
(It is a design-point study: annual yield needs the off-design model of Phase 2.)

Run:  python scripts/04_hot_climate.py      (takes a few minutes)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dataclasses import replace
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from orc.system import SystemInputs, solve_system
from orc.optimize import optimize_single

ROOT = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(ROOT, "results"); os.makedirs(RES, exist_ok=True)

base = SystemInputs(ITD=15.0, eps_reg=0.863, pressure_ratio=18.85 / 1.99, T_max=195.0)
UA_BUDGET = solve_system(replace(base, T_amb=35.0))["UA_total"]
print(f"UA budget (paper-like design at 35 degC) = {UA_BUDGET:.1f} kW/K")

CSV = os.path.join(RES, "hot_climate_design_for_site.csv")
REUSE = "--reuse" in sys.argv and os.path.exists(CSV)     # re-plot without re-optimising
rows = []
for Ta in ([] if REUSE else range(20, 51, 5)):
    b = replace(base, T_amb=float(Ta))
    r0 = solve_system(b)
    si, r1 = optimize_single(b, "power", UA_max=UA_BUDGET, popsize=12, maxiter=40)
    row = dict(T_amb=Ta, W_fixed=r0["W_net"] if r0["feasible"] else np.nan,
               UA_fixed=r0.get("UA_total", np.nan), eta_fixed=100 * r0.get("eta_cycle", np.nan))
    if r1["feasible"]:
        row.update(W_opt=r1["W_net"], UA_opt=r1["UA_total"], eta_opt=100 * r1["eta_cycle"], PR=si.pressure_ratio,
                   T_max=si.T_max, ITD=si.ITD, eps=si.eps_reg, dT_air=si.dT_air, W_fan_opt=r1["W_fan"])
    rows.append(row)
    print(f"T_amb {Ta}: fixed design {row['W_fixed']:.1f} kW | re-optimised {row.get('W_opt', float('nan')):.1f} kW "
          f"(PR {row.get('PR', float('nan')):.1f}, ITD {row.get('ITD', float('nan')):.1f}, eps {row.get('eps', float('nan')):.2f})")
df = pd.read_csv(CSV) if REUSE else pd.DataFrame(rows)
df.to_csv(CSV, index=False)

ok = df.dropna(subset=["W_fixed"])
i20 = df[df.T_amb == 20].iloc[0]
iH = ok.iloc[-1]                                  # hottest ambient where the paper's knobs still work
i50 = df[df.T_amb == 50].iloc[0]
print("\n=== SUMMARY ===")
print(f"fixed design : {i20.W_fixed:.0f} kW at 20 C -> {iH.W_fixed:.0f} kW at {iH.T_amb:.0f} C  "
      f"({100*(iH.W_fixed/i20.W_fixed-1):.0f} %), {(i20.W_fixed-iH.W_fixed)/(iH.T_amb-20):.2f} kW per K")
if len(ok) < len(df):
    hot = df[df.W_fixed.isna()].T_amb.min()
    why = solve_system(replace(base, T_amb=float(hot)))["why"]
    print(f"fixed design INFEASIBLE from {hot:.0f} C upward: {why}  -> pressure ratio must be reduced at hot sites")
print(f"re-optimised : {i20.W_opt:.0f} kW at 20 C -> {i50.W_opt:.0f} kW at 50 C  ({100*(i50.W_opt/i20.W_opt-1):.0f} %)")
print(f"design re-tuning recovers {iH.W_opt - iH.W_fixed:.1f} kW ({100*(iH.W_opt/iH.W_fixed-1):.1f} %) at {iH.T_amb:.0f} C for the same UA")

fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
axs[0].plot(df.T_amb, df.W_fixed, "o-", label="paper knobs, re-sized on full gas")
axs[0].plot(df.T_amb, df.W_opt, "s-", label=f"re-optimised, UA ≤ {UA_BUDGET:.0f} kW/K")
axs[0].set_xlabel("Design ambient temperature (°C)"); axs[0].set_ylabel("Net power after fan (kW)")
axs[0].legend(); axs[0].grid(alpha=0.3)
axs[1].plot(df.T_amb, df.ITD, "o-", label="ITD (K)")
axs[1].plot(df.T_amb, df.PR, "s-", label="pressure ratio (-)")
axs[1].plot(df.T_amb, df.dT_air, "^-", label="air temperature rise (K)")
axs[1].set_xlabel("Design ambient temperature (°C)"); axs[1].set_ylabel("Optimal design variable")
axs[1].legend(); axs[1].grid(alpha=0.3)
fig.suptitle("R1336mzz(Z) ORC on 4.62 kg/s, 335 °C flue gas, air-cooled condenser")
fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_hot_climate.png"), dpi=170)
print("\nSaved: results/hot_climate_design_for_site.csv, fig_hot_climate.png")
