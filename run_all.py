# -*- coding: utf-8 -*-
"""Ejecuta, en orden, todos los scripts del artículo y registra el tiempo de cada uno.

Uso (desde la carpeta del proyecto):
  python run_all.py                 # todo el flujo
  python run_all.py --desde 05      # desde el 05 en adelante
  python run_all.py --solo 11       # solo el 11
  python run_all.py --sin-r         # omite el AFMD en R (paso 23)
"""
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
# (script, paso de Métodos)
ORDEN = [
    ("00_check_env", "control"),
    ("01_audit_data", "(a)-(b)"), ("02_build_dataset", "(b)-(c)"), ("03_descriptives", "(b)"),
    ("09_validacion_historial", "(c)"), ("10_sesgo_supervivencia", "(c)"),
    ("04_kaplan_meier", "(d) ec. 1"), ("05_cox", "(d) ec. 3"), ("11_rmst_aft_evalue", "(d) ec. 2, 4; (e) ec. 9"),
    ("18_diferencias_absolutas", "(d) ec. 5"), ("19_trayectorias_figuras", "(d) niveles ganados"),
    ("21_trayectoria_por_cohorte_genero", "(d) niveles ganados por cohorte"),
    ("06_tramos_subgrupos", "(d) ec. 6 y subgrupos"), ("12_interacciones", "(d) LR y Holm"),
    ("07_robustez", "(e)"), ("17_respuesta_revisores", "(e)"),
    ("22_panel_afmd", "(d) panel AFMD"), ("23_afmd_trayectorias", "(d) ec. 7-8, R"),
    ("24_figuras_compuestas", "figuras 3 a 8 del artículo"), ("25_tabla4_articulo", "tabla 4 del artículo"),
]


def correr(s):
    if s.startswith("23_"):
        rs = shutil.which("Rscript")
        if not rs:
            sys.exit("No se encontró Rscript. Instale R (ver paquetes_R.txt) o use --sin-r.")
        return subprocess.run([rs, str(SRC / "afmd" / f"{s}.R")], cwd=ROOT,
                              env={**__import__("os").environ, "LC_ALL": "C.UTF-8"}).returncode
    return subprocess.run([sys.executable, str(SRC / f"{s}.py")], cwd=SRC).returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde"); ap.add_argument("--solo"); ap.add_argument("--sin-r", action="store_true")
    a = ap.parse_args()
    lista = ORDEN
    if a.solo:
        lista = [x for x in ORDEN if x[0].startswith(a.solo)]
    elif a.desde:
        i = next(i for i, x in enumerate(ORDEN) if x[0].startswith(a.desde))
        lista = ORDEN[i:]
    if a.sin_r:
        lista = [x for x in lista if not x[0].startswith("23_")]
    t0 = time.time()
    for s, paso in lista:
        t = time.time()
        print(f"\n===== {s}  [Métodos {paso}] =====", flush=True)
        rc = correr(s)
        print(f"===== {s}: {'OK' if rc == 0 else 'ERROR'} ({(time.time() - t) / 60:.1f} min) =====", flush=True)
        if rc != 0:
            sys.exit(f"Se detuvo en {s}. Revise outputs/logs/{s}.log")
    print(f"\nTodo listo en {(time.time() - t0) / 60:.1f} min. Resultados en outputs/.")


if __name__ == "__main__":
    main()
