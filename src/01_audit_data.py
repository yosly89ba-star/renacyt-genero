# -*- coding: utf-8 -*-
"""01 · Auditoría de calidad de la base principal (no modifica datos).

Responde: cuántas filas se leen; datos faltantes por variable; duplicados y homónimos; fechas
imposibles; valores atípicos de puntaje (global y dentro de cada nivel); e inconsistencias del
historial (código ID, niveles 2018 mal etiquetados, tramos repetidos o superpuestos, bajadas).
"""
import numpy as np
import pandas as pd

from common import NIVEL_ORD, corte, get_logger, load_config, read_reporte, save_numbers, save_table, tramos_2021


def main():
    cfg = load_config()
    log = get_logger("01_audit_data", cfg)
    CUT = corte(cfg)
    df, n_file, n_bad = read_reporte(cfg)
    N = len(df)
    log.info("Filas en el archivo: %d · leídas: %d · no reconocidas: %d", n_file, N, n_bad)

    # 1. Faltantes
    vac = lambda s: s.isna() | s.isin(["", "-", "null", "NULL"])
    ocde_basura = df.ocde.fillna("").map(lambda o: o != "" and all(a.split("|")[0] in ("n", "") for a in o.split("||")))
    lab = {"codigo": "Código RENACYT", "tipodoc": "Tipo de documento", "nrodoc": "N.º de documento",
           "nombre": "Investigador", "institucion": "Institución", "condicion": "Condición",
           "emision": "Emisión de constancia", "nivel": "Nivel", "ocde": "Área OCDE", "url": "URL CTI Vitae",
           "genero": "Género", "f_ingreso": "Fecha de ingreso", "f_ultprod": "Fecha última producción",
           "historial": "Historial de calificaciones"}
    miss = pd.DataFrame({"variable": list(lab.values()), "faltantes": [int(vac(df[c]).sum()) for c in lab]})
    miss.loc[miss.variable == "Área OCDE", "faltantes"] += int(ocde_basura.sum())
    miss["pct"] = (100 * miss.faltantes / N).round(2)
    save_table(cfg, miss, "01_faltantes")
    log.info("Faltantes:\n%s", miss.to_string(index=False))
    log.info("Área OCDE con algún valor basura ('null'): %d · solo basura: %d",
             df.ocde.str.contains("null", na=False).sum(), ocde_basura.sum())

    # 2. Duplicados
    dup = {"filas_identicas": int(df.duplicated().sum()), "codigo_repetido": int(df.codigo.duplicated().sum()),
           "documento_repetido": int(df.nrodoc.duplicated().sum()),
           "mismo_doc_distinto_codigo": int(df.groupby("nrodoc").codigo.nunique().gt(1).sum()),
           "mismo_nombre_distinto_codigo": int(df.groupby("nombre").codigo.nunique().gt(1).sum())}
    log.info("Duplicados: %s", dup)

    # 3. Fechas
    fi = pd.to_datetime(df.f_ingreso, dayfirst=True, errors="coerce")
    fp = pd.to_datetime(df.f_ultprod, dayfirst=True, errors="coerce")
    em = pd.to_datetime(df.emision, dayfirst=True, errors="coerce")
    fechas = {"ingreso_min": str(fi.min().date()), "ingreso_max": str(fi.max().date()),
              "ultprod_posterior_al_corte": int((fp > CUT).sum()), "ultprod_posterior_2026": int((fp.dt.year > CUT.year).sum()),
              "ultprod_pct_dia_1": round(100 * (fp.dt.day == 1).mean(), 1),
              "ultprod_pct_1_enero": round(100 * ((fp.dt.day == 1) & (fp.dt.month == 1)).mean(), 1),
              "emision_antes_de_ingreso": int((em < fi).sum()), "ingreso_posterior_al_corte": int((fi > CUT).sum())}
    log.info("Fechas: %s", fechas)
    save_table(cfg, fi.dt.year.value_counts().sort_index().rename_axis("anio_ingreso").reset_index(name="n"),
               "01_ingresos_por_anio")

    # 4. Puntaje (atípicos)
    H = df.historial.map(tramos_2021)
    first = df.historial.str.split(" | ", regex=False).str[0].str.split(",")
    df["puntaje"] = pd.to_numeric(first.str[3], errors="coerce")
    p = df.puntaje
    q1, q3 = p.quantile([0.25, 0.75])
    g = df.groupby("nivel").puntaje
    z = (p - g.transform("median")) / (g.transform(lambda x: x.quantile(0.75) - x.quantile(0.25)) + 1e-9)
    out = {"puntaje_mediana": float(p.median()), "puntaje_max": float(p.max()),
           "atipicos_iqr_global": int((p > q3 + 1.5 * (q3 - q1)).sum()),
           "atipicos_dentro_de_nivel": int((z.abs() > 3).sum())}
    log.info("Puntaje: %s", out)
    save_table(cfg, df.groupby("nivel").puntaje.describe().round(1).reset_index(), "01_puntaje_por_nivel")

    # 5. Historial
    grupo0 = first.str[1].str.strip()
    hist = {"nivel_2018_mal_etiquetado": int((grupo0 != "-").sum()),
            "entradas_codigo_ID": int(df.historial.str.count(r"RENACYT 2021,[^,]*,ID,").sum()),
            "tramos_vigentes_superpuestos": int(H.map(lambda h: sum(1 for x in h if pd.isna(x[1])) > 1).sum()),
            "personas_con_bajada": int(H.map(lambda h: any(b[2] < a[2] for a, b in zip(h, h[1:]))).sum()),
            "tramo_2021_antes_de_vigencia": int(H.map(lambda h: bool(h) and h[0][0] < pd.Timestamp(cfg["inicio_reglamento_2021"])).sum()),
            "sin_tramo_2021": int(H.map(len).eq(0).sum()),
            "fin_antes_de_inicio": int(sum(1 for h in H for x in h if pd.notna(x[1]) and x[1] < x[0]))}
    log.info("Historial: %s", hist)

    resumen = pd.DataFrame([{"chequeo": k, "valor": v} for d in (dup, fechas, out, hist) for k, v in d.items()])
    save_table(cfg, resumen, "01_resumen_calidad")
    save_numbers(cfg, {"filas_reporte": N, "pct_sin_institucion": float(miss.set_index("variable").loc["Institución", "pct"]),
                       "pct_sin_area": float(miss.set_index("variable").loc["Área OCDE", "pct"])})
    log.info("Listo: tablas 01_* en outputs/tables")


if __name__ == "__main__":
    main()
