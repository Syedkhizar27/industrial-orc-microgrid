"""Storage and heat-pump component models, written independently of the LP so they can be used to cross-check it."""
import numpy as np


def bess_step(soc, charge, discharge, p):
    """One-hour battery energy update (kWh). charge/discharge in kW at the terminals."""
    return soc + p.bess_eta_c * charge - discharge / p.bess_eta_d


def tes_step(soc, charge, discharge, p):
    """One-hour hot-water tank update (kWh_th). charge = heat sent in, discharge = heat delivered to the load."""
    return soc * (1 - p.tes_loss_h) + p.tes_eta * charge - discharge / p.tes_eta


def hp_cop(T_amb, p):
    """Air-source heat-pump COP: fraction of Carnot between ambient and supply temperature, clipped to [1.5, cop_max]."""
    Ts = p.hp_t_sup + 273.15
    return np.clip(p.hp_carnot_frac * Ts / (p.hp_t_sup - np.asarray(T_amb, float)), 1.5, p.hp_cop_max)
