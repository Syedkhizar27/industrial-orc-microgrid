# Integrated Modelling, Scale-Up and Techno-Economic Optimisation of an ORC-Based Industrial Multi-Energy Microgrid

**Project author:** Syed Khizar Zubair  
**Supervisor:** Dr. Syed Mujahid Abbas  
**Institution:** College of Electrical and Mechanical Engineering (CEME), National University of Sciences and Technology (NUST), Pakistan

This repository contains the computational models, scripts, notebook, test suite, input data, generated results, figures and project report for an industrial multi-energy microgrid study integrating an Organic Rankine Cycle (ORC) for waste-heat recovery with solar PV, battery storage and thermal energy technologies.

> **Project report:** [Download the complete project report (PDF)](report/ORC_Industrial_Multi_Energy_Microgrid_Project_Report.pdf)

## Project overview

The work is organised in two connected parts.

### Part I — ORC modelling, pilot reproduction and industrial scale-up

A regenerative ORC using R1336mzz(Z) is modelled using CoolProp. The model is benchmarked against the published 50 kW-class pilot reported by Park et al. and then extended to the full industrial flue-gas source with an air-cooled condenser. The ORC study includes:

- Reproduction of the published pilot design point and comparison of the twelve cycle states.
- Scale-up from the pilot flue-gas slice to the full flue-gas source of 4.62 kg/s at 335 °C.
- Regenerator, evaporator, condenser and fan-power modelling.
- Hot-climate design analysis and subcritical pressure-ratio constraints.
- Comparison of five working fluids under a common turbine-inlet temperature cap.
- Latin-hypercube uncertainty analysis and a fixed-hardware off-design performance table.

### Part II — Industrial multi-energy microgrid integration

The ORC performance table is coupled to an hourly energy-management and sizing model. The model represents an electrical bus with PV, ORC, battery energy storage (BESS) and grid import/export, alongside a thermal bus with an air-source heat pump, gas boiler and hot-water thermal energy storage (TES).

The microgrid analysis includes:

- Hourly dispatch formulated as a linear programme.
- Multi-objective PV, battery and thermal-storage sizing using NSGA-II.
- Annualised-cost and CO₂-emissions comparisons.
- Hot-climate, tariff, resource and forecast-error stress tests.
- Sensitivity analysis and an ORC capital-cost break-even assessment.

## System configuration

![ORC system schematic](results/fig_system_diagram.png)

The ORC converts industrial furnace waste heat into electrical power. Its output is represented in the microgrid dispatch model alongside PV generation, battery storage, grid exchange and thermal-system components.

## Modelling workflow

![ORC modelling workflow](results/fig_model_flowchart.png)

The ORC model is first benchmarked against the published pilot design point. The heat-source-matched model is then used for scale-up, design studies, uncertainty analysis and generation of the fixed-hardware off-design table. The off-design table is subsequently used by the annual microgrid dispatch and sizing routines.

## Selected results

### ORC model and scale-up

The project report gives the following principal model results:

| Case / metric | Result |
|---|---:|
| Maximum deviation in ORC state temperature against the reference pilot | 0.15 K |
| Maximum deviation in state enthalpy against the reference pilot | 0.21 kJ/kg |
| Difference in reported powers, efficiencies and duties against the pilot design point | Within 0.25% |
| Pilot-slice net output with dry cooling at 35 °C ambient | 47.0 kW |
| Full-flue-gas net output using pilot cycle settings at 35 °C ambient | 153.6 kW |
| Re-optimised net output at the same total UA | 168.5 kW |

The figures are model results benchmarked at the published design point; the scale-up and off-design predictions are computational results, not measurements from a new industrial installation.

### Microgrid optimisation — synthetic case study

The microgrid uses a synthetic Multan-like weather and demand profile with assumed equipment costs and operating inputs. The results below therefore illustrate the modelled scenario and should not be interpreted as measured savings or a forecast for a specific plant.

| Scenario | Annualised cost (kUSD/year) | Annual CO₂ (tonnes/year) |
|---|---:|---:|
| Grid + boiler baseline | 636.1 | 2,344 |
| Minimum-cost design with ORC | 523.9 | 1,175 |
| Knee design with ORC | 577.2 | 767 |
| Minimum-CO₂ design with ORC | 715.8 | 633 |

The minimum-cost design is 17.6% lower in annualised cost and 50% lower in CO₂ emissions than the grid-plus-boiler baseline in this synthetic case. The knee design is approximately 9% lower in cost and 67% lower in CO₂ emissions than the baseline.

![Microgrid cost and emissions Pareto fronts](results/microgrid/fig_pareto.png)

### Dispatch and climate stress analysis

