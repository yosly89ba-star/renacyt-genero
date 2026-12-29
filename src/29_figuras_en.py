# -*- coding: utf-8 -*-
"""29 · Figuras del artículo en inglés.

No reemplaza ni modifica ningún archivo del proyecto (ni config.yaml, ni common.py, ni los
scripts). Corre los mismos scripts de figuras, traduce sus textos al inglés y guarda todo en
outputs/figures_en. Las figuras y las tablas en español no se tocan.

Uso (desde la carpeta del proyecto):   python src/29_figuras_en.py
"""
import glob
import os
import runpy
import shutil
import subprocess
import sys
import time
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
os.environ["RENACYT_IDIOMA"] = "en"
os.chdir(SRC)
sys.path.insert(0, str(SRC))

import matplotlib
matplotlib.use("Agg")
import matplotlib.text as mtext  # noqa: E402

import common  # noqa: E402
from traduccion_en import traducir  # noqa: E402

# 1) Las figuras van a outputs/figures_en (solo dentro de esta ejecución)
_out_dir = common.out_dir


def out_dir_en(cfg, sub):
    return _out_dir(cfg, "figures_en" if sub == "figures" else sub)


common.out_dir = out_dir_en

# 2) Todo texto que dibuje matplotlib pasa por la traducción
#    (si common.py ya trae su propia traducción, se usa esa para no traducir dos veces)
if not hasattr(common, "_activar_ingles"):
    _set_text = mtext.Text.set_text
    mtext.Text.set_text = lambda self, s: _set_text(self, traducir(s))

PY = ["28_figura_fases", "04_kaplan_meier", "19_trayectorias_figuras", "21_trayectoria_por_cohorte_genero",
      "06_tramos_subgrupos", "07_robustez", "17_respuesta_revisores"]


def paso(nombre, funcion):
    t = time.time()
    print(f"\n===== {nombre} (inglés) =====", flush=True)
    try:
        funcion()
    except SystemExit as e:
        if e.code not in (None, 0):
            sys.exit(f"ERROR en {nombre}. Mande una captura de esta ventana.")
    except Exception as e:
        print(f"ERROR en {nombre}: {e}")
        sys.exit("Se detuvo. Mande una captura de esta ventana.")
    print(f"===== OK ({(time.time() - t) / 60:.1f} min) =====", flush=True)


def correr_py(s):
    paso(s, lambda: runpy.run_path(str(SRC / f"{s}.py"), run_name="__main__"))


def rscript():
    r = shutil.which("Rscript")
    if r:
        return r
    cand = sorted(glob.glob(r"C:\Program Files\R\R-*\bin\Rscript.exe"))
    return cand[-1] if cand else None


def pdf_y_png():
    """Deja las 8 figuras del artículo en PNG y PDF, con nombres articulo_fig1 ... articulo_fig8."""
    from PIL import Image
    fd = ROOT / "outputs" / "figures_en"
    for ext in ("png", "pdf"):
        dag = fd / f"fig2_dag_en.{ext}"
        if dag.exists():
            shutil.copyfile(dag, fd / f"articulo_fig2.{ext}")
    for n in range(1, 9):
        png = fd / f"articulo_fig{n}.png"
        pdf = fd / f"articulo_fig{n}.pdf"
        if png.exists() and n not in (1, 2):        # la 1 y la 2 ya tienen su PDF vectorial
            Image.open(png).convert("RGB").save(pdf, "PDF", resolution=300)
        print(f"  Figura {n}: {'PNG' if png.exists() else '—'} · {'PDF' if pdf.exists() else '—'}")


def main():
    t0 = time.time()
    if "--compuestas" not in sys.argv:
        for s in PY:
            correr_py(s)
        r = rscript()
        if not r:
            print("\nNo se encontró Rscript. Falta la parte de R. Abra RStudio y escriba en la consola:\n"
                  f'  setwd("{ROOT.as_posix()}")\n'
                  '  source("src/afmd/23_afmd_trayectorias_en.R", encoding = "UTF-8")\n'
                  "Luego vuelva a esta ventana y escriba:\n"
                  "  python src\\29_figuras_en.py --compuestas")
            return

        def corre_r():
            rc = subprocess.run([r, str(SRC / "afmd" / "23_afmd_trayectorias_en.R")], cwd=ROOT,
                                env={**os.environ, "LC_ALL": "C.UTF-8"}).returncode
            if rc != 0:
                raise RuntimeError("el script de R terminó con error")
        paso("23_afmd_trayectorias_en (R)", corre_r)
    correr_py("24_figuras_compuestas")
    print("\nFiguras del artículo en inglés:")
    pdf_y_png()
    print(f"\nListo en {(time.time() - t0) / 60:.1f} min. Figuras en inglés: {ROOT / 'outputs' / 'figures_en'}")


if __name__ == "__main__":
    main()
