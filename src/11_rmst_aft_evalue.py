# -*- coding: utf-8 -*-
"""11 · Medidas en unidades de tiempo y robustez a confusión no medida.

- RMST (tiempo medio restringido sin ascender, hasta tau años): diferencia mujeres − hombres en
  meses, IC por bootstrap. No requiere el supuesto de riesgos proporcionales.
- AFT (tiempo de falla acelerado, Weibull y log-normal) con los controles de M3: razón de tiempos.
  TR > 1 = las mujeres tardan más; responde literalmente a la pregunta del título.
- E-value (VanderWeele y Ding, 2017) para el HR de M3: fuerza mínima que debería tener una variable
  omitida (p. ej., edad o hijos), asociada tanto al género como al ascenso, para anular el efecto.
"""
import json

import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter, LogNormalAFTFitter, WeibullAFTFitter
from lifelines.utils import restricted_mean_survival_time

from common import M3, NIVEL_LAB, Timer, design, get_logger, load_analytic, load_config, path, poblacion_riesgo, \
    save_numbers, save_table

TAU = 4.0       # años; la observación máxima es ~4,7 años en ambos grupos


def rmst(t, e, tau):
    return restricted_mean_survival_time(KaplanMeierFitter().fit(t, e), t=tau)


def rmst_diff(S, tau, B=200, seed=0):
    """Diferencia de RMST (mujeres − hombres) con IC 95 % por bootstrap estratificado por género."""
    h, m = S[S.mujer == 0], S[S.mujer == 1]
    mh, mm = rmst(h.tiempo, h.evento, tau), rmst(m.tiempo, m.evento, tau)
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(B):
        hb = h.iloc[rng.integers(0, len(h), len(h))]
        mb = m.iloc[rng.integers(0, len(m), len(m))]
        bs.append(rmst(mb.tiempo, mb.evento, tau) - rmst(hb.tiempo, hb.evento, tau))
    d = mm - mh
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return dict(rmst_h=mh, rmst_m=mm, dif=d, lo=lo, hi=hi, dif_meses=12 * d, lo_meses=12 * lo, hi_meses=12 * hi,
                n=len(S), eventos=int(S.evento.sum()))


def evalue_hr(hr, common=True):
    """E-value para un HR. Con desenlace común (>15 %), se convierte a RR (VanderWeele 2017)."""
    if common:
        rr = (1 - 0.5 ** np.sqrt(hr)) / (1 - 0.5 ** np.sqrt(1 / hr))
    else:
        rr = hr
    rr = 1 / rr if rr < 1 else rr
    return rr + np.sqrt(rr * (rr - 1))


def main():
    cfg = load_config()
    log = get_logger("11_rmst_aft_evalue", cfg)
    S = poblacion_riesgo(load_analytic(cfg))

    # RMST global y por nivel de partida
    rows = [{"grupo": "Todos", **rmst_diff(S, TAU, B=cfg["remuestreo"]["bootstrap_rmst"], seed=cfg["semilla"])}]
    for lv in sorted(S.nivel0.unique()):
        sub = S[S.nivel0 == lv]
        if sub.evento.sum() >= cfg["min_eventos_subgrupo"] and sub.mujer.nunique() == 2:
            rows.append({"grupo": f"Parte en {NIVEL_LAB[lv]}", **rmst_diff(sub, TAU, B=cfg["remuestreo"]["bootstrap_rmst"], seed=cfg["semilla"])})
    R = pd.DataFrame(rows)
    save_table(cfg, R, "11_rmst")
    log.info("RMST (años sin ascender hasta %.0f años; dif = mujeres − hombres):\n%s", TAU,
             R[["grupo", "rmst_h", "rmst_m", "dif_meses", "lo_meses", "hi_meses", "n"]].round(2).to_string(index=False))

    # AFT con los controles de M3 (nivel de partida como dummies: el AFT no estratifica)
    X = design(S, cfg, **M3).drop(columns="inst_grp")
    X = X.join(pd.get_dummies(X.pop("nivel0"), prefix="niv", dtype=float).iloc[:, 1:])
    X["tiempo"] = X.tiempo.clip(lower=1 / 365.25)
    aft = []
    for name, F in (("Weibull", WeibullAFTFitter), ("Log-normal", LogNormalAFTFitter)):
        with Timer(log, f"AFT {name}"):
            m = F(penalizer=cfg["cox"]["penalizer"]).fit(X, "tiempo", "evento", robust=True)
        s = m.summary.loc[(m.summary.index.get_level_values(0)[0], "mujer")]
        aft.append({"modelo": f"AFT {name}", "TR": s["exp(coef)"], "lo": s["exp(coef) lower 95%"],
                    "hi": s["exp(coef) upper 95%"], "p": s["p"], "AIC": m.AIC_, "n": len(X)})
    A = pd.DataFrame(aft)
    A["pct_mas_tiempo"] = 100 * (A.TR - 1)
    save_table(cfg, A, "11_aft")
    log.info("AFT (TR > 1 = las mujeres tardan más):\n%s", A.round(3).to_string(index=False))
    best = A.loc[A.AIC.idxmin()]

    # E-value del HR de M3 (lee el resultado del 05)
    nums = json.loads((path(cfg, "outputs") / "numbers.json").read_text(encoding="utf-8"))
    hr, hi = nums["hr_m3"], nums["hr_m3_hi"]
    ev, ev_ci = evalue_hr(hr), evalue_hr(hi)
    E = pd.DataFrame([{"medida": "HR M3", "estimado": hr, "limite_IC_cercano_a_1": hi,
                       "E_value_estimado": ev, "E_value_IC": ev_ci}])
    save_table(cfg, E, "11_evalue")
    log.info("E-value: estimado=%.2f · límite del IC=%.2f", ev, ev_ci)

    g = R.iloc[0]
    save_numbers(cfg, {"rmst_tau": TAU, "rmst_h": g.rmst_h, "rmst_m": g.rmst_m, "rmst_dif_meses": g.dif_meses,
                       "rmst_dif_lo_meses": g.lo_meses, "rmst_dif_hi_meses": g.hi_meses,
                       "aft_mejor": best.modelo, "aft_tr": best.TR, "aft_tr_lo": best.lo, "aft_tr_hi": best.hi,
                       "aft_pct_mas": best.pct_mas_tiempo, "aft_p": best.p,
                       "evalue": ev, "evalue_ci": ev_ci})
    log.info("Listo: tablas 11_*")


if __name__ == "__main__":
    main()
