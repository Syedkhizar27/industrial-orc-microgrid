"""Evaporator against the flue-gas heat source: pinch analysis, UA and heat-source-limited flow."""
import numpy as np


def lmtd(d1, d2):
    if d1 <= 0 or d2 <= 0:
        return float("nan")
    return d1 if abs(d1 - d2) < 1e-9 else (d1 - d2) / np.log(d1 / d2)


def evaporator_profile(fl, S5, S6, gas, m_wf, dT_min):
    """Counter-flow evaporator, working fluid S5 -> S6, gas from gas.T_in.
    Returns dict (feasible flag, Tg_out, pinch, UA, zone data)."""
    P_b = 0.5 * (S5["P"] + S6["P"])                      # boiling pressure (mean)
    Ts = fl.Tsat_P(P_b)
    h_f, h_g = fl.h_satliq_P(P_b), fl.h_satvap_P(P_b)
    h5, h6 = S5["h"], S6["h"]
    if h6 <= h_g or h5 >= h_g:
        return {"feasible": False, "why": "evaporator states not liquid->superheated"}
    Q_sh = m_wf * (h6 - h_g)
    Q_ev = m_wf * (h_g - max(h_f, h5))
    Q_pre = m_wf * max(h_f - h5, 0.0)
    Q = Q_sh + Q_ev + Q_pre
    hg0 = gas.h(gas.T_in)
    Tg1 = gas.T_of_h(hg0 - Q_sh / gas.m)
    Tg2 = gas.T_of_h(hg0 - (Q_sh + Q_ev) / gas.m)
    Tg3 = gas.T_of_h(hg0 - Q / gas.m)
    T5 = S5["T"]
    d_hot, d_dew, d_bub = gas.T_in - S6["T"], Tg1 - Ts, Tg2 - Ts
    d_cold = Tg3 - T5 if Q_pre > 0 else Tg3 - Ts
    pinch = min(d_hot, d_dew, d_bub, d_cold)
    UA = 0.0
    zones = ((Q_sh, d_hot, d_dew), (Q_ev, d_dew, d_bub),
             (Q_pre, d_bub, d_cold if Q_pre > 0 else d_bub))
    for q, d1, d2 in zones:
        if q > 0:
            UA += q / lmtd(d1, d2) if min(d1, d2) > 0 else float("nan")
    return {"feasible": pinch > 0 and np.isfinite(UA), "Q": Q, "Tg_out": Tg3, "pinch": pinch,
            "UA": UA, "Tsat": Ts}


def max_flow(fl, S5, S6, gas, dT_min=10.0, m_hi=30.0):
    """Largest working-fluid flow with pinch >= dT_min and gas outlet >= gas.T_out_min."""
    def ok(m):
        r = evaporator_profile(fl, S5, S6, gas, m, dT_min)
        return r["feasible"] and r["pinch"] >= dT_min and r["Tg_out"] >= gas.T_out_min
    if not ok(1e-3):
        return None
    lo, hi = 1e-3, m_hi
    for _ in range(45):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo
