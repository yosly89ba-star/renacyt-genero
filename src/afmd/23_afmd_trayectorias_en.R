# =============================================================================
# Análisis Factorial Múltiple Dual (AFMD / DMFA) de las trayectorias RENACYT
# Adaptado del script del curso (afmd_rendimiento_estudiantes.R)
# =============================================================================
# Estructura
#   - Grupos de individuos  = semestres (2022-1 a 2026-2; 10 grupos).
#   - Individuos            = investigador × semestre (toda la población en riesgo
#                             presente en cada semestre; N = 15 603 personas).
#   - Variables comunes     = 6 variables que cambian en el tiempo, reconstruidas
#                             del historial de calificaciones (22_panel_afmd.py).
#   - Suplementarias        = género, área, cohorte (se usan para las trayectorias).
# Pregunta: ¿cómo se desplazan hombres y mujeres en el espacio común de la
# trayectoria a lo largo de los semestres?
# Uso: LC_ALL=C.UTF-8 Rscript src/afmd/23_afmd_trayectorias.R   (desde la carpeta del proyecto)
# =============================================================================
suppressPackageStartupMessages({library(FactoMineR); library(ggplot2); library(ggrepel)})
set.seed(20261103)
# Versión en inglés de 23_afmd_trayectorias.R: figuras en outputs/figures_en (no modifica las de español)
EN <- TRUE
options(OutDec = if (EN) "." else ",")   # coma decimal en español, punto en inglés
dir_fig <- if (EN) "outputs/figures_en" else "outputs/figures"
dir_tab <- if (EN) "outputs/tables_en" else "outputs/tables"   # en inglés no se sobrescriben las tablas
dir.create(dir_fig, showWarnings = FALSE, recursive = TRUE); dir.create(dir_tab, showWarnings = FALSE, recursive = TRUE)
COL <- c(Hombre = "#2a78d6", Mujer = "#eb6834")
LEY <- if (EN) c(Hombre = "Men", Mujer = "Women") else c(Hombre = "Hombres", Mujer = "Mujeres")
AREA_EN <- c("Ciencias Agrícolas" = "Agricultural Sciences", "Ciencias Médicas y de la Salud" = "Medical and Health Sciences",
             "Ciencias Naturales" = "Natural Sciences", "Ciencias Sociales" = "Social Sciences",
             "Humanidades" = "Humanities", "Ingeniería y Tecnología" = "Engineering and Technology", "Sin área" = "No field")

datos <- read.csv("data/processed/panel_afmd.csv", encoding = "UTF-8")
semestres <- paste0(rep(2022:2026, each = 2), "-", rep(1:2, 5))
datos$semestre <- factor(datos$semestre, levels = semestres)
vars <- c("nivel", "puntaje", "niveles_ganados", "anios_registro", "calificaciones", "meses_vigente")
etq  <- c(nivel = "Nivel", puntaje = "Puntaje", niveles_ganados = "Niveles ganados",
          anios_registro = "Años en el registro", calificaciones = "N.º de calificaciones",
          meses_vigente = "Meses con la calificación vigente")
if (EN) etq <- c(nivel = "Level", puntaje = "Score", niveles_ganados = "Levels gained",
                 anios_registro = "Years in the registry", calificaciones = "No. of qualifications",
                 meses_vigente = "Months with current qualification")
# Ordenar por semestre y dejar los nombres de fila por defecto: con nombres propios,
# DMFA devuelve las coordenadas de los individuos en un orden distinto al de los datos.
datos <- datos[order(datos$semestre, datos$id), ]; rownames(datos) <- NULL

# -----------------------------------------------------------------------------
# 1. Ajuste del AFMD
# -----------------------------------------------------------------------------
res <- DMFA(datos[, c("semestre", vars)], num.fact = 1, scale.unit = TRUE, ncp = 5, graph = FALSE)
eig <- res$eig
write.csv(round(eig, 3), file.path(dir_tab, "23_afmd_valores_propios.csv"))
write.csv(round(res$var$cor[, 1:3], 3), file.path(dir_tab, "23_afmd_variables_globales.csv"))
print(round(eig, 2)); print(round(res$var$cor[, 1:2], 3))
# Control de alineación: la correlación de cada variable con la Dim 1 de los individuos de un semestre
# debe coincidir con la variable parcial de ese semestre
x <- datos$semestre == "2026-2"
chk <- max(abs(cor(datos[x, vars], res$ind$coord[x, 1]) - res$var.partiel[["2026-2"]][, 1]))
cat("Control de alineación (debe ser ~0):", round(chk, 4), "\n"); stopifnot(chk < 0.01)
xl <- sprintf("Dim 1 (%.1f %%)", eig[1, 2]); yl <- sprintf("Dim 2 (%.1f %%)", eig[2, 2])
pct <- function(x) if (EN) sprintf("%.1f%%", x) else gsub("\\.", ",", sprintf("%.1f %%", x))
xl <- paste0("Dim 1 (", pct(eig[1, 2]), ")"); yl <- paste0("Dim 2 (", pct(eig[2, 2]), ")")
tema <- theme_minimal(base_size = 12) + theme(panel.grid.minor = element_blank())

