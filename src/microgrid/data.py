"""Synthetic but climatologically plausible hourly data for an industrial site (Multan-like).

PVGIS was not reachable from the build environment, so irradiance and temperature are generated
(pvlib clear-sky x stochastic clear-sky index, monthly temperature climatology + AR(1) anomalies).
`load_pvgis_csv` swaps in real PVGIS hourly data without touching anything else.
"""
import io
import numpy as np, pandas as pd
import pvlib
from .pv_model import pv_cf  # noqa: F401  (re-exported)

# approximate monthly mean temperature (degC) and mean clear-sky index for the Multan area,
# typed from general climate knowledge (NOT from a dataset): replace with PVGIS TMY for the paper
T_MONTH = np.array([12.5, 15.5, 21.0, 27.0, 32.5, 35.0, 34.0, 33.0, 31.0, 26.0, 19.0, 13.5])
KC_MONTH = np.array([0.90, 0.92, 0.94, 0.95, 0.93, 0.88, 0.76, 0.78, 0.92, 0.95, 0.93, 0.90])
DIURNAL_HALF = np.array([7.0, 7.5, 8.0, 8.5, 8.5, 8.0, 6.0, 6.0, 7.0, 8.0, 8.0, 7.0])


def hourly_index(year=2025):
    return pd.date_range(f"{year}-01-01", periods=8760, freq="h")


def synth_weather(p, seed=1, year=2025, dT_shift=0.0):
    """Return DataFrame [ghi, dni, dhi, poa, t_amb] for 8760 hours."""
    rng = np.random.default_rng(seed)
    idx = hourly_index(year)
    loc = pvlib.location.Location(p.lat, p.lon, tz="Asia/Karachi", altitude=p.alt)
    cs = loc.get_clearsky(idx.tz_localize("Asia/Karachi", nonexistent="shift_forward"), model="simplified_solis",
                          aod700=0.15, precipitable_water=1.5)
    cs.index = idx
    doy = idx.dayofyear.values - 1
    month = idx.month.values - 1
    # daily clear-sky index with AR(1) persistence
    nd = 365
    kc_d = np.zeros(nd); e = 0.0
    for d in range(nd):
        e = 0.55 * e + rng.normal(0, 0.12)
        kc_d[d] = np.clip(KC_MONTH[month[24 * d]] + e, 0.15, 1.0)
    kc = np.repeat(kc_d, 24)
    ghi = cs["ghi"].values * kc * np.clip(1 + rng.normal(0, 0.04, 8760), 0.8, 1.2)
    ghi = np.minimum(ghi, cs["ghi"].values)
    # temperature: monthly mean + AR anomaly + diurnal cycle peaking at 15:00
    anom_d = np.zeros(nd); a = 0.0
    for d in range(nd):
        a = 0.75 * a + rng.normal(0, 1.8)
        anom_d[d] = a
    # smooth seasonal mean
    t_m = np.interp(np.arange(8760) / 24.0, (np.arange(12) + 0.5) * 30.4, T_MONTH, period=365)
    half = np.interp(np.arange(8760) / 24.0, (np.arange(12) + 0.5) * 30.4, DIURNAL_HALF, period=365)
    hod = idx.hour.values
    t_amb = t_m + np.repeat(anom_d, 24) + half * np.cos(2 * np.pi * (hod - 15) / 24) + dT_shift
    # plane-of-array
    ts = idx.tz_localize("Asia/Karachi", nonexistent="shift_forward")
    sp = loc.get_solarposition(ts)
    erbs = pvlib.irradiance.erbs(ghi, sp.zenith.values, doy + 1)
    dni, dhi = np.asarray(erbs["dni"]), np.asarray(erbs["dhi"])
    poa = pvlib.irradiance.get_total_irradiance(p.tilt, 180.0, sp.apparent_zenith.values, sp.azimuth.values,
                                                dni, ghi, dhi, albedo=0.25)["poa_global"]
    df = pd.DataFrame({"ghi": ghi, "poa": np.nan_to_num(poa), "t_amb": t_amb}, index=idx)
    return df


def load_pvgis_csv(path, p=None, year=2025):
    """Read a PVGIS hourly 'seriescalc' CSV and return the same frame as synth_weather (ghi, poa, t_amb).

    Download from PVGIS (Hourly data, 'Slope' = tilt used here, azimuth 0 = south, 'Radiation components' ticked
    if you want G(h)). Needs columns time, G(i) (plane-of-array) and T2m. A leap-year file is cut to 8,760 rows.
    """
    with open(path) as fh:
        lines = fh.read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("time,"))
    end = next((i for i in range(start + 1, len(lines)) if not lines[i].strip() or not lines[i][:4].isdigit()), len(lines))
    d = pd.read_csv(io.StringIO("\n".join(lines[start:end])))
    t = pd.to_datetime(d["time"], format="%Y%m%d:%H%M")
    d = d[~((t.dt.month == 2) & (t.dt.day == 29))].reset_index(drop=True)
    if len(d) != 8760:
        raise ValueError(f"expected 8760 hourly rows after dropping 29 Feb, got {len(d)}")
    poa = d["G(i)"].astype(float).values
    ghi = d["G(h)"].astype(float).values if "G(h)" in d else poa
    return pd.DataFrame({"ghi": ghi, "poa": poa, "t_amb": d["T2m"].astype(float).values}, index=hourly_index(year))


def plant_profile(seed=2, year=2025):
    """Production level u(t) in [0,1] of a continuous-process plant (furnace firing rate)."""
    rng = np.random.default_rng(seed)
    idx = hourly_index(year)
    hod, dow, doy = idx.hour.values, idx.dayofweek.values, idx.dayofyear.values
    u = np.where((hod >= 6) & (hod < 22), 1.0, 0.75)
    u = np.where(dow == 6, 0.55, u)                                    # Sunday reduced shift
    day_noise = np.repeat(np.clip(1 + rng.normal(0, 0.05, 365), 0.85, 1.1), 24)
    u = np.clip(u * day_noise, 0, 1)
    shutdown = (doy >= 170) & (doy < 180)                              # 10-day annual maintenance
    u = np.where(shutdown, 0.0, u)
    return u


def loads(weather, u, p):
    """Electrical and thermal demand (kW) and flue-gas state of the furnace."""
    T = weather["t_amb"].values
    cool = 9.0 * np.clip(T - 25.0, 0, None) * (0.5 + 0.5 * u)           # cooling / HVAC / process cooling
    L_el = 220.0 + 380.0 * u + cool
    Q_th = (200.0 + 450.0 * u) * (1 + 0.004 * np.clip(20.0 - T, 0, None))
    f_gas = u.copy()                                                  # flue-gas flow fraction
    T_gas = np.minimum(335.0, 250.0 + 85.0 * u)                       # flue-gas temperature
    T_gas = np.where(u > 0, T_gas, 150.0)
    return L_el, Q_th, f_gas, T_gas
