# -*- coding: utf-8 -*-
"""07 · Robustez del efecto de género: seis submuestras + logit de tiempo discreto (persona-año).
Figura 2: modelos, tramos y robustez en un mismo gráfico."""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from common import COL_M, GRID, INK, INK2, M3, Timer, fit_cox, get_logger, load_analytic, load_config, out_dir, \
    poblacion_riesgo, save_fig, save_numbers, save_table, setup_matplotlib


def persona_anio(S: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for r in S.itertuples():
        T = int(np.ceil(r.tiempo))
        for y in range(1, T + 1):
            rows.append((y, int(r.evento and y == T), r.mujer, r.nivel0, r.area, r.cohorte, r.inst_grp, r.vino_2018))
    return pd.DataFrame(rows, columns=["anio", "y", "mujer", "nivel0", "area", "cohorte", "inst_grp", "vino_2018"])


def main():
    cfg = load_config()
    log = get_logger("07_robustez", cfg)
    plt = setup_matplotlib()
    S = poblacion_riesgo(load_analytic(cfg))
    pruebas = [("Base (M3)", S),
               ("Sin «Sin institución»", S[S.inst_grp != "Sin institución"]),
               ("Sin quienes bajaron de nivel", S[S.n_bajadas == 0]),
               ("Solo activos", S[S.activo == 1]),
               ("Sin «Sin área»", S[S.area != "Sin área"]),
               ("Solo ingreso directo al reglamento 2021", S[S.vino_2018 == 0]),
               ("Solo con ≥ 1 año de observación", S[S.anios_sistema >= 1])]
    rows = []
    for name, sub in pruebas:
        with Timer(log, name):
            _, r = fit_cox(sub, cfg, **M3)
        rows.append({"prueba": name, "medida": "HR", **r})
    with Timer(log, "Logit de tiempo discreto"):
        PY = persona_anio(S)
        lg = smf.logit("y ~ mujer + C(anio) + C(nivel0) + C(area) + C(cohorte) + C(inst_grp) + vino_2018", PY).fit(
            disp=False, cov_type="cluster", cov_kwds={"groups": pd.factorize(PY.inst_grp)[0]}, maxiter=300)
        b, se = lg.params["mujer"], lg.bse["mujer"]
    rows.append({"prueba": "Tiempo discreto (logit persona-año)", "medida": "OR", "HR": np.exp(b),
                 "lo": np.exp(b - 1.96 * se), "hi": np.exp(b + 1.96 * se), "p": lg.pvalues["mujer"],
                 "n": len(S), "eventos": int(PY.y.sum())})
    rb = pd.DataFrame(rows)
    save_table(cfg, rb, "07_robustez")
    log.info("\n%s", rb.round(3).to_string(index=False))

    # Figura 2 (requiere 05 y 06)
    T = out_dir(cfg, "tables")
    bloques = [("Modelos", pd.read_csv(T / "05_tabla2_cox.csv").rename(columns={"modelo": "lab"})),
               ("Por tramo de tiempo (M3)", pd.read_csv(T / "06_cox_por_tramo.csv").assign(lab=lambda d: "Tramo " + d.tramo)),
               ("Robustez (M3)", rb.iloc[1:].rename(columns={"prueba": "lab"}))]
    fig, ax = plt.subplots(figsize=(8, 6.2))
    y, ticks, labs = 0, [], []
    for bl, d in bloques:
        y -= 0.6; ax.text(0.505, y, bl, fontsize=8.5, fontweight="bold", color=INK, va="center"); y -= 1
        for _, r in d.iterrows():
            col = COL_M if r.lab.startswith("M3") else INK2
            ax.plot([r.lo, r.hi], [y, y], color=col, lw=2); ax.plot(r.HR, y, "o", color=col, ms=6, mec="white", mew=1.5)
            ax.text(1.19, y, f"{r.HR:.2f} [{r.lo:.2f}–{r.hi:.2f}]".replace(".", ","), fontsize=7.5, va="center", color=INK)
            ticks.append(y); labs.append(r.lab); y -= 1
    ax.axvline(1, color=INK2, ls="--", lw=1)
    ax.set_yticks(ticks); ax.set_yticklabels(labs, fontsize=7.8); ax.set_xlim(0.5, 1.35); ax.set_ylim(y + 0.3, 0.8)
    ax.set_xlabel("Razón de riesgos de ascender: mujeres vs. hombres (HR < 1 = ascienden más lento)")
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ",")))
    save_fig(cfg, fig, "fig02_forest_cox")

    rr = rb.iloc[1:]
    save_numbers(cfg, {"rob_hr_min": rr.HR.min(), "rob_hr_max": rr.HR.max(), "rob_todas_p05": bool((rr.p < 0.05).all()),
                       "or_discreto": rb.HR.iloc[-1], "or_discreto_lo": rb.lo.iloc[-1], "or_discreto_hi": rb.hi.iloc[-1]})
    log.info("Listo: tabla 07 y Fig. 2")


if __name__ == "__main__":
    main()
