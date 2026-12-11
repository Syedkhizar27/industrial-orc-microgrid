# Literature check (15 Oct 2026) - what is already known, what may be new

**Method and limits.** About eight targeted web searches, read at abstract/snippet level only. No Scopus /
Web of Science / Google Scholar search yet, so absence of prior work below means "not found", not "does not
exist". Run the query list at the end before claiming anything is new. Where a snippet did not show authors,
the entry is cited by title only.

## Sources found (open or abstract-level)
| # | Source | Relevance to us |
|---|---|---|
| 1 | Park, Kim, Kwon, *Energy* 323 (2025) 135698 | Our baseline (50 kWe R1336mzz(Z) pilot) |
| 2 | Kontomaris, Simoni, Nilsson et al., Purdue IRAC 2016, "Combined heat and power from low temperature heat: HFO-1336mzz(Z)..." | Prototype ORC, expander inlet 196 degC, condensing 60 and 80 degC |
| 3 | Chemours Opteon MZ product page | Fluid stable to more than 225 degC, GWP 2, A1 (use for the stability cap) |
| 4 | Castelli, Elsido, Scaccabarozzi, Nord, Martelli, *Front. Energy Res.* 7 (2019) 44 | ORC optimisation for aluminium waste heat, 102 fluids, HFO-1336mzz included |
| 5 | Sadek et al., *Chem. Eng. Trans.* 98 (2023) | Refinery ORC, R1234ze(Z)/R1224yd(Z), condensing 15/35/50 degC |
| 6 | "Methods of Increasing Net Work Output of ORCs for Low-Grade Waste-Heat Recovery", Purdue IRAC (iracc/1391) | Air-cooled ORC, net power maximisation, pinch model, condenser fan power |
| 7 | Korolija & Greenough, *Energies* 9 (2016) 335 | Climate effect, dry condenser vs cooling tower, regenerator, pump/fan power, 106 European sites |
| 8 | "An ORC off-design model for the search of the optimal control strategy", *Energy* 58 (2013) 97-106 | Off-design model, ambient 0-30 degC, dry condensation |
| 9 | Wang, Yuan, Yu, *Energy Built Environ.* 5 (2024) 665-682 | Off-design GA optimisation for net power |
| 10 | Yang, Gao, Ye, Hwang, Chen, *Energy* 217 (2021) | NSGA-II, low-GWP alternatives to R245fa, efficiency vs LEC, annual performance |
| 11 | Navarro-Esbri, Moles, Peris, Mota-Babiloni, Kontomaris, *Energy* 133 (2017) 79-89 | Micro-scale R1336mzz(Z) ORC test, heat sink 25-40 degC, regenerative; open accepted version at repositori.uji.es |
| 12 | SINTEF DECAGONE paper (iron and steel plant, Czech Republic) | Net power maximisation: recuperative vs not, air vs water sink, direct vs indirect evaporation |
| 13 | "Optimal design of ORC recovering LNG cold energy with finite heat exchanger size", *Energy* 217 (2021) | UA allocation among heat exchangers |
| 14 | Jia, Lei, Sun, Zhou, *Green Energy Resour.* 2 (2024) 100101 | Maximum-power operating conditions incl. condenser conductance |
| 15 | Bekiloglu, MSc thesis, Bogazici 2019 | NSGA-II, minimum conductance per net power |
| 16 | Turboden press release (2 Oct 2024); Global Cement listing | 13 MWe air-cooled cement-plant ORC at Riyadh; 10 MW WHR at Lafarge Fujairah - industry context |
| 17 | Engineering Proceedings 45 (2023) 45; Zeb et al., *RSER* (2016); Talib et al. (2024) | Pakistan: cement WHR mostly steam cycles (100-200 MW remaining potential), TEG-focused survey, textile-mill ORC |

## Claim-by-claim verdict
| Our claim | Prior work | Verdict |
|---|---|---|
| Net-power maximisation from a fixed heat source with pinch and condenser fan power | #6, #12, #14 | **Not novel** (method) |
| Regenerator vs none; air vs water sink under site constraints | #12, #7 | **Not novel** |
| Ambient / climate effect on dry-cooled ORC, auxiliary power | #7, #8, #9 | **Not novel** as a topic; Gulf / Pakistan sites and HFO fluids not found in my search |
| Power-vs-conductance (UA) trade-off | #13, #14, #15 | **Not novel** as a method |
| Multi-objective comparison of low-GWP fluids (R1233zd(E), R1224yd(Z), R1234ze(Z), R1336mzz(Z)) | #10 and others | **Not novel** as a method |
| Subcritical pressure-ratio headroom vs condensing temperature for HFO fluids; paper's PR infeasible above ~65 degC condensing (R1336mzz(Z)) | none found | **Possibly new but simple**; needs a proper search |
| Scale-up of the Park pilot to the full 4.62 kg/s flue gas (about 154 kW at 35 degC, dry-cooled) | none found | **New as a case**, not as a method |
| Reproducibility findings on Park (94 % regenerator effectiveness, "45 degC best", 193 degC power criterion) | none found | **Original, but must be checked with the authors first** |

