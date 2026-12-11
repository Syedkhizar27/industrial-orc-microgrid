"""Shared scenario builder used by all microgrid scripts and tests."""
import numpy as np
from .params import Params
from .data import synth_weather, load_pvgis_csv, plant_profile, loads, pv_cf
from .orc_surrogate import OrcSurrogate
from .dispatch import Inputs

_SG = None


def surrogate():
    global _SG
    if _SG is None:
        _SG = OrcSurrogate()
    return _SG


def build_inputs(p=None, dT_shift=0.0, pv_scale=1.0, orc_flat_T=None, seed=1, weather_csv=None):
    """Hourly inputs for one scenario. orc_flat_T: evaluate the ORC at that fixed ambient (ignores climate)."""
    p = p or Params()
    if weather_csv:                                  # real PVGIS hourly data (G(i), T2m)
        w = load_pvgis_csv(weather_csv, p)
        w = w.assign(t_amb=w.t_amb + dT_shift)
    else:
        w = synth_weather(p, seed=seed, dT_shift=dT_shift)
    u = plant_profile()
    L, Q, f, Tg = loads(w, u, p)
    T = w.t_amb.values
    orc = surrogate().power(T if orc_flat_T is None else np.full_like(T, orc_flat_T), f, Tg)
    inp = Inputs(pv_cf(w, p) * pv_scale, orc, L, Q, T, w.index.hour.values)
    return inp, w, u, dict(f=f, Tg=Tg)