# -----------------------------------------------------------------------------
# 2. Valores propios
# -----------------------------------------------------------------------------
e <- data.frame(dim = factor(seq_len(nrow(eig))), pct = eig[, 2])
g <- ggplot(e, aes(dim, pct)) + geom_col(fill = "#3B6FB6", width = 0.65) +
  geom_text(aes(label = pct(pct)), vjust = -0.4, size = 3.5) +
  labs(x = if (EN) "Dimension" else "Dimensión", y = if (EN) "% of inertia" else "% de inercia") + tema
ggsave(file.path(dir_fig, "afmd_01_valores_propios.png"), g, width = 6.5, height = 4, dpi = 300, bg = "white")

# -----------------------------------------------------------------------------
# 3. Variables globales y parciales por semestre
# -----------------------------------------------------------------------------
parcial <- do.call(rbind, lapply(names(res$var.partiel), function(s) {
  m <- res$var.partiel[[s]]
  data.frame(semestre = s, variable = etq[rownames(m)], Dim.1 = m[, 1], Dim.2 = m[, 2])
}))
parcial$semestre <- factor(parcial$semestre, levels = semestres)
parcial$orden <- as.integer(parcial$semestre)
global <- data.frame(variable = etq[rownames(res$var$cor)], Dim.1 = res$var$cor[, 1], Dim.2 = res$var$cor[, 2])
circulo <- data.frame(x = cos(seq(0, 2 * pi, length.out = 200)), y = sin(seq(0, 2 * pi, length.out = 200)))
g <- ggplot() +
  geom_path(data = circulo, aes(x, y), colour = "grey70") +
  geom_hline(yintercept = 0, linetype = "dashed", colour = "grey60") +
  geom_vline(xintercept = 0, linetype = "dashed", colour = "grey60") +
  geom_path(data = parcial, aes(Dim.1, Dim.2, group = variable, colour = variable), alpha = 0.6) +
  geom_point(data = parcial, aes(Dim.1, Dim.2, colour = variable, alpha = orden), size = 1.8, show.legend = FALSE) +
  geom_segment(data = global, aes(0, 0, xend = Dim.1, yend = Dim.2, colour = variable),
               arrow = arrow(length = unit(0.25, "cm")), linewidth = 0.9) +
  geom_text_repel(data = global, aes(Dim.1, Dim.2, label = variable, colour = variable), size = 3.6, show.legend = FALSE) +
  scale_alpha(range = c(0.25, 1)) + coord_equal() +
  labs(x = xl, y = yl, colour = "Variable") + tema
ggsave(file.path(dir_fig, "afmd_02_variables_parciales.png"), g, width = 8.5, height = 7, dpi = 300, bg = "white")

# -----------------------------------------------------------------------------
# 4. Semestres según su estructura de correlaciones
# -----------------------------------------------------------------------------
grupos <- data.frame(res$group$coord.n[, 1:2], semestre = factor(rownames(res$group$coord.n), levels = semestres))
grupos$orden <- as.integer(grupos$semestre)
g <- ggplot(grupos, aes(Dim.1, Dim.2)) +
  geom_path(colour = "grey60", arrow = arrow(length = unit(0.18, "cm"))) +
  geom_point(aes(colour = orden), size = 3) + geom_text_repel(aes(label = semestre), size = 3.3) +
  scale_colour_gradient(low = "#9EC5E8", high = "#1D3F72", guide = "none") +
  labs(x = "Dim 1", y = "Dim 2") + tema
ggsave(file.path(dir_fig, "afmd_03_grupos_semestres.png"), g, width = 7, height = 5.5, dpi = 300, bg = "white")

# -----------------------------------------------------------------------------
# 5. Biplot con trayectorias medias de hombres y mujeres (toda la población)
# -----------------------------------------------------------------------------
ind <- data.frame(res$ind$coord[, 1:2], genero = datos$genero, area = datos$area,
                  cohorte = datos$cohorte, semestre = datos$semestre)
