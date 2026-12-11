"""Thin CoolProp wrapper with engineering units (degC, bar, kJ/kg)."""
import CoolProp.CoolProp as CP

K = 273.15

# CoolProp names for the four candidate fluids discussed in Park et al. (2025)
FLUIDS = {
    "R1336mzz(Z)": "R1336mzz(Z)",
    "R1233zd(E)": "R1233zd(E)",
    "R1224yd(Z)": "R1224YDZ",
    "R1234ze(Z)": "R1234ze(Z)",
    "R245fa": "R245fa",          # reference fluid being replaced
}


class Fluid:
    """Property calls in (degC, bar, kJ/kg). Reference state = CoolProp default,
    which reproduces the enthalpies of Table 7 of the paper to within 0.01 kJ/kg."""

    def __init__(self, name="R1336mzz(Z)"):
        self.label = name
        self.cp_name = FLUIDS.get(name, name)
        self.Tcrit = CP.PropsSI("Tcrit", self.cp_name) - K
        self.Pcrit = CP.PropsSI("pcrit", self.cp_name) / 1e5

    def h_TP(self, T, P):
        return CP.PropsSI("H", "T", T + K, "P", P * 1e5, self.cp_name) / 1e3

    def s_TP(self, T, P):
        return CP.PropsSI("S", "T", T + K, "P", P * 1e5, self.cp_name) / 1e3

    def T_hP(self, h, P):
        """T from (h, P). CoolProp fails exactly on the saturation boundary, so
        retry with a tiny enthalpy perturbation."""
        try:
            return CP.PropsSI("T", "H", h * 1e3, "P", P * 1e5, self.cp_name) - K
        except ValueError:
            for dh in (1e-3, -1e-3, 1e-2, -1e-2):
                try:
                    return CP.PropsSI("T", "H", (h + dh) * 1e3, "P", P * 1e5, self.cp_name) - K
                except ValueError:
                    continue
            raise

    def s_hP(self, h, P):
        try:
            return CP.PropsSI("S", "H", h * 1e3, "P", P * 1e5, self.cp_name) / 1e3
        except ValueError:
            return CP.PropsSI("S", "H", (h + 1e-3) * 1e3, "P", P * 1e5, self.cp_name) / 1e3

    def state_hP(self, h, P):
        """State from (h, P); valid also for two-phase."""
        return {"T": self.T_hP(h, P), "P": P, "h": h, "s": self.s_hP(h, P)}

    def h_sP(self, s, P):
        return CP.PropsSI("H", "S", s * 1e3, "P", P * 1e5, self.cp_name) / 1e3

    def cp_TP(self, T, P):
        return CP.PropsSI("C", "T", T + K, "P", P * 1e5, self.cp_name) / 1e3

    def rho_TP(self, T, P):
        return CP.PropsSI("D", "T", T + K, "P", P * 1e5, self.cp_name)

    def Psat_T(self, T):
        return CP.PropsSI("P", "T", T + K, "Q", 0, self.cp_name) / 1e5

    def h_satliq_P(self, P):
        return CP.PropsSI("H", "P", P * 1e5, "Q", 0, self.cp_name) / 1e3

    def h_satvap_P(self, P):
        return CP.PropsSI("H", "P", P * 1e5, "Q", 1, self.cp_name) / 1e3

    def Tsat_P(self, P):
        return CP.PropsSI("T", "P", P * 1e5, "Q", 0, self.cp_name) - K

    def state(self, T, P):
        """Return dict with T, P, h, s."""
        return {"T": T, "P": P, "h": self.h_TP(T, P), "s": self.s_TP(T, P)}
