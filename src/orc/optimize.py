"""Optimization helpers: single-objective (differential evolution) and NSGA-II (pymoo)."""
from dataclasses import replace
import numpy as np
from scipy.optimize import differential_evolution

from .system import SystemInputs, solve_system

# Thermal-stability caps on the turbine-inlet temperature (degC).
# R1336mzz(Z): 215 degC stability quoted in the paper (we keep a margin).
# Other values are PLACEHOLDERS to be verified from the literature before submission.
T_MAX_CAP = {"R1336mzz(Z)": 200.0, "R1233zd(E)": 200.0, "R1224yd(Z)": 180.0,
             "R1234ze(Z)": 160.0, "R245fa": 150.0}

NAMES = ["pressure_ratio", "T_max", "ITD", "eps_reg", "dT_air"]


def bounds_for(fluid, free=("pressure_ratio", "T_max", "ITD", "eps_reg", "dT_air")):
    cap = T_MAX_CAP.get(fluid, 200.0)
    full = {"pressure_ratio": (4.0, 14.0), "T_max": (120.0, cap), "ITD": (10.0, 35.0),
            "eps_reg": (0.0, 0.90), "dT_air": (6.0, 18.0)}
    return [full[n] for n in free], list(free)


def build(base: SystemInputs, names, x):
    return replace(base, **{n: float(v) for n, v in zip(names, x)})


def optimize_single(base, objective="power", free=None, seed=1, popsize=14, maxiter=50, UA_max=None):
    """objective: 'power' (max net power after fan) or 'efficiency' (max cycle efficiency).
    UA_max: optional cap on total heat-exchanger conductance (kW/K), a cost proxy."""
    from scipy.optimize import NonlinearConstraint
    free = free or tuple(NAMES)
    bnds, names = bounds_for(base.fluid, free)
    cache = {}

    def ev(x):
        key = tuple(np.round(x, 10))
        if key not in cache:
            cache[key] = solve_system(build(base, names, x))
        return cache[key]

    def f(x):
        r = ev(x)
        if not r["feasible"]:
            return 1e3
        return -r["W_net"] if objective == "power" else -r["eta_cycle"]

    cons = ()
    if UA_max is not None:
        cons = NonlinearConstraint(lambda x: ev(x)["UA_total"] if ev(x)["feasible"] else 1e6,
                                   -np.inf, UA_max)
    res = differential_evolution(f, bnds, seed=seed, popsize=popsize, maxiter=maxiter, tol=1e-6,
                                 polish=False, mutation=(0.4, 1.0), recombination=0.8,
                                 constraints=cons)
    si = build(base, names, res.x)
    r = solve_system(si)
    if UA_max is not None and r["feasible"] and r["UA_total"] > UA_max * 1.001:
        r = {"feasible": False, "why": "UA budget not met"}
    return si, r


def pareto_nsga2(base, free=None, pop=48, gens=40, seed=1):
    """Maximise net power, minimise total UA. Returns list of (SystemInputs, result)."""
    from pymoo.core.problem import ElementwiseProblem
    from pymoo.algorithms.moo.nsga2 import NSGA2
    from pymoo.optimize import minimize

    free = free or tuple(NAMES)
    bnds, names = bounds_for(base.fluid, free)

    class P(ElementwiseProblem):
        def __init__(self):
            super().__init__(n_var=len(names), n_obj=2, n_ieq_constr=1,
                             xl=np.array([b[0] for b in bnds]), xu=np.array([b[1] for b in bnds]))

        def _evaluate(self, x, out, *a, **k):
            r = solve_system(build(base, names, x))
            if r["feasible"]:
                out["F"] = [-r["W_net"], r["UA_total"]]
                out["G"] = [-1.0]
            else:
                out["F"] = [0.0, 1e4]
                out["G"] = [1.0]

    res = minimize(P(), NSGA2(pop_size=pop), ("n_gen", gens), seed=seed, verbose=False)
    out = []
    if res.X is None:
        return out
    X = np.atleast_2d(res.X)
    for x in X:
        si = build(base, names, x)
        out.append((si, solve_system(si)))
    return out
