# Citation verification sheet (fill this in before citing anything)

Rule: cite a paper only after you have opened it (publisher page or PDF), copied the DOI, and checked that
the year, journal and the specific claim match. A synthesis written by an AI tool or a third party is NOT a source.

## Status of the 13 items in the pasted "Literature Search Synthesis"
| # | Item as claimed | My check (15 Oct 2026) | Your check (DOI + verified?) |
|---|---|---|---|
| 1 | Yang et al. (2026), Processes - seasonal temperature, ORC | not checked | |
| 2 | Dawo / Welzl et al. (2022), Energies - low-GWP fluids, geothermal | not checked (Dawo et al. 2021 Appl. Energy on R245fa replacements does exist) | |
| 3 | Khan et al. (2023), Int. J. Refrigeration - R1336mzz(Z) molecular dynamics | not checked | |
| 4 | Rai & Shaik (2026) - dry ACC CFD for MENA | not checked | |
| 5 | Donate Sanchez et al. (2025), Energies - ORC review | not checked | |
| 6 | Almefreji et al. (2021), Machines - solar ORC, semi-arid | not checked | |
| 7 | Witanowski (2024), Energies - ORC-VCC | not checked | |
| 8 | Valverde-Isorna et al. (2021), Energies - subcritical ORC, superheater pressure | not checked | |
| 9 | Alshammari et al. (2020), Energies - hybrid vehicles, Saudi Arabia | not checked | |
| 10 | Stoppato et al. (2026), Applied Sciences - off-design, dry condensers | searched by title: NOT FOUND | |
| 11 | Zhou et al. (2024), Energies - dual-vapor generator ORC | not checked | |
| 12 | Appell et al. (2026), Applied Thermal Engineering - 50 kW-class R1336mzz(Z) experiments | searched by title: NOT FOUND | |
| 13 | Uddin et al. (2024), Energy Conv. Manag. - evaporative pre-cooling of refrigeration condensers | not checked; it concerns refrigeration, not ORC | |

"Not found" after two searches is NOT proof that a paper does not exist. It means: verify in Google Scholar
with the exact title in quotes before trusting it. Items 10 and 12 matter most: if real, #12 is a direct
validation dataset or competitor, and #10 narrows our off-design novelty further.

## Statements in the pasted synthesis that conflict with our own numbers
* Critical pressure 2.84 MPa: CoolProp and the Park paper (Table 4) give 2.90 MPa.
* "Saturation pressure about 100-140 kPa at 40-50 degC condensing": our model gives 1.52 bar at 45 degC and
  1.79 bar at 50 degC, so it is wrong at the hot end.
* "Operating pressures below 2.2 MPa": the Park design is 1.9 MPa and our power-optimal designs reach 2.7 MPa.
* Evaporative-pad gains (20 % power, 50 % COP, 2.14-year payback) come from refrigeration condensers; they cannot be transferred to an ORC.
* The "claims" it audits (first R1336mzz(Z) study; dry cooling unviable above 40 degC; subcritical cannot be efficient;
  no annual off-design modelling) were never claims of this project.

## The novelty statement proposed in that synthesis must NOT be used yet
It promises a Stodola-ellipse sliding-pressure and fan-speed control law, hybrid evaporative pre-cooling and
thermo-economic maps. None of these are built. Claim only what is built and verified.


---
## Your completed checks (received 15 Oct 2026) and my review

| # | Your result | My review |
|---|---|---|
| 1 | Verified, Processes 2026, 14(14), 2312, DOI 10.3390/pr14142312 | I could not confirm or contradict it (my search tool does not resolve DOIs). Open the DOI yourself and check that the paper really reports "CNY 2.217 million" and "10.59 % annual efficiency" before quoting either number |
| 2 | "Verified" - but the paper you found is Zhao et al., Energies 2022, 15(17), 6230, which only CITES Dawo and Welzl | NOT verified as claimed. The item in the synthesis (R1336mzz(Z) vs R1233zd(E) in recuperative geothermal ORCs, +1-3 % power) is still unchecked. Find the actual paper, or cite Dawo et al. 2021 (Appl. Energy 288:116661, already in Park's reference [9]) instead |
| 3 | Corrected to 2022, Int. J. Refrigeration 146, 290-299 | Good catch on the year. Add the exact title and DOI |
| 4, 10, 12 | Rejected (not found) | Agree: do not cite. Say "could not be verified" in notes rather than "hallucinated" unless you are certain |
| 5, 6, 7, 9 | Verified with DOIs | Good. Still open each DOI once and confirm title and year |
| 8 | "Energies 2021 (Subcritical ORC / superheater studies)" | NOT a verification: no title and no DOI. Redo |
| 11 | "Energies 2024 / RePEc index listings" | NOT a verification: no title and no DOI. Redo |
| 13 | Real, but refrigeration, out of scope | Agree: do not cite it for ORC performance |

Open items: #1 (open the DOI), #2, #3 (DOI), #8, #11. Whoever or whatever produced the check, click each DOI and read the abstract.
