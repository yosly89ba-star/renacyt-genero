# -*- coding: utf-8 -*-
"""18 · Diferencias absolutas ajustadas (estandarización del Cox M3) a 1, 2, 3 y 4 años.
Proporción que habría ascendido si toda la población fuera de hombres o de mujeres, con las demás
características observadas; IC por bootstrap de individuos (B en config: remuestreo.bootstrap_abs)."""
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from lifelines import CoxPHFitter

from common import M3, design, get_logger, load_analytic, load_config, poblacion_riesgo, save_numbers, save_table

H = [1, 2, 3, 4]


def estandarizar(X, pen):
    c = CoxPHFitter(penalizer=pen).fit(X, "tiempo", "evento", strata=["nivel0"])
    out = {}
    for m in (0, 1):
        Z = X.drop(columns=["tiempo", "evento"]).copy()
        Z["mujer"] = m
        out[m] = 1 - c.predict_survival_function(Z, times=H).mean(axis=1).values
    return out[0], out[1]


def una(X, pen, seed):
    rng = np.random.default_rng(seed)
    Xb = X.iloc[rng.integers(0, len(X), len(X))].reset_index(drop=True)
    Xb = Xb.loc[:, (Xb.nunique() > 1) | Xb.columns.isin(["nivel0", "mujer"])]
    h, m = estandarizar(Xb, pen)
    return np.r_[h, m]


def main():
    cfg = load_config()
    log = get_logger("18_diferencias_absolutas", cfg)
    S = poblacion_riesgo(load_analytic(cfg))
    X = design(S, cfg, **M3).drop(columns="inst_grp").reset_index(drop=True)
    pen = cfg["cox"]["penalizer"]
    h, m = estandarizar(X, pen)
    B = cfg["remuestreo"].get("bootstrap_abs", 500)
    R = np.array(Parallel(n_jobs=-1)(delayed(una)(X, pen, cfg["semilla"] + b) for b in range(B)))
    rh, rm = R[:, :4], R[:, 4:]
    rows = []
    for i, t in enumerate(H):
        d = 100 * (rm[:, i] - rh[:, i])
        rows.append({"anios": t, "hombres_pct": 100 * h[i], "mujeres_pct": 100 * m[i], "dif_pp": 100 * (m[i] - h[i]),
                     "dif_lo": np.percentile(d, 2.5), "dif_hi": np.percentile(d, 97.5)})
    T = pd.DataFrame(rows)
    save_table(cfg, T, "18_diferencias_absolutas_ajustadas")
    log.info("B = %d\n%s", B, T.round(2).to_string(index=False))
    save_numbers(cfg, {f"abs_{r.anios}_{k}": getattr(r, k) for r in T.itertuples()
                       for k in ("hombres_pct", "mujeres_pct", "dif_pp", "dif_lo", "dif_hi")} | {"abs_B": B})


if __name__ == "__main__":
    main()
