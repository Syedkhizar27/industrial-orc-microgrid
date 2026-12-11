"""Phase 3a (OUR OWN EXTENSION): size the ORC on the FULL flue-gas flow and study the
regenerator / stack-temperature trade-off.

The paper's pilot takes only a bypassed slice of the furnace flue gas (50 kWe). Here the
working-fluid flow is the largest the heat source supports (evaporator pinch >= 10 K and
flue-gas exit >= stack limit), air-cooled condenser at T_amb, cost proxy = total UA.

Run:  python scripts/03_heat_source_matched.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dataclasses import replace
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from orc.system import SystemInputs, solve_system
from orc.flue_gas import FlueGas
from orc.optimize import optimize_single

ROOT = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(ROOT, "results"); os.makedirs(RES, exist_ok=True)
T_AMB = 35.0
base = SystemInputs(T_amb=T_AMB, ITD=15.0, eps_reg=0.863, pressure_ratio=18.85 / 1.99, T_max=195.0)

rows = []
def add(tag, si, r):
    if not r["feasible"]:
        print(tag, "INFEASIBLE:", r["why"]); return
    rows.append(dict(case=tag, PR=si.pressure_ratio, T_max=si.T_max, ITD=si.ITD, eps_reg=si.eps_reg,
                     dT_air=si.dT_air, m_wf=r["m_wf"], W_cycle_kW=r["W_net_cycle"], W_fan_kW=r["W_fan"],
                     W_net_kW=r["W_net"], eta_cycle_pct=100 * r["eta_cycle"], Q_evap_kW=r["Q_evap"],
                     Tg_out_C=r["Tg_out"], UA_total=r["UA_total"], UA_evap=r["UA_evap"],
                     UA_reg=r["UA_reg"], UA_cond=r["UA_cond"], exergy_eff_pct=r["exergy_eff_pct"],
                     VFR=r["VFR"]))

# 1. same cycle: pilot slice vs full flue gas ---------------------------------------
add("A  pilot slice (m = 1.6025 kg/s)", base, solve_system(replace(base, m_fixed=1.6025)))
add("B  same cycle, full flue gas", base, solve_system(base))
# 2. optimised designs --------------------------------------------------------------
ref = solve_system(base)
si, r = optimize_single(base, "power", UA_max=ref["UA_total"])
add("C  re-optimised, same UA as B", si, r)
si, r = optimize_single(base, "power")
add("D  max power, no UA limit", si, r)
si, r = optimize_single(base, "power", UA_max=0.6 * ref["UA_total"])
add("E  re-optimised, 60 % of B's UA", si, r)

df = pd.DataFrame(rows)
df.loc[0, "Tg_out_C"] = np.nan          # case A uses only a slice of the gas: stack temperature not meaningful
df.to_csv(os.path.join(RES, "heat_source_matched_cases.csv"), index=False)
pd.set_option("display.width", 250, "display.max_columns", 30, "display.float_format", "{:.2f}".format)
print(f"\n=== CASES at ambient {T_AMB:.0f} degC, air-cooled (power after fan; UA in kW/K = cost proxy) ===")
print(df[["case", "PR", "T_max", "ITD", "eps_reg", "m_wf", "W_net_kW", "W_fan_kW",
          "eta_cycle_pct", "Tg_out_C", "UA_total"]].to_string(index=False))

# 3. regenerator effectiveness x stack-temperature limit -------------------------------
print("\n=== REGENERATOR vs STACK LIMIT (design B knobs) ===")
fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
sweep = []
for Tmin in (90, 120, 150):
    g = FlueGas(T_out_min=Tmin)
    eps_v = np.linspace(0, 0.9, 19)
    W, UA = [], []
    for e in eps_v:
        r = solve_system(replace(base, eps_reg=e, gas=g))
        W.append(r["W_net"] if r["feasible"] else np.nan); UA.append(r["UA_total"] if r["feasible"] else np.nan)
        sweep.append(dict(T_stack_min=Tmin, eps_reg=e, W_net=W[-1], UA_total=UA[-1]))
    axs[0].plot(eps_v, W, "o-", ms=3, label=f"stack limit {Tmin} °C")
    axs[1].plot(UA, W, "o-", ms=3, label=f"stack limit {Tmin} °C")
    print(f"stack limit {Tmin} C: no regenerator {W[0]:.1f} kW -> eps 0.85 {W[int(round(0.85/0.05))]:.1f} kW")
axs[0].set_xlabel("Regenerator effectiveness (-)"); axs[0].set_ylabel("Net power after fan (kW)")
axs[1].set_xlabel("Total UA (kW/K)"); axs[1].set_ylabel("Net power after fan (kW)")
for a in axs: a.grid(alpha=0.3); a.legend()
fig.suptitle(f"Full flue-gas ORC, R1336mzz(Z), ambient {T_AMB:.0f} °C (air-cooled)")
fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_regenerator_vs_stack_limit.png"), dpi=170)
pd.DataFrame(sweep).to_csv(os.path.join(RES, "regenerator_stack_sweep.csv"), index=False)

# 4. composition sensitivity (water content of the flue gas) ----------------------------
print("\n=== FLUE-GAS WATER CONTENT (assumed 7.5 mol %; real LNG gas has more) ===")
for x in (0.075, 0.12, 0.17):
    g = FlueGas(x_h2o=x)
    r = solve_system(replace(base, gas=g))
    print(f"H2O {x*100:4.1f} %: m_wf {r['m_wf']:.2f} kg/s, net {r['W_net']:.1f} kW, heat to stack limit {g.heat_available(120):.0f} kW")
print("\nSaved: results/heat_source_matched_cases.csv, regenerator_stack_sweep.csv, fig_regenerator_vs_stack_limit.png")
