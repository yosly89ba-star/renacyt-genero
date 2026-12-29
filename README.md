# renacyt-genero

Código del artículo *A Slower First Step: The Gender Gap in the First Promotion of Peruvian Researchers (RENACYT)*, enviado a la revista *Publications* (MDPI).

Autores: Lourdes Yosli Barturén Sánchez, Ivonne Sadith Musayón Oblitas y Javier Linkolk López Gonzales (Universidad Peruana Unión).

> **English summary.** This repository contains the code used to compare time to first promotion between women and men in Peru's National Registry of Science, Technology, and Technological Innovation (RENACYT), 2022–2026. Survival analyses (Kaplan–Meier, RMST, stratified Cox, AFT models) are in Python; the dual multiple factor analysis (DMFA) is in R. The raw data are public but contain names and identity numbers, so they are not included; see Section 2.

El análisis de supervivencia está en Python y el análisis factorial múltiple dual (AFMD), en R. `python run_all.py` reproduce las tablas y cifras del artículo; las figuras finales se generan con los dos scripts de la Sección 4.

## 1. Instalación (una sola vez)

**Python 3.13**

```bash
cd renacyt-genero
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # versiones exactas usadas en el artículo
```

**R 4.3** (solo para el AFMD). Las versiones están en `paquetes_R.txt`.

```r
install.packages(c("FactoMineR", "ggplot2", "ggrepel"))
```

## 2. Datos

Los datos no se incluyen porque el reporte original contiene nombres y documentos de identidad. Descárguelos de las fuentes públicas y guárdelos en `data/raw/` con estos nombres:

| Archivo | Fuente | Uso |
|---|---|---|
| `ReporteInvestigadores_2026-11-03.csv` | Buscador de investigadores RENACYT (CONCYTEC), corte al 03/11/2026: https://servicio-renacyt.concytec.gob.pe/busqueda-de-investigadores/ | Base principal de todos los análisis |
| `RENACYT_2023.xlsx` | Plataforma Nacional de Datos Abiertos, «Registro Nacional de Investigadores Renacyt 2023» (archivo `0_GEO_Peru-CONCYTEC-20231231.xlsx`): https://www.datosabiertos.gob.pe/dataset/registro-nacional-de-investigadores-renacyt-2023 | Solo validación (paso c) |
| `RENACYT_2024_05.csv` | Plataforma Nacional de Datos Abiertos, «Registro Nacional de Investigadores RENACYT», actualizado al 29/05/2024: https://www.datosabiertos.gob.pe | Solo validación y salidas del registro (paso c) |

`config.yaml` ya apunta a esos archivos. Ahí también están la fecha de corte, la semilla (20261103), el número de remuestras y el umbral de 30 investigadores por institución.

### Base anonimizada

La carpeta `data/anonimizada/` contiene la base de trabajo (`trayectorias_anonimizadas.csv`, 15 788 registros), sin nombres, documentos, URL ni código RENACYT: cada persona tiene un identificador aleatorio y las instituciones con menos de 30 investigadores se agrupan como «Otra». Al excluir a quienes ingresaron como Investigador Distinguido se obtienen las 15 603 personas en riesgo del análisis.

| Columna | Descripción |
|---|---|
| `id` | Identificador aleatorio |
| `mujer` | 1 = mujer; 0 = hombre |
| `area` | Gran área OCDE (o «Sin área») |
| `t0` | Inicio de vigencia de la primera calificación del reglamento 2021 |
| `cohorte` | Año de `t0` |
| `nivel0`, `nivel_actual` | Nivel de partida y nivel al 03/11/2026 |
| `evento`, `tiempo` | 1 si ascendió; años hasta el primer ascenso o hasta la censura |
| `n_ascensos`, `n_bajadas`, `n_tramos`, `niveles_ganados` | Cambios de nivel en el registro |
| `anios_sistema` | Años en el registro |
| `vino_2018` | 1 si tuvo calificación previa con el reglamento 2018 |
| `activo` | Condición de actividad al 03/11/2026 |
| `inst_grp` | Institución principal (agrupada) |

## 3. Ejecutar

```bash
python run_all.py            # todo el flujo (unos 20 minutos)
python run_all.py --sin-r    # sin el AFMD, si no tiene R
python run_all.py --desde 05 # desde un script en adelante
```

Cada script deja su registro en `outputs/logs/`, sus tablas en `outputs/tables/` y sus figuras (PNG y PDF) en `outputs/figures/`. Las cifras principales quedan en `outputs/numbers.json`.

## 4. Figuras del artículo

Después de `run_all.py`, estos dos scripts generan las figuras tal como aparecen en el artículo:

```bash
python src/28_figura_fases.py   # Figura 1: fases del estudio
python src/29_figuras_en.py     # todas las figuras en inglés, en outputs/figures_en/
```

