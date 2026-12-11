"""Regenerative subcritical ORC at a design point.

State numbering follows Fig. 4 / Table 7 of Park et al., Energy 323 (2025) 135698:
 1 pump in | 2 pump out | 3 regen cold in | 4 regen cold out | 5 evap in | 6 evap out
 7 turbine in | 8 turbine out | 9 regen hot in | 10 regen hot out | 11 cond in | 12 cond out
"""
from dataclasses import dataclass, field
from typing import Optional

from .props import Fluid
from . import components as C

# Pressure drops (bar) read from Table 7 of the paper
PAPER_DP = dict(
    line_12_1=0.01, line_2_3=0.10, regen_cold=0.08, line_4_5=0.10, evap=0.79,
    line_6_7=0.10, line_8_9=0.10, regen_hot=0.03, line_10_11=0.05, cond=0.05,
)


@dataclass
class CycleInputs:
    fluid: str = "R1336mzz(Z)"
    T_pump_in: float = 45.0            # degC, state 1
    P_pump_in: Optional[float] = 1.75  # bar; None -> Psat(T_pump_in) + dP_margin
    dP_margin: float = 0.231           # bar, used only if P_pump_in is None
    pressure_ratio: float = 18.85 / 1.99   # turbine P_in / P_out (paper quotes 9.5)
    T_max: float = 195.0               # degC, evaporator outlet (state 6)
    eta_pump: float = 0.65
    eta_turb: float = 0.84
    eps_reg: float = 0.863             # see README: paper's "94 %" is not reproducible
    eps_mode: str = "hot_T"
    eta_motor: float = 0.97            # assumed (not stated in paper); fitted to 52.98 kWe
    eta_gen: float = 0.97              # assumed
    dT_line: float = 0.2               # K temperature drop per pipe segment (Table 7)
    dp: dict = field(default_factory=lambda: dict(PAPER_DP))
    m_dot: Optional[float] = 1.6025    # kg/s (Fig. 9)
    target_net_kW: Optional[float] = None   # if set, m_dot is solved for this net power


@dataclass
class CycleResult:
    inputs: CycleInputs
    states: dict
    m_dot: float
    W_turb_shaft: float
    W_pump_hyd: float
    W_turb_el: float
    W_pump_el: float
    W_gross: float
    W_net: float
    Q_evap: float
    Q_cond: float
    Q_reg: float
    eta_net: float
    eta_gross: float
    feasible: bool = True
    warnings: list = field(default_factory=list)


def _line(fl, st, P_new, dT):
    """Pipe segment with pressure drop and a temperature drop dT (paper Table 7).
    If the temperature-based update would change the phase (liquid flashing after a
    pressure drop, or vapour condensing), the enthalpy is kept instead (adiabatic)."""
    h, P_old = st["h"], st["P"]
    try:
        h_f_old, h_g_old = fl.h_satliq_P(P_old), fl.h_satvap_P(P_old)
        h_f_new, h_g_new = fl.h_satliq_P(P_new), fl.h_satvap_P(P_new)
    except ValueError:
        return fl.state(st["T"] - dT, P_new)
    cand = fl.state(st["T"] - dT, P_new)
    if h < h_f_old - 1e-6:                      # subcooled liquid before
        ok = cand["h"] < h_f_new - 1e-6
    elif h > h_g_old + 1e-6:                    # superheated vapour before
        ok = cand["h"] > h_g_new + 1e-6
    else:
        ok = False                              # saturated / two-phase: keep h
    return cand if ok else fl.state_hP(h, P_new)


def _infeasible(inp, msg):
    nan = float("nan")
    return CycleResult(inp, {}, nan, nan, nan, nan, nan, nan, nan, nan, nan, nan, nan,
                       nan, feasible=False, warnings=[msg])


