"""Phase 1: reproduce the design point of Park et al. (2025): Table 7, Table 8, Fig. 9.

Run from the project root:   python scripts/01_validate_design_point.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import CoolProp.CoolProp as CP

from orc import CycleInputs, solve_cycle, Fluid
from orc.flue_gas import exit_temperature, available_heat

ROOT = os.path.join(os.path.dirname(__file__), "..")
os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)

paper7 = pd.read_csv(os.path.join(ROOT, "data", "table7_park2025.csv"))
paper8 = pd.read_csv(os.path.join(ROOT, "data", "table8_fig9_park2025.csv")).set_index("quantity")

res = solve_cycle(CycleInputs())
assert res.feasible, res.warnings

# ---------------------------------------------------------------- state table
rows = []
for _, r in paper7.iterrows():
    st = res.states[int(r.point)]
    rows.append(dict(point=int(r.point), name=r["name"],
                     T_paper=r.T_C, T_model=st["T"], dT=st["T"] - r.T_C,
                     P_paper=r.P_bar, P_model=st["P"],
                     h_paper=r.h_kJkg, h_model=st["h"], dh=st["h"] - r.h_kJkg,
                     s_paper=r.s_kJkgK, s_model=st["s"]))
states = pd.DataFrame(rows)
states.to_csv(os.path.join(ROOT, "results", "table7_comparison.csv"), index=False)
pd.set_option("display.width", 200, "display.float_format", "{:.2f}".format)
print("\n=== TABLE 7 COMPARISON (paper vs this model) ===")
print(states[["point", "name", "T_paper", "T_model", "P_paper", "P_model",
              "h_paper", "h_model", "dh"]].to_string(index=False))
print(f"\nmax |dT| = {states.dT.abs().max():.2f} K   max |dh| = {states.dh.abs().max():.2f} kJ/kg")

# ------------------------------------------------------ Table 8 / Fig. 9 check
cmp = {
    "mass_flow": res.m_dot, "net_efficiency": res.eta_net * 100,
    "gross_efficiency": res.eta_gross * 100, "net_power": res.W_net,
    "gross_power": res.W_gross, "turbine_power": res.W_turb_shaft,
    "pump_power": res.W_pump_hyd, "evaporator_duty": res.Q_evap,
    "regenerator_duty": res.Q_reg, "condenser_duty": res.Q_cond,
}
out = []
for k, v in cmp.items():
    p = paper8.loc[k, "value"]
    out.append(dict(quantity=k, unit=paper8.loc[k, "unit"], paper=p, model=v,
                    error_pct=100 * (v - p) / p))
t8 = pd.DataFrame(out)
t8.to_csv(os.path.join(ROOT, "results", "table8_comparison.csv"), index=False)
print("\n=== TABLE 8 / FIG. 9 COMPARISON ===")
print(t8.to_string(index=False))

# --------------------------------------- regenerator effectiveness "audit"
S = {int(r.point): r for _, r in paper7.iterrows()}
fl = Fluid()
Th_in, Tc_in = S[9].T_C, S[3].T_C
dh_hot = S[9].h_kJkg - S[10].h_kJkg
eps_T = (S[9].T_C - S[10].T_C) / (Th_in - Tc_in)
q_cold_max = fl.h_TP(Th_in, S[4].P_bar) - S[3].h_kJkg
q_hot_max = S[9].h_kJkg - fl.h_TP(Tc_in, S[10].P_bar)
eps_h = dh_hot / min(q_cold_max, q_hot_max)
print("\n=== REGENERATOR EFFECTIVENESS AUDIT (from the paper's own Table 7) ===")
print("paper states eps = 94 %")
print(f"  temperature-based (hot side, textbook)  : {eps_T*100:5.1f} %")
print(f"  enthalpy-based q/q_max (real fluid)     : {eps_h*100:5.1f} %")
print("  -> neither definition gives 94 %; the model uses eps_T = 86.3 % to reproduce the design point.")

# -------------------------------------------------- pump inlet / saturation
Tsat1 = fl.Tsat_P(S[1].P_bar)
print(f"\nNOTE: pump inlet 45.0 degC at {S[1].P_bar} bar -> Tsat = {Tsat1:.1f} degC, "
      f"i.e. {Tsat1-45:.1f} K subcooled (paper text says 'saturated liquid' at condenser outlet).")

# ------------------------------------------------------------- heat source
# NOTE: the paper says only PART of the furnace flue gas is bypassed to the evaporator,
# so the pilot is a slice of the source, not a wasteful design. Table 1 gives the full flow.
print("\n=== HEAT SOURCE SCALE (Table 1: full furnace flue gas 4.62 kg/s, 335 degC) ===")
print(f"pilot evaporator duty {res.Q_evap:.0f} kW; heat available if the gas is cooled 335 -> 150 degC "
      f"~ {available_heat(150):.0f} kW")
print("-> the full flue-gas flow could feed an ORC roughly 2.5-3x larger than the pilot "
      "(the authors plan a 200 kWe second stage). See script 03.")

# --------------------------------------------------------------- T-s figure
cp_name = fl.cp_name
Ts = np.linspace(-20, fl.Tcrit - 0.01, 200)
sl = [CP.PropsSI("S", "T", t + 273.15, "Q", 0, cp_name) / 1e3 for t in Ts]
sv = [CP.PropsSI("S", "T", t + 273.15, "Q", 1, cp_name) / 1e3 for t in Ts]
fig, ax = plt.subplots(figsize=(6.5, 4.8))
ax.plot(sl, Ts, "k-", lw=1); ax.plot(sv, Ts, "k-", lw=1)
order = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 1]
ax.plot([res.states[i]["s"] for i in order], [res.states[i]["T"] for i in order],
        "o-", color="tab:blue", label="this model")
ax.plot([S[i].s_kJkgK for i in order], [S[i].T_C for i in order],
        "x--", color="tab:red", label="paper Table 7")
for i in range(1, 13):
    ax.annotate(str(i), (res.states[i]["s"], res.states[i]["T"]), fontsize=7,
                xytext=(3, 3), textcoords="offset points")
ax.set_xlabel("Entropy (kJ/kg-K)"); ax.set_ylabel("Temperature (°C)")
ax.set_xlim(0.95, 2.1); ax.set_ylim(0, 215); ax.legend(); ax.grid(alpha=0.3)
ax.set_title("R1336mzz(Z) regenerative ORC, design point")
fig.tight_layout()
fig.savefig(os.path.join(ROOT, "results", "fig_Ts_design_point.png"), dpi=200)
print("\nSaved: results/table7_comparison.csv, table8_comparison.csv, fig_Ts_design_point.png")
