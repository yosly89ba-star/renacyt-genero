# -*- coding: utf-8 -*-
"""06 · Objetivo 3 (H2): ¿cuándo y dónde se concentra la brecha?
Cox M3 por tramos de tiempo, por área OCDE y por nivel de partida (Fig. 3)."""
import numpy as np
import pandas as pd

from common import COL_M, GRID, INK, INK2, M3, NIVEL_LAB, fit_cox, get_logger, load_analytic, load_config, \
    poblacion_riesgo, save_fig, save_numbers, save_table, setup_matplotlib


def main():
    cfg = load_config()
    log = get_logger("06_tramos_subgrupos", cfg)
    plt = setup_matplotlib()
    S = poblacion_riesgo(load_analytic(cfg))

    # tramos: se observa a quienes siguen en riesgo al inicio del tramo y se censura al final
    cortes = cfg["tramos_anios"] + [np.inf]
    rows = []
    for a, b in zip(cortes[:-1], cortes[1:]):
        sub = S[S.tiempo > a].copy()
        sub["evento"] = np.where(sub.tiempo <= b, sub.evento, 0)
        sub["tiempo"] = np.minimum(sub.tiempo, b)
        _, r = fit_cox(sub, cfg, **M3)
        rows.append({"tramo": f"{a}–{b if np.isfinite(b) else 'fin'} años", **r})
    tr = pd.DataFrame(rows)
    save_table(cfg, tr, "06_cox_por_tramo")
    log.info("Por tramo:\n%s", tr.round(3).to_string(index=False))

    het, minev = [], cfg["min_eventos_subgrupo"]
    for a in sorted(S.area.unique()):
        sub = S[S.area == a]
        if a == "Sin área" or sub.evento.sum() < minev:
            continue
        _, r = fit_cox(sub, cfg, **{**M3, "area": False})
        het.append({"tipo": "Área", "grupo": a, **r})
    for lv in sorted(S.nivel0.unique()):
        sub = S[S.nivel0 == lv]
        if sub.evento.sum() < minev:
            continue
        _, r = fit_cox(sub, cfg, **M3)
        het.append({"tipo": "Nivel de partida", "grupo": f"Parte en {NIVEL_LAB[lv]}", **r})
    H = pd.DataFrame(het)
    from statsmodels.stats.multitest import multipletests
    H["p_holm"] = multipletests(H.p, method="holm")[1]
    save_table(cfg, H, "06_cox_por_subgrupo")
    log.info("Por subgrupo:\n%s", H.round(3).to_string(index=False))

    fig, ax = plt.subplots(figsize=(7.2, 0.36 * len(H) + 1))
    yy = np.arange(len(H))[::-1]
    for y, (_, r) in zip(yy, H.iterrows()):
        col = COL_M if r.p_holm < 0.05 else INK2
        ax.plot([r.lo, r.hi], [y, y], color=col, lw=2)
        ax.plot(r.HR, y, "o", color=col, ms=6, mec="white", mew=1.5)
        ax.text(1.78, y, f"{r.HR:.2f}{' *' if r.p_holm < 0.05 else ''}  (n={int(r.n):,})".replace(",", " ").replace(".", ","),
                fontsize=7.5, va="center", color=INK)
    ax.axvline(1, color=INK2, ls="--", lw=1)
    ax.axhline(yy[(H.tipo == "Área").sum() - 1] - 0.5, color=GRID, lw=1)
    ax.set_yticks(yy); ax.set_yticklabels(H.grupo, fontsize=8); ax.set_xlim(0.3, 2.05)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",")))
    ax.set_xlabel("HR mujeres vs. hombres (M3 dentro de cada grupo) · * p < 0,05 tras corrección de Holm")
    ax.grid(axis="x", color=GRID, lw=0.6)
    save_fig(cfg, fig, "fig03_subgrupos")

    nums = {}
    for i, r in tr.iterrows():
        nums.update({f"hr_tramo{i + 1}": r.HR, f"hr_tramo{i + 1}_lo": r.lo, f"hr_tramo{i + 1}_hi": r.hi,
                     f"hr_tramo{i + 1}_p": r.p, f"eventos_tramo{i + 1}": r.eventos})
    sig = H[H.p < 0.05]
    nums["subgrupos_significativos"] = "; ".join(sig.grupo)
    save_numbers(cfg, nums)
    log.info("Subgrupos con brecha significativa: %s", sig.grupo.tolist())


if __name__ == "__main__":
    main()
