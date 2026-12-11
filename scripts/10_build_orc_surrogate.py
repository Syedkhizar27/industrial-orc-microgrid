"""Microgrid step 1: fixed-hardware ORC look-up table P_ORC(T_amb, gas flow fraction, gas T).

Hardware is the paper-like design on the FULL flue gas at 35 degC ambient (script 03/04):
condenser UA is frozen at that design value. At any other ambient / gas condition we
  * let the condensing temperature float (ITD solved so UA_cond = UA_design, ITD >= 12 K),
  * let the evaporator take the largest working-fluid flow that keeps pinch >= 10 K and gas exit >= 120 degC,
  * cut the pressure ratio in 0.25 steps if the evaporator pressure would go supercritical.
So hot ambient costs power through higher T_cond (physics) and through the PR cut (operating rule).
Run:  python scripts/10_build_orc_surrogate.py     (~10 min on 2 cores)
"""
import os, sys, itertools
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dataclasses import replace
from multiprocessing import Pool
import numpy as np, pandas as pd
from orc.system import SystemInputs, solve_system
from orc.flue_gas import FlueGas

RES = os.path.join(os.path.dirname(__file__), "..", "results", "microgrid")
os.makedirs(RES, exist_ok=True)

T_AMB = np.arange(10.0, 50.1, 5.0)
F_GAS = np.array([0.3, 0.5, 0.75, 1.0])
T_GAS = np.array([270.0, 300.0, 335.0])
PR0, ITD_MIN = 18.85 / 1.99, 12.0
_gas = None


def _g(f, Tg):
    global _gas
    if _gas is None:
        _gas = FlueGas()
    _gas.m, _gas.T_in = 4.62 * f, Tg
    return _gas


def _sys(Ta, f, Tg, itd, pr):
    si = SystemInputs(T_amb=Ta, ITD=itd, pressure_ratio=pr, T_max=min(195.0, Tg - 30.0), eps_reg=0.863,
                      gas=_g(f, Tg))
    return solve_system(si)


UA_DES = None


def offdesign(args):
    Ta, f, Tg = args
    ua = UA_DES if UA_DES is not None else _sys(35.0, 1.0, 335.0, 15.0, PR0)["UA_total"]  # reference only
    return args


def design_ua():
    r = _sys(35.0, 1.0, 335.0, 15.0, PR0)
    return r["UA_cond"], r["W_net"]


def solve_point(args):
    Ta, f, Tg, ua_des = args

    def ua_at(itd, pr):
        r = _sys(Ta, f, Tg, itd, pr)
        return r, (r["UA_cond"] if r["feasible"] else np.nan)

    pr = PR0
    for _ in range(40):                      # reduce PR until the UA-matched ITD is a genuine UA match
        r_lo, u_lo = ua_at(ITD_MIN, pr)
        if not r_lo["feasible"]:             # even the smallest ITD is infeasible at this PR
            pr -= 0.25
            continue
        if u_lo <= ua_des:                   # hardware oversized for this duty: ITD at its floor
            r, itd, matched = r_lo, ITD_MIN, True
        else:
            a, b, r = ITD_MIN, 45.0, r_lo
            for _ in range(9):               # UA falls as ITD rises
                m = 0.5 * (a + b)
                rm, um = ua_at(m, pr)
                if not rm["feasible"] or um < ua_des:
                    b = m
                else:
                    a, r = m, rm
            itd = a
            matched = abs(r["UA_cond"] - ua_des) / ua_des < 0.02
        if matched:
            return dict(T_amb=Ta, f_gas=f, T_gas=Tg, feasible=True, W_net=r["W_net"], W_fan=r["W_fan"],
                        Q_rej=r["Q_cond"], T_cond=r["T_cond"], PR=pr, ITD=itd, m_wf=r["m_wf"],
                        eta_cycle=r["eta_cycle"], Q_evap=r["Q_evap"], Tg_out=r["Tg_out"], UA_cond=r["UA_cond"])
        pr -= 0.25
    return dict(T_amb=Ta, f_gas=f, T_gas=Tg, feasible=False, W_net=0.0, Q_rej=0.0, T_cond=np.nan, PR=np.nan, ITD=np.nan)


if __name__ == "__main__":
    ua_des, w_des = design_ua()
    print(f"Design: UA_cond = {ua_des:.2f} kW/K, W_net(35 C, full gas) = {w_des:.1f} kW", flush=True)
    jobs = [(Ta, f, Tg, ua_des) for Ta, f, Tg in itertools.product(T_AMB, F_GAS, T_GAS)]
    with Pool(2) as p:
        rows = p.map(solve_point, jobs, chunksize=2)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(RES, "orc_surrogate_table.csv"), index=False)
    shape = (len(T_AMB), len(F_GAS), len(T_GAS))
    W = df.W_net.values.reshape(shape); Q = df.Q_rej.values.reshape(shape)
    Tc = df.T_cond.fillna(0).values.reshape(shape)
    np.savez(os.path.join(RES, "orc_surrogate.npz"), T_amb=T_AMB, f_gas=F_GAS, T_gas=T_GAS, W_net=W, Q_rej=Q, T_cond=Tc,
             UA_cond_design=ua_des, W_design=w_des)
    print(df[(df.f_gas == 1.0) & (df.T_gas == 335.0)][["T_amb", "W_net", "T_cond", "PR", "ITD"]].round(2).to_string(index=False))
