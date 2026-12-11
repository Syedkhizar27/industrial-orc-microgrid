import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import numpy as np
import pytest
from microgrid.params import Params
from microgrid.setup import build_inputs, surrogate
from microgrid.dispatch import DispatchLP, IMP, BOIL, SB, ST, PV, ORC
from microgrid.sizing import Designer

p = Params()
inp, w, u, g = build_inputs(p)
LP = DispatchLP(inp, p, np.arange(365))


def test_surrogate_matches_design_point():
    sg = surrogate()
    assert abs(sg.power(35.0, 1.0, 335.0) - 153.6) < 1.0          # same cycle as scripts 03/04


def test_surrogate_monotone_in_ambient_and_off_below_min_flow():
    sg = surrogate()
    T = np.linspace(10, 50, 17)
    P = sg.power(T, np.ones_like(T), np.full_like(T, 335.0))
    assert np.all(np.diff(P) <= 0.1)            # flat below ~20 degC (0.04 kW wiggle from the ITD solve), falling above
    assert P[-1] < P[4] - 10
    assert sg.power(30.0, 0.2, 335.0) == 0.0


def test_energy_balances_close():
    s = LP.solve(1000, 1000, 2000)
    assert s.balance_residuals() < 1e-6


def test_baseline_cost_matches_hand_calculation():
    s = LP.solve(0, 0, 0, with_orc=False, with_hp=False)
    hand = (inp.L_el * p.price_el(inp.hour)).sum() + inp.Q_th.sum() / p.boiler_eff * p.gas_price
    assert abs(s.summary()["opex"] - hand) / hand < 1e-6


def test_storage_within_bounds_and_cyclic():
    s = LP.solve(1000, 1000, 2000)
    assert s.x[..., SB].min() >= p.bess_soc_min * 1000 - 1e-6 and s.x[..., SB].max() <= p.bess_soc_max * 1000 + 1e-6
    assert s.x[..., ST].max() <= 2000 + 1e-6
    assert (s.x[..., PV] <= 1000 * LP.pv_cf + 1e-6).all() and (s.x[..., ORC] <= LP.orc_av + 1e-6).all()


def test_more_storage_never_costs_more_opex():
    a = LP.solve(1000, 0, 0).summary()["opex"]
    b = LP.solve(1000, 1000, 2000).summary()["opex"]
    assert b <= a + 1e-6


def test_representative_days_error_small():
    D = Designer(inp, p, u, k=30)
    a, b = D.evaluate(1200, 1500, 3000), D.evaluate(1200, 1500, 3000, full=True)
    assert abs(a["total"] - b["total"]) / b["total"] < 0.01


def test_storage_models_match_lp_and_pvgis_loader(tmp_path):
    from microgrid.storage_models import bess_step, tes_step, hp_cop
    from microgrid.dispatch import cop_hp, BCH, BDIS, TCH, TDIS
    from microgrid.data import load_pvgis_csv
    s = LP.solve(1000, 1000, 2000)
    sb = s.x[0, :, SB]
    nxt = bess_step(sb[:-1], s.x[0, 1:, BCH], s.x[0, 1:, BDIS], p)
    assert np.allclose(nxt, sb[1:], atol=1e-6)
    st = s.x[0, :, ST]
    assert np.allclose(tes_step(st[:-1], s.x[0, 1:, TCH], s.x[0, 1:, TDIS], p), st[1:], atol=1e-6)
    assert np.allclose(hp_cop(inp.T_amb, p), cop_hp(inp.T_amb, p))
    # PVGIS-format file round trip (leap year with 29 Feb)
    import pandas as pd
    t = pd.date_range("2020-01-01", periods=8784, freq="h")
    body = "\n".join(f"{x:%Y%m%d}:{x:%H}10,{300 + i % 7:.2f},{250 + i % 5:.2f},{20 + (i % 24) / 2:.1f},2.0,0" for i, x in enumerate(t))
    f = tmp_path / "pvgis.csv"
    f.write_text("Latitude (decimal degrees):\t30.2\nElevation (m):\t122\n\ntime,G(i),H_sun,T2m,WS10m,Int\n" + body +
                 "\n\nG(i): Global irradiance on the inclined plane (plane-of-array irradiance) (W/m2)\n")
    w2 = load_pvgis_csv(str(f))
    assert len(w2) == 8760 and set(w2.columns) == {"ghi", "poa", "t_amb"}
