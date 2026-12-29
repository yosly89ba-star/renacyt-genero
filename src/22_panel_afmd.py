# -*- coding: utf-8 -*-
"""22 · Panel investigador × semestre (2022-1 a 2026-2) para el AFMD.
En cada fecha de cierre de semestre se reconstruye, desde el historial, la situación de cada
investigador de la población en riesgo que ya tenía una calificación del reglamento 2021.
Variables (todas cambian en el tiempo):
  nivel           nivel vigente (1 = VII ... 7 = I)
  puntaje         puntaje de la calificación vigente
  niveles_ganados nivel vigente − nivel de partida
  anios_registro  años desde la primera calificación 2021
  calificaciones  número de calificaciones 2021 emitidas hasta la fecha
  meses_vigente   meses desde el inicio de la calificación vigente
El identificador es interno (no se guarda el código RENACYT)."""
import importlib.util
import numpy as np
import pandas as pd
from common import corte, get_logger, load_analytic, load_config, path, poblacion_riesgo, read_reporte, tramos_2021

spec = importlib.util.spec_from_file_location("r17", __file__.replace("22_panel_afmd.py", "17_respuesta_revisores.py"))
r17 = importlib.util.module_from_spec(spec); spec.loader.exec_module(r17)


def main():
    cfg = load_config(); log = get_logger("22_panel_afmd", cfg)
    CUT = corte(cfg)
    B = load_analytic(cfg)
    link, _ = r17.base_con_codigo(cfg)
    B["codigo"] = link.codigo.values
    B["id"] = np.arange(len(B))
    rep, _, _ = read_reporte(cfg)
    hist = rep.drop_duplicates("codigo").set_index("codigo").historial
    S = poblacion_riesgo(B).reset_index(drop=True)
    fechas = {}
    for y in range(2022, 2027):
        fechas[f"{y}-1"] = pd.Timestamp(f"{y}-06-30")
        fechas[f"{y}-2"] = min(pd.Timestamp(f"{y}-12-31"), CUT)
    rows = []
    for r in S.itertuples():
        T = tramos_2021(hist[r.codigo])
        for sem, f in fechas.items():
            if f < r.t0:
                continue
            vig = [x for x in T if x[0] <= f and (pd.isna(x[1]) or f < x[1])]
            if not vig:
                continue
            ini, fin, niv, emi, pts, _ = vig[-1]
            ncal = len({(x[0], x[2], x[4]) for x in T if x[0] <= f})
            rows.append((sem, r.id, "Mujer" if r.mujer else "Hombre", r.area, r.cohorte, niv, pts, niv - r.nivel0,
                         (f - r.t0).days / 365.25, ncal, (f - ini).days / 30.44))
    P = pd.DataFrame(rows, columns=["semestre", "id", "genero", "area", "cohorte", "nivel", "puntaje", "niveles_ganados",
                                    "anios_registro", "calificaciones", "meses_vigente"])
    log.info("Filas: %d · personas: %d · puntaje faltante: %.2f %%", len(P), P.id.nunique(), 100 * P.puntaje.isna().mean())
    log.info("\n%s", P.groupby(["semestre", "genero"]).size().unstack().to_string())
    out = path(cfg, "processed") / "panel_afmd.csv"
    P.round(3).to_csv(out, index=False, encoding="utf-8")
    log.info("Guardado %s", out)


if __name__ == "__main__":
    main()
