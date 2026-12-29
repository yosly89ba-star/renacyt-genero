# -*- coding: utf-8 -*-
"""17 · Análisis adicionales para responder a la evaluación crítica (noviembre de 2026).

1. Vínculo temporal con los cortes 2023 y 2024 (solo para edad y salidas; el código se descarta).
2. Selección: salidas del registro desde los cortes 2023 y 2024, y reestimación añadiendo a quienes salieron.
3. Números en riesgo por género y cohorte; eventos por género y cohorte.
4. Kaplan-Meier: incidencia acumulada a 1–4 años con IC y medianas con IC.
5. Cohortes maduras (2022–2023), ventana común de 1,8 años (2022–2024) y nuevos ingresos 2021, con tramos.
6. Ajuste por rango de edad (submuestra presente en el corte de 2024 o 2023).
7. Datos faltantes: perfil de «Sin área» y «Sin institución» y análisis de casos completos.
8. Riesgos proporcionales: residuos de Schoenfeld del género (figura) y estratos nivel × cohorte.
9. AFT: Weibull, log-normal y log-logística; ajuste visual frente a Kaplan-Meier.
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from lifelines import CoxPHFitter, KaplanMeierFitter, WeibullAFTFitter, LogNormalAFTFitter, LogLogisticAFTFitter
from lifelines.utils import median_survival_times

from common import (COL_H, COL_M, GRID, INK, INK2, M3, NIVEL_ORD, ROOT, area_principal, corte, design, fit_cox,
                    get_logger, load_analytic, load_config, norm_inst, poblacion_riesgo, read_reporte, save_fig,
                    save_numbers, save_table, setup_matplotlib, tramos_2021)


# ---------------------------------------------------------------- 1. vínculo con cortes previos
def base_con_codigo(cfg):
    """Repite la construcción de 02 conservando el código solo en memoria, para unir la edad de 2023/2024."""
    CUT, inicio = corte(cfg), pd.Timestamp(cfg["inicio_reglamento_2021"])
    df, _, _ = read_reporte(cfg)
    presentes = set(df.codigo)
    df = df.drop_duplicates("codigo")
    df = df[df.nivel.isin(NIVEL_ORD)]
    g0 = df.historial.str.split(" | ", regex=False).str[0].str.split(",").str[1].str.strip()
    df = df[g0 == "-"]
    rows = []
    for r in df.itertuples():
        T = tramos_2021(r.historial)
        if not T or T[0][0] < inicio:
            continue
        rows.append(dict(codigo=r.codigo, t0=T[0][0]))
    B = pd.DataFrame(rows).sample(frac=1, random_state=cfg["semilla"]).reset_index(drop=True)
    B.insert(0, "id", [f"R{i:05d}" for i in range(1, len(B) + 1)])
    return B, presentes


def leer_cortes(cfg):
    v = {str(k): val for k, val in cfg["paths"]["validacion"].items()}
    a = pd.read_excel(ROOT / v["2023-12-29"], dtype=str)
    a = a.rename(columns={"codigo_renacyt": "codigo", "genero": "sexo", "rango_edad": "edad",
                          "nivel_reglamento_2021": "nivel", "emision_de_constancia_reglamento_2021": "emision"})
    a["emision"] = pd.to_datetime(a.emision, errors="coerce")
    a["fecha"] = pd.Timestamp("2023-12-29")
    b = pd.read_csv(ROOT / v["2024-05-30"], sep=";", encoding="utf-8-sig", dtype=str)
    b.columns = [c.strip().lower() for c in b.columns]
    b = b.rename(columns={"codigo_renacyt": "codigo", "rango_edad": "edad", "nivel_reglamento_2021": "nivel",
                          "emision_constancia_reglamento_2021": "emision"})
    b["emision"] = pd.to_datetime(b.emision, format="%Y%m%d", errors="coerce")
    b["fecha"] = pd.Timestamp("2024-05-30")
    cols = ["codigo", "sexo", "edad", "nivel", "emision", "fecha", "condicion_actividad"]
    out = pd.concat([a[cols], b[cols]]).apply(lambda s: s.str.strip() if s.dtype == object else s)
    return out


def km_tabla(d, label, horizontes=(1, 2, 3, 4)):
    rows = []
    for g, sub in d.groupby("mujer"):
        k = KaplanMeierFitter().fit(sub.tiempo, sub.evento)
        ci = k.confidence_interval_survival_function_
        for h in horizontes:
            s = k.survival_function_at_times(h).iloc[0]
            lo = np.interp(h, ci.index, ci.iloc[:, 0]); hi = np.interp(h, ci.index, ci.iloc[:, 1])
            rows.append({"grupo": label, "genero": "Mujeres" if g else "Hombres", "anios": h,
                         "pct_ascendio": 100 * (1 - s), "lo": 100 * (1 - hi), "hi": 100 * (1 - lo),
                         "en_riesgo": int((sub.tiempo >= h).sum())})
        med = k.median_survival_time_
        mci = median_survival_times(k.confidence_interval_)
        rows.append({"grupo": label, "genero": "Mujeres" if g else "Hombres", "anios": "mediana",
                     "pct_ascendio": med, "lo": mci.iloc[0, 0], "hi": mci.iloc[0, 1], "en_riesgo": np.nan})
    return rows


def tramos(sub, cfg, kw=M3):
    cortes = cfg["tramos_anios"] + [np.inf]
    out = []
    for a, b in zip(cortes[:-1], cortes[1:]):
        s = sub[sub.tiempo > a].copy()
        s["evento"] = np.where(s.tiempo <= b, s.evento, 0)
        s["tiempo"] = np.minimum(s.tiempo, b)
        if s.evento.sum() < 50:
            continue
        _, r = fit_cox(s, cfg, **kw)
        out.append((f"{a}–{b if np.isfinite(b) else 'fin'}", r))
    return out


def main():
    cfg = load_config()
    log = get_logger("17_respuesta_revisores", cfg)
    plt = setup_matplotlib()
    CUT = corte(cfg)
    B = load_analytic(cfg)
    link, presentes = base_con_codigo(cfg)
    assert (link.t0.values == B.t0.values).all(), "el orden de la base no coincide con 02"
    B["codigo"] = link.codigo.values
    CORTES = leer_cortes(cfg)
    nums, sens = {}, []

    # ------------------------------------------------------------ 2. selección / salidas
    C21 = CORTES[CORTES.nivel.isin(NIVEL_ORD)].copy()
    C21["salio"] = (~C21.codigo.isin(presentes)).astype(int)
    C21["mujer"] = (C21.sexo == "Femenino").astype(int)
    rows = []
    for f, g in C21.groupby("fecha"):
        for m, gg in g.groupby("mujer"):
            rows.append({"corte": f.date(), "genero": "Mujeres" if m else "Hombres", "n": len(gg),
                         "salieron": int(gg.salio.sum()), "pct": 100 * gg.salio.mean()})
    sal = pd.DataFrame(rows)
    save_table(cfg, sal, "17_salidas_por_corte")
    log.info("Salidas por corte:\n%s", sal.round(2).to_string(index=False))
    union = C21.sort_values("fecha").drop_duplicates("codigo", keep="last")
    sal_u = union[union.salio == 1]
    nums.update({"sel_n_union": len(union), "sel_salieron": len(sal_u),
                 "sel_pct_h": 100 * union[union.mujer == 0].salio.mean(),
                 "sel_pct_m": 100 * union[union.mujer == 1].salio.mean()})
    # reincorporación de quienes salieron como censurados sin ascenso al último corte en que figuran
    S = poblacion_riesgo(B)
    add = sal_u.dropna(subset=["emision"]).copy()
    add = add[add.emision >= pd.Timestamp(cfg["inicio_reglamento_2021"])]
    add = pd.DataFrame({"tiempo": (add.fecha - add.emision).dt.days / 365.25, "evento": 0, "mujer": add.mujer,
                        "nivel0": add.nivel.map(NIVEL_ORD), "area": "Sin área", "inst_grp": "Sin institución",
                        "cohorte": add.emision.dt.year, "vino_2018": 0})
    add = add[(add.tiempo > 0) & (add.nivel0 < 8)]
    S_add = pd.concat([S, add], ignore_index=True)
    _, r = fit_cox(S_add, cfg, **M3)
    sens.append({"analisis": f"Reincorporando a quienes salieron (n = {len(add)}) como censurados", **r})
    # escenario extremo: las mujeres que salieron se tratan como si nunca hubieran ascendido y los hombres
    # que salieron se excluyen (sesgo máximo en contra de la brecha observada ya está en el anterior)

    # ------------------------------------------------------------ 3. números en riesgo y eventos
    nr = []
    for h in [0, 1, 2, 3, 4]:
        for m in (0, 1):
            nr.append({"anios": h, "genero": "Mujeres" if m else "Hombres",
                       "en_riesgo": int(((S.mujer == m) & (S.tiempo >= h)).sum())})
    nr = pd.DataFrame(nr).pivot(index="anios", columns="genero", values="en_riesgo")
    save_table(cfg, nr, "17_numero_en_riesgo", index=True)
    ev = S.groupby(["cohorte", "mujer"]).agg(n=("evento", "size"), ascensos=("evento", "sum"),
                                             seguimiento_max=("tiempo", "max")).reset_index()
    ev["mujer"] = ev.mujer.map({0: "Hombres", 1: "Mujeres"})
    save_table(cfg, ev, "17_eventos_cohorte_genero")
    nrc = []
    for (co, m), g in S.groupby(["cohorte", "mujer"]):
        nrc.append({"cohorte": co, "genero": "Mujeres" if m else "Hombres",
                    **{f"t{h}": int((g.tiempo >= h).sum()) for h in [0, 1, 2, 3, 4]}})
    save_table(cfg, pd.DataFrame(nrc), "17_numero_en_riesgo_cohorte")
    log.info("En riesgo:\n%s\nEventos por cohorte:\n%s", nr, ev)

    # ------------------------------------------------------------ 4. KM con IC
    kmt = pd.DataFrame(km_tabla(S, "Todos"))
    save_table(cfg, kmt, "17_km_horizontes")
    log.info("KM:\n%s", kmt.round(2).to_string(index=False))

    # ------------------------------------------------------------ 5. cohortes maduras, ventana común, nuevos
    def tr_rows(label, sub):
        out = []
        _, r = fit_cox(sub, cfg, **M3)
        out.append({"analisis": label, "tramo": "global", **r})
        for t, rr in tramos(sub, cfg):
            out.append({"analisis": label, "tramo": t, **rr})
        return out
    T = []
    T += tr_rows("Cohortes maduras (2022–2023)", S[S.cohorte <= 2023])
    w = S[S.cohorte <= 2024].copy()
    w["evento"] = np.where(w.tiempo <= 1.8, w.evento, 0); w["tiempo"] = w.tiempo.clip(upper=1.8)
    _, r = fit_cox(w, cfg, **M3)
    T.append({"analisis": "Ventana común de 1,8 años (cohortes 2022–2024)", "tramo": "global", **r})
    T += tr_rows("Solo ingreso directo al reglamento 2021", S[S.vino_2018 == 0])
    T += tr_rows("Solo con calificación previa 2018", S[S.vino_2018 == 1])
    T = pd.DataFrame(T)
    save_table(cfg, T, "17_cohortes_y_nuevos")
    log.info("Cohortes/nuevos:\n%s", T.round(3).to_string(index=False))
    kmm = pd.DataFrame(km_tabla(S[S.cohorte <= 2023], "Cohortes 2022–2023") +
                       km_tabla(S[S.vino_2018 == 0], "Ingreso directo 2021"))
    save_table(cfg, kmm, "17_km_cohortes_maduras_nuevos")

    # ------------------------------------------------------------ 6. edad
    E = CORTES.dropna(subset=["edad"]).sort_values("fecha").drop_duplicates("codigo", keep="last")[["codigo", "edad"]]
    SE = S.merge(E, on="codigo", how="inner")
    SE["edad"] = SE.edad.replace({"80 a 89": "70 o más", "90 a 99": "70 o más", "70 a 79": "70 o más"})
    eg = pd.crosstab(SE.edad, SE.mujer.map({0: "Hombres", 1: "Mujeres"}), normalize="columns") * 100
    save_table(cfg, eg.round(1), "17_edad_por_genero", index=True)
    D = pd.get_dummies(SE.edad, prefix="edad", dtype=float).drop(columns="edad_40 a 49")
    for c in D:
        SE[c] = D[c]
    _, r0 = fit_cox(SE, cfg, **M3)
    _, r1 = fit_cox(SE, cfg, **{**M3, "extra": ("vino_2018",) + tuple(D.columns)})
    ed = pd.DataFrame([{"modelo": "M3 en la submuestra con edad", **r0},
                       {"modelo": "M3 + rango de edad", **r1}])
    for t, rr in tramos(SE, cfg, {**M3, "extra": ("vino_2018",) + tuple(D.columns)}):
        ed.loc[len(ed)] = {"modelo": f"M3 + edad, tramo {t}", **rr}
    save_table(cfg, ed, "17_ajuste_edad")
    log.info("Edad:\n%s\n%s", eg.round(1), ed.round(3).to_string(index=False))
    nums.update({"edad_n": len(SE), "edad_pct": 100 * len(SE) / len(S), "edad_hr0": r0["HR"], "edad_hr1": r1["HR"],
                 "edad_hr1_lo": r1["lo"], "edad_hr1_hi": r1["hi"]})

    # ------------------------------------------------------------ 7. faltantes
    S["sin_area"] = (S.area == "Sin área").astype(int)
    S["sin_inst"] = (S.inst_grp == "Sin institución").astype(int)
    fr = []
    for v in ("sin_area", "sin_inst"):
        for by in ("mujer", "cohorte", "evento", "vino_2018"):
            g = S.groupby(by)[v].mean() * 100
            for k, val in g.items():
                fr.append({"faltante": v, "por": by, "valor": k, "pct": val})
        m = smf.logit(f"{v} ~ mujer + C(cohorte) + C(nivel0) + vino_2018 + evento", S).fit(disp=False)
        fr.append({"faltante": v, "por": "OR mujer (logit ajustado)", "valor": f"p = {m.pvalues['mujer']:.3f}",
                   "pct": np.exp(m.params["mujer"])})
    fr = pd.DataFrame(fr)
    save_table(cfg, fr, "17_faltantes_perfil")
    log.info("Faltantes:\n%s", fr.round(3).to_string(index=False))
    cc = S[(S.sin_area == 0) & (S.sin_inst == 0)]
    _, r = fit_cox(cc, cfg, **M3)
    sens.append({"analisis": "Casos completos (con área e institución)", **r})

    # ------------------------------------------------------------ 8. riesgos proporcionales
    S["nivel_coh"] = S.nivel0 * 10000 + S.cohorte
    X = design(S, cfg, **{**M3, "cohorte": False})
    X["nivel0"] = S.nivel_coh.values
    c = CoxPHFitter(penalizer=cfg["cox"]["penalizer"]).fit(X, "tiempo", "evento", strata=["nivel0"],
                                                          cluster_col="inst_grp", robust=True)
    s = c.summary.loc["mujer"]
    sens.append({"analisis": "Estratos de nivel de partida × cohorte", "HR": s["exp(coef)"],
                 "lo": s["exp(coef) lower 95%"], "hi": s["exp(coef) upper 95%"], "p": s["p"],
                 "n": len(S), "eventos": int(S.evento.sum())})
    Xs = design(S, cfg, **M3).drop(columns="inst_grp")
    cn = CoxPHFitter(penalizer=cfg["cox"]["penalizer"]).fit(Xs, "tiempo", "evento", strata=["nivel0"])
    sr = cn.compute_residuals(Xs, "scaled_schoenfeld")["mujer"]
    tt = Xs.loc[sr.index, "tiempo"]
    from statsmodels.nonparametric.smoothers_lowess import lowess
    lw = lowess(sr.values, tt.values, frac=0.3)
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.scatter(tt, sr, s=3, alpha=0.15, color=INK2)
    ax.plot(lw[:, 0], lw[:, 1], color=COL_M, lw=2.2)
    ax.axhline(cn.params_["mujer"], color=INK, ls="--", lw=1)
    ax.set_ylim(-3, 3); ax.set_xlabel("Años desde la primera calificación")
    ax.set_ylabel("Residuo de Schoenfeld escalado (β mujer)")
    ax.grid(color=GRID, lw=0.6)
    save_fig(cfg, fig, "figS6_schoenfeld_mujer")

    # ------------------------------------------------------------ 9. AFT
    Xa = design(S, cfg, **M3).drop(columns="inst_grp")
    Xa["tiempo"] = Xa.tiempo.clip(lower=1 / 365.25)
    Dn = pd.get_dummies(S.nivel0, prefix="niv", dtype=float).drop(columns="niv_1")
    Xa = Xa.drop(columns="nivel0").join(Dn)
    aft = []
    fits = {}
    for name, F in [("Weibull", WeibullAFTFitter), ("Log-normal", LogNormalAFTFitter),
                    ("Log-logística", LogLogisticAFTFitter)]:
        m = F(penalizer=cfg["cox"]["penalizer"]).fit(Xa, "tiempo", "evento")
        fits[name] = m
        k = [i for i in m.summary.index if i[1] == "mujer"][0]
        sm = m.summary.loc[k]
        aft.append({"modelo": name, "TR": sm["exp(coef)"], "lo": sm["exp(coef) lower 95%"],
                    "hi": sm["exp(coef) upper 95%"], "AIC": m.AIC_})
    aft = pd.DataFrame(aft)
    save_table(cfg, aft, "17_aft_comparacion")
    log.info("AFT:\n%s", aft.round(3).to_string(index=False))
    grid = np.linspace(0.01, 4.5, 120)
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.8), sharey=True)
    for ax, name in zip(axes, ["Weibull", "Log-logística"]):
        for mval, col, lab in [(0, COL_H, "Hombres"), (1, COL_M, "Mujeres")]:
            sub = S[S.mujer == mval]
            k = KaplanMeierFitter().fit(sub.tiempo, sub.evento)
            ax.step(k.timeline, 1 - k.survival_function_.iloc[:, 0], where="post", color=col, lw=1.6,
                    label=f"{lab} · Kaplan-Meier")
            pr = fits[name].predict_survival_function(Xa.loc[sub.index], times=grid).mean(axis=1)
            ax.plot(grid, 1 - pr.values, color=col, ls="--", lw=1.4, label=f"{lab} · {name} (promedio predicho)")
        ax.set_xlabel("Años desde la primera calificación"); ax.grid(color=GRID, lw=0.6); ax.set_xlim(0, 4.7)
        ax.set_title(f"({'ab'[['Weibull', 'Log-logística'].index(name)]}) AFT {name} (AIC = {fits[name].AIC_:,.0f})".replace(",", " "), fontsize=10, loc="left")
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{100 * v:.0f}"))
        ax.legend(fontsize=6.5, frameon=False)
    axes[0].set_ylabel("% que ascendió")
    save_fig(cfg, fig, "figS7_ajuste_aft")
    # Panel único del modelo de mejor ajuste, para la figura compuesta del artículo
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for mval, col, lab in [(0, COL_H, "Hombres"), (1, COL_M, "Mujeres")]:
        sub = S[S.mujer == mval]
        k = KaplanMeierFitter().fit(sub.tiempo, sub.evento)
        ax.step(k.timeline, 100 * (1 - k.survival_function_.iloc[:, 0]), where="post", color=col, lw=1.8,
                label=f"{lab} · observado (Kaplan-Meier)")
        pr = fits["Log-logística"].predict_survival_function(Xa.loc[sub.index], times=grid).mean(axis=1)
        ax.plot(grid, 100 * (1 - pr.values), color=col, ls="--", lw=1.6, label=f"{lab} · predicho (AFT log-logístico)")
    ax.set_xlabel("Años desde la primera calificación (reglamento 2021)"); ax.set_ylabel("% que ya ascendió de nivel")
    ax.grid(color=GRID, lw=0.6); ax.set_xlim(0, 4.7); ax.set_ylim(0, 70)
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    save_fig(cfg, fig, "fig_ajuste_aft_loglogistica")

    sens = pd.DataFrame(sens)
    save_table(cfg, sens, "17_sensibilidad_adicional")
    log.info("Sensibilidad:\n%s", sens.round(3).to_string(index=False))
    save_numbers(cfg, nums)
    log.info("Listo: tablas 17_* y figuras S6–S7")


if __name__ == "__main__":
    main()
