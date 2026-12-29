# -*- coding: utf-8 -*-
"""04 · Objetivo 1: tiempo hasta el primer ascenso por género. Kaplan-Meier + log-rank (Fig. 1)."""
import pandas as pd
from lifelines import KaplanMeierFitter
from lifelines.statistics import logrank_test

from common import COL_H, COL_M, GRID, INK, INK2, get_logger, load_analytic, load_config, poblacion_riesgo, \
    save_fig, save_numbers, save_table, setup_matplotlib


def main():
    cfg = load_config()
    log = get_logger("04_kaplan_meier", cfg)
    plt = setup_matplotlib()
    S = poblacion_riesgo(load_analytic(cfg))
    km = {}
    for m, lab in ((0, "Hombres"), (1, "Mujeres")):
        km[lab] = KaplanMeierFitter().fit(S.tiempo[S.mujer == m], S.evento[S.mujer == m], label=lab)
    tab = pd.DataFrame({lab: [100 * (1 - k.survival_function_at_times(t).iloc[0]) for t in (1, 2, 3, 4)]
                        for lab, k in km.items()}, index=[1, 2, 3, 4]).rename_axis("anios")
    tab["diferencia_pp"] = tab.Hombres - tab.Mujeres
    save_table(cfg, tab.round(2).reset_index(), "04_pct_ascendio_por_anio")
    med = {lab: k.median_survival_time_ for lab, k in km.items()}
    lr = logrank_test(S.tiempo[S.mujer == 0], S.tiempo[S.mujer == 1], S.evento[S.mujer == 0], S.evento[S.mujer == 1])
    log.info("Porcentaje que ya ascendió:\n%s", tab.round(1).to_string())
    log.info("Mediana (años): %s · log-rank chi2=%.2f p=%.2e", med, lr.test_statistic, lr.p_value)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    for lab, col in (("Hombres", COL_H), ("Mujeres", COL_M)):
        k = km[lab]; sf = k.survival_function_; ci = k.confidence_interval_
        ax.step(sf.index, 100 * (1 - sf[lab]), where="post", color=col, lw=2, label=lab)
        ax.fill_between(ci.index, 100 * (1 - ci.iloc[:, 1]), 100 * (1 - ci.iloc[:, 0]), step="post", color=col, alpha=0.15, lw=0)
    for t in (1, 2, 3, 4):
        ax.axvline(t, color=GRID, lw=0.6, zorder=0)
    for lab, dy in (("Hombres", 9), ("Mujeres", -7)):
        v = tab.loc[3, lab]
        ax.annotate(f"{v:.1f}% a los 3 años".replace(".", ","), (3, v), (3.1, v + dy), color=INK, fontsize=8,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
    ax.set_xlim(0, S.tiempo.max()); ax.set_ylim(0, 70)
    ax.set_xlabel("Años desde la primera calificación (reglamento 2021)"); ax.set_ylabel("% que ya ascendió de nivel")
    ax.legend(frameon=False, loc="upper left")
    save_fig(cfg, fig, "fig01_kaplan_meier")

    save_numbers(cfg, {"km_mediana_h": med["Hombres"], "km_mediana_m": med["Mujeres"],
                       "km_mediana_dif_meses": 12 * (med["Mujeres"] - med["Hombres"]),
                       "km_1a_h": tab.loc[1, "Hombres"], "km_1a_m": tab.loc[1, "Mujeres"],
                       "km_3a_h": tab.loc[3, "Hombres"], "km_3a_m": tab.loc[3, "Mujeres"],
                       "logrank_chi2": lr.test_statistic, "logrank_p": lr.p_value})
    log.info("Listo: Fig. 1 y tabla 04")


if __name__ == "__main__":
    main()
