# -*- coding: utf-8 -*-
"""12 · Heterogeneidad con pruebas formales (en lugar de solo comparar subgrupos).

- Pruebas de razón de verosimilitud (LR) en el Cox M3: mujer × área, mujer × nivel de partida y
  mujer × tramo de tiempo (datos divididos en episodios 0–1, 1–2 y 2+ años).
- Corrección de Holm sobre los p-valores de los subgrupos del script 06.
- Robustez adicional: Cox estratificado por nivel de partida × institución.
"""
import numpy as np
import pandas as pd
from lifelines import CoxPHFitter, CoxTimeVaryingFitter
from scipy import stats
from statsmodels.stats.multitest import multipletests

from common import M3, Timer, design, get_logger, load_analytic, load_config, out_dir, poblacion_riesgo, \
    save_numbers, save_table


def lr(ll0, ll1, df):
    s = 2 * (ll1 - ll0)
    return s, stats.chi2.sf(s, df)


def main():
    cfg = load_config()
    log = get_logger("12_interacciones", cfg)
    pen = cfg["cox"]["penalizer"]
    S = poblacion_riesgo(load_analytic(cfg))
    X = design(S, cfg, **M3).drop(columns="inst_grp").reset_index(drop=True)

    with Timer(log, "Cox M3 sin interacciones"):
        ll0 = CoxPHFitter(penalizer=pen).fit(X, "tiempo", "evento", strata=["nivel0"]).log_likelihood_
    tests = []
    # mujer × área
    A = [c for c in X.columns if c.startswith("area_")]
    Xa = X.copy()
    for c in A:
        Xa[f"m_{c}"] = Xa.mujer * Xa[c]
    with Timer(log, "mujer × área"):
        ll1 = CoxPHFitter(penalizer=pen).fit(Xa, "tiempo", "evento", strata=["nivel0"]).log_likelihood_
    tests.append(("mujer × área OCDE", len(A), *lr(ll0, ll1, len(A))))
    # mujer × nivel de partida (el nivel es estrato; la interacción sí se estima)
    niv = sorted(X.nivel0.unique())[1:]
    Xn = X.copy()
    for lv in niv:
        Xn[f"m_niv{lv}"] = Xn.mujer * (Xn.nivel0 == lv)
    with Timer(log, "mujer × nivel de partida"):
        ll1 = CoxPHFitter(penalizer=pen).fit(Xn, "tiempo", "evento", strata=["nivel0"]).log_likelihood_
    tests.append(("mujer × nivel de partida", len(niv), *lr(ll0, ll1, len(niv))))
    # mujer × tramo de tiempo (episodios)
    cortes = cfg["tramos_anios"] + [np.inf]
    ep = []
    Xi = X.assign(id=np.arange(len(X)))
    for j, (a, b) in enumerate(zip(cortes[:-1], cortes[1:])):
        sub = Xi[Xi.tiempo > a].copy()
        sub["start"], sub["stop"] = a, np.minimum(sub.tiempo, b)
        sub["ev"] = np.where(sub.tiempo <= b, sub.evento, 0)
        sub["tramo"] = j
        ep.append(sub)
    E = pd.concat(ep, ignore_index=True).drop(columns=["tiempo", "evento"])
    for j in range(1, len(cortes) - 1):
        E[f"m_tramo{j}"] = E.mujer * (E.tramo == j)
    base_cols = [c for c in E.columns if not c.startswith("m_tramo") and c != "tramo"]
    with Timer(log, "mujer × tramo (episodios)"):
        c0 = CoxTimeVaryingFitter(penalizer=pen).fit(E[base_cols], id_col="id", event_col="ev", start_col="start",
                                                     stop_col="stop", strata=["nivel0"])
        c1 = CoxTimeVaryingFitter(penalizer=pen).fit(E.drop(columns="tramo"), id_col="id", event_col="ev",
                                                     start_col="start", stop_col="stop", strata=["nivel0"])
    k = len(cortes) - 2
    tests.append(("mujer × tramo de tiempo", k, *lr(c0.log_likelihood_, c1.log_likelihood_, k)))
    T = pd.DataFrame(tests, columns=["interaccion", "gl", "chi2_LR", "p"])
    save_table(cfg, T, "12_pruebas_interaccion")
    log.info("Pruebas de interacción:\n%s", T.round(4).to_string(index=False))

    # Holm sobre los subgrupos del 06
    H = pd.read_csv(out_dir(cfg, "tables") / "06_cox_por_subgrupo.csv")
    H["p_holm"] = multipletests(H.p, method="holm")[1]
    H["sig_holm"] = H.p_holm < 0.05
    save_table(cfg, H, "12_subgrupos_holm")
    log.info("Subgrupos tras Holm:\n%s", H[["grupo", "HR", "p", "p_holm"]].round(4).to_string(index=False))

    # robustez: estratos nivel × institución (sin dummies de institución)
    Xs = design(S, cfg, area=True, cohorte=True, inst=False, extra=("vino_2018",))
    with Timer(log, "Cox estratificado por nivel × institución"):
        cs = CoxPHFitter(penalizer=pen).fit(Xs, "tiempo", "evento", strata=["nivel0", "inst_grp"], robust=True)
    s = cs.summary.loc["mujer"]
    strat = {"prueba": "Estratos nivel × institución", "HR": s["exp(coef)"], "lo": s["exp(coef) lower 95%"],
             "hi": s["exp(coef) upper 95%"], "p": s["p"], "n": len(Xs), "eventos": int(Xs.evento.sum())}
    save_table(cfg, pd.DataFrame([strat]), "12_cox_estratos_institucion")
    log.info("Cox estratificado por nivel × institución: HR=%.3f [%.3f–%.3f] p=%.2e",
             strat["HR"], strat["lo"], strat["hi"], strat["p"])

    t = T.set_index("interaccion")
    save_numbers(cfg, {"int_area_p": t.loc["mujer × área OCDE", "p"], "int_nivel_p": t.loc["mujer × nivel de partida", "p"],
                       "int_tramo_chi2": t.loc["mujer × tramo de tiempo", "chi2_LR"],
                       "int_tramo_p": t.loc["mujer × tramo de tiempo", "p"],
                       "holm_significativos": "; ".join(H[H.sig_holm].grupo),
                       "hr_estratos_inst": strat["HR"], "hr_estratos_inst_lo": strat["lo"], "hr_estratos_inst_hi": strat["hi"]})
    log.info("Listo: tablas 12_*")


if __name__ == "__main__":
    main()
