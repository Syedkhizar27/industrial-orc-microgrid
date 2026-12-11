"""Phase 5a: global uncertainty / sensitivity analysis of the heat-source-matched model.

Every assumption that is NOT from the paper is sampled (Latin hypercube) and we ask:
 - how wide is the plausible range of net power?
 - which assumptions matter most (Spearman rank correlation)?
 - do the headline conclusions survive (regenerator beneficial, design feasible)?

Run:  python scripts/06_sensitivity.py       (about 1-2 minutes)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dataclasses import replace
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import qmc, spearmanr
from orc.system import SystemInputs, solve_system
from orc.flue_gas import FlueGas

ROOT = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(ROOT, "results"); os.makedirs(RES, exist_ok=True)

T_AMB = 40.0
base = SystemInputs(T_amb=T_AMB, ITD=15.0, eps_reg=0.863, pressure_ratio=9.47, T_max=195.0)

# uncertain inputs: name -> (low, high)
RANGES = {
    "T_stack_min": (90.0, 150.0),      # flue-gas exit limit, degC
    "x_h2o": (0.05, 0.17),             # water content of flue gas (mole fraction)
    "dT_pinch": (5.0, 15.0),           # evaporator pinch, K
    "eta_turb": (0.75, 0.88),
    "eta_pump": (0.55, 0.75),
    "dp_fan": (100.0, 250.0),          # Pa
    "eta_fan": (0.55, 0.75),
    "dT_air": (7.0, 15.0),             # K
    "ITD": (12.0, 25.0),               # K, condensing temperature minus ambient
}
names = list(RANGES)
N = 256
sample = qmc.LatinHypercube(d=len(names), seed=7).random(N)
lo = np.array([RANGES[n][0] for n in names]); hi = np.array([RANGES[n][1] for n in names])
X = lo + sample * (hi - lo)

# five water-content tables are built once (table build takes ~3 s each)
levels = np.linspace(RANGES["x_h2o"][0], RANGES["x_h2o"][1], 5)
gases = [FlueGas(x_h2o=float(x)) for x in levels]

rows = []
for x in X:
    p = dict(zip(names, x))
    g = gases[int(np.argmin(np.abs(levels - p["x_h2o"])))]
    g.T_out_min = p["T_stack_min"]
    si = replace(base, gas=g, dT_pinch=p["dT_pinch"], eta_turb=p["eta_turb"], eta_pump=p["eta_pump"],
                 dp_fan=p["dp_fan"], eta_fan=p["eta_fan"], dT_air=p["dT_air"], ITD=p["ITD"])
    r = solve_system(si)
    r0 = solve_system(replace(si, eps_reg=0.0))
    rows.append(dict(**p, W_net=r["W_net"] if r["feasible"] else np.nan,
                     W_noreg=r0["W_net"] if r0["feasible"] else np.nan,
                     UA=r.get("UA_total", np.nan)))
df = pd.DataFrame(rows)
df.to_csv(os.path.join(RES, "sensitivity_samples.csv"), index=False)
ok = df.dropna(subset=["W_net"])
print(f"feasible samples: {len(ok)}/{N}")
q = ok.W_net.quantile([0.05, 0.5, 0.95])
print(f"net power at {T_AMB:.0f} degC ambient with paper knobs: P5 {q[0.05]:.0f}, median {q[0.5]:.0f}, P95 {q[0.95]:.0f} kW")
both = ok.dropna(subset=["W_noreg"])
print(f"regenerator beats no-regenerator in {100*(both.W_net > both.W_noreg).mean():.0f} % of samples "
      f"(median gain {100*np.median(both.W_net/both.W_noreg-1):.0f} %)")

# rank correlation of each input with net power
corr = {n: spearmanr(ok[n], ok.W_net)[0] for n in names}
order = sorted(corr, key=lambda n: abs(corr[n]))
print("\nSpearman rank correlation with net power (largest first):")
for n in order[::-1]:
    print(f"  {n:12s} {corr[n]:+.2f}")

fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
axs[0].barh(order, [corr[n] for n in order], color=["tab:red" if corr[n] < 0 else "tab:blue" for n in order])
axs[0].set_xlabel("Spearman correlation with net power"); axs[0].grid(alpha=0.3, axis="x")
axs[1].hist(ok.W_net, bins=25, color="tab:gray", edgecolor="k")
axs[1].axvline(q[0.5], color="r"); axs[1].set_xlabel("Net power after fan (kW)"); axs[1].set_ylabel("Samples")
fig.suptitle(f"Uncertainty of the 40 °C design (paper cycle knobs), N = {len(ok)}")
fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_sensitivity.png"), dpi=170)
print("\nSaved: results/sensitivity_samples.csv, fig_sensitivity.png")
