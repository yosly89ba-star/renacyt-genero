# -*- coding: utf-8 -*-
"""Traducción al inglés de los textos de las figuras.
Se usa solo cuando config.yaml dice «idioma: en». Las tablas y los cálculos no cambian."""
import re

# Textos completos
EXACTO = {
    # ejes y leyendas
    "Años desde la primera calificación (reglamento 2021)": "Years since first qualification (2021 regulation)",
    "Años desde la primera calificación del reglamento 2021": "Years since first qualification under the 2021 regulation",
    "Años desde la primera calificación": "Years since first qualification",
    "% que ya ascendió de nivel": "% promoted",
    "% que ascendió": "% promoted",
    "Hombres": "Men",
    "Mujeres": "Women",
    "En observación\n(H / M)": "At risk\n(M / W)",
    "Niveles ganados (promedio)": "Levels gained (mean)",
    "Años en el registro": "Years in the registry",
    "Nivel": "Level",
    "○ primer ascenso      | fin de la observación (3/11/2026)": "○ first promotion      | end of follow-up (3 Nov 2026)",
    # áreas OCDE
    "Ciencias Agrícolas": "Agricultural Sciences",
    "Ciencias Médicas y de la Salud": "Medical and Health Sciences",
    "Ciencias Naturales": "Natural Sciences",
    "Ciencias Sociales": "Social Sciences",
    "Humanidades": "Humanities",
    "Ingeniería y Tecnología": "Engineering and Technology",
    "Sin área": "No field",
    # figura de robustez (forest)
    "Modelos": "Models",
    "Por tramo de tiempo (M3)": "By time interval (M3)",
    "Robustez (M3)": "Robustness (M3)",
    "M1 · Solo género (estrato: nivel de partida)": "M1 · Gender only (stratified by starting level)",
    "M2 · + área OCDE y cohorte": "M2 · + OECD field and cohort",
    "M3 · + institución (efectos fijos) y origen 2018": "M3 · + institution (fixed effects) and 2018 origin",
    "Tramo 0–1 años": "Interval 0–1 years",
    "Tramo 1–2 años": "Interval 1–2 years",
    "Tramo 2–fin años": "Interval > 2 years",
    "Sin «Sin institución»": "Excluding «No institution»",
    "Sin quienes bajaron de nivel": "Excluding those who moved down a level",
    "Solo activos": "Active researchers only",
    "Sin «Sin área»": "Excluding «No field»",
    "Solo ingreso directo al reglamento 2021": "Direct entry under the 2021 regulation only",
    "Solo con ≥ 1 año de observación": "Only with ≥ 1 year of follow-up",
    "Tiempo discreto (logit persona-año)": "Discrete time (person-year logit)",
    "Razón de riesgos de ascender: mujeres vs. hombres (HR < 1 = ascienden más lento)":
        "Hazard ratio of promotion: women vs. men (HR < 1 = slower promotion)",
    # Schoenfeld y AFT
    "Residuo de Schoenfeld escalado (β mujer)": "Scaled Schoenfeld residual (β women)",
    "Hombres · Kaplan-Meier": "Men · Kaplan-Meier",
    "Mujeres · Kaplan-Meier": "Women · Kaplan-Meier",
    "Hombres · Weibull (promedio predicho)": "Men · Weibull (mean predicted)",
    "Mujeres · Weibull (promedio predicho)": "Women · Weibull (mean predicted)",
    "Hombres · Log-logística (promedio predicho)": "Men · Log-logistic (mean predicted)",
    "Mujeres · Log-logística (promedio predicho)": "Women · Log-logistic (mean predicted)",
    "Hombres · observado (Kaplan-Meier)": "Men · observed (Kaplan-Meier)",
    "Mujeres · observado (Kaplan-Meier)": "Women · observed (Kaplan-Meier)",
    "Hombres · predicho (AFT log-logístico)": "Men · predicted (log-logistic AFT)",
    "Mujeres · predicho (AFT log-logístico)": "Women · predicted (log-logistic AFT)",
}

# Fragmentos (para textos que llevan números)
PARTES = [
    ("HR mujeres vs. hombres (M3 dentro de cada grupo) · * p < 0,05 tras corrección de Holm",
     "HR women vs. men (M3 within each group) · * p < 0.05 after Holm correction"),
    (" a los 3 años", " at 3 years"),
    ("Parte en ", "Starting level "),
    ("Hombre · ", "Man · "), ("Mujer · ", "Woman · "),
    ("sin ascenso", "no promotion"), ("1 nivel ganado", "1 level gained"), (" niveles ganados", " levels gained"),
    ("Cohorte ", "Cohort "), (" · M = ", " · W = "), ("(H = ", "(M = "),
    ("(a) AFT Weibull", "(a) Weibull AFT"), ("(b) AFT Log-logística", "(b) Log-logistic AFT"),
    ("Tramo ", "Interval "),
]

_DEC = re.compile(r"(?<=\d),(?=\d)")
_VISTOS = set()


def traducir(s):
    if s is None or not isinstance(s, str) or not s.strip():
        return s
    clave = s.strip()
    if clave in EXACTO:
        t = EXACTO[clave]
    else:
        t = s
        for a, b in PARTES:
            t = t.replace(a, b)
        if t == s and re.search(r"[áéíóúñÁÉÍÓÚ]|\b(de|del|y|los|las|Sin|Solo|años)\b", s) and s not in _VISTOS:
            _VISTOS.add(s)          # texto sin traducción: queda registrado para revisarlo
            print(f"[sin traducción] {s!r}")
    if _DEC.search(t):
        t = _DEC.sub(".", t)
    t = re.sub(r"(?<=\d)[ \u202f\u00a0](?=\d{3}\b)", ",", t)   # 3 123 -> 3,123
    return t.replace("−", "-")
