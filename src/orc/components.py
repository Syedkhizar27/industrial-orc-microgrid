"""Component models (design point). Specific quantities in kJ/kg."""
from .props import Fluid


def pump(fl: Fluid, st_in: dict, P_out: float, eta: float):
    """Isentropic-efficiency pump (paper Eq. 1-2). Returns (state_out, w_pump kJ/kg)."""
    h_s = fl.h_sP(st_in["s"], P_out)
    w = (h_s - st_in["h"]) / eta
    h_out = st_in["h"] + w
    return fl.state_hP(h_out, P_out), w


def turbine(fl: Fluid, st_in: dict, P_out: float, eta: float):
    """Isentropic-efficiency turbine (paper Eq. 6-7). Returns (state_out, w_turb kJ/kg)."""
    h_s = fl.h_sP(st_in["s"], P_out)
    w = (st_in["h"] - h_s) * eta
    h_out = st_in["h"] - w
    return fl.state_hP(h_out, P_out), w


def regenerator(fl: Fluid, hot_in: dict, cold_in: dict, P_hot_out: float,
                P_cold_out: float, eps: float, mode: str = "hot_T"):
    """Counter-flow regenerator, equal mass flow on both sides.

    mode = 'hot_T'    : eps = (T_hot_in - T_hot_out)/(T_hot_in - T_cold_in)
                        (textbook definition when the vapour side is C_min)
    mode = 'enthalpy' : eps = q / q_max, q_max = min(hot-side, cold-side) enthalpy
                        limit -> rigorous for real fluids (phase change allowed)
    Returns (hot_out_state, cold_out_state, q kJ/kg).
    """
    if mode == "hot_T":
        T_ho = hot_in["T"] - eps * (hot_in["T"] - cold_in["T"])
        h_ho = fl.h_TP(T_ho, P_hot_out)
        q = hot_in["h"] - h_ho
    elif mode == "enthalpy":
        q_hot_max = hot_in["h"] - fl.h_TP(cold_in["T"], P_hot_out)
        q_cold_max = fl.h_TP(hot_in["T"], P_cold_out) - cold_in["h"]
        q = eps * min(q_hot_max, q_cold_max)
        h_ho = hot_in["h"] - q
    else:
        raise ValueError("mode must be 'hot_T' or 'enthalpy'")
    # physical limits (no pinch analysis in this simple model, so we forbid the two
    # cases that violate the second law): (i) hot side may not condense inside the
    # regenerator (it only de-superheats), (ii) cold side leaves as at most
    # saturated liquid (no boiling in the regenerator).
    limited = False
    q_vap = hot_in["h"] - fl.h_satvap_P(P_hot_out)
    q_sat = fl.h_satliq_P(P_cold_out) - cold_in["h"]
    q_lim = max(min(q_vap, q_sat), 0.0)
    if q > q_lim:
        q, limited = q_lim, True
        h_ho = hot_in["h"] - q
    h_co = cold_in["h"] + q
    hot_out = fl.state_hP(h_ho, P_hot_out)
    cold_out = fl.state_hP(h_co, P_cold_out)
    cold_out["limited"] = limited
    return hot_out, cold_out, q
