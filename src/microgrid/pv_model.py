"""PV model: plane-of-array irradiance and ambient temperature -> kW per kWp with cell-temperature derating."""
import numpy as np


def pv_cf(weather, p):
    """PV capacity factor (kW per kWp) with cell-temperature derating."""
    g = weather["poa"].values
    tc = weather["t_amb"].values + p.noct_rise * g
    cf = g / 1000.0 * (1 + p.pv_gamma * (tc - 25.0)) * p.pv_loss
    return np.clip(cf, 0, None)
