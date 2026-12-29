# -*- coding: utf-8 -*-
"""03 · Descriptivos de la población en riesgo por género (Tabla 1 del artículo)."""
import pandas as pd

from common import NIVEL_LAB, get_logger, load_analytic, load_config, poblacion_riesgo, save_numbers, save_table


def main():
    cfg = load_config()
    log = get_logger("03_descriptives", cfg)
    S = poblacion_riesgo(load_analytic(cfg))
    G = {0: "Hombres", 1: "Mujeres"}

    gen = S.groupby("mujer").agg(n=("id", "size"), ascendieron=("evento", "sum"), pct_ascendio=("evento", "mean"),
                                 seguimiento_mediano=("tiempo", "median"),
                                 pct_sin_institucion=("inst_grp", lambda x: (x == "Sin institución").mean()),
                                 pct_origen_2018=("vino_2018", "mean"), pct_activo=("activo", "mean"))
    for c in ("pct_ascendio", "pct_sin_institucion", "pct_origen_2018", "pct_activo"):
        gen[c] *= 100
    gen.index = gen.index.map(G)
    tot = S.agg({"id": "size", "evento": ["sum", "mean"], "tiempo": "median"})
    save_table(cfg, gen.round(2).reset_index(names="grupo"), "03_resumen_por_genero")
    log.info("\n%s", gen.round(2).to_string())

    rows = []
    for var, lab in (("area", "Área OCDE"), ("nivel0", "Nivel de partida"), ("cohorte", "Cohorte")):
        ct = pd.crosstab(S[var], S.mujer)
        pc = pd.crosstab(S[var], S.mujer, normalize="columns") * 100
        for k in ct.index:
            rows.append({"variable": lab, "categoria": NIVEL_LAB.get(k, k) if var == "nivel0" else k,
                         "hombres_n": ct.loc[k, 0], "hombres_pct": pc.loc[k, 0],
                         "mujeres_n": ct.loc[k, 1], "mujeres_pct": pc.loc[k, 1],
                         "pct_mujeres_en_categoria": 100 * ct.loc[k, 1] / ct.loc[k].sum()})
    t1 = pd.DataFrame(rows).round(1)
    save_table(cfg, t1, "03_tabla1_descriptivos")
    log.info("\n%s", t1.to_string(index=False))

    # Tabla 3 del artículo: mismo orden del texto, III a I agrupados, origen 2018, ascensos y prueba de chi cuadrado
    from scipy.stats import chi2_contingency, mannwhitneyu

    def chi(var):
        c = chi2_contingency(pd.crosstab(var, S.mujer))
        return f"{c[0]:.1f} ({c[2]}); " + ("< 0,001" if c[1] < 0.001 else f"{c[1]:.3f}")

    def fila(lab, mask, prueba=""):
        h, m = int(mask[S.mujer == 0].sum()), int(mask[S.mujer == 1].sum())
        return {"Característica": lab, "Hombres": f"{h} ({100 * h / (S.mujer == 0).sum():.1f})",
                "Mujeres": f"{m} ({100 * m / (S.mujer == 1).sum():.1f})",
                "% de mujeres en la categoría": f"{100 * m / (h + m):.1f}", "χ² (gl); p": prueba}

    niv = S.nivel0.clip(upper=5)                     # 1 = VII ... 5 = III a I
    T3 = [{"Característica": "Nivel de partida", "χ² (gl); p": chi(niv)}]
    T3 += [fila(l, niv == k) for k, l in [(1, "VII"), (2, "VI"), (3, "V"), (4, "IV"), (5, "III a I")]]
    T3 += [{"Característica": "Área OCDE", "χ² (gl); p": chi(S.area)}]
    T3 += [fila(a, S.area == a) for a in sorted(S.area.unique(), key=lambda a: (a == "Sin área", a))]
    T3 += [{"Característica": "Cohorte", "χ² (gl); p": chi(S.cohorte)}]
    T3 += [fila(str(c), S.cohorte == c) for c in sorted(S.cohorte.unique())]
    T3 += [fila("Calificación previa del reglamento 2018", S.vino_2018 == 1, chi(S.vino_2018)),
           fila("Ascendieron durante el periodo", S.evento == 1, chi(S.evento))]
    T3 = pd.DataFrame(T3, columns=["Característica", "Hombres", "Mujeres", "% de mujeres en la categoría", "χ² (gl); p"]).fillna("")
    T3.columns = ["Característica", f"Hombres (n = {(S.mujer == 0).sum()})", f"Mujeres (n = {(S.mujer == 1).sum()})",
                  "% de mujeres en la categoría", "χ² (gl); p"]
    T3 = T3.apply(lambda c: c.astype(str).str.replace(".", ",", regex=False) if c.name != "Característica" else c)
    save_table(cfg, T3, "03_tabla3_articulo")
    log.info("Tabla 3 del artículo:\n%s", T3.to_string(index=False))
    mw = mannwhitneyu(S.tiempo[S.mujer == 0], S.tiempo[S.mujer == 1])
    log.info("Seguimiento (Mann-Whitney) p = %.3f", mw.pvalue)

    coh = S.groupby("cohorte").mujer.mean() * 100
    save_numbers(cfg, {"n_riesgo": len(S), "n_eventos": int(S.evento.sum()), "pct_mujeres": 100 * S.mujer.mean(),
                       "n_mujeres": int(S.mujer.sum()),
                       "pct_ascendio_h": gen.loc["Hombres", "pct_ascendio"], "pct_ascendio_m": gen.loc["Mujeres", "pct_ascendio"],
                       "pct_mujeres_primera_cohorte": coh.iloc[0], "pct_mujeres_ultima_cohorte": coh.iloc[-1],
                       "seguimiento_mediano": float(S.tiempo.median())})
    log.info("Listo: Tabla 1 (03_tabla1_descriptivos) · total %s", tot.to_dict())


if __name__ == "__main__":
    main()
