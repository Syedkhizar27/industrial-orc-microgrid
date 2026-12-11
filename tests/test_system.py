"""Tests of the heat-source-matched, air-cooled system model."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dataclasses import replace
from orc.system import SystemInputs, solve_system, default_gas

BASE = SystemInputs(T_amb=35.0)


def test_pinch_and_stack_limits_respected():
    r = solve_system(BASE)
    assert r["feasible"]
    assert r["pinch_evap"] >= BASE.dT_pinch - 1e-3
    assert r["Tg_out"] >= default_gas().T_out_min - 1e-3


def test_evaporator_duty_equals_gas_heat_release():
    r = solve_system(BASE)
    g = default_gas()
    assert abs(r["Q_evap"] - g.heat_available(r["Tg_out"])) / r["Q_evap"] < 0.01


def test_power_below_source_exergy_and_carnot():
    r = solve_system(BASE)
    g = default_gas()
    assert r["W_net"] < g.exergy_flow(35.0)
    assert r["eta_cycle"] < 1 - (BASE.T_amb + BASE.ITD + 273.15) / (BASE.T_max + 273.15)


def test_regenerator_raises_power_with_fixed_stack_limit():
    with_reg = solve_system(BASE)["W_net"]
    no_reg = solve_system(replace(BASE, eps_reg=0.0))["W_net"]
    assert with_reg > no_reg


def test_hotter_ambient_costs_power():
    a = solve_system(replace(BASE, T_amb=25.0))["W_net"]
    b = solve_system(replace(BASE, T_amb=45.0))["W_net"]
    assert a > b


def test_pilot_slice_scales_with_flow():
    r = solve_system(replace(BASE, m_fixed=1.6025))
    assert r["feasible"] and 40 < r["W_net"] < 55