def solve_cycle(inp: CycleInputs) -> CycleResult:
    fl = Fluid(inp.fluid)
    dp, dT = inp.dp, inp.dT_line
    warn = []

    # ---- pressure levels, built outward from the pump inlet ------------------
    P1 = inp.P_pump_in if inp.P_pump_in is not None else fl.Psat_T(inp.T_pump_in) + inp.dP_margin
    P12 = P1 + dp["line_12_1"]
    P11 = P12 + dp["cond"]
    P10 = P11 + dp["line_10_11"]
    P9 = P10 + dp["regen_hot"]
    P8 = P9 + dp["line_8_9"]
    P7 = inp.pressure_ratio * P8
    P6 = P7 + dp["line_6_7"]
    P5 = P6 + dp["evap"]
    P4 = P5 + dp["line_4_5"]
    P3 = P4 + dp["regen_cold"]
    P2 = P3 + dp["line_2_3"]

    if P5 >= 0.995 * fl.Pcrit:
        return _infeasible(inp, f"subcritical limit exceeded (P5={P5:.1f} bar)")

    # ---- states ---------------------------------------------------------------
    S = {}
    try:
        S[1] = fl.state(inp.T_pump_in, P1)
        if inp.T_pump_in >= fl.Tsat_P(P1):
            return _infeasible(inp, "pump inlet is not subcooled liquid")
        S[2], w_p = C.pump(fl, S[1], P2, inp.eta_pump)
        S[3] = _line(fl, S[2], P3, dT)

        S[6] = fl.state(inp.T_max, P6)
        if inp.T_max <= fl.Tsat_P(P6) + 1.0:
            return _infeasible(inp, "turbine inlet not superheated (T_max <= Tsat)")
        S[7] = _line(fl, S[6], P7, dT)
        S[8], w_t = C.turbine(fl, S[7], P8, inp.eta_turb)
        if S[8]["T"] <= fl.Tsat_P(P8):
            return _infeasible(inp, "wet expansion at turbine outlet")
        S[9] = _line(fl, S[8], P9, dT)

        S[10], S[4], q_reg = C.regenerator(fl, S[9], S[3], P10, P4,
                                           inp.eps_reg, inp.eps_mode)
        if S[10]["T"] <= fl.Tsat_P(P10) + 0.5:
            warn.append("regenerator hot outlet near/below saturation (condensation)")
        if S[4].pop("limited", False):
            warn.append("regenerator duty limited by saturation (no condensation/boiling allowed inside it)")
        S[5] = _line(fl, S[4], P5, dT)
        S[11] = _line(fl, S[10], P11, dT)
        S[12] = fl.state(inp.T_pump_in + dT, P12)
    except Exception as exc:                      # CoolProp range errors etc.
        return _infeasible(inp, f"property error: {str(exc)[:80]}")

    # ---- energy balances -----------------------------------------------------
    w_pump = S[2]["h"] - S[1]["h"]
    w_turb = S[7]["h"] - S[8]["h"]
    q_evap = S[6]["h"] - S[5]["h"]
    q_cond = S[11]["h"] - S[12]["h"]
    eta_ge = inp.eta_motor * inp.eta_gen
    # Paper Eq. (4)-(5),(9)-(10): pump electrical = shaft/(eta_motor*eta_gen),
    # turbine electrical = shaft*eta_motor*eta_gen
    net_spec = w_turb * eta_ge - w_pump / eta_ge
    if net_spec <= 0:
        return _infeasible(inp, "negative net work")
    m = inp.target_net_kW / net_spec if inp.target_net_kW else inp.m_dot

    W_t, W_p = m * w_turb, m * w_pump
    W_t_el, W_p_el = W_t * eta_ge, W_p / eta_ge
    Q_evap = m * q_evap
    return CycleResult(
        inputs=inp, states=S, m_dot=m,
        W_turb_shaft=W_t, W_pump_hyd=W_p, W_turb_el=W_t_el, W_pump_el=W_p_el,
        W_gross=W_t - W_p, W_net=W_t_el - W_p_el,
        Q_evap=Q_evap, Q_cond=m * q_cond, Q_reg=m * q_reg,
        eta_net=(W_t_el - W_p_el) / Q_evap, eta_gross=(W_t - W_p) / Q_evap,
        feasible=True, warnings=warn,
    )