`29_figuras_en.py` usa `traduccion_en.py` y ejecuta `afmd/23_afmd_trayectorias_en.R` para las figuras del AFMD en inglés. No modifica las tablas ni las figuras en español.

## 5. Correspondencia con la sección de Métodos

| Paso / ecuación | Script | Salida principal |
|---|---|---|
| (a) Lectura del reporte | `common.py` (`read_reporte`), `01_audit_data` | `01_resumen_calidad.csv` |
| (b) Depuración y población en riesgo | `02_build_dataset`, `03_descriptives` | `02_flujo_exclusiones.csv`, `03_tabla1_descriptivos.csv` |
| (c) Reconstrucción del tiempo y del evento | `02_build_dataset` (`tramos_2021` en `common.py`) | `data/processed/trayectorias.parquet` |
| (c) Validación con 2023 y 2024 | `09_validacion_historial` | `09_validacion_historial.csv` |
| (c) Salidas del registro (logit) | `10_sesgo_supervivencia` | `10_salida_logit.csv` |
| (d) Ec. 1 Kaplan–Meier y log-rank | `04_kaplan_meier` | figura de curvas, `04_pct_ascendio_por_anio.csv` |
| (d) Ec. 2 RMST a 4 años | `11_rmst_aft_evalue` | `11_rmst.csv` |
| (d) Ec. 3 Cox M1–M3 | `05_cox` | `05_tabla2_cox.csv` |
| (d) Ec. 4 AFT (Weibull, log-normal, log-logística) | `11_rmst_aft_evalue`, `17_respuesta_revisores` | `17_aft_comparacion.csv` |
| (d) Ec. 5 Diferencias absolutas estandarizadas | `18_diferencias_absolutas` | `18_diferencias_absolutas_ajustadas.csv` |
| (d) Niveles ganados por año | `19_trayectorias_figuras`, `21_trayectoria_por_cohorte_genero` | `19_niveles_ganados_por_anio.csv`, `21_niveles_ganados_cohorte_genero.csv` |
| (d) Ec. 6 Cox por tramos (H2) | `06_tramos_subgrupos`, `12_interacciones` | `06_cox_por_tramo.csv`, `12_pruebas_interaccion.csv` |
| (d) Interacciones y subgrupos con Holm | `06_tramos_subgrupos`, `12_interacciones` | `12_subgrupos_holm.csv` |
| (d) Ec. 7–8 AFMD | `22_panel_afmd` (Python) → `afmd/23_afmd_trayectorias.R` (R) | `23_afmd_*.csv`, `afmd_0*.png` |
| (e) Robustez y modelo logístico de tiempo discreto | `07_robustez`, `17_respuesta_revisores` | `07_robustez.csv`, `17_*.csv` |
| (e) Residuos de Schoenfeld | `05_cox`, `17_respuesta_revisores` | `05_supuesto_riesgos_proporcionales.csv` |
| (e) Ec. 9 E-value | `11_rmst_aft_evalue` | `11_evalue.csv` |
| Figuras y tabla del artículo | `24_figuras_compuestas`, `25_tabla4_articulo`, `28_figura_fases`, `29_figuras_en` | `outputs/figures/`, `outputs/figures_en/` |

## 6. Decisiones de diseño

- **Evento:** primera calificación del reglamento 2021 con un nivel superior al de partida. **Tiempo:** años desde el inicio de vigencia de la primera calificación 2021 hasta el inicio de vigencia de la calificación con la que se asciende, o hasta el 03/11/2026 (censura).
- Se excluye a quienes ingresan como Investigador Distinguido, porque esa categoría no admite ascensos.
- Cox estratificado por nivel de partida, con errores estándar agrupados por institución y penalización L2 de 0,0001.
- Los casos sin área o sin institución se conservan como categorías propias.
- El área es la gran área OCDE predominante de la columna «Área OCDE - Fuente: CTI Vitae».
- Las bases de 2023 y 2024 no entran en los modelos principales: solo validan la reconstrucción y aportan las salidas y el rango de edad para los análisis de sensibilidad.
- En el AFMD, los datos se ordenan por semestre y se dejan los nombres de fila por defecto: con nombres propios, `DMFA()` devuelve las coordenadas en otro orden. El script se detiene si detecta ese problema.

## 7. Datos personales

`data/raw/` contiene nombres y documentos de identidad y **no se publica** (está en `.gitignore`). Las bases de trabajo (`data/processed/`) no guardan nombre, documento, URL ni código RENACYT; el código se usa solo en memoria para leer el historial. Solo se publica la base de `data/anonimizada/`.

## 8. Cómo citar

Si usa este código, cite el artículo y el depósito en Zenodo: https://doi.org/10.5281/zenodo.XXXXXXX

## 9. Licencia

Código bajo licencia MIT (ver `LICENSE`).
