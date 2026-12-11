"""Phase 6: schematic diagrams for the paper (own drawings, not copied from [1]).

  results/fig_system_diagram.png   regenerative ORC on the flue-gas source with air-cooled condenser, states 1-12
  results/fig_model_flowchart.png  solution procedure, optimisation and uncertainty loops

Run:  python scripts/08_make_diagrams.py
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Polygon

ROOT = os.path.join(os.path.dirname(__file__), "..")
RES = os.path.join(ROOT, "results"); os.makedirs(RES, exist_ok=True)
BLUE, RED, GREEN, GREY = "#1f5fa8", "#c0392b", "#2e8b57", "#555555"


def box(ax, cx, cy, w, h, text, fc="#eaf1fb", ec=BLUE, fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0.3,rounding_size=1.2",
                                fc=fc, ec=ec, lw=1.3, zorder=2))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, zorder=3,
            fontweight="bold" if bold else "normal", linespacing=1.25)


def path(ax, pts, color=BLUE, lw=1.8, arrow=True):
    xs, ys = zip(*pts)
    ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, zorder=1, solid_capstyle="butt")
    if arrow:
        ax.annotate("", xy=pts[-1], xytext=pts[-2], zorder=1,
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, mutation_scale=14, shrinkA=0, shrinkB=0))
        ax.plot(xs[-2:-1], ys[-2:-1], color=color, lw=lw)
    else:
        ax.plot(xs, ys, color=color, lw=lw)


def state(ax, x, y, n):
    ax.add_patch(Circle((x, y), 1.9, fc="white", ec=GREY, lw=1.1, zorder=4))
    ax.text(x, y, str(n), ha="center", va="center", fontsize=8, zorder=5, fontweight="bold")


# ======================================================================= system schematic
fig, ax = plt.subplots(figsize=(10, 6.4))
ax.set_xlim(0, 100); ax.set_ylim(0, 66); ax.axis("off")

box(ax, 11, 53, 17, 10, "Flue gas\n4.62 kg/s\n335 °C", fc="#fdecea", ec=RED)
box(ax, 35, 53, 18, 12, "Evaporator", fc="#eaf1fb")
box(ax, 82, 53, 15, 12, "Turbine +\ngenerator")
box(ax, 58, 30, 18, 12, "Regenerator")
box(ax, 82, 12, 18, 10, "Air-cooled\ncondenser", fc="#eaf6ee", ec=GREEN)
ax.add_patch(Circle((35, 12), 4.8, fc="#eaf1fb", ec=BLUE, lw=1.3, zorder=2))
ax.text(35, 12, "Pump", ha="center", va="center", fontsize=9, zorder=3)

# working fluid (blue)
path(ax, [(44, 53), (74.5, 53)])                                   # evaporator -> turbine
path(ax, [(82, 47), (82, 33), (67, 33)])                           # turbine -> regenerator hot side
path(ax, [(67, 27), (82, 27), (82, 17)])                           # regenerator hot -> condenser
path(ax, [(73, 12), (39.8, 12)])                                   # condenser -> pump
path(ax, [(35, 16.8), (35, 27), (49, 27)])                         # pump -> regenerator cold side
path(ax, [(49, 33), (35, 33), (35, 47)])                           # regenerator cold -> evaporator
# flue gas (red)
path(ax, [(19.5, 53), (26, 53)], color=RED)
path(ax, [(35, 59), (35, 63.5)], color=RED)
ax.text(36.5, 63.2, "to stack (exit ≥ 120 °C)", fontsize=8.5, color=RED, va="center")
ax.text(22.8, 55.4, "hot gas", fontsize=8.5, color=RED, ha="center")
# power output
path(ax, [(89.5, 53), (98, 53)], color=GREY)
ax.text(93.5, 56.2, "net power", fontsize=8.5, color=GREY, ha="center")
# ambient air (green) and fan
path(ax, [(82, 1.5), (82, 7)], color=GREEN)
ax.add_patch(Circle((82, 4.2), 1.8, fc="white", ec=GREEN, lw=1.2, zorder=4)); ax.text(82, 4.2, "F", ha="center", va="center", fontsize=7, color=GREEN, zorder=5)
ax.text(85, 2.3, "ambient air, T$_{amb}$", fontsize=8.5, color=GREEN)
path(ax, [(91.3, 12), (98, 12)], color=GREEN)
ax.text(94.8, 15, "air out\n(+ΔT$_{air}$)", fontsize=8, color=GREEN, ha="center")

# state numbers
for n, (x, y) in {1: (43.5, 14.6), 2: (37.7, 19.5), 3: (44.5, 29), 4: (44.5, 35), 5: (37.7, 43), 6: (47, 55.3),
                  7: (71.5, 55.3), 8: (84.6, 43), 9: (70, 35.2), 10: (70, 24.8), 11: (84.7, 22), 12: (70, 14.4)}.items():
    state(ax, x, y, n)
ax.text(1, 5.5, "Blue: working fluid R1336mzz(Z)\nRed: flue gas   Green: ambient air\nCircled numbers: cycle states 1–12",
        fontsize=8.5, va="center", color="#333333", linespacing=1.4)
fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_system_diagram.png"), dpi=200); plt.close(fig)

# ======================================================================= flowchart
fig, ax = plt.subplots(figsize=(6.6, 7.6))
ax.set_xlim(0, 109); ax.set_ylim(0, 112); ax.axis("off")
X, W, FS = 35, 58, 8.6
box(ax, X, 104, W, 11, "Inputs: fluid, PR, T$_{max}$, T$_{amb}$, ITD, ε, ΔT$_{air}$;\nflue gas 4.62 kg/s, 335 °C; Table 1 assumptions", fs=FS)
box(ax, X, 89, W, 10, "Condensing level: T$_{cond}$ = T$_{amb}$ + ITD;\nP$_{sat}$(T$_{cond}$); pressure drops of Table 7 [1]", fs=FS)
dx, dy = X, 73
ax.add_patch(Polygon([(dx, dy + 8.5), (dx + 29, dy), (dx, dy - 8.5), (dx - 29, dy)], fc="#fff6e0", ec="#b9770e", lw=1.3, zorder=2))
ax.text(dx, dy, "P$_5$ < 0.995 P$_{crit}$, superheated\ninlet, dry expansion?", ha="center", va="center", fontsize=FS, zorder=3)
box(ax, 87, 73, 17, 10, "Reject\n(infeasible)", fc="#fdecea", ec=RED, fs=FS)
box(ax, X, 56, W, 10, "States 1–12 per kg: pump, turbine,\nregenerator (ε, guarded), pipe drops", fs=FS)
box(ax, X, 42, W, 10, "Evaporator: largest flow ṁ with pinch ≥ 10 K\nand gas exit ≥ 120 °C; UA$_{evap}$", fs=FS)
box(ax, X, 28, W, 10, "Condenser: UA$_{cond}$, fan power W$_{fan}$;\nregenerator UA$_{reg}$", fs=FS)
box(ax, X, 13, W, 12, "Outputs: net power, η$_{cycle}$, UA$_{tot}$,\nexergy efficiency, turbine volume ratio", fc="#eaf6ee", ec=GREEN, fs=FS)
for y0, y1 in ((98.5, 94), (84, 81.7), (64.5, 61), (51, 47), (37, 33), (23, 19)):
    path(ax, [(X, y0), (X, y1)], color=GREY, lw=1.5)
path(ax, [(dx + 29, dy), (78.4, dy)], color=RED, lw=1.5)
ax.text(dx + 31, dy + 2.3, "no", fontsize=8.5, color=RED); ax.text(dx + 1.5, dy - 11, "yes", fontsize=8.5, color=GREY)
box(ax, 86, 28, 29, 26, "Outer loops\nOptimisation (DE, NSGA-II)\nvaries PR, T$_{max}$, ITD,\nε, ΔT$_{air}$\nUncertainty: Latin\nhypercube, 9 inputs", fc="#f3ecfa", ec="#7d3c98", fs=8.2)
path(ax, [(X + W / 2, 13), (X + W / 2 + 4, 13), (X + W / 2 + 4, 20), (71.2, 20)], color="#7d3c98", lw=1.5)
path(ax, [(100.5, 28), (105, 28), (105, 104), (X + W / 2, 104)], color="#7d3c98", lw=1.5)
ax.text(107.6, 66, "next design or sample", fontsize=8, color="#7d3c98", ha="center", va="center", rotation=90)
fig.tight_layout(); fig.savefig(os.path.join(RES, "fig_model_flowchart.png"), dpi=200); plt.close(fig)
print("Saved: results/fig_system_diagram.png, results/fig_model_flowchart.png")
