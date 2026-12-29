# -*- coding: utf-8 -*-
"""19 · Figuras de trayectoria inspiradas en el script de AFMD del curso.
A. Niveles ganados en promedio desde la primera calificación, por género, año a año.
B. Trayectorias individuales anónimas (escalones de nivel) de seis investigadores.
El código RENACYT se usa solo en memoria para leer el historial; no se guarda."""
import importlib.util
import numpy as np
import pandas as pd
from common import (COL_H, COL_M, GRID, INK, INK2, NIVEL_LAB, corte, get_logger, load_analytic, load_config,
                    nivel_en_fecha, poblacion_riesgo, read_reporte, save_fig, save_numbers, save_table,
                    setup_matplotlib, tramos_2021)

spec = importlib.util.spec_from_file_location("r17", __file__.replace("19_trayectorias_figuras.py", "17_respuesta_revisores.py"))
r17 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r17)


def main():
    cfg = load_config(); log = get_logger("19_trayectorias_figuras", cfg); plt = setup_matplotlib()
    CUT = corte(cfg)
    B = load_analytic(cfg)
    link, _ = r17.base_con_codigo(cfg)
    B["codigo"] = link.codigo.values
    rep, _, _ = read_reporte(cfg)
    hist = rep.drop_duplicates("codigo").set_index("codigo").historial
    S = poblacion_riesgo(B).reset_index(drop=True)
    grid = np.round(np.arange(0, 4.51, 0.25), 2)
    rows = []
    for r in S.itertuples():
        T = tramos_2021(hist[r.codigo])
        seg = max((CUT - r.t0).days / 365.25, 0)
        for k in grid[grid <= seg]:
            n = nivel_en_fecha(T, r.t0 + pd.Timedelta(days=int(round(k * 365.25))))
            if n is None:
                continue
            rows.append((r.id, r.mujer, r.cohorte, k, n - r.nivel0))
    P = pd.DataFrame(rows, columns=["id", "mujer", "cohorte", "anios", "ganados"])
    A = (P.groupby(["mujer", "anios"]).ganados.agg(["mean", "std", "count"]).reset_index())
    A["lo"] = A["mean"] - 1.96 * A["std"] / np.sqrt(A["count"]); A["hi"] = A["mean"] + 1.96 * A["std"] / np.sqrt(A["count"])
    save_table(cfg, A, "19_niveles_ganados_por_anio")
    log.info("\n%s", A[A.anios.isin([1, 2, 3, 4])].round(3).to_string(index=False))

    # ---------------- Figura A
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for m, col, lab in [(0, COL_H, "Hombres"), (1, COL_M, "Mujeres")]:
        a = A[(A.mujer == m) & (A["count"] >= 100)]
        ax.fill_between(a.anios, a.lo, a.hi, color=col, alpha=0.18, lw=0)
        ax.plot(a.anios, a["mean"], color=col, lw=2.2, marker="o", ms=3.5, label=lab)
    for k in [1, 2, 3, 4]:
        nh = int(A[(A.mujer == 0) & (A.anios == k)]["count"].iloc[0]); nm = int(A[(A.mujer == 1) & (A.anios == k)]["count"].iloc[0])
        ax.text(k, -0.12, f"{nh:,} / {nm:,}".replace(",", " "), ha="center", va="top", fontsize=7.5, color=INK2)
    ax.text(0, -0.12, "En observación\n(H / M)", ha="left", va="top", fontsize=7.5, color=INK2)
    ax.set_xlim(-0.05, 4.55); ax.set_ylim(-0.32, None)
    ax.set_xlabel("Años desde la primera calificación del reglamento 2021")
    ax.set_ylabel("Niveles ganados (promedio)")
    ax.grid(color=GRID, lw=0.6); ax.legend(frameon=False, loc="upper left")
    from matplotlib.ticker import MultipleLocator
    ax.yaxis.set_major_locator(MultipleLocator(0.25))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, p: f"{v:.2f}".replace(".", ",").replace("-", "−")))
    save_fig(cfg, fig, "fig_trayectoria_media_genero")

    # ---------------- Figura B: seis ejemplos anónimos de la cohorte 2022
    rng = np.random.default_rng(cfg["semilla"])
    C = S[(S.cohorte == 2022) & (S.nivel0 <= 3)].copy()
    C["n_asc"] = C.niveles_ganados.clip(lower=0).astype(int)
    pick = []
    for m in (0, 1):
        for na in (0, 1, 2):
            pool = C[(C.mujer == m) & (C.n_asc == na)] if na < 2 else C[(C.mujer == m) & (C.n_asc >= 2)]
            pick.append(pool.iloc[rng.integers(len(pool))])
    fig, axes = plt.subplots(2, 3, figsize=(9.6, 5.4), sharex=True, sharey=True)
    for ax, r in zip(axes.ravel(), pick):
        T = tramos_2021(hist[r.codigo]); seg = (CUT - r.t0).days / 365.25
        xs = np.linspace(0, seg, 400)
        ys = [nivel_en_fecha(T, r.t0 + pd.Timedelta(days=int(x * 365.25))) for x in xs]
        col = COL_M if r.mujer else COL_H
        ax.step(xs, ys, where="post", color=col, lw=2.2)
        if r.evento:
            ax.plot(r.tiempo, ys[min(np.searchsorted(xs, r.tiempo) + 1, len(ys) - 1)], marker="o", ms=7, mfc="white", mec=col, mew=2)
        ax.plot(seg, ys[-1], marker="|", ms=12, color=INK, mew=2)
        ax.set_title(("Mujer" if r.mujer else "Hombre") + (" · sin ascenso" if r.n_asc == 0 else (" · 1 nivel ganado" if r.n_asc == 1 else f" · {r.n_asc} niveles ganados")), fontsize=9.5)
        ax.grid(color=GRID, lw=0.6)
    axes[0, 0].set_yticks(range(1, 8)); axes[0, 0].set_yticklabels([NIVEL_LAB[k] for k in range(1, 8)])
    axes[0, 0].set_ylim(0.6, 7.4)
    for ax in axes[1]: ax.set_xlabel("Años en el registro")
    for ax in axes[:, 0]: ax.set_ylabel("Nivel")
    fig.text(0.5, -0.02, "○ primer ascenso      | fin de la observación (3/11/2026)", ha="center", fontsize=9, color=INK2)
    save_fig(cfg, fig, "fig_trayectorias_individuales")
    save_numbers(cfg, {f"tray_{('h','m')[m]}_{k}": float(A[(A.mujer == m) & (A.anios == k)]["mean"].iloc[0]) for m in (0, 1) for k in (1, 2, 3, 4)})


if __name__ == "__main__":
    main()