## Honest positioning
All methods are known. The defensible contribution is an **application and validation study**: a pilot-validated
open model, applied to scale-up and hot-climate dry cooling for a low-GWP fluid, with a robustness analysis. That fits a
conference paper or a mid-tier journal (Energies, Case Studies in Thermal Engineering). A higher-tier paper needs at
least: (1) validation against independent experimental data, (2) annual yield with real weather and fixed hardware
(off-design), (3) a real cost model.

## Ranked ideas to add real novelty
1. **Fixed-hardware off-design model + annual yield for a real site** (hourly weather, Sharjah or a Pakistani site),
   comparing design-ambient choices. Highest value; not built yet because it needs turbine/pump/condenser maps.
2. **Independent validation** against #11 (heat sink 25-40 degC) and #2, extracting their tables.
3. **Techno-economics**: replace UA by cost, include fluid price, compare LCOE.
4. **Dry vs wet cooling with water scarcity** as an explicit trade-off for Gulf sites.
5. **Transcritical or two-pressure cycles** for the 335 degC source, since R1336mzz(Z) is stable beyond 225 degC (#3).

## Formal search strings to run (Scopus / Google Scholar)
* ("organic Rankine" AND ("air-cooled" OR "dry cooling") AND ("hot climate" OR "high ambient" OR "Gulf" OR "Middle East"))
* ("R1336mzz(Z)" OR "HFO-1336mzz") AND ("organic Rankine") AND ("condens*" AND "ambient")
* ("organic Rankine" AND "waste heat" AND ("Pakistan" OR "UAE" OR "Saudi")) AND ("R1233zd" OR "R1336mzz")
* ("organic Rankine") AND ("subcritical" AND "critical pressure") AND ("condensing temperature")
* ("organic Rankine") AND "off-design" AND "annual" AND "dry condenser" AND "regenerat*"


## Addendum (15 Oct 2026): third-party synthesis
A pasted synthesis (12 papers, mostly 2021-2026) could not be verified; see `citation_verification.md`. Two of its key
citations (Appell 2026, Stoppato 2026) were not found by title search. My own search additionally found established
off-design work: Zhang et al., Energies 15 (2022) 8240 (operation maps validated by experiments), Fu et al.,
Energies 7 (2014) 3684 (250 kW ORC off-design), Ibarra et al., Appl. Therm. Eng. 149 (2019) 688. Off-design ORC modelling
is therefore established; only the application (R1336mzz(Z), hot dry-cooled sites, this heat source) can be new.

## Further prior art found on 15 Oct 2026 (ambient and seasonal ORC design) - cited from abstracts only
| Source | Relevance |
|---|---|
| Read, Smith, Stosic, Kovacevic, *Energies* 9(8):614 (2016), doi 10.3390/en9080614 | Multi-variable optimisation of ORC (turbine vs twin-screw) with ambient-temperature variation, seasonal net power, about 100 kWe |
| Hu, Li, Yang, Yang, Duan, "How to design organic Rankine cycle system under fluctuating ambient temperature: A multi-objective approach" (journal not shown in my snippet) | Design under varying ambient, directly overlaps "design-ambient choice" |
| Wang, Lei, Wu (Beijing Univ. of Technology), cross-seasonal ORC performance under variable condensing conditions (journal not shown) | Seasonal condensing effect and cooling-system power |
| Song, Gu, Ren, "Parametric design and off-design analysis of ORC system" (Birmingham) | Off-design, cooling-water temperature effect, 534 kW |
| Wang, Song, Chatzopoulou (Imperial), small-scale solar ORC thermoeconomics with annual off-design simulation (London weather) | Annual simulation with real weather is established |

Consequence: design-for-ambient and annual-yield ORC studies are well established. An annual-yield build adds value only
through its application (R1336mzz(Z), hot dry-cooled industrial source, validation), not as a method.
