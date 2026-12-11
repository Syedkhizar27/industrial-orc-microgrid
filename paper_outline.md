# Paper outline (revised after the literature check)

**Positioning:** an application and validation study, NOT a new method (see `literature_review.md`: net-power
maximisation, climate effects, UA trade-offs and low-GWP fluid MOO are all known).

**Working title:** Scale-up of a pilot-validated R1336mzz(Z) regenerative ORC to a full industrial flue-gas source with
dry cooling in hot climates: model validation, robustness and design limits

## Contributions we can support now (computational)
1. Open, tested reproduction of Park et al. (2025): all 12 states within 0.15 K / 0.21 kJ/kg, powers and duties within 0.25 %.
2. Reproducibility findings on the source paper (to be confirmed with the authors): the 94 % regenerator effectiveness
   is not reproducible (86.3 % hot-side, 61.8 % enthalpy-based); the "45 degC pump inlet is best" ranking appears
   only at fixed pump-inlet pressure; the 193 degC net-power criterion is not reproduced.
3. Scale-up case: the full 4.62 kg/s, 335 degC flue gas supports about 154 kW (dry-cooled, 35 degC, paper cycle)
   versus about 47 kW for the pilot slice; about 169 kW after re-optimisation at equal UA.
4. Hot-climate limits: net power falls 7 % from 20 to 45 degC for fixed knobs; the paper's pressure ratio is infeasible
   above about 65 degC condensing (R1336mzz(Z)); subcritical headroom is largest for R1336mzz(Z) among five fluids.
5. Robustness: P5/median/P95 of 116/140/158 kW at 40 degC; regenerator beneficial in all samples (median +42 %).

## Must be done before submission
* Formal literature search; rewrite the novelty statement accordingly.
* Independent experimental validation (Navarro-Esbri 2017; Kontomaris 2016) or at least Fig. 15 trends.
* Annual yield with real hourly weather and fixed hardware (off-design model) - this is what would lift the paper.
* Replace placeholder fluid temperature caps; use Chemours' >225 degC stability statement for R1336mzz(Z).
* Cost model (or keep UA and justify), water-use comparison dry vs wet cooling.
* Contact authors (regenerator definition, pump-inlet pressure assumption, power criterion, Fig. 15 raw data).
* Supervisor / co-author; cite Park et al. clearly; publish code and data.

## Structure
1. Introduction  2. Reference system and validation  3. Model (cycle, pinch evaporator, air-cooled condenser, UA)
4. Optimisation and uncertainty analysis  5. Results: validation, scale-up, regenerator, ambient, subcritical headroom,
   fluids, sensitivity  6. Limitations (design-point only, UA proxy, constant efficiencies)  7. Conclusions

## Venues
Conference first (ECOS, ASME Turbo Expo / IMECE, ORC Power Systems seminar), then journal extension
(Energies, Case Studies in Thermal Engineering, Energy Conversion and Management: X; Applied Thermal Engineering is harder).
Check scope, fees and deadlines.
