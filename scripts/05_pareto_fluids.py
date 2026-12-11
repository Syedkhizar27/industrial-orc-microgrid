"""Phase 4 (OUR OWN EXTENSION): power-vs-UA Pareto fronts (NSGA-II) for the low-GWP fluids
on the full flue-gas flow, air-cooled condenser at a design ambient of 40 degC.

Decision variables: pressure ratio, turbine-inlet temperature, ITD, regenerator effectiveness,
air temperature rise.  Objectives: maximise net power after fan, minimise total UA.

Run:  python scripts/05_pareto_fluids.py     (a few minutes)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from orc.system import SystemInputs
from orc.optimize import pareto_nsga2, T_MAX_CAP

ROOT = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(ROOT, "results"); os.makedirs(RES, exist_ok=True)
T_AMB = 40.0
# optional: --cap=150 forces the same turbine-inlet cap on every fluid (removes the unverified per-fluid caps)
CAP = None
for a in sys.argv[1:]:
    if a.startswith("--cap="):
        CAP = float(a.split("=")[1])
if CAP is not None:
    for k in T_MAX_CAP:
        T_MAX_CAP[k] = CAP
SUF = f"_cap{int(CAP)}" if CAP is not None else ""
UA_REF = 130.0      # kW/K, reference budget for the comparison
# GWP / safety group as listed in Tables 3-4 of Park et al. (2025)
META = {"R1336mzz(Z)": ("2", "A1"), "R1233zd(E)": ("4.7-7", "A1"), "R1224yd(Z)": ("0.88", "A1"),
        "R1234ze(Z)": ("4", "A2L"), "R245fa": ("1030", "B1 (baseline)")}

allrows, summary = [], []
fig, ax = plt.subplots(figsize=(7.2, 5))
for fl in META:
    base = SystemInputs(fluid=fl, T_amb=T_AMB)
    sol = pareto_nsga2(base, pop=48, gens=40, seed=3)
    if not sol:
        print(fl, "no feasible design"); continue
    pts = sorted(((r["UA_total"], r["W_net"], si, r) for si, r in sol), key=lambda t: t[0])
    UA = np.array([p[0] for p in pts]); W = np.array([p[1] for p in pts])
    ax.plot(UA, W, "o-", ms=3, label=fl)
    for ua, w, si, r in pts:
        allrows.append(dict(fluid=fl, UA=ua, W_net=w, PR=si.pressure_ratio, T_max=si.T_max, ITD=si.ITD,
                            eps=si.eps_reg, dT_air=si.dT_air, m_wf=r["m_wf"], eta_cycle_pct=100 * r["eta_cycle"],
                            P_high=r["P_high"], P_low=r["P_low"], VFR=r["VFR"]))
    w_ref = float(np.interp(UA_REF, UA, W)) if UA.min() <= UA_REF <= UA.max() else np.nan
    k = int(np.argmax(W))
    summary.append(dict(fluid=fl, GWP=META[fl][0], safety=META[fl][1], T_max_cap=T_MAX_CAP[fl],
                        W_max=W[k], UA_at_Wmax=UA[k], W_at_UA130=w_ref, P_high_bar=pts[k][3]["P_high"],
                        VFR=pts[k][3]["VFR"]))
    print(f"{fl:12s} max net {W[k]:6.1f} kW (UA {UA[k]:5.0f}) | at UA=130: {w_ref:6.1f} kW")
ax.set_xlabel("Total UA (kW/K)  [cost proxy]"); ax.set_ylabel("Net power after fan (kW)")
ax.set_title(f"Pareto fronts, ambient {T_AMB:.0f} °C" + (f", common T$_{{max}}$ cap {CAP:.0f} °C" if CAP else ", per-fluid caps"))
ax.grid(alpha=0.3); ax.legend()
fig.tight_layout(); fig.savefig(os.path.join(RES, f"fig_pareto_fluids{SUF}.png"), dpi=170)
pd.DataFrame(allrows).to_csv(os.path.join(RES, f"pareto_fluids_all_points{SUF}.csv"), index=False)
sm = pd.DataFrame(summary)
sm.to_csv(os.path.join(RES, f"pareto_fluids_summary{SUF}.csv"), index=False)
pd.set_option("display.width", 200, "display.float_format", "{:.1f}".format)
print("\n=== SUMMARY ===\n", sm.to_string(index=False))
print("\nNOTE: with per-fluid caps, values other than R1336mzz(Z) are unverified; use --cap=150 for a like-for-like comparison.")
print(f"Saved: results/pareto_fluids_all_points{SUF}.csv, pareto_fluids_summary{SUF}.csv, fig_pareto_fluids{SUF}.png")
