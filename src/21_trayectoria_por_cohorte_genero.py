# -*- coding: utf-8 -*-
"""21 · Trayectoria media de toda la población en riesgo, por cohorte y género.
Para cada persona se reconstruye el nivel cada trimestre desde su primera calificación del reglamento 2021
hasta el corte, y se promedian los niveles ganados por cohorte (2022–2026) y género, con IC 95 %.
El código RENACYT se usa solo en memoria para leer el historial; no se guarda."""
import importlib.util
import numpy as np
import pandas as pd
from common import (COL_H, COL_M, GRID, INK2, corte, get_logger, load_analytic, load_config, nivel_en_fecha,
                    poblacion_riesgo, read_reporte, save_fig, save_table, setup_matplotlib, tramos_2021)

spec = importlib.util.spec_from_file_location("r17", __file__.replace("21_trayectoria_por_cohorte_genero.py", "17_respuesta_revisores.py"))
r17 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r17)


def main():
    cfg = load_config(); log = get_logger("21_trayectoria_por_cohorte_genero", cfg); plt = setup_matplotlib()
    CUT = corte(cfg)
    B = load_analytic(cfg)
    link, _ = r17.base_con_codigo(cfg)
    B["codigo"] = link.codigo.values
    rep, _, _ = read_reporte(cfg)
    hist = rep.drop_duplicates("codigo").set_index("codigo").historial
    S = poblacion_riesgo(B).reset_index(drop=True)
    grid = np.round(np.arange(0, 4.76, 0.25), 2)
    rows = []
    for r in S.itertuples():
        T = tramos_2021(hist[r.codigo])
        seg = max((CUT - r.t0).days / 365.25, 0)
        for k in grid[grid <= seg]:
            n = nivel_en_fecha(T, r.t0 + pd.Timedelta(days=int(round(k * 365.25))))
            if n is not None:
                rows.append((r.mujer, r.cohorte, k, n - r.nivel0))
    P = pd.DataFrame(rows, columns=["mujer", "cohorte", "anios", "ganados"])
    A = P.groupby(["cohorte", "mujer", "anios"]).ganados.agg(["mean", "std", "count"]).reset_index()
    se = A["std"].fillna(0) / np.sqrt(A["count"])
    A["lo"], A["hi"] = A["mean"] - 1.96 * se, A["mean"] + 1.96 * se
    save_table(cfg, A, "21_niveles_ganados_cohorte_genero")
    ncoh = S.groupby(["cohorte", "mujer"]).size().unstack()
    log.info("Personas por cohorte:\n%s", ncoh.to_string())

    cohs = [2022, 2023, 2024, 2025, 2026]
    fig, axes = plt.subplots(1, 5, figsize=(13, 3.9), sharey=True)
    for ax, c in zip(axes, cohs):
        for m, col, lab in [(0, COL_H, "Hombres"), (1, COL_M, "Mujeres")]:
            a = A[(A.cohorte == c) & (A.mujer == m) & (A["count"] >= 30)]
            ax.fill_between(a.anios, a.lo, a.hi, color=col, alpha=0.18, lw=0)
            ax.plot(a.anios, a["mean"], color=col, lw=2, label=lab)
        ax.set_title(f"Cohorte {c}\n(H = {ncoh.loc[c, 0]:,} · M = {ncoh.loc[c, 1]:,})".replace(",", " "), fontsize=9.5)
        ax.set_xlim(-0.05, 4.8); ax.set_xticks(range(0, 5))
        ax.grid(color=GRID, lw=0.6)
        ax.set_xlabel("Años en el registro", fontsize=9)
    axes[0].set_ylabel("Niveles ganados (promedio)")
    from matplotlib.ticker import MultipleLocator
    axes[0].yaxis.set_major_locator(MultipleLocator(0.25))
    axes[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, p: f"{v:.2f}".replace(".", ",")))
    axes[0].legend(frameon=False, loc="upper left")
    save_fig(cfg, fig, "fig_trayectoria_cohorte_genero")
    for c in cohs:
        for k in (1, 2, 3, 4):
            s = A[(A.cohorte == c) & (A.anios == k)].set_index("mujer")["mean"]
            if len(s) == 2:
                log.info(f"cohorte {c} año {k}: H {s[0]:.2f}  M {s[1]:.2f}")


if __name__ == "__main__":
    main()
