"""Heat-source-matched, climate-aware ORC system model (our own extension).

Working-fluid flow is NOT fixed: it is the largest flow the flue gas can support
(evaporator pinch >= dT_pinch and flue-gas exit >= gas.T_out_min). The condenser is an
air-cooled unit at ambient T_amb with condensing temperature T_amb + ITD.
"""
from dataclasses import dataclass, field
from typing import Optional
import numpy as np

from .props import Fluid
from .cycle import CycleInputs, solve_cycle
from .flue_gas import FlueGas
from .evaporator import max_flow, evaporator_profile, lmtd
from .condenser import condenser_ua_and_fan

_DEFAULT_GAS = None


def default_gas():
    global _DEFAULT_GAS
    if _DEFAULT_GAS is None:
        _DEFAULT_GAS = FlueGas()
    return _DEFAULT_GAS


@dataclass
class SystemInputs:
    fluid: str = "R1336mzz(Z)"
    pressure_ratio: float = 9.47
    T_max: float = 195.0
    T_amb: float = 35.0               # degC dry-bulb (air-cooled condenser)
    ITD: float = 15.0                 # K, condensing temperature minus ambient (>= 12)
    eps_reg: float = 0.863            # regenerator effectiveness (0 = no regenerator)
    dT_pinch: float = 10.0            # K, evaporator pinch
    subcool: float = 3.0              # K at pump inlet
    dT_air: float = 10.0              # K air temperature rise
    dp_fan: float = 150.0             # Pa
    eta_fan: float = 0.65
    eta_pump: float = 0.65
    eta_turb: float = 0.84
    gas: Optional[FlueGas] = None
    m_fixed: Optional[float] = None   # if set, use this flow instead of the pinch limit


def solve_system(si: SystemInputs):
    """Return dict of results; r['feasible'] False if the design is not realisable."""
    gas = si.gas or default_gas()
    fl = Fluid(si.fluid)
    T_cond = si.T_amb + si.ITD
    try:
        P1 = fl.Psat_T(T_cond)
    except ValueError:
        return {"feasible": False, "why": "condensing state out of range"}
    mode = "hot_T"
    ci = CycleInputs(fluid=si.fluid, T_pump_in=T_cond - si.subcool, P_pump_in=P1,
                     pressure_ratio=si.pressure_ratio, T_max=si.T_max,
                     eps_reg=si.eps_reg, eps_mode=mode, eta_pump=si.eta_pump,
                     eta_turb=si.eta_turb, m_dot=1.0)
    r1 = solve_cycle(ci)
    if not r1.feasible:
        return {"feasible": False, "why": r1.warnings[0] if r1.warnings else "cycle"}
    S = r1.states
    m = si.m_fixed
    if m is None:
        m = max_flow(fl, S[5], S[6], gas, si.dT_pinch)
        if m is None:
            return {"feasible": False, "why": "no evaporator flow satisfies the pinch"}
    ev = evaporator_profile(fl, S[5], S[6], gas, m, si.dT_pinch)
    if not ev["feasible"] or ev["pinch"] < si.dT_pinch - 1e-6 or ev["Tg_out"] < gas.T_out_min - 1e-6:
        if si.m_fixed is None or ev["pinch"] <= 0:
            return {"feasible": False, "why": "evaporator pinch/exit constraint"}
    cd = condenser_ua_and_fan(fl, S[11], S[12], m, si.T_amb, si.dT_air, si.dp_fan, si.eta_fan)
    if not np.isfinite(cd["UA"]) or cd["pinch"] < 1.0:
        return {"feasible": False, "why": "condenser pinch"}
    # regenerator UA
    q_reg = r1.Q_reg * m
    if q_reg > 1e-9:
        ua_reg = q_reg / lmtd(S[9]["T"] - S[4]["T"], S[10]["T"] - S[3]["T"])
        if not np.isfinite(ua_reg):
            return {"feasible": False, "why": "regenerator temperature cross"}
    else:
        ua_reg = 0.0
    vfr = fl.rho_TP(S[7]["T"], S[7]["P"]) / fl.rho_TP(S[8]["T"], S[8]["P"])
    W_net_cycle = r1.W_net * m
    W_net = W_net_cycle - cd["W_fan"]
    Ex_in = gas.exergy_flow(si.T_amb)
    return {
        "feasible": True, "m_wf": m, "W_net_cycle": W_net_cycle, "W_fan": cd["W_fan"],
        "W_net": W_net, "eta_cycle": r1.eta_net, "Q_evap": ev["Q"], "Q_cond": cd["Q"],
        "Q_reg": q_reg, "Tg_out": ev["Tg_out"], "pinch_evap": ev["pinch"],
        "UA_evap": ev["UA"], "UA_reg": ua_reg, "UA_cond": cd["UA"],
        "UA_total": ev["UA"] + ua_reg + cd["UA"], "T_cond": T_cond,
        "P_high": S[7]["P"], "P_low": S[1]["P"], "VFR": vfr,
        "heat_used_pct": 100 * ev["Q"] / gas.heat_available(gas.T_out_min),
        "exergy_eff_pct": 100 * W_net / Ex_in, "eta_sys_pct": 100 * W_net / ev["Q"],
    }
