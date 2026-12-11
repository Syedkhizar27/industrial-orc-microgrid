"""Run with:  pytest -q   (from the project root)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from orc import CycleInputs, solve_cycle


def test_design_point_matches_paper():
    r = solve_cycle(CycleInputs())
    assert r.feasible
    assert abs(r.eta_net * 100 - 15.91) < 0.05      # Table 8
    assert abs(r.eta_gross * 100 - 17.04) < 0.05
    assert abs(r.W_net - 52.98) < 0.3
    assert abs(r.Q_evap - 333.01) < 1.0              # Fig. 9
    assert abs(r.Q_cond - 274.35) < 1.0
    assert abs(r.Q_reg - 132.81) < 1.0


def test_energy_balance_closes():
    r = solve_cycle(CycleInputs())
    # evaporator + pump = turbine + condenser (up to small pipe-loss terms of Table 7)
    lhs = r.Q_evap + r.W_pump_hyd
    rhs = r.W_turb_shaft + r.Q_cond
    assert abs(lhs - rhs) / lhs < 0.005


def test_target_power_solver():
    r = solve_cycle(CycleInputs(m_dot=None, target_net_kW=50.0))
    assert abs(r.W_net - 50.0) < 1e-9


def test_no_second_law_violation_in_sweep():
    for Tp in (25, 45):
        for PR in (5, 9.5, 13):
            for Tm in (160, 195):
                r = solve_cycle(CycleInputs(T_pump_in=Tp, P_pump_in=1.75, pressure_ratio=PR, T_max=Tm))
                if r.feasible:
                    carnot = 1 - (Tp + 273.15) / (Tm + 273.15)
                    assert r.eta_net < carnot
