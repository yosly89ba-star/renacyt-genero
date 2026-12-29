# -*- coding: utf-8 -*-
"""24 · Figuras compuestas del artículo (paneles a, b, c).
Une figuras ya generadas por los scripts 04, 17, 19, 21 y 23 (R), sin volver a calcular nada.
Salida: outputs/figures/articulo_fig3.png ... articulo_fig8.png (las figuras 1 y 2 son la de fases y el diagrama causal)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from common import load_config, get_logger, out_dir

FUENTES = ["DejaVuSans-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf"]


def fuente(tam):
    for f in FUENTES:
        try:
            return ImageFont.truetype(f, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def abrir(fig_dir, nombre, ancho):
    im = Image.open(fig_dir / f"{nombre}.png").convert("RGB")
    return im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)


def rotular(im, letra, tam):
    """Agrega una franja blanca arriba con la letra del panel."""
    franja = round(tam * 1.6)
    out = Image.new("RGB", (im.width, im.height + franja), "white")
    out.paste(im, (0, franja))
    ImageDraw.Draw(out).text((round(tam * 0.4), round(tam * 0.25)), f"({letra})", fill="black", font=fuente(tam))
    return out


def fila(ims, sep=40):
    h = max(i.height for i in ims)
    out = Image.new("RGB", (sum(i.width for i in ims) + sep * (len(ims) - 1), h), "white")
    x = 0
    for i in ims:
        out.paste(i, (x, 0)); x += i.width + sep
    return out


def columna(ims, sep=40):
    w = max(i.width for i in ims)
    out = Image.new("RGB", (w, sum(i.height for i in ims) + sep * (len(ims) - 1)), "white")
    y = 0
    for i in ims:
        out.paste(i, ((w - i.width) // 2, y)); y += i.height + sep
    return out


def main():
    cfg = load_config(); log = get_logger("24_figuras_compuestas", cfg)
    fd = out_dir(cfg, "figures"); T = 64
    faltan = [f for f in ("afmd_01_valores_propios", "afmd_02_variables_parciales", "afmd_03_grupos_semestres",
                          "afmd_05_trayectorias_cohorte", "afmd_05_trayectorias_area") if not (fd / f"{f}.png").exists()]
    if faltan:
        log.warning("Faltan figuras del AFMD (corra el paso 23 en R); se omiten las figuras 7 y 8: %s", faltan)
    comp = {
        # Fig. 3: (a) Kaplan-Meier, (b) ajuste del AFT log-logístico
        "articulo_fig3": fila([rotular(abrir(fd, "fig01_kaplan_meier", 2200), "a", T),
                               rotular(abrir(fd, "fig_ajuste_aft_loglogistica", 2200), "b", T)]),
        # Fig. 4: (a) niveles ganados, total; (b) por cohorte
        "articulo_fig4": columna([rotular(abrir(fd, "fig_trayectoria_media_genero", 2600), "a", T),
                                  rotular(abrir(fd, "fig_trayectoria_cohorte_genero", 4000), "b", T)]),
        # Fig. 5 y 6: sin cambios
        "articulo_fig5": abrir(fd, "fig02_forest_cox", 3000),
        "articulo_fig6": abrir(fd, "fig03_subgrupos", 3000),
    }
    if not faltan:
        comp.update({
        # Fig. 7: (a) valores propios, (b) semestres, (c) círculo de correlaciones
        "articulo_fig7": columna([fila([rotular(abrir(fd, "afmd_01_valores_propios", 2000), "a", T),
                                        rotular(abrir(fd, "afmd_03_grupos_semestres", 2000), "b", T)]),
                                  rotular(abrir(fd, "afmd_02_variables_parciales", 2600), "c", T)]),
        # Fig. 8: (a) trayectorias AFMD por cohorte, (b) por área
        "articulo_fig8": columna([rotular(abrir(fd, "afmd_05_trayectorias_cohorte", 3200), "a", T),
                                  rotular(abrir(fd, "afmd_05_trayectorias_area", 3200), "b", T)]),
        })
    for nombre, im in comp.items():
        im.save(fd / f"{nombre}.png", dpi=(300, 300))
        log.info("%s: %d × %d px", nombre, *im.size)


if __name__ == "__main__":
    main()
