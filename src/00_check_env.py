# -*- coding: utf-8 -*-
"""00 · Verifica librerías, config.yaml y que la base principal tenga el formato esperado."""
import importlib

from common import REGLAMENTO, ROOT, get_logger, load_config

REQ = ["pandas", "numpy", "scipy", "statsmodels", "lifelines", "matplotlib", "openpyxl", "joblib",
       "yaml", "pyarrow"]
ENCABEZADO = ["Codigo Renacyt", "Tipo Documento", "N° Documento", "Investigador",
              "Institución Principal Autodeclarada en CTI VITAE", "Reglamento", "Condición de Actividad",
              "Emision de Constancia", "Nivel", "Ver calificación previa Reglamento 2018",
              "Área OCDE - Fuente: CTI Vitae", "URL CTI Vitae", "Genero", "Fecha de ingreso Renacyt",
              "Fecha de última producción científica", "Calificaciones RENACYT"]


def main():
    cfg = load_config()
    log = get_logger("00_check_env", cfg)
    ok = True
    for m in REQ:
        try:
            mod = importlib.import_module(m)
            log.info("%-12s %s", m, getattr(mod, "__version__", "?"))
        except ImportError:
            ok = False
            log.error("Falta la librería %s: pip install -r requirements.txt", m)

    f = ROOT / cfg["paths"]["reporte"]
    if not f.exists():
        ok = False
        log.error("No existe la base principal: %s (revise paths.reporte en config.yaml)", f)
    else:
        with open(f, encoding="utf-8") as fh:
            head = fh.readline()
            linea = fh.readline()
        for c in ENCABEZADO:
            if c not in head:
                ok = False
                log.error("La columna '%s' no está en el encabezado de %s", c, f.name)
        if f"Condición de Actividad a fecha" in head:
            fecha = head.split("Condición de Actividad a fecha")[1].split(",")[0].strip()
            log.info("Fecha de corte según el encabezado: %s · config.yaml: %s", fecha, cfg["fecha_corte"])
        if REGLAMENTO not in linea:
            log.warning("La primera fila no contiene '%s': el lector puede no reconocer las filas", REGLAMENTO)
        log.info("Base principal: %s (%.1f MB)", f.name, f.stat().st_size / 1e6)

    for fecha, rel in (cfg["paths"].get("validacion") or {}).items():
        g = ROOT / rel
        log.info("Validación %s: %s", fecha, "presente" if g.exists() else "AUSENTE (el script 09 la omite)")
    log.info("RESULTADO: %s", "todo listo" if ok else "corrija los errores de arriba antes de seguir")
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
