"""Air-cooled condenser: zone-wise UA and fan power for a given ambient temperature."""
import numpy as np
from .evaporator import lmtd

RHO_AIR, CP_AIR = 1.10, 1.006     # kg/m3 (hot ambient), kJ/(kg K)


def condenser_ua_and_fan(fl, S11, S12, m_wf, T_amb, dT_air=10.0, dp_fan=150.0, eta_fan=0.65):
    P_c = 0.5 * (S11["P"] + S12["P"])
    Ts = fl.Tsat_P(P_c)
    h_f, h_g = fl.h_satliq_P(P_c), fl.h_satvap_P(P_c)
    h11, h12 = S11["h"], S12["h"]
    Q_d = m_wf * max(h11 - h_g, 0.0)
    Q_c = m_wf * (min(h11, h_g) - max(h12, h_f) if h12 < h_f else min(h11, h_g) - h_f)
    Q_s = m_wf * max(h_f - h12, 0.0)
    Q = Q_d + Q_c + Q_s
    C_air = Q / dT_air                                   # kW/K
    Ta1 = T_amb + Q_s / C_air
    Ta2 = Ta1 + Q_c / C_air
    Ta3 = Ta2 + Q_d / C_air
    d = {"s_cold": S12["T"] - T_amb, "s_hot": Ts - Ta1, "c_cold": Ts - Ta1, "c_hot": Ts - Ta2,
         "d_cold": Ts - Ta2, "d_hot": S11["T"] - Ta3}
    pinch = min(d.values())
    UA = 0.0
    for q, d1, d2 in ((Q_s, d["s_cold"], d["s_hot"]), (Q_c, d["c_cold"], d["c_hot"]),
                      (Q_d, d["d_cold"], d["d_hot"])):
        if q > 0:
            UA += q / lmtd(d1, d2) if min(d1, d2) > 0 else float("nan")
    m_air = C_air / CP_AIR
    W_fan = m_air / RHO_AIR * dp_fan / eta_fan / 1e3     # kW
    return {"UA": UA, "W_fan": W_fan, "pinch": pinch, "Q": Q, "T_cond": Ts, "m_air": m_air}
