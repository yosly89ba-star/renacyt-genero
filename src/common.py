# -*- coding: utf-8 -*-
"""Utilidades compartidas: configuración, rutas, registro, lectura del reporte RENACYT,
historial de calificaciones y modelo de Cox."""
from __future__ import annotations

import json
import logging
import platform
import re
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]

NIVEL_ORD = {"VII": 1, "VI": 2, "V": 3, "IV": 4, "III": 5, "II": 6, "I": 7,
             "Investigador Distinguido": 8, "ID": 8}            # el historial escribe "ID"
NIVEL_LAB = {1: "VII", 2: "VI", 3: "V", 4: "IV", 5: "III", 6: "II", 7: "I", 8: "Distinguido"}
AREAS = ["Ciencias Naturales", "Ingeniería y Tecnología", "Ciencias Médicas y de la Salud",
         "Ciencias Agrícolas", "Ciencias Sociales", "Humanidades"]
REGLAMENTO = "RENACYT 2021(RP 090-2022-CONCYTEC-P)"


# ------------------------------------------------------------------ configuración
def load_config() -> dict:
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def path(cfg: dict, key: str) -> Path:
    p = ROOT / cfg["paths"][key]
    p.mkdir(parents=True, exist_ok=True)
    return p


def out_dir(cfg: dict, sub: str) -> Path:
    p = path(cfg, "outputs") / sub
    p.mkdir(parents=True, exist_ok=True)
    return p


def corte(cfg: dict) -> pd.Timestamp:
    return pd.Timestamp(cfg["fecha_corte"])


# ------------------------------------------------------------------ registro
def get_logger(name: str, cfg: dict) -> logging.Logger:
    log = logging.getLogger(name)
    if log.handlers:
        return log
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", "%Y-%m-%d %H:%M:%S")
    fh = logging.FileHandler(out_dir(cfg, "logs") / f"{name}.log", mode="w", encoding="utf-8")
    sh = logging.StreamHandler(sys.stdout)
    for h in (fh, sh):
        h.setFormatter(fmt)
        log.addHandler(h)
    log.info("Python %s | %s", platform.python_version(), platform.platform())
    return log


class Timer:
    def __init__(self, log, label):
        self.log, self.label = log, label

    def __enter__(self):
        self.t = time.time()
        self.log.info("Inicio: %s", self.label)
        return self

    def __exit__(self, *a):
        self.log.info("Fin: %s (%.1f s)", self.label, time.time() - self.t)


# ------------------------------------------------------------------ salidas
def save_numbers(cfg: dict, values: dict) -> None:
    """Acumula cifras clave en outputs/numbers.json (luego 15 las convierte en macros LaTeX)."""
    f = path(cfg, "outputs") / "numbers.json"
    data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for k, v in values.items():
        data[k] = float(v) if isinstance(v, (np.floating, np.integer, float, int)) and not isinstance(v, bool) else v
    f.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def save_table(cfg: dict, df: pd.DataFrame, name: str, index: bool = False) -> Path:
    p = out_dir(cfg, "tables") / f"{name}.csv"
    df.to_csv(p, index=index, encoding="utf-8")
    return p


SER = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
COL_H, COL_M = SER[0], SER[1]           # hombres azul, mujeres naranja (en todas las figuras)
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#ffffff"


def setup_matplotlib():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID,
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                         "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
                         "axes.spines.top": False, "axes.spines.right": False,
                         "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.bbox": "tight"})
    return plt


def save_fig(cfg: dict, fig, name: str) -> None:
    d = out_dir(cfg, "figures")
    fig.savefig(d / f"{name}.png", dpi=300)
    fig.savefig(d / f"{name}.pdf")
    import matplotlib.pyplot as plt
    plt.close(fig)


# ------------------------------------------------------------------ texto
def norm_text(s):
    """Mayúsculas, sin tildes y sin espacios extra (para comparar nombres)."""
    if pd.isna(s):
        return s
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", s).strip().upper()


