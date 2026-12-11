"""Phase 5b: subcritical pressure headroom versus condensing temperature.

For a subcritical cycle the evaporator inlet pressure must stay below the critical pressure.
With a fixed pressure ratio, a hotter condenser raises the low pressure and eventually forces the
evaporator above Pcrit. This chart gives the largest allowed pressure ratio for each fluid -
a simple design aid for hot-climate (dry-cooled) ORCs.

Run:  python scripts/07_subcritical_headroom.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from orc.props import Fluid
from orc.cycle import PAPER_DP

ROOT = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(ROOT, "results"); os.makedirs(RES, exist_ok=True)
dp = PAPER_DP
low_sum = dp["line_12_1"] + dp["cond"] + dp["line_10_11"] + dp["regen_hot"] + dp["line_8_9"]   # P8 - P1
hi_sum = dp["line_6_7"] + dp["evap"]                                                           # P5 - P7

fluids = ["R1336mzz(Z)", "R1233zd(E)", "R1224yd(Z)", "R1234ze(Z)", "R245fa"]
Tc = np.arange(30, 81, 2.5)
rows = []
fig, ax = plt.subplots(figsize=(7, 4.6))
for f in fluids:
    fl = Fluid(f)
    prmax = []
    for t in Tc:
        P1 = fl.Psat_T(t)
        P8 = P1 + low_sum
        prmax.append((0.995 * fl.Pcrit - hi_sum) / P8)
        rows.append(dict(fluid=f, T_cond=t, PR_max=prmax[-1], P_low=P1, Pcrit=fl.Pcrit))
    ax.plot(Tc, prmax, label=f"{f} (Pcrit {fl.Pcrit:.1f} bar)")
ax.axhline(9.47, color="k", ls=":", label="paper design PR 9.5")
ax.set_ylim(0, 30); ax.set_xlabel("Condensing temperature (°C)")
ax.set_ylabel("Largest subcritical pressure ratio (-)"); ax.grid(alpha=0.3); ax.legend(fontsize=7)
ax.set_title("Subcritical headroom vs condensing temperature")
fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_subcritical_headroom.png"), dpi=170)
df = pd.DataFrame(rows); df.to_csv(os.path.join(RES, "subcritical_headroom.csv"), index=False)

print("Condensing temperature at which the paper's PR = 9.47 stops being subcritical:")
for f in fluids:
    d = df[df.fluid == f]
    hit = d[d.PR_max < 9.47]
    print(f"  {f:12s}: {hit.T_cond.min() if len(hit) else '> 80':>5} degC   (PR_max at 50 degC = {float(np.interp(50, d.T_cond, d.PR_max)):.1f}, "
          f"at 65 degC = {float(np.interp(65, d.T_cond, d.PR_max)):.1f})")
print("\nSaved: results/subcritical_headroom.csv, fig_subcritical_headroom.png")
