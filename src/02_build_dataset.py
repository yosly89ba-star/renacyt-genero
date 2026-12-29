# -*- coding: utf-8 -*-
"""02 · Base de trayectorias limpia y anonimizada: una fila por investigador.

Aplica las decisiones de calidad (ver 01) y guarda data/processed/trayectorias.parquet.
La base NO guarda nombre, documento, URL ni código RENACYT: el id es aleatorio.
"""
import numpy as np
import pandas as pd

from common import NIVEL_ORD, area_principal, corte, get_logger, load_config, norm_inst, path, read_reporte, \
    save_numbers, save_table, tramos_2021


def main():
    cfg = load_config()
    log = get_logger("02_build_dataset", cfg)
    CUT = corte(cfg)
    inicio = pd.Timestamp(cfg["inicio_reglamento_2021"])
    df, _, _ = read_reporte(cfg)
    flujo = [("Registros en el reporte", len(df))]

    df = df.drop_duplicates("codigo")
    flujo.append(("Sin código duplicado", len(df)))
    df = df[df.nivel.isin(NIVEL_ORD)]
    flujo.append(("Con nivel asignado", len(df)))
    g0 = df.historial.str.split(" | ", regex=False).str[0].str.split(",").str[1].str.strip()
    df = df[g0 == "-"]
    flujo.append(("Sin niveles 2018 etiquetados como 2021", len(df)))

    rows = []
    for r in df.itertuples():
        T = tramos_2021(r.historial)
        if not T or T[0][0] < inicio:
            continue
        t0, l0 = T[0][0], T[0][2]
        nivel_por_inicio = {}
        for ini, _fin, lv, _emi, _pts, _g in T:   # mismo inicio -> vale el de emisión más reciente
            nivel_por_inicio[ini] = lv
        seq = sorted(nivel_por_inicio.items())
        lvls = [lv for _, lv in seq]
        sube = [t for t, lv in seq if lv > l0]
        t_up = min(sube) if sube else pd.NaT
        rows.append(dict(
            codigo=r.codigo, mujer=int(r.genero == "Femenino"), area=area_principal(r.ocde),
            inst=norm_inst(r.institucion) if r.institucion not in ("", "-") else np.nan,
            t0=t0, cohorte=t0.year, nivel0=l0, nivel_actual=NIVEL_ORD[r.nivel],
            evento=int(pd.notna(t_up)), tiempo=((t_up if pd.notna(t_up) else CUT) - t0).days / 365.25,
            n_ascensos=sum(1 for a, b in zip(lvls, lvls[1:]) if b > a),
            n_bajadas=sum(1 for a, b in zip(lvls, lvls[1:]) if b < a),
            n_tramos=len(T), anios_sistema=(CUT - t0).days / 365.25,
            vino_2018=int("RENACYT 2018" in r.historial), activo=int(r.condicion == "Activo")))
    B = pd.DataFrame(rows)
    flujo.append(("Con tramo 2021 desde la vigencia del reglamento", len(B)))
    B["niveles_ganados"] = B.nivel_actual - B.nivel0
    B["inst"] = B.inst.fillna("Sin institución")
    vc = B[B.inst != "Sin institución"].inst.value_counts()
    grandes = vc[vc >= cfg["poblacion"]["min_inv_institucion"]].index
    B["inst_grp"] = np.where(B.inst == "Sin institución", "Sin institución",
                             np.where(B.inst.isin(grandes), B.inst, "Otra (<30 inv.)"))

    # anonimización: orden aleatorio, id propio; se descarta el código RENACYT
    B = B.sample(frac=1, random_state=cfg["semilla"]).reset_index(drop=True)
    B.insert(0, "id", [f"R{i:05d}" for i in range(1, len(B) + 1)])
    B = B.drop(columns=["codigo", "inst"])
    B.to_parquet(path(cfg, "processed") / "trayectorias.parquet", index=False)

    fl = pd.DataFrame(flujo, columns=["paso", "n"])
    fl["excluidos"] = (-fl.n.diff()).fillna(0).astype(int)
    save_table(cfg, fl, "02_flujo_exclusiones")
    log.info("Flujo:\n%s", fl.to_string(index=False))
    log.info("Instituciones con efecto fijo: %d (+ «Otra» y «Sin institución»)", len(grandes))
    log.info("Cohortes: %s", B.cohorte.value_counts().sort_index().to_dict())
    log.info("Parten como Distinguido (no pueden ascender): %d", int((B.nivel0 == 8).sum()))
    save_numbers(cfg, {"n_base": len(B), "n_instituciones_ef": len(grandes),
                       "n_parte_distinguido": int((B.nivel0 == 8).sum()),
                       "n_excluidos": int(fl.n.iloc[0] - len(B))})
    log.info("Listo: data/processed/trayectorias.parquet (%d filas, anonimizada)", len(B))


if __name__ == "__main__":
    main()
