# Decisions and assumptions log

Keep adding to this file. Every assumption we make goes here so we can defend it in the paper.

## Phase 1 (design-point reproduction of Park et al., Energy 323 (2025) 135698)

| # | Decision / finding | Why |
|---|---|---|
| 1 | CoolProp (HEOS) used instead of REFPROP | Free, open. Reproduces Table 7 enthalpies of R1336mzz(Z) to within 0.01 kJ/kg |
| 2 | All 4 candidate fluids are in CoolProp: R1336mzz(Z), R1233zd(E), R1224YDZ, R1234ze(Z) | Checked with `FluidsList` |
| 3 | Pressure drops and 0.2 K per-pipe temperature drop copied from Table 7 | Needed to match states exactly |
| 4 | Turbine pressure ratio defined as P7/P8 = 18.85/1.99 = 9.47 (paper rounds to 9.5) | Table 7 values |
| 5 | Pump work: 3.42 kW in Fig. 9 equals m*(h2-h1) with 65 % efficiency. The text says 2.8 kW (Grundfos datasheet, 62 %) | Internal inconsistency in paper; we follow Fig. 9 |
| 6 | eta_motor = eta_gen = 0.97 (assumed, NOT in paper) | Gives net 52.92 vs paper 52.98 kWe. Paper's Eq. 4-5 divide pump power by the generator efficiency too; we copy this convention for reproducibility |
| 7 | Regenerator effectiveness: paper says 94 %, but Table 7 states give 86.3 % (hot-side temperature) or 61.8 % (enthalpy q/q_max). Model uses 86.3 % | The 94 % cannot be reproduced with a standard definition. Question for the authors |
| 8 | Regenerator may not condense hot side or boil cold side (duty is clamped) | Without it the model violates the second law at low pump-inlet temperature |
| 9 | Pump inlet is 4.3 K sub-cooled (45 degC at 1.75 bar, Tsat = 49.3 degC) although the text says "saturated liquid" | Visible in Table 7 |
| 10 | CORRECTION: the paper bypasses only PART of the flue gas to the pilot evaporator, so the pilot using ~333 kW of ~930 kW available is NOT a gap; it defines scale-up potential | Section 2.1.2 of the paper |
| 11 | Flue-gas composition: O2 3.5 %, CO2 11 %, N2 78 %, H2O 7.5 % (mole) assumed | Table 1 lumps water into "etc" |

## Extension (scripts 03-05): assumptions

| # | Decision | Note |
|---|---|---|
| 12 | Working-fluid flow = largest flow with evaporator pinch >= 10 K and flue-gas exit >= 120 degC | Stack limit 120 degC is our assumption (sensitivity 90-150 degC in script 03) |
| 13 | Cost proxy = total UA (evaporator + regenerator + condenser), no U values | Proper cost model is future work |
| 14 | Air-cooled condenser: condensing T = ambient + ITD, fan 150 Pa at 65 %, pump-inlet subcooling 3 K | Assumed |
| 15 | Turbine 84 %, pump 65 %, motor/gen 97 % held constant, even at 3x pilot size and PR up to 14 | Optimistic at large PR; turbine volume ratio is reported (VFR 7-15) |
| 16 | Flue-gas exergy is thermo-mechanical only, reference = ambient | No chemical or condensation exergy |
| 17 | T_max caps: only R1336mzz(Z) (200 degC, below the 215 degC quoted by Park and >225 degC by the manufacturer) has a sourced limit. R1233zd(E): Kim, Rached, Abbas (Purdue IRAC 2018, paper 2053, read in full) report isomerisation as a concern above ~150 degC sustained, but small in sealed-tube tests (<1.6 % in 14 d at 180 degC, ~9 % at 220 degC unstabilised; ~0 / <0.5 % with stabiliser) - so 200 degC is a plausible SCENARIO, not a proven limit. Other fluids unverified, hence the paper compares all fluids at a COMMON 150 degC cap (script 05 --cap=150); R1336mzz(Z) leads R1233zd(E) by 2-4 % at equal caps of 150 or 200 degC. CORRECTION: an earlier note here said the reviewer's 200 degC for R1233zd(E) "conflicts" with the source; that was based on the abstract only and overstated | Reviewer-suggested caps for R1224yd(Z) 170 and R1234ze(Z) 150 still have no source |
| 18 | Design-point, quasi-steady only: no annual yield yet | Needs the off-design model (Phase 2) |
| 19 | Finding: with the stack limit fixed, power-optimal and efficiency-optimal designs coincide (heat used is the same), so the interesting trade-off is power vs UA, not power vs efficiency | Do not claim "efficiency != power" |

## Sensitivity and literature (scripts 06-07)

| # | Decision | Note |
|---|---|---|
| 20 | Sensitivity ranges: stack limit 90-150 degC, H2O 5-17 %, pinch 5-15 K, turbine 75-88 %, pump 55-75 %, fan 100-250 Pa at 55-75 %, air rise 7-15 K, ITD 12-25 K | Ranges are my judgement, not data; 15 % of samples are infeasible and dropped |
| 21 | Subcritical limit: P5 < 0.995 Pcrit with the paper's pressure drops | Conservative simple criterion |
| 22 | Literature check was ~8 web searches at snippet level | Not a systematic review; see literature_review.md |

| 23 | Subcritical constraint stated as P5 = PR*P8 + 0.89 bar < 0.995 Pcrit with P8 = Psat(Tcond) + 0.24 bar (PR = P7/P8), not PR*Psat | Matches the code; a reviewer-suggested simpler form (PR * Pcond,sat < Pcrit) is not what the model does |
| 24 | Pump-inlet pressure: fixed 1.75 bar only to reproduce Park's sensitivity trend; scale-up and climate sections let pressure follow Tcond. Park's pilot can hold pressure via low/high-pressure inventory tanks (their Sec. 4.5), but which assumption their sensitivity study used is unknown | Do not write that the fixed-pressure case "mirrors the published design" |
| 25 | UA split: the air-cooled condenser is 59-80 % of total UA in cases B-E | Cost weighting is future work |

## Open questions for the authors (joohp@kaeri.re.kr)
1. Which definition of regenerator effectiveness gives 94 %?
2. Were the pump-inlet temperature sweeps (25/35/45 degC) run at a fixed pump-inlet pressure?
3. How was the "net power above 193 degC" criterion in Fig. 8(b) computed?
4. Raw data for Fig. 15 (commissioning test, 1 Hz logging).
