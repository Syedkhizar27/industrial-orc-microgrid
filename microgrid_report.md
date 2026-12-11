# Techno-economic dispatch and sizing of an industrial multi-energy microgrid with a dry-cooled waste-heat ORC

Project for the DENSYS 2.0 application. Built on the R1336mzz(Z) ORC model in this repo (reproduction and extension of Park et al., Energy 323 (2025) 135698).
**All site data are synthetic and all costs are assumptions** (see `microgrid_assumptions.md`). Numbers below are model results for that synthetic case, not predictions for a real plant.

## 1. System
Electrical bus: PV, ORC, BESS, grid import/export. Thermal bus: heat pump (500 kWth, air-source, COP 2-4.5), gas boiler, hot-water TES. Furnace flue gas (4.62 kg/s, 335 C at full load) feeds the ORC only. Hourly, 8,760 h, Multan-like climate (T_max 47.6 C, 370 h above 40 C).

**ORC surrogate** (`scripts/10`): 108-point table P_net(T_amb 10-50 C, flue-gas flow 30-100 %, flue-gas T 270-335 C) from the CoolProp model with the hardware frozen at the 35 C design (condenser UA 87.9 kW/K). Condensing temperature floats, pressure ratio is cut when the evaporator would go supercritical. At full gas: 158 kW (10-20 C), 154 kW (35 C), 146 kW (45 C), 140 kW (50 C) after fan power; condenser heat rejection 0.9 MWth at 50 C.

## 2. Dispatch model
Linear programme (HiGHS via scipy), 13 variables per hour: balances on both buses, BESS and TES state-of-charge with efficiencies and standing loss, bounds, ramp limits (ORC up-ramp, heat pump both ways). It is an LP, not a MILP, because nothing needs an on/off binary once ORC availability comes from the surrogate. 24-h blocks with cyclic storage make the year exactly separable (365 blocks, about 1 s). 30 representative days (k-means) reproduce full-year cost within 0.3 % and CO2 within 0.6 % (tested), so NSGA-II uses them and the final fronts are re-evaluated on all 365 days.
Checks: electrical, thermal, BESS and TES balances close to 1e-13 on a 48-h hot window and on the full year; the baseline cost matches an independent hand calculation; 17 tests pass.

## 3. Results (synthetic case)
| Case | Cost (kUSD/yr) | CO2 (t/yr) |
|---|---|---|
| S0 grid + boiler | 636.1 | 2,344 |
| S1 + heat pump | 649.0 | 1,987 |
| S2 + ORC (no PV/storage) | 620.4 | 1,723 |
| Min-cost design, with ORC (PV 2.0 MWp, almost no storage) | 523.9 | 1,175 |
| Knee design, with ORC (PV 3.1 MWp, BESS 3.9 MWh, TES 0.9 MWh) | 577.2 | 767 |
| Min-CO2 end of the front (PV 6 MWp, BESS 5 MWh) | 715.8 | 633 |

* Min-cost design is 17.6 % cheaper and emits 50 % less than the baseline; the knee design costs 9 % less and emits 67 % less. Levelised cost of delivered energy 63.5 -> 52.3 USD/MWh (min cost).
* **ORC value:** on the Pareto front the ORC (capex included, 3,500 USD/kW assumed) lowers total cost by 23-28 kUSD/yr at 1,000-1,200 t CO2 and moves the lowest reachable CO2 from 781 to 633 t/yr. At the cost minimum it is worth 11 kUSD/yr (2 %). These gains depend directly on the ORC capex assumption.
* Heat pump alone does not pay at these prices (S1 +2 %): it only helps once cheap PV hours exist.
* TES size is noisy along the front (0-3 MWh, flat objective): with a 500 kWth heat pump, one tariff peak and cheap gas, TES has little value here. Do not claim a TES optimum.
* Front ends touch the search bounds (PV 6 MWp, BESS 5 MWh) only at the extreme low-CO2 end.

