# Microgrid assumptions (every number is in `src/microgrid/params.py` and `data.py`)

**Read this before quoting any result.** Nothing below is measured site data.

| Item | Value | Status |
|---|---|---|
| Weather | Synthetic Multan-like year: pvlib clear-sky x stochastic clearness index, monthly temperature climatology typed from general knowledge + AR(1) anomalies. About 1,880 kWh/m2 GHI, 1,555 kWh/kWp, T_max about 47.6 C | PVGIS was unreachable from the build environment. **Replace with a PVGIS TMY before submitting** (`data.load_pvgis_csv` is a stub) |
| Electrical load | 220 + 380 u + 9 (T-25)+ (0.5+0.5u) kW, range about 220-800 kW | Synthetic plant: u = production level (shifts, Sunday, 10-day shutdown) |
| Thermal load | (200 + 450 u)(1 + 0.004 (20-T)+) kWth, 200-700 | Synthetic |
| Flue gas | flow fraction = u, T = 250 + 85u (max 335 C), ORC off below 30 % flow | Scaled from the Park et al. pilot furnace (4.62 kg/s, 335 C) |
| Tariff | B-3 peak PKR 35.68, off-peak PKR 23.67 per kWh, peak 18-22 h | Reported by propakistani.pk (Feb 2026); the peak window is my assumption. No demand (MDI) charge modelled |
| Export | PKR 10/kWh, cap 600 kW | Reported net-metering buy-back; the cap is my assumption |
| FX | 280 PKR/USD | Assumption |
| Gas | USD 0.032/kWh fuel (about 9.4 USD/MMBtu) | Assumption |
| Grid CO2 | 0.244 kg/kWh (average, no export credit) | Our World in Data 2025, read as 244 g/kWh (the page text is ambiguous). A marginal factor would be higher |
| Capex | PV 550 USD/kWp, BESS 250 USD/kWh, TES 20 USD/kWh_th, HP 450 USD/kWth, ORC 3,500 USD/kW; 8 % discount rate; OM 1-3 % | Assumptions, not quotes |
| ORC | Fixed hardware designed at 35 C on the full flue gas (condenser UA frozen); condensing T floats; PR cut when evaporator would go supercritical | Our model; quasi-steady, evaporator re-sized per condition (optimistic at part load) |
| Dispatch | LP (no binaries), 24-h blocks with cyclic storage, perfect foresight | Exactly separable per day; no inter-day or seasonal storage |
| Not modelled | ORC condenser heat recovery, absorption cooling, BESS degradation beyond a throughput cost, HP min load, demand charges, grid outages | Future work |
