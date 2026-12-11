"""Microgrid step 2: hourly dispatch, baseline comparison, 48-h energy-balance check.

Run:  python scripts/11_dispatch_baseline.py        (needs results/microgrid/orc_surrogate.npz from script 10)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from microgrid.params import Params
from microgrid.setup import build_inputs, surrogate
from microgrid.dispatch import *

RES = os.path.join(os.path.dirname(__file__), "..", "results", "microgrid"); os.makedirs(RES, exist_ok=True)
p = Params()
inp, w, u, g = build_inputs(p)
pd.DataFrame({"ghi": w.ghi.values, "poa": w.poa.values, "t_amb": inp.T_amb, "pv_cf": inp.pv_cf, "L_el_kW": inp.L_el,
              "Q_th_kW": inp.Q_th, "orc_avail_kW": inp.orc_avail, "flue_flow_frac": g["f"], "flue_T": g["Tg"]},
             index=w.index).to_csv(os.path.join(RES, "hourly_inputs.csv"))
lp = DispatchLP(inp, p, np.arange(365))

cases = {
    "S0 baseline: grid + gas boiler": dict(kwp=0, bess_kwh=0, tes_kwh=0, with_orc=False, with_hp=False),
    "S1 + heat pump, smart dispatch": dict(kwp=0, bess_kwh=0, tes_kwh=0, with_orc=False, with_hp=True),
    "S2 + waste-heat ORC": dict(kwp=0, bess_kwh=0, tes_kwh=0, with_orc=True, with_hp=True),
    "S3 + PV 1000 kWp, BESS 1000 kWh, TES 2000 kWh_th": dict(kwp=1000, bess_kwh=1000, tes_kwh=2000, with_orc=True, with_hp=True),
}
rows, sols = [], {}
for name, a in cases.items():
    s = lp.solve(**a); sols[name] = s
    m = s.summary(); m["case"] = name; m["balance_residual"] = s.balance_residuals()
    rows.append(m)
df = pd.DataFrame(rows).set_index("case")
df.to_csv(os.path.join(RES, "scenario_ladder.csv"))
cols = ["opex", "capex", "total", "co2_t", "grid_dependency", "orc_kwh", "pv_kwh", "lcoe_usd_mwh", "peak_import_kw", "balance_residual"]
print(df[cols].round(3).to_string())
b = df.iloc[0]
for n, r in df.iloc[1:].iterrows():
    print(f"{n}: cost {100*(r.total/b.total-1):+.1f} %, CO2 {100*(r.co2_t/b.co2_t-1):+.1f} %")

# ---- 48-h sample (hottest day and the next) -----------------------------------------------------------------
s = sols[list(cases)[-1]]
run = inp.orc_avail.reshape(365, 24).min(1) > 0          # days (and next day) on which the furnace and ORC run all day
Tmax_d = np.where(run & np.roll(run, -1), inp.T_amb.reshape(365, 24).max(1), -1)
d0 = min(int(np.argmax(Tmax_d)), 363)
x = s.x[d0:d0 + 2].reshape(48, NV)
cop = cop_hp(inp.T_amb.reshape(365, 24)[d0:d0 + 2].ravel(), p)
hp_el = x[:, HP] / cop
L = inp.L_el.reshape(365, 24)[d0:d0 + 2].ravel(); Q = inp.Q_th.reshape(365, 24)[d0:d0 + 2].ravel()
res_el = x[:, PV] + x[:, ORC] + x[:, IMP] + x[:, BDIS] - x[:, EXP] - x[:, BCH] - hp_el - L
res_th = x[:, HP] + x[:, BOIL] + x[:, TDIS] - x[:, TCH] - x[:, DUMP] - Q
# stored-energy balances, recomputed independently of the LP matrices
sb, st = x[:, SB].reshape(2, 24), x[:, ST].reshape(2, 24)
bch, bdis, tch, tdis = (x[:, k].reshape(2, 24) for k in (BCH, BDIS, TCH, TDIS))
res_b = sb - np.roll(sb, 1, axis=1) - p.bess_eta_c * bch + bdis / p.bess_eta_d          # cyclic inside each day
res_t = st - (1 - p.tes_loss_h) * np.roll(st, 1, axis=1) - p.tes_eta * tch + tdis / p.tes_eta
print(f"\n48-h check from day {d0} (T_max {inp.T_amb.reshape(365,24)[d0].max():.1f} C): "
      f"max |residual| electrical {np.abs(res_el).max():.2e} kW, thermal {np.abs(res_th).max():.2e} kW, "
      f"BESS {np.abs(res_b).max():.2e} kWh, TES {np.abs(res_t).max():.2e} kWh")
pd.Series({"day_index": d0, "res_electrical_kW": np.abs(res_el).max(), "res_thermal_kW": np.abs(res_th).max(),
           "res_bess_kWh": np.abs(res_b).max(), "res_tes_kWh": np.abs(res_t).max()}).to_csv(os.path.join(RES, "energy_balance_48h.csv"))

C = dict(pv="#E69F00", orc="#009E73", grid="#7F7F7F", bess="#CC79A7", hp="#0072B2", boil="#D55E00", tes="#56B4E9", load="#000000")
fig, ax = plt.subplots(4, 1, figsize=(11, 10), sharex=True)
t = np.arange(48)
ax[0].stackplot(t, x[:, PV], x[:, ORC], x[:, BDIS], x[:, IMP], colors=[C["pv"], C["orc"], C["bess"], C["grid"]],
                labels=["PV", "ORC", "BESS discharge", "Grid import"])
ax[0].plot(t, L + hp_el + x[:, BCH] + x[:, EXP], "k-", lw=1.2, label="Consumption (load + HP + BESS charge + export)")
ax[0].set_ylabel("Electrical bus (kW)"); ax[0].legend(ncol=3, fontsize=8, loc="upper left")
ax[1].stackplot(t, x[:, HP], x[:, BOIL], x[:, TDIS], colors=[C["hp"], C["boil"], C["tes"]],
                labels=["Heat pump", "Gas boiler", "TES discharge"])
ax[1].plot(t, Q + x[:, TCH] + x[:, DUMP], "k-", lw=1.2, label="Heat demand + TES charge")
ax[1].set_ylabel("Thermal bus (kW$_{th}$)"); ax[1].legend(ncol=2, fontsize=8, loc="upper left")
ax[2].plot(t, sb.ravel(), color=C["bess"], label="BESS energy (kWh)"); ax[2].plot(t, st.ravel(), color=C["tes"], label="TES energy (kWh$_{th}$)")
ax[2].set_ylabel("Stored energy"); ax[2].legend(fontsize=8)
ax[3].plot(t, inp.T_amb.reshape(365, 24)[d0:d0 + 2].ravel(), color="#D55E00"); ax[3].set_ylabel("Ambient (°C)")
a2 = ax[3].twinx(); a2.step(t, p.price_el(inp.hour.reshape(365, 24)[d0:d0 + 2].ravel()) * 1000, color="k", where="mid", alpha=.6)
a2.set_ylabel("Tariff (USD/MWh)"); ax[3].set_xlabel("Hour of the 48-h window")
for a in ax: a.grid(alpha=.25)
fig.suptitle("Optimal dispatch over two hot summer days (PV 1000 kWp, BESS 1000 kWh, TES 2000 kWh$_{th}$)")
fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_dispatch_hot_48h.png"), dpi=150)

# ---- ORC availability vs ambient ----------------------------------------------------------------------------
sg = surrogate()
Ta = np.linspace(10, 50, 41)
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
for f_, Tg_, ls in ((1.0, 335, "-"), (0.75, 335, "--"), (0.5, 300, ":")):
    ax[0].plot(Ta, sg.power(Ta, np.full_like(Ta, f_), np.full_like(Ta, Tg_)), ls, label=f"gas {f_:.0%} flow, {Tg_} °C")
ax[0].set_xlabel("Ambient temperature (°C)"); ax[0].set_ylabel("Net ORC output (kW)"); ax[0].legend(); ax[0].grid(alpha=.3)
ax[1].plot(Ta, sg.heat_rejected(Ta, np.ones_like(Ta), np.full_like(Ta, 335.0)), color="#D55E00")
ax[1].set_xlabel("Ambient temperature (°C)"); ax[1].set_ylabel("Condenser heat rejection (kW$_{th}$)"); ax[1].grid(alpha=.3)
a2 = ax[1].twinx(); a2.plot(Ta, sg.T_cond(Ta, np.ones_like(Ta), np.full_like(Ta, 335.0)), "k--"); a2.set_ylabel("Condensing T (°C)")
fig.suptitle("Fixed-hardware R1336mzz(Z) ORC surrogate (condenser UA frozen at the 35 °C design)")
fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_orc_surrogate.png"), dpi=150)
mon = pd.DataFrame({"orc_kWh": inp.orc_avail, "m": w.index.month}).groupby("m").orc_kWh.sum()
print("\nORC annual energy (kWh):", round(inp.orc_avail.sum()), " monthly:", mon.round(0).astype(int).tolist())