## 4. Stress tests
**Hot climate (+0, +2, +4 K; up to 1,074 h above 40 C).** At full flue-gas load the dry-cooled ORC drops from 158 kW (20 C) to 146 kW (45 C) and 140 kW (50 C), about -8 to -11 %, but dispatched ORC energy over the year moves only -0.4 to -0.7 % at +4 K because cool-season hours dominate. Rating the ORC at 35 C all year would misstate annual energy by about 1-2 %, so the hot-climate penalty for this ORC is real in the hot hours but small annually. The bigger effects are on the demand side: cost rises 1.2 % (knee) to 1.5 % (no PV, no storage) at +4 K. The knee design (BESS) takes grid import in the 4 peak hours to zero at every shift, while a PV-only design imports 658-716 MWh/yr in peak hours.
**Price and resource uncertainty (60 scenarios:** tariff x0.7-1.3, buy-back x0-2, gas x0.7-1.4, PV +-5 %, flue-gas availability +-8 %). The min-cost design has the lowest mean cost (520 kUSD) and beats the baseline in 100 % of scenarios; low-CO2 designs beat it in only 25 % (min-CO2) to 90 % (CO2 about 800 t) of scenarios. Capex is not varied, so this understates risk for storage-heavy designs.
**Forecast error** (day-ahead plan on noisy PV, load and flue-gas forecasts, storage and heat-pump schedule frozen, grid and boiler absorb deviations; knee design). Total cost is 1.0 / 2.1 / 3.4 % above perfect foresight at forecast sigma 10 / 20 / 30 % (operating cost +3.6 / 7.4 / 11.8 %).

## 5. Sensitivity (script 14; sizing re-optimised for each case, ORC value = optimal cost without ORC minus with ORC)
| Change | Optimal cost (kUSD/yr) | ORC value (kUSD/yr) | PV (kWp) |
|---|---|---|---|
| Base | 522 | 11.0 | 2,026 |
| Tariff -30 % / +30 % | 436 / 583 | -8.7 / 27.6 | 1,868 / 2,596 |
| PV capex -30 % / +30 % | 483 / 555 | 5.5 / 16.0 | 2,438 / 1,621 |
| ORC capex -30 % / +30 % | 501 / 544 | 32.3 / -10.3 | 2,026 / 2,026 |
| Discount rate 6 % / 10 % | 493 / 552 | 16.3 / 5.1 | 2,168 / 1,868 |
| Gas price -30 % / +40 % | 489 / 543 | 10.5 / 11.0 | 1,965 / 2,026 |
| Export price x0 / x2 | 540 / 481 | 12.7 / 12.0 | 1,398 / 2,529 |

* **ORC break-even capex is about 4,040 USD/kW** (value 51.6, 31.3, 11.0, -9.3 kUSD/yr at 1,500, 2,500, 3,500, 4,500 USD/kW). The ORC case rests on capex and on the electricity tariff, not on gas price or the export price.
* Tariff is the dominant driver of total cost. PV size is driven by export price and PV capex.
* BESS appears only when the tariff is high or BESS capex is low; the cost-optimal design at base prices has almost no storage. The optimiser is a local search (Powell, two starts), so small storage sizes are not precisely located.

## 6. Limitations (state these in any application)
Synthetic weather and loads (PVGIS blocked here); assumed capex, gas price and FX; perfect-foresight daily LP without inter-day storage; ORC off-design is quasi-steady with the evaporator re-sized per condition (optimistic at part load) and no start-up dynamics; ORC condenser heat is not recovered; no demand charge, so peak import is not optimised; average (not marginal) grid emission factor with no export credit; ORC cycle assumptions inherited from `decisions_log.md` (turbine 84 % held constant, stack limit 120 C).

## 7. Reproduce
`python scripts/10_build_orc_surrogate.py` (20 s), `11_dispatch_baseline.py`, `12_sizing_pareto.py` (about 9 min), `13_stress_tests.py` (about 5 min), `14_sensitivity.py` (about 30 min), notebook `notebooks/microgrid_dispatch_sizing.ipynb` (runs end to end, outputs saved), `python -m pytest -q tests` (18 pass). Real data: `build_inputs(weather_csv='pvgis.csv')` reads a PVGIS hourly CSV (G(i), T2m). Needs `pip install pvlib highspy scikit-learn pymoo coolprop`.
