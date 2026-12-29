# -*- coding: utf-8 -*-
"""10 · Sesgo de supervivencia: ¿la salida del registro difiere por género?

La base principal solo contiene a quienes siguen en el RENACYT al corte. Si las investigadoras
(o los investigadores) que ascendían lento salieron más, la brecha estimada estaría sesgada.
Se usa la versión pública de mayo de 2024 SOLO para esta verificación: se identifica a quienes
tenían calificación del reglamento 2021 en 2024 y ya no aparecen en el reporte del corte.
Si el archivo 2024 no está, el script termina sin error.
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from common import NIVEL_LAB, NIVEL_ORD, ROOT, corte, get_logger, load_config, read_reporte, save_numbers, save_table


def or_row(m, term, label):
    b, se = m.params[term], m.bse[term]
    return {"modelo": label, "OR": np.exp(b), "lo": np.exp(b - 1.96 * se), "hi": np.exp(b + 1.96 * se),
            "p": m.pvalues[term], "n": int(m.nobs)}


def main():
    cfg = load_config()
    log = get_logger("10_sesgo_supervivencia", cfg)
    val = cfg["paths"].get("validacion") or {}
    fecha = next((k for k in val if str(k).startswith("2024")), None)
    if fecha is None or not (ROOT / val[fecha]).exists():
        log.warning("No está la base de 2024: se omite el 10")
        return
    t24 = pd.Timestamp(str(fecha))
    v = pd.read_csv(ROOT / val[fecha], sep=";", encoding="utf-8-sig", dtype=str)
    v.columns = [c.strip().lower() for c in v.columns]
    v = v.apply(lambda s: s.str.strip()).drop_duplicates("codigo_renacyt")
    rep, _, _ = read_reporte(cfg)
    presentes = set(rep.codigo)

    v["salio"] = (~v.codigo_renacyt.isin(presentes)).astype(int)
    v["mujer"] = (v.sexo == "Femenino").astype(int)
    log.info("Base 2024: %d registros · reglamento: %s", len(v), v.reglamento.value_counts().to_dict())

    # población relevante: quienes ya tenían calificación del reglamento 2021 en 2024
    d = v[v.nivel_reglamento_2021.isin(NIVEL_ORD)].copy()
    d["nivel"] = d.nivel_reglamento_2021.map(NIVEL_ORD)
    d["emision"] = pd.to_datetime(d.emision_constancia_reglamento_2021, format="%Y%m%d", errors="coerce")
    d["anios_en_nivel"] = (t24 - d.emision).dt.days / 365.25          # tiempo en su nivel a mayo de 2024
    d["anio_emision"] = d.emision.dt.year
    d["activo"] = (d.condicion_actividad == "Activo").astype(int)
    d = d.dropna(subset=["anios_en_nivel"])

    gen = d.groupby("mujer").agg(n=("salio", "size"), salieron=("salio", "sum"), pct_salio=("salio", "mean"))
    gen["pct_salio"] *= 100
    gen.index = gen.index.map({0: "Hombres", 1: "Mujeres"})
    niv = (pd.crosstab(d.nivel.map(NIVEL_LAB), d.mujer, values=d.salio, aggfunc="mean") * 100).rename(
        columns={0: "pct_salio_hombres", 1: "pct_salio_mujeres"})
    niv["n"] = d.groupby(d.nivel.map(NIVEL_LAB)).size()
    save_table(cfg, gen.round(2).reset_index(names="grupo"), "10_salida_por_genero")
    save_table(cfg, niv.round(2).reset_index(names="nivel_2024"), "10_salida_por_nivel")
    log.info("Salida del registro (2024 → %s):\n%s", cfg["fecha_corte"], gen.round(2).to_string())

    rows = []
    m0 = smf.logit("salio ~ mujer", d).fit(disp=False)
    rows.append(or_row(m0, "mujer", "Sin controles"))
    m1 = smf.logit("salio ~ mujer + C(nivel) + C(anio_emision) + activo", d).fit(disp=False)
    rows.append(or_row(m1, "mujer", "+ nivel, año de constancia y condición"))
    # ¿salen más las mujeres "estancadas"? interacción con el tiempo que llevaban en su nivel
    m2 = smf.logit("salio ~ mujer * anios_en_nivel + C(nivel) + activo", d).fit(disp=False)
    rows.append(or_row(m2, "mujer:anios_en_nivel", "Interacción mujer × años en el nivel"))
    tab = pd.DataFrame(rows)
    save_table(cfg, tab, "10_salida_logit")
    log.info("Logit de salida:\n%s", tab.round(3).to_string(index=False))

    # grupo del reglamento 2018 que aún no se recalificó en 2024 (no entra al análisis; contexto)
    r18 = v[v.reglamento == "Reglamento_2018"]
    g18 = r18.groupby("mujer").salio.mean() * 100
    log.info("Solo reglamento 2018 en 2024 (n=%d): salió %.1f %% de hombres y %.1f %% de mujeres",
             len(r18), g18.get(0, np.nan), g18.get(1, np.nan))

    save_numbers(cfg, {"surv_n": len(d), "surv_pct_salio_h": gen.loc["Hombres", "pct_salio"],
                       "surv_pct_salio_m": gen.loc["Mujeres", "pct_salio"],
                       "surv_or_adj": tab.OR.iloc[1], "surv_or_adj_lo": tab.lo.iloc[1], "surv_or_adj_hi": tab.hi.iloc[1],
                       "surv_or_adj_p": tab.p.iloc[1], "surv_inter_p": tab.p.iloc[2],
                       "surv18_n": len(r18), "surv18_pct_salio_h": g18.get(0, np.nan), "surv18_pct_salio_m": g18.get(1, np.nan)})
    log.info("Listo: tablas 10_*")


if __name__ == "__main__":
    main()