media_ic <- function(df, por) {
  a <- aggregate(cbind(Dim.1, Dim.2) ~ ., data = df[, c(por, "Dim.1", "Dim.2")], FUN = mean)
  s <- aggregate(cbind(Dim.1, Dim.2) ~ ., data = df[, c(por, "Dim.1", "Dim.2")], FUN = function(x) sd(x) / sqrt(length(x)))
  n <- aggregate(Dim.1 ~ ., data = df[, c(por, "Dim.1")], FUN = length)
  a$se1 <- s$Dim.1; a$se2 <- s$Dim.2; a$n <- n$Dim.1
  a[do.call(order, a[por]), ]
}
tg <- media_ic(ind, c("genero", "semestre"))
write.csv(tg, file.path(dir_tab, "23_afmd_trayectoria_genero.csv"), row.names = FALSE)
k <- 0.6 * max(abs(tg[, c("Dim.1", "Dim.2")])) / max(abs(global[, c("Dim.1", "Dim.2")]))
et <- subset(tg, semestre %in% c("2022-1", "2024-1", "2026-2"))
g <- ggplot() +
  geom_hline(yintercept = 0, linetype = "dashed", colour = "grey60") +
  geom_vline(xintercept = 0, linetype = "dashed", colour = "grey60") +
  geom_segment(data = global, aes(0, 0, xend = k * Dim.1, yend = k * Dim.2),
               arrow = arrow(length = unit(0.2, "cm")), colour = "#7A8FA8") +
  geom_text_repel(data = global, aes(k * Dim.1, k * Dim.2, label = variable), colour = "#2F4F72", size = 3.2) +
  geom_errorbar(data = tg, aes(Dim.1, ymin = Dim.2 - 1.96 * se2, ymax = Dim.2 + 1.96 * se2, colour = genero), width = 0, alpha = 0.6) +
  geom_errorbar(data = tg, aes(y = Dim.2, xmin = Dim.1 - 1.96 * se1, xmax = Dim.1 + 1.96 * se1, colour = genero), orientation = "y", width = 0, alpha = 0.6) +
  geom_path(data = tg, aes(Dim.1, Dim.2, colour = genero), linewidth = 1, arrow = arrow(length = unit(0.18, "cm"))) +
  geom_point(data = tg, aes(Dim.1, Dim.2, colour = genero), size = 1.9) +
  geom_text_repel(data = et, aes(Dim.1, Dim.2, label = semestre, colour = genero), size = 2.9, show.legend = FALSE) +
  scale_colour_manual(values = COL, labels = LEY) +
  labs(x = xl, y = yl, colour = NULL) + tema + theme(legend.position = "top")
ggsave(file.path(dir_fig, "afmd_04_trayectorias_genero.png"), g, width = 8.5, height = 6.8, dpi = 300, bg = "white")
ggsave(file.path(dir_fig, "afmd_04_trayectorias_genero.pdf"), g, width = 8.5, height = 6.8, bg = "white")

# -----------------------------------------------------------------------------
# 6. Trayectorias por género dentro de cada área y de cada cohorte
# -----------------------------------------------------------------------------
panel_traj <- function(var, nombre, minn = 30) {
  t <- media_ic(ind, c(var, "genero", "semestre")); t <- subset(t, n >= minn)
  t$panel <- t[[var]]
  ini <- do.call(rbind, lapply(split(t, list(t$panel, t$genero), drop = TRUE), function(d) d[1, ]))
  g <- ggplot(t, aes(Dim.1, Dim.2, colour = genero, group = genero)) +
    geom_point(data = ind[sample(nrow(ind), 3000), c("Dim.1", "Dim.2")], aes(Dim.1, Dim.2),
               inherit.aes = FALSE, colour = "grey88", size = 0.3) +
    geom_hline(yintercept = 0, linetype = "dashed", colour = "grey70") +
    geom_vline(xintercept = 0, linetype = "dashed", colour = "grey70") +
    geom_path(linewidth = 0.8, arrow = arrow(length = unit(0.14, "cm"))) +
    geom_point(size = 1.3) + geom_point(data = ini, shape = 15, size = 2) +
    facet_wrap(~ panel, ncol = 3) +
    scale_colour_manual(values = COL, labels = LEY) +
    coord_cartesian(xlim = range(t$Dim.1) + c(-0.3, 0.3), ylim = range(t$Dim.2) + c(-0.3, 0.3)) +
    labs(x = xl, y = yl, colour = NULL) + theme_minimal(base_size = 11) + theme(legend.position = "top")
  write.csv(t, file.path(dir_tab, paste0("23_afmd_trayectoria_genero_", nombre, ".csv")), row.names = FALSE)
  ggsave(file.path(dir_fig, paste0("afmd_05_trayectorias_", nombre, ".png")), g, width = 9.5, height = 7, dpi = 300, bg = "white")
}
if (EN) ind$area <- factor(AREA_EN[as.character(ind$area)], levels = c(sort(setdiff(AREA_EN, "No field")), "No field"))
panel_traj("area", "area")
ind$cohorte <- paste(if (EN) "Cohort" else "Cohorte", ind$cohorte)
panel_traj("cohorte", "cohorte")

# -----------------------------------------------------------------------------
# 7. Tabla: correlación parcial con la Dim 1 por semestre
# -----------------------------------------------------------------------------
tp <- as.data.frame.matrix(round(xtabs(Dim.1 ~ variable + semestre, data = parcial), 3))
write.csv(tp, file.path(dir_tab, "23_afmd_correlacion_parcial_dim1.csv"))
print(tp)