![Illustrative 48-hour microgrid dispatch](results/microgrid/fig_dispatch_hot_48h.png)

![Hot-climate stress-test results](results/microgrid/fig_stress_hot.png)

The climate stress tests distinguish the ORC's hot-hour output derating from its annual energy contribution. The report also evaluates the effects of tariff, resource and forecast uncertainty.

## Repository structure

```text
.
├── README.md
├── report/
│   └── ORC_Industrial_Multi_Energy_Microgrid_Project_Report.pdf
├── src/
│   ├── orc/                  # ORC cycle, properties and component models
│   └── microgrid/             # Dispatch, sizing, storage, PV and ORC surrogate
├── scripts/                   # Numbered modelling and analysis workflows
├── notebooks/
│   └── microgrid_dispatch_sizing.ipynb
├── tests/                     # Automated model and system tests
├── data/                      # Reference-pilot data tables
├── results/
│   ├── *.png, *.csv           # ORC figures and numerical outputs
│   └── microgrid/             # Microgrid figures, tables and surrogate outputs
├── requirements.txt
├── environment.yml
├── decisions_log.md            # Modelling decisions and assumptions
├── microgrid_assumptions.md    # Synthetic inputs and model assumptions
├── microgrid_report.md         # Detailed microgrid results
├── literature_review.md
├── citation_verification.md
└── paper_outline.md
```

## Getting started

### 1. Create the Python environment

The project uses Python 3.11. With Anaconda or Miniconda:

```bash
conda env create -f environment.yml
conda activate orc
```

Alternatively, create a Python 3.11 environment and install the dependencies:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Set the source path

From the repository root, set `PYTHONPATH` so Python can import the packages in `src/`.

```bash
# Windows PowerShell
$env:PYTHONPATH = "src"

# Windows Command Prompt
set PYTHONPATH=src

# macOS/Linux
export PYTHONPATH=src
```

### 3. Run the tests

```bash
python -m pytest -q tests
```

### 4. Reproduce the ORC analyses

Run the scripts from the repository root, in sequence:

```bash
python scripts/01_validate_design_point.py
python scripts/02_sweeps_fig6_8.py
python scripts/03_heat_source_matched.py
python scripts/04_hot_climate.py
python scripts/05_pareto_fluids.py --cap=150
python scripts/06_sensitivity.py
python scripts/07_subcritical_headroom.py
python scripts/08_make_diagrams.py
```

### 5. Run the microgrid analyses

```bash
python scripts/10_build_orc_surrogate.py
python scripts/11_dispatch_baseline.py
python scripts/12_sizing_pareto.py
python scripts/13_stress_tests.py
python scripts/14_sensitivity.py
```

The interactive workflow is also available in `notebooks/microgrid_dispatch_sizing.ipynb`. Generated tables, figures and logs are stored under `results/`.

## Assumptions, limitations and interpretation

Please read [`microgrid_assumptions.md`](microgrid_assumptions.md) and [`decisions_log.md`](decisions_log.md) before interpreting or reusing the numerical results.

Key limitations include:

- The microgrid weather, electrical and thermal demand profiles are synthetic; they are not measured data from a named industrial facility.
- Equipment capital costs, gas price, exchange rate and several operating assumptions are assumed inputs rather than supplier quotations.
- The microgrid dispatch uses daily cyclic storage and perfect foresight within each day; seasonal and inter-day storage are not represented.
- The ORC off-design model is quasi-steady. The evaporator is re-sized for each operating condition, which may be optimistic at part load; start-up and shutdown dynamics are not modelled.
- ORC component efficiencies are held constant, and the total-UA metric is a preliminary heat-exchanger size/cost proxy rather than a detailed capital-cost model.
- ORC condenser heat recovery, absorption cooling, demand charges and grid outages are not included.
- Some working-fluid stability limits require further independent verification.

Accordingly, the microgrid results demonstrate the modelling method and scenario trends; they are not validated site predictions.

## Main reference

J. H. Park, J. Kim and J. G. Kwon, “50 kWe R1336mzz(Z) ORC power generation system for industrial waste heat recovery: system design and commissioning test results,” *Energy*, vol. 323, 2025, article 135698. [https://doi.org/10.1016/j.energy.2025.135698](https://doi.org/10.1016/j.energy.2025.135698).

Other references and citation-verification notes are maintained in the project files. Please consult the original publications before reusing individual literature claims.

## Project files and reproducibility

The repository includes the Python implementation, analysis scripts, notebook, reference input tables, automated tests, generated CSV/PNG outputs, assumptions logs and the project report PDF. The numerical results should be interpreted together with the assumptions and limitations documented above.
