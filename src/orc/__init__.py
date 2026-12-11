"""Regenerative ORC model (R1336mzz(Z) and other low-GWP fluids).

Units used everywhere: T in degC, P in bar, h in kJ/kg, s in kJ/(kg K),
power in kW, mass flow in kg/s.
"""
from .props import Fluid
from .cycle import CycleInputs, CycleResult, solve_cycle

__all__ = ["Fluid", "CycleInputs", "CycleResult", "solve_cycle"]
