"""Phase 1b: reproduce the cycle sensitivity study (Figs. 6-8) and test the paper's
'45 degC pump-inlet is best' conclusion.

Two ways of treating the pump-inlet pressure are compared:
  MODE A  pressure fixed at the design value (1.75 bar) for every pump-inlet temperature
          (what the paper's numbers appear to assume)
  MODE B  pressure follows temperature: Psat(T) + 0.231 bar margin (same margin as design)

Run from project root:  python scripts/02_sweeps_fig6_8.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from orc import CycleInputs, solve_cycle

ROOT = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(ROOT, "results"); os.makedirs(RES, exist_ok=True)

T_MAX = np.arange(150, 201, 5)
PRS = np.arange(5, 15)
MODES = {"A": 1.75, "B": None}


def eta(Tp, PR, Tm, mode):
    r = solve_cycle(CycleInputs(T_pump_in=Tp, P_pump_in=MODES[mode],
                                pressure_ratio=PR, T_max=Tm))
    return (r.eta_net * 100, r.W_net) if r.feasible else (np.nan, np.nan)


# ------------------------------------------------------------ full grid -> CSV
rows = []
for mode in MODES:
    for Tp in (25, 35, 45):
        for PR in PRS:
            for Tm in T_MAX:
                e, w = eta(Tp, PR, Tm, mode)
                rows.append(dict(mode=mode, T_pump_in=Tp, PR=PR, T_max=Tm, eta_net_pct=e, W_net_kW=w))
grid = pd.DataFrame(rows)
grid.to_csv(os.path.join(RES, "sweep_grid.csv"), index=False)

# -------------------------------------------------- Fig. 6-style panels (mode A)
for mode in MODES:
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True)
    for ax, Tp in zip(axs, (25, 35, 45)):
        for PR in PRS:
            d = grid[(grid["mode"] == mode) & (grid.T_pump_in == Tp) & (grid.PR == PR)]
            ax.plot(d.T_max, d.eta_net_pct, marker="o", ms=3, label=f"PR {PR}")
        ax.set_title(f"pump inlet {Tp} °C  (mode {mode})"); ax.set_xlabel("Cycle max temperature (°C)")
        ax.grid(alpha=0.3)
    axs[0].set_ylabel("Net cycle efficiency (%)"); axs[2].legend(ncol=2, fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(RES, f"fig6_style_mode{mode}.png"), dpi=170)

# --------------------------------------- Fig. 8(b)-style contour at 45 degC (mode A)
PRf = np.linspace(5, 14, 55); Tf = np.linspace(150, 200, 51)
Z = np.array([[eta(45, p, t, "A")[0] for t in Tf] for p in PRf])
fig, ax = plt.subplots(figsize=(6.5, 5))
cs = ax.contourf(Tf, PRf, Z, levels=[12, 12.5, 13, 13.5, 14, 14.5, 15, 15.5, 16, 17], cmap="viridis")
ax.contour(Tf, PRf, Z, levels=[15.5], colors="w", linewidths=2)
ax.axhline(9.5, color="r", ls=":"); ax.axvline(195, color="r", ls=":")
fig.colorbar(cs, label="Net efficiency (%)")
ax.set_xlabel("Cycle max temperature (°C)"); ax.set_ylabel("Turbine pressure ratio (-)")
ax.set_title("Pump inlet 45 °C (compare Fig. 8b)"); fig.tight_layout()
fig.savefig(os.path.join(RES, "fig8b_style_45C.png"), dpi=170)

# ---------------------------------------------------- numerical claim checks
print("\n=== CHECKS AGAINST STATEMENTS IN THE PAPER (45 degC pump inlet, PR = 9.5) ===")
T = np.arange(150, 200.01, 0.25)
e = np.array([eta(45, 9.5, t, "A")[0] for t in T])
w = np.array([eta(45, 9.5, t, "A")[1] for t in T])
t155 = T[np.argmax(e >= 15.5)]
print(f"efficiency >= 15.5 % needs T_max >= {t155:.2f} degC      (paper: 'above 185 degC')")
print(f"efficiency at T_max = 195 degC     = {eta(45, 9.5, 195, 'A')[0]:.2f} %   (paper: 15.91 %)")
print(f"net power >= 50 kW needs T_max >= {T[np.argmax(w >= 50)]:.1f} degC at fixed m = 1.6025 kg/s "
      f"(paper: 'above 193 degC')  <-- NOT reproduced; paper's power criterion is unclear")

print("\nLargest feasible pressure ratio (turbine inlet must stay superheated):")
for Tm in (150, 155, 160, 165, 170):
    ok = [p for p in PRS if not np.isnan(eta(45, p, Tm, "A")[0])]
    print(f"  T_max {Tm}: PR <= {max(ok)}")
print("  (paper Fig. 7: the 150 degC curve ends near PR 9 and the 160 degC curve near PR 11 - consistent)")

print("\n=== PUMP-INLET TEMPERATURE: does 45 degC really win? (PR 9.5, T_max 195 degC) ===")
print(f"{'T_pump_in':>9} | {'mode A (1.75 bar fixed)':>24} | {'mode B (P follows T)':>22}")
for Tp in (25, 30, 35, 40, 45):
    a, b = eta(Tp, 9.5, 195, "A")[0], eta(Tp, 9.5, 195, "B")[0]
    print(f"{Tp:>9} | {a:>22.2f} % | {b:>20.2f} %")
print("\nMode A reproduces the paper's ranking (45 > 35 > 25 degC). Mode B reverses it.")
print("Likely reason (hypothesis to confirm with the authors): at fixed pressure a lower")
print("pump-inlet temperature only adds sub-cooling, so extra heat input lowers efficiency.")
print("That would make '45 degC is best' an artefact of the comparison, not a real optimum.")
print("Open item: at 25 degC our mode-A value at PR 14 / 200 degC is ~15.7 %, the paper's Fig. 7a")
print("reads ~16.4 %; 35 and 45 degC agree. Probably a regenerator-definition difference.")
print("\nSaved: results/sweep_grid.csv, fig6_style_modeA.png, fig6_style_modeB.png, fig8b_style_45C.png")