_TOK = {"UNIV": "UNIVERSIDAD", "UNIVERS": "UNIVERSIDAD", "NAC": "NACIONAL", "EDUC": "EDUCACION"}
_ALIAS = {
    "UNIVERSIDAD NACIONAL DE SAN AGUSTIN DE AREQUIPA": "UNIVERSIDAD NACIONAL DE SAN AGUSTIN",
    "UNIVERSIDAD PRIVADA ANTENOR ORREGO TRUJILLO": "UNIVERSIDAD PRIVADA ANTENOR ORREGO",
    "UNIVERSIDAD NACIONAL DEL ALTIPLANO": "UNIVERSIDAD NACIONAL DEL ALTIPLANO PUNO",
    "UNIVERSIDAD NACIONAL DEL ALTIPLANO DE PUNO": "UNIVERSIDAD NACIONAL DEL ALTIPLANO PUNO",
    "UNIVERSIDAD PRIVADA CESAR VALLEJO": "UNIVERSIDAD CESAR VALLEJO",
    "UNIVERSIDAD NACIONAL JORGE BASADRE G": "UNIVERSIDAD NACIONAL JORGE BASADRE GROHMANN",
    "UNIVERSIDAD NACIONAL JOSE FAUSTINO SANCHEZ CARRI": "UNIVERSIDAD NACIONAL JOSE FAUSTINO SANCHEZ CARRION",
    "UNIVERSIDAD NACIONAL DE SAN CRISTOBAL DH": "UNIVERSIDAD NACIONAL DE SAN CRISTOBAL DE HUAMANGA",
    "UNIVERSIDAD SAN MARTIN DE PORRES": "UNIVERSIDAD DE SAN MARTIN DE PORRES",
    "UNIVERSIDAD NACIONAL HERMILIO VALDIZAN HUANUCO": "UNIVERSIDAD NACIONAL HERMILIO VALDIZAN",
    "ASOCIACION CIVIL UNIVERSIDAD DE CIENCIAS Y HUMANIDADES": "UNIVERSIDAD DE CIENCIAS Y HUMANIDADES",
}


