# -*- coding: utf-8 -*-
"""25 · Tabla 4 del artículo: proporción que ascendió (Kaplan-Meier), mediana y RMST según género.
Une tablas ya generadas por los scripts 11 y 17, sin volver a calcular nada."""
import pandas as pd

from common import get_logger, load_config, out_dir, save_table


def f(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def main():
    cfg = load_config(); log = get_logger("25_tabla4_articulo", cfg)
    td = out_dir(cfg, "tables")
    K = pd.read_csv(td / "17_km_horizontes.csv")
    K = K[K.grupo == "Todos"]
    R = pd.read_csv(td / "11_rmst.csv").set_index("grupo").loc["Todos"]
    filas = []
    for a in ["1", "2", "3", "4"]:
        h = K[(K.genero == "Hombres") & (K.anios.astype(str).str.startswith(a))].iloc[0]
        m = K[(K.genero == "Mujeres") & (K.anios.astype(str).str.startswith(a))].iloc[0]
        filas.append({"Medida": f"Ascendió a {a} año{'s' if a != '1' else ''}, %",
                      "Hombres": f"{f(h.pct_ascendio)} ({f(h.lo)}–{f(h.hi)})",
                      "Mujeres": f"{f(m.pct_ascendio)} ({f(m.lo)}–{f(m.hi)})",
                      "Diferencia": f"{f(h.pct_ascendio - m.pct_ascendio)} pp",
                      "En riesgo (H / M)": f"{int(h.en_riesgo)} / {int(m.en_riesgo)}"})
    h = K[(K.genero == "Hombres") & (K.anios == "mediana")].iloc[0]
    m = K[(K.genero == "Mujeres") & (K.anios == "mediana")].iloc[0]
    filas.append({"Medida": "Mediana del tiempo hasta el primer ascenso, años",
                  "Hombres": f"{f(h.pct_ascendio, 2)} ({f(h.lo, 2)}–{f(h.hi, 2)})",
                  "Mujeres": f"{f(m.pct_ascendio, 2)} ({f(m.lo, 2)}–{f(m.hi, 2)})",
                  "Diferencia": f"{f(12 * (m.pct_ascendio - h.pct_ascendio))} meses", "En riesgo (H / M)": ""})
    filas.append({"Medida": "Tiempo medio sin ascender en los primeros 4 años (RMST), años",
                  "Hombres": f(R.rmst_h, 2), "Mujeres": f(R.rmst_m, 2),
                  "Diferencia": f"{f(R.dif_meses)} meses ({f(R.lo_meses)}–{f(R.hi_meses)})", "En riesgo (H / M)": ""})
    T = pd.DataFrame(filas)
    save_table(cfg, T, "25_tabla4_articulo")
    log.info("Tabla 4 del artículo:\n%s", T.to_string(index=False))


if __name__ == "__main__":
    main()
