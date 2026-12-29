# -*- coding: utf-8 -*-
"""09 · Validación externa (anexo): ¿el historial de la base principal reproduce el nivel que
publicaban las versiones anteriores del registro? Estas bases NO entran en ningún modelo.
Si los archivos no están, el script termina sin error."""
import pandas as pd

from common import NIVEL_LAB, NIVEL_ORD, ROOT, get_logger, load_config, nivel_en_fecha, read_reporte, \
    save_numbers, save_table, tramos_2021


def leer(rel: str) -> pd.DataFrame:
    f = ROOT / rel
    if f.suffix.lower() in (".xlsx", ".xls"):
        d = pd.read_excel(f, dtype=str)
    else:
        d = pd.read_csv(f, sep=";", encoding="utf-8-sig", dtype=str)
    d.columns = [c.strip().lower() for c in d.columns]
    d = d.apply(lambda s: s.str.strip())
    d = d.rename(columns={"codigo_renacyt": "codigo", "nivel_reglamento_2021": "nivel"})
    return d[["codigo", "nivel"]].dropna().drop_duplicates("codigo")


def main():
    cfg = load_config()
    log = get_logger("09_validacion_historial", cfg)
    val = cfg["paths"].get("validacion") or {}
    disp = {k: v for k, v in val.items() if (ROOT / v).exists()}
    if not disp:
        log.warning("No hay bases de validación en data/raw: se omite el 09")
        return
    df, _, _ = read_reporte(cfg)
    H = df.drop_duplicates("codigo").set_index("codigo").historial.map(tramos_2021)
    rows, nums = [], {}
    for fecha, rel in disp.items():
        t = pd.Timestamp(str(fecha))
        v = leer(rel)
        v = v[v.nivel.isin(NIVEL_ORD)]
        v["obs"] = v.nivel.map(NIVEL_ORD)
        v = v[v.codigo.isin(H.index)]
        v["rec"] = [nivel_en_fecha(H[c], t) for c in v.codigo]
        ok = v.rec == v.obs
        dif = (v.rec - v.obs)[~ok].value_counts().sort_index()
        rows.append({"corte": str(fecha), "archivo": rel, "comparados": len(v), "coinciden": int(ok.sum()),
                     "pct_coincide": 100 * ok.mean(), "no_coinciden": int((~ok).sum()),
                     "diferencias_niveles": dif.to_dict()})
        log.info("Corte %s: %d comparados · coincide %.2f %% · diferencias (reconstruido − publicado): %s",
                 fecha, len(v), 100 * ok.mean(), dif.to_dict())
        key = str(fecha)[:4]
        nums.update({f"val_{key}_n": len(v), f"val_{key}_pct": 100 * ok.mean()})
        cm = pd.crosstab(v.obs.map(NIVEL_LAB), v.rec.map(NIVEL_LAB).fillna("(sin tramo)"))
        save_table(cfg, cm, f"09_matriz_{key}", index=True)
    save_table(cfg, pd.DataFrame(rows), "09_validacion_historial")
    save_numbers(cfg, nums)
    log.info("Listo: tabla 09 (para el anexo)")


if __name__ == "__main__":
    main()