def norm_inst(s):
    """Normaliza el nombre de institución autodeclarado (tildes, razón social, abreviaturas)."""
    s = norm_text(s)
    if pd.isna(s):
        return np.nan
    s = re.sub(r"\bS\.?\s?A\.?\s?C\.?(?=\s|$)|\bS\.?A\.?(?=\s|$)|SOCIEDAD ANONIMA CERRADA"
               r"|\bO UTP\b.*$|\bSAC\b|\bE\.?I\.?R\.?L\.?", "", s)
    s = re.sub(r"[^A-Z ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if s in ("", "NULL"):
        return np.nan
    s = " ".join(_TOK.get(t, t) for t in s.split())
    s = re.sub(r" (UNFV|UPSJB|UNTELS|UCH|S R L)$", "", s)
    s = s.replace("VELASQ UEZ", "VELASQUEZ").replace("VILLAREAL", "VILLARREAL")
    return _ALIAS.get(s, s)


# ------------------------------------------------------------------ lectura del reporte
# El CSV de CTI Vitae no entrecomilla los campos con comas (institución, áreas OCDE, historial):
# se lee línea a línea con una expresión regular anclada en campos de valor conocido.
_PAT = re.compile(
    r"^([^,]*),([^,]*),([^,]*),(.*?),(.*)," + re.escape(REGLAMENTO) + r","
    r"([^,]*),([^,]*),([^,]*),(.*),(https://ctivitae[^,]*),(Masculino|Femenino),"
    r"([^,]*),([^,]*),(.*)$")
_COLS = ["codigo", "tipodoc", "nrodoc", "nombre", "institucion", "condicion", "emision", "nivel",
         "previa_ocde", "url", "genero", "f_ingreso", "f_ultprod", "historial"]


def read_reporte(cfg: dict) -> tuple[pd.DataFrame, int, int]:
    """Devuelve (base cruda, filas en el archivo, filas no leídas)."""
    f = ROOT / cfg["paths"]["reporte"]
    rows, bad, n = [], 0, 0
    with open(f, encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            n += 1
            m = _PAT.match(line.rstrip("\r\n"))
            if m:
                rows.append(m.groups())
            else:
                bad += 1
    df = pd.DataFrame(rows, columns=_COLS)
    # "Ver calificación previa 2018" puede traer ", Vigencia: ..." que se desborda al campo OCDE
    sp = df.previa_ocde.str.extract(r"^(.*?(?:,?\s*Vigencia: [^,]*)?),(.*)$")
    df["previa2018"], df["ocde"] = sp[0], sp[1]
    df = df.drop(columns="previa_ocde")
    for c in df.columns:
        df[c] = df[c].str.strip()
    return df, n, bad


def area_principal(ocde: str):
    """Gran área OCDE más mencionada en CTI Vitae; descarta valores basura ('n|nu|null')."""
    c = {}
    for a in str(ocde).split("||"):
        g = a.split("|")[0].strip()
        if g in AREAS:
            c[g] = c.get(g, 0) + 1
    if not c:
        return "Sin área"
    return max(AREAS, key=lambda a: (c.get(a, 0), -AREAS.index(a)))


def tramos_2021(historial: str) -> list[tuple]:
    """Tramos del reglamento 2021, limpios: (inicio, fin, nivel 1–8, emisión, puntaje, grupo).
    Sin repetidos exactos ni niveles '-'. Ordenados por inicio y emisión."""
    out = set()
    for e in str(historial).split(" | "):
        p = e.split(",")
        if len(p) < 6 or p[0].strip() != "RENACYT 2021" or p[2].strip() not in NIVEL_ORD:
            continue
        v = p[5].split("-")
        ini = pd.to_datetime(v[0], dayfirst=True, errors="coerce")
        fin = pd.to_datetime(v[1], dayfirst=True, errors="coerce") if len(v) > 1 and v[1].strip() else pd.NaT
        emi = pd.to_datetime(p[4], dayfirst=True, errors="coerce")
        try:
            pts = float(p[3]) if p[3] else np.nan
        except ValueError:
            pts = np.nan
        if pd.notna(ini):
            out.add((ini, fin, NIVEL_ORD[p[2].strip()], emi, pts, p[1].strip()))
    # desempate determinista: inicio, emisión, puntaje y grupo (sin depender del orden del conjunto)
    return sorted(out, key=lambda x: (x[0], x[3] if pd.notna(x[3]) else pd.Timestamp.min,
                                      x[4] if pd.notna(x[4]) else -1.0, str(x[5])))


def nivel_en_fecha(tramos: list[tuple], t: pd.Timestamp):
    """Nivel vigente en la fecha t (el de inicio más reciente cuyo tramo contiene t)."""
    c = [x for x in tramos if x[0] <= t and (pd.isna(x[1]) or t < x[1])]
    return c[-1][2] if c else None


# ------------------------------------------------------------------ datos procesados
def load_analytic(cfg: dict) -> pd.DataFrame:
    f = path(cfg, "processed") / "trayectorias.parquet"
    if not f.exists():
        sys.exit("Falta data/processed/trayectorias.parquet: ejecute antes 02_build_dataset.py")
    return pd.read_parquet(f)


def poblacion_riesgo(df: pd.DataFrame) -> pd.DataFrame:
    """Quienes pueden ascender: se excluye a quienes empiezan como Investigador Distinguido."""
    return df[df.nivel0 < 8].copy()


# ------------------------------------------------------------------ Cox
def design(data: pd.DataFrame, cfg: dict, area=True, cohorte=True, inst=True, extra=()) -> pd.DataFrame:
    X = data[["tiempo", "evento", "mujer", "nivel0", "inst_grp"]].copy()
    if area:
        D = pd.get_dummies(data.area, prefix="area", dtype=float)
        X = X.join(D.drop(columns=f"area_{cfg['cox']['area_referencia']}", errors="ignore"))
    if cohorte:
        D = pd.get_dummies(data.cohorte, prefix="coh", dtype=float)
        X = X.join(D.drop(columns=D.columns[0]))
    if inst:
        D = pd.get_dummies(data.inst_grp, prefix="inst", dtype=float)
        X = X.join(D.drop(columns="inst_Otra (<30 inv.)", errors="ignore"))
    for e in extra:
        if data[e].nunique() > 1:
            X[e] = data[e].astype(float)
    keep = (X.nunique() > 1) | X.columns.isin(["tiempo", "evento", "nivel0", "inst_grp", "mujer"])
    return X.loc[:, keep]


def fit_cox(data: pd.DataFrame, cfg: dict, **kw):
    """Cox estratificado por nivel de partida, errores agrupados por institución.
    Devuelve (modelo, dict con HR de mujer)."""
    from lifelines import CoxPHFitter
    X = design(data, cfg, **kw)
    c = CoxPHFitter(penalizer=cfg["cox"]["penalizer"]).fit(
        X, "tiempo", "evento", strata=["nivel0"], cluster_col="inst_grp", robust=True)
    s = c.summary.loc["mujer"]
    return c, dict(HR=s["exp(coef)"], lo=s["exp(coef) lower 95%"], hi=s["exp(coef) upper 95%"],
                   p=s["p"], n=int(c._n_examples), eventos=int(X.evento.sum()))


M3 = dict(area=True, cohorte=True, inst=True, extra=("vino_2018",))

# ------------------------------------------------------------------ k-means
KM_FEAT = ["nivel0", "nivel_actual", "velocidad", "n_ascensos", "anios_sistema"]


def kmeans_data(cfg: dict):
    """Población y matriz estandarizada del k-means (compartida por 08 y 13)."""
    B = load_analytic(cfg)
    K0 = B[B.anios_sistema >= cfg["poblacion"]["min_anios_kmeans"]].copy()
    K0["velocidad"] = K0.niveles_ganados.clip(lower=0) / K0.anios_sistema      # niveles por año
    Z = ((K0[KM_FEAT] - K0[KM_FEAT].mean()) / K0[KM_FEAT].std(ddof=0)).values
    return K0, Z
