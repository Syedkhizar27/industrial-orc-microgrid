"""All economic and technical assumptions in one place (every one is listed in microgrid_assumptions.md)."""
from dataclasses import dataclass, field


def crf(rate, years):
    """Capital recovery factor."""
    return rate * (1 + rate) ** years / ((1 + rate) ** years - 1)


@dataclass
class Params:
    # ---- site (synthetic weather, Multan-like) ------------------------------------------
    lat: float = 30.2
    lon: float = 71.5
    alt: float = 122.0
    tilt: float = 25.0
    # ---- tariffs (USD) ------------------------------------------------------------------
    usd_pkr: float = 280.0               # ASSUMPTION
    tariff_peak_pkr: float = 35.68       # B-3 peak, propakistani.pk 17 Feb 2026
    tariff_off_pkr: float = 23.67        # B-3 off-peak, same source
    peak_hours: tuple = (18, 19, 20, 21)  # 4 h evening peak
    buyback_pkr: float = 10.0            # solar net-metering buyback, reported 2025 revision
    gas_usd_kwh: float = 0.032           # ASSUMPTION: ~ USD 9.4 / MMBtu industrial gas (fuel LHV basis)
    tariff_scale: float = 1.0            # stress-test multipliers
    buyback_scale: float = 1.0
    gas_scale: float = 1.0
    # ---- emissions (kg CO2 / kWh) -------------------------------------------------------
    ef_grid: float = 0.244               # OWID 2025 value, read as 244 g/kWh (average, not marginal)
    ef_gas: float = 0.202                # natural gas, per kWh fuel
    # ---- technical ----------------------------------------------------------------------
    pv_loss: float = 0.86                # inverter, soiling, wiring
    pv_gamma: float = -0.0040            # 1/K power temperature coefficient
    noct_rise: float = 0.030             # cell temperature rise K per W/m2
    bess_eta_c: float = 0.95
    bess_eta_d: float = 0.95
    bess_soc_min: float = 0.10
    bess_soc_max: float = 0.95
    bess_c_rate: float = 0.5             # power = 0.5 * kWh (2 h battery)
    bess_deg_usd_kwh: float = 0.010      # throughput cost, USD per kWh discharged
    tes_loss_h: float = 0.005            # standing loss per hour of stored heat
    tes_eta: float = 0.98                # charge and discharge each
    tes_hours: float = 4.0               # max charge/discharge power = kWh / 4
    hp_cap_th: float = 500.0             # kW_th heat pump, fixed hardware
    hp_t_sup: float = 85.0               # degC process-heat supply
    hp_carnot_frac: float = 0.45
    hp_cop_max: float = 4.5
    hp_ramp: float = 0.5                 # fraction of capacity per hour
    orc_ramp: float = 0.3                # fraction of rated ORC output per hour
    boiler_eff: float = 0.90
    boiler_cap_th: float = 1200.0
    grid_import_cap: float = 2500.0      # kW connection
    grid_export_cap: float = 600.0       # kW
    # ---- capex (USD) --------------------------------------------------------------------
    rate: float = 0.08
    pv_capex: float = 550.0              # USD/kWp, ASSUMPTION
    pv_life: int = 25
    pv_om: float = 0.015
    bess_capex: float = 250.0            # USD/kWh installed, ASSUMPTION
    bess_life: int = 15
    bess_om: float = 0.015
    tes_capex: float = 20.0              # USD/kWh_th, ASSUMPTION (insulated hot-water tank)
    tes_life: int = 25
    tes_om: float = 0.01
    hp_capex: float = 450.0              # USD/kW_th
    hp_life: int = 20
    hp_om: float = 0.02
    orc_capex: float = 3500.0            # USD/kW_net, ASSUMPTION (small waste-heat ORC)
    orc_life: int = 20
    orc_om: float = 0.03
    orc_rated: float = 154.0             # kW_net at 35 degC, full flue gas (model design point)

    def price_el(self, hour_of_day):
        import numpy as np
        h = np.asarray(hour_of_day)
        peak = np.isin(h, self.peak_hours)
        p = np.where(peak, self.tariff_peak_pkr, self.tariff_off_pkr) / self.usd_pkr
        return p * self.tariff_scale

    @property
    def sell_price(self):
        return self.buyback_pkr / self.usd_pkr * self.buyback_scale

    @property
    def gas_price(self):
        return self.gas_usd_kwh * self.gas_scale

    def annual_capex(self, kwp, bess_kwh, tes_kwh, with_orc=True, with_hp=True):
        r = self.rate
        a = kwp * self.pv_capex * (crf(r, self.pv_life) + self.pv_om)
        a += bess_kwh * self.bess_capex * (crf(r, self.bess_life) + self.bess_om)
        a += tes_kwh * self.tes_capex * (crf(r, self.tes_life) + self.tes_om)
        if with_hp:
            a += self.hp_cap_th * self.hp_capex * (crf(r, self.hp_life) + self.hp_om)
        if with_orc:
            a += self.orc_rated * self.orc_capex * (crf(r, self.orc_life) + self.orc_om)
        return a
