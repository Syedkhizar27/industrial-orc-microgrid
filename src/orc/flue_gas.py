"""Flue-gas heat source (Table 1 of the paper: LNG combustion, 4.62 kg/s, 335 degC usable).

The paper gives O2 3-4 %, CO2 10-12 %, N2 78 % and lumps H2O/CO/NOx/dust into "etc".
We therefore ASSUME mole fractions O2 3.5 %, CO2 11 %, N2 78 %, H2O = remainder (7.5 %).
Real LNG flue gas usually carries more water vapour; use `x_h2o` to test sensitivity.
"""
import CoolProp.CoolProp as CP

K = 273.15


def _mix(x_h2o=0.075, x_o2=0.035, x_co2=0.11):
    x_n2 = 1.0 - x_h2o - x_o2 - x_co2
    return f"Nitrogen[{x_n2}]&Oxygen[{x_o2}]&CO2[{x_co2}]&Water[{x_h2o}]"


def h_gas(T, x_h2o=0.075, P_bar=1.013):
    """Specific enthalpy of the flue gas, kJ/kg."""
    return CP.PropsSI("H", "T", T + K, "P", P_bar * 1e5, "HEOS::" + _mix(x_h2o)) / 1e3


def cp_gas(T, x_h2o=0.075, P_bar=1.013):
    return CP.PropsSI("C", "T", T + K, "P", P_bar * 1e5, "HEOS::" + _mix(x_h2o)) / 1e3


def exit_temperature(Q_kW, m_gas=4.62, T_in=335.0, x_h2o=0.075):
    """Flue-gas temperature after giving up Q_kW (energy balance)."""
    target = h_gas(T_in, x_h2o) - Q_kW / m_gas
    lo, hi = 20.0, T_in
    for _ in range(60):                       # bisection
        mid = 0.5 * (lo + hi)
        if h_gas(mid, x_h2o) > target:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def available_heat(T_cut, m_gas=4.62, T_in=335.0, x_h2o=0.075):
    """Heat (kW) released when cooling the gas from T_in down to T_cut."""
    return m_gas * (h_gas(T_in, x_h2o) - h_gas(T_cut, x_h2o))


# ======================================================================================
# Fast table-based flue-gas model used by the system / optimization code
# ======================================================================================
import numpy as np


class FlueGas:
    """Flue gas as a variable-cp ideal gas (CoolProp mixture cp tabulated 70-420 degC in 10 K steps).

    Below 70 degC (water dew point region) cp is held constant. Exergy is thermo-mechanical
    only (no chemical or condensation exergy), reference = ambient temperature T0.
    """

    def __init__(self, m=4.62, T_in=335.0, x_h2o=0.075, T_out_min=120.0):
        self.m, self.T_in, self.x_h2o, self.T_out_min = m, T_in, x_h2o, T_out_min
        self._T = np.arange(70.0, 421.0, 10.0)
        mix = "HEOS::" + _mix(x_h2o)
        self._cp = np.array([CP.PropsSI("C", "T", t + K, "P", 1.013e5, mix) / 1e3 for t in self._T])
        # cumulative integrals A = int cp dT, B = int cp/T dT (relative to 70 degC)
        dT = np.diff(self._T)
        cp_mid = 0.5 * (self._cp[1:] + self._cp[:-1])
        T_mid = 0.5 * (self._T[1:] + self._T[:-1]) + K
        self._A = np.concatenate([[0.0], np.cumsum(cp_mid * dT)])
        self._B = np.concatenate([[0.0], np.cumsum(cp_mid / T_mid * dT)])
        self._cp70 = self._cp[0]

    def A(self, T):
        T = np.asarray(T, dtype=float)
        return np.where(T < 70.0, self._cp70 * (T - 70.0), np.interp(T, self._T, self._A))

    def B(self, T):
        T = np.asarray(T, dtype=float)
        low = self._cp70 * np.log((T + K) / (70.0 + K))
        return np.where(T < 70.0, low, np.interp(T, self._T, self._B))

    def h(self, T):
        """Specific enthalpy relative to 70 degC, kJ/kg."""
        return float(self.A(T))

    def T_of_h(self, h):
        if h <= 0:
            return 70.0 + h / self._cp70
        return float(np.interp(h, self._A, self._T))

    def cp(self, T):
        return float(np.interp(T, self._T, self._cp))

    def heat_available(self, T_cut):
        """kW released cooling from T_in to T_cut."""
        return self.m * (self.h(self.T_in) - self.h(T_cut))

    def exergy_flow(self, T0, T=None):
        """kW of thermo-mechanical exergy of the stream at T relative to ambient T0 (degC)."""
        T = self.T_in if T is None else T
        T0K = T0 + K
        a = float(self.A(T) - self.A(T0))
        b = float(self.B(T) - self.B(T0))
        return self.m * (a - T0K * b)
