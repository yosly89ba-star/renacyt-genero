# -*- coding: utf-8 -*-
"""05 · Objetivo 2 (H1): modelos de Cox M1–M3 y supuesto de riesgos proporcionales (Tabla 2)."""
import pandas as pd
from lifelines import CoxPHFitter
from lifelines.statistics import proportional_hazard_test

from common import M3, Timer, design, fit_cox, get_logger, load_analytic, load_config, poblacion_riesgo, \
    save_numbers, save_table

SPECS = {"M1 · Solo género (estrato: nivel de partida)": dict(area=False, cohorte=False, inst=False),
         "M2 · + área OCDE y cohorte": dict(area=True, cohorte=True, inst=False),
         "M3 · + institución (efectos fijos) y origen 2018": M3}


def main():
    cfg = load_config()
    log = get_logger("05_cox", cfg)
    S = poblacion_riesgo(load_analytic(cfg))
    rows, modelos = [], {}
    for name, kw in SPECS.items():
        with Timer(log, name):
            modelos[name], r = fit_cox(S, cfg, **kw)
        rows.append({"modelo": name, **r})
        log.info("%s: HR=%.3f [%.3f–%.3f] p=%.2e", name, r["HR"], r["lo"], r["hi"], r["p"])
    tab = pd.DataFrame(rows)
    save_table(cfg, tab, "05_tabla2_cox")

    c3 = modelos[list(SPECS)[-1]]
    co = c3.summary[["exp(coef)", "exp(coef) lower 95%", "exp(coef) upper 95%", "p"]]
    co.columns = ["HR", "IC95_inf", "IC95_sup", "p"]
    save_table(cfg, co[~co.index.str.startswith("inst_")].reset_index(), "05_cox_M3_coeficientes")
    save_table(cfg, co[co.index.str.startswith("inst_")].reset_index(), "05_cox_M3_efectos_institucion")

    # supuesto de riesgos proporcionales (residuos de Schoenfeld; sin errores agrupados)
    with Timer(log, "Prueba de riesgos proporcionales"):
        X = design(S, cfg, **M3).drop(columns="inst_grp")
        c_np = CoxPHFitter(penalizer=cfg["cox"]["penalizer"]).fit(X, "tiempo", "evento", strata=["nivel0"])
        ph = proportional_hazard_test(c_np, X, time_transform="rank").summary
    ph = ph.rename(columns={"test_statistic": "estadistico"})[["estadistico", "p"]]
    save_table(cfg, ph.reset_index(names="variable"), "05_supuesto_riesgos_proporcionales")
    viol = ph[ph.p < 0.05]
    log.info("Schoenfeld · mujer: estadístico=%.2f p=%.3f", ph.loc["mujer", "estadistico"], ph.loc["mujer", "p"])
    log.info("Covariables que violan el supuesto (p<0,05): %s", viol.index.tolist())

    m = tab.set_index("modelo")
    save_numbers(cfg, {"hr_m1": m.HR.iloc[0], "hr_m1_lo": m.lo.iloc[0], "hr_m1_hi": m.hi.iloc[0],
                       "hr_m2": m.HR.iloc[1], "hr_m2_lo": m.lo.iloc[1], "hr_m2_hi": m.hi.iloc[1],
                       "hr_m3": m.HR.iloc[2], "hr_m3_lo": m.lo.iloc[2], "hr_m3_hi": m.hi.iloc[2], "hr_m3_p": m.p.iloc[2],
                       "pct_menos_m3": 100 * (1 - m.HR.iloc[2]), "concordancia_m3": c3.concordance_index_,
                       "ph_mujer_p": ph.loc["mujer", "p"], "ph_n_violan": len(viol)})
    log.info("Listo: Tabla 2 (05_tabla2_cox) y supuesto PH")


if __name__ == "__main__":
    main()
