"""Presentación de sustentación (estilo institucional UNMSM) en PPTX para importar a Canva."""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from PIL import Image

G = RGBColor(0x7A, 0x1F, 0x2B)    # guinda
G2 = RGBColor(0x5C, 0x14, 0x1F)   # guinda oscuro
O = RGBColor(0xC9, 0xA2, 0x27)    # dorado
CR = RGBColor(0xFB, 0xF8, 0xF3)   # crema
BL = RGBColor(0xFF, 0xFF, 0xFF)
TX = RGBColor(0x2B, 0x2B, 0x2B)
GR = RGBColor(0x6B, 0x6B, 0x6B)
LN = RGBColor(0xE8, 0xDE, 0xD0)
VE = RGBColor(0x2E, 0x7D, 0x4F)   # verde (cumple)
RO = RGBColor(0xB0, 0x3A, 0x2E)   # rojo (no cumple)
TF = "Playfair Display"; BF = "Lato"

prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
N = [0]

def box(s, x, y, w, h, fill=BL, line=None, shape=MSO_SHAPE.RECTANGLE, lw=1):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.shadow.inherit = False
    if fill is None: sh.fill.background()
    else: sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None: sh.line.fill.background()
    else: sh.line.color.rgb = line; sh.line.width = Pt(lw)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE: sh.adjustments[0] = 0.06
    return sh

def text(s, x, y, w, h, runs, size=15, color=TX, font=BF, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.12, after=4):
    """runs: str | list de párrafos; cada párrafo str o lista de (texto, dict)."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame
    tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"): setattr(tf, m, Inches(0.04))
    paras = runs if isinstance(runs, list) else [runs]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align; para.line_spacing = spacing; para.space_after = Pt(after)
        segs = p if isinstance(p, list) else [(p, {})]
        for t, o in segs:
            r = para.add_run(); r.text = t; f = r.font
            f.name = o.get("font", font); f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False); f.color.rgb = o.get("color", color)
    return tb

def B(t): return (t, {"bold": True})
def C(t, col=G): return (t, {"bold": True, "color": col})

def slide(titulo, kicker, notas, fuente=None):
    N[0] += 1; s = prs.slides.add_slide(BLANK)
    s.background.fill.solid(); s.background.fill.fore_color.rgb = CR
    box(s, 0, 0, 0.22, 7.5, G)                       # franja lateral guinda
    box(s, 0.22, 0, 0.06, 7.5, O)                    # filete dorado
    text(s, 0.6, 0.22, 10.6, 0.3, kicker.upper(), size=11.5, color=O, bold=True)
    text(s, 0.6, 0.48, 12.2, 0.85, titulo, size=27, color=G, font=TF, bold=True, anchor=MSO_ANCHOR.MIDDLE, spacing=1.0)
    box(s, 0.6, 1.36, 12.15, 0.035, O)
    # pie
    box(s, 0.28, 7.08, 13.06, 0.42, G)
    text(s, 0.6, 7.12, 9.8, 0.34, fuente or "Detección de lesiones de TB y explicaciones visuales · UNMSM – FISI · 2026", size=10, color=BL, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 11.6, 7.12, 1.5, 0.34, f"{N[0]} / 21", size=10.5, color=O, bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = notas
    return s

def card(s, x, y, w, h, titulo, cuerpo, acento=G, size=14, tsize=16.5, fill=BL):
    box(s, x, y, w, h, fill, LN)
    box(s, x, y, 0.09, h, acento)
    text(s, x + 0.25, y + 0.14, w - 0.4, 0.45, titulo, size=tsize, color=acento if acento != O else RGBColor(0x8A, 0x6D, 0x0B), bold=True, font=TF)
    text(s, x + 0.25, y + 0.62, w - 0.4, h - 0.72, cuerpo, size=size)

def stat(s, x, y, w, h, num, label, fill=G, ncol=O, lcol=BL, nsize=40, lsize=13.5):
    box(s, x, y, w, h, fill)
    text(s, x + 0.2, y + 0.12, w - 0.4, h * 0.48, num, size=nsize, color=ncol, bold=True, font=TF, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.2, y + h * 0.5, w - 0.4, h * 0.48, label, size=lsize, color=lcol)

def callout(s, msg, y=6.12, h=0.8, x=0.6, w=12.15):
    box(s, x, y, w, h, G2)
    box(s, x, y, 0.09, h, O)
    text(s, x + 0.3, y + 0.05, w - 0.5, h - 0.1, [[("¿Qué significa?  ", {"bold": True, "color": O}), (msg, {"color": BL})]], size=14.5, anchor=MSO_ANCHOR.MIDDLE)

def img(s, path, x, y, w, h, frame=False):
    im = Image.open(path); r = im.width / im.height
    if w / h > r: ww, hh = h * r, h
    else: ww, hh = w, w / r
    if frame: box(s, x, y, w, h, BL, LN)
    s.shapes.add_picture(path, Inches(x + (w - ww) / 2), Inches(y + (h - hh) / 2), Inches(ww), Inches(hh))

def arrow(s, x, y, w=0.45, h=0.4, col=O):
    box(s, x, y, w, h, col, shape=MSO_SHAPE.RIGHT_ARROW)

def table(s, x, y, w, rows, colw, rowh=0.46, size=13, head=G, zebra=True, hl=None):
    nr, nc = len(rows), len(rows[0])
    t = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(rowh * nr)).table
    for j, cw in enumerate(colw): t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(rowh)
        for j, val in enumerate(row):
            c = t.cell(i, j); c.margin_left = c.margin_right = Inches(0.08); c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = head if i == 0 else (RGBColor(0xF6, 0xEF, 0xE4) if (zebra and i % 2 == 0) else BL)
            col = BL if i == 0 else TX; bold = i == 0
            if hl and (i, j) in hl: col, bold = hl[(i, j)], True
            p = c.text_frame.paragraphs[0]; p.text = ""; r = p.add_run(); r.text = str(val)
            r.font.size = Pt(size); r.font.name = BF; r.font.bold = bold; r.font.color.rgb = col
    return t

F = "/home/claude/canva/"

# 1 PORTADA ----------------------------------------------------------------
N[0] += 1; s = prs.slides.add_slide(BLANK)
s.background.fill.solid(); s.background.fill.fore_color.rgb = G
box(s, 0, 0, 0.35, 7.5, O); box(s, 8.9, 0, 4.433, 7.5, G2)
text(s, 0.9, 0.55, 7.8, 0.9, [[B("UNIVERSIDAD NACIONAL MAYOR DE SAN MARCOS")], "Universidad del Perú, Decana de América", "Facultad de Ingeniería de Sistemas e Informática"], size=15, color=BL, spacing=1.05, after=2)
box(s, 0.9, 1.75, 1.6, 0.06, O)
text(s, 0.9, 2.0, 7.7, 3.2, "Detección de lesiones de tuberculosis pulmonar y evaluación de explicaciones visuales en radiografías de tórax mediante aprendizaje profundo, Lima 2026", size=31, color=BL, font=TF, bold=True, spacing=1.02)
text(s, 0.9, 5.35, 7.7, 0.45, "Tesis para optar el Título Profesional de Ingeniero de Sistemas", size=15, color=O, bold=True)
text(s, 9.35, 1.0, 3.6, 5.6, [[("AUTOR", {"bold": True, "color": O, "size": 12})], [("Jeremi Axcel Cortez Hijar", {"size": 19, "font": TF, "bold": True})], "",
     [("ASESOR", {"bold": True, "color": O, "size": 12})], [("Felix Armando Fermin Perez", {"size": 19, "font": TF, "bold": True})], "",
     [("ENFOQUE", {"bold": True, "color": O, "size": 12})], "Detector de lesiones YOLO11 · clasificadores con Grad-CAM · validación externa · prototipo web", "",
     [("LUGAR Y AÑO", {"bold": True, "color": O, "size": 12})], "Lima, 2026"], size=15, color=BL, spacing=1.05, after=3)
text(s, 0.9, 6.55, 7.7, 0.5, "Sustentación pública · Escuela Profesional de Ingeniería de Sistemas", size=12, color=RGBColor(0xE9, 0xD8, 0xB0))
s.notes_slide.notes_text_frame.text = "Buenos días, señores miembros del jurado. Presento un sistema de apoyo al tamizaje de tuberculosis que no solo clasifica la radiografía, sino que señala la lesión y mide si sus explicaciones visuales realmente miran donde está la enfermedad. (30 s)"

# 2 PROBLEMA ---------------------------------------------------------------
s = slide("La tuberculosis sigue concentrada en Lima y el tamizaje necesita apoyo", "1 · El problema",
          "El Perú tiene una de las incidencias más altas de la región y más de la mitad de los casos están en Lima y Callao. La OMS ya acepta que un software CAD lea radiografías en el tamizaje, y el MINSA ya instala equipos con IA. La pregunta no es si se usará IA, sino si podemos confiar en lo que muestra. (1 min)",
          "Fuentes: OCDE y Banco Mundial (2026); MINSA (2025); Agencia Andina (2025); OMS (2021).")
stat(s, 0.6, 1.62, 3.9, 2.15, "139", "casos por cada 100 000 habitantes en el Perú (2024): la segunda incidencia más alta de América Latina")
stat(s, 4.72, 1.62, 3.9, 2.15, "54.7 %", "de los casos de TB del país están en Lima Metropolitana y el Callao (73.3 % de los de TB multidrogorresistente)")
stat(s, 8.84, 1.62, 3.91, 2.15, "50", "equipos de rayos X digitales con inteligencia artificial anunciados por el MINSA en 2025")
card(s, 0.6, 3.97, 6.0, 1.95, "La radiografía es la puerta de entrada", "Es sensible, barata y está en muchos establecimientos del primer nivel. Desde 2021 la OMS acepta que un software de detección asistida por computadora (CAD) la lea en el tamizaje de personas de 15 años o más.", size=15.5)
card(s, 6.75, 3.97, 6.0, 1.95, "Pero faltan lectores expertos", "Hay pocos radiólogos fuera de los grandes hospitales. Un sistema de IA puede priorizar a quién hacer la prueba bacteriológica, siempre que sea confiable y explique su decisión.", acento=O, size=15.5)
callout(s, "la IA ya está llegando al tamizaje en el Perú; el reto es demostrar que acierta por las razones correctas y que funciona fuera de donde se entrenó.")

# 3 POR QUÉ NO BASTA CLASIFICAR --------------------------------------------
s = slide("Clasificar bien no basta: el modelo debe mirar la lesión", "1 · El problema",
          "La mayoría de modelos solo dan una probabilidad. Un modelo puede acertar por razones equivocadas, por ejemplo por marcas del hospital, y entonces falla en otro centro: eso se llama aprendizaje por atajos. Y los mapas de calor que se agregan para explicar casi nunca se miden contra las lesiones reales. (1 min)",
          "Fuentes: Zech et al. (2018); DeGrave et al. (2021); Luo et al. (2022); Saporta et al. (2022).")
card(s, 0.6, 1.62, 3.9, 2.75, "1. Solo una probabilidad", ["La mayoría de los sistemas devuelve “TB: 87 %” sin decir dónde está la lesión.", "", "El médico no puede verificar en qué se basó la decisión."], size=14.5)
card(s, 4.72, 1.62, 3.9, 2.75, "2. Aprendizaje por atajos", ["El modelo puede apoyarse en marcas del hospital, del equipo o de los bordes de la placa.", "", "Brilla en su propio conjunto de datos y falla en otro hospital."], acento=O, size=14.5)
card(s, 8.84, 1.62, 3.91, 2.75, "3. Explicaciones sin medir", ["Los mapas de calor (Grad-CAM) se muestran con ejemplos elegidos.", "", "Casi nunca se comprueba con números si coinciden con las lesiones que marcó un radiólogo."], size=14.5)
box(s, 0.6, 4.52, 12.15, 0.42, G)
text(s, 0.8, 4.52, 11.8, 0.42, "LO QUE NECESITA EL PERSONAL DE SALUD", size=13, color=O, bold=True, anchor=MSO_ANCHOR.MIDDLE)
for i, (t_, d_) in enumerate([("Ver la lesión", "Un recuadro sobre la zona sospechosa"), ("Funcionar fuera de casa", "Desempeño estable en otros hospitales"), ("Umbral ajustado", "Calibrado para su población"), ("Evidencia auditable", "Explicaciones medidas, no solo mostradas")]):
    x_ = 0.6 + i * 3.06
    box(s, x_, 5.0, 2.9, 0.95, BL, LN)
    text(s, x_ + 0.15, 5.03, 2.65, 0.9, [[C(t_)], d_], size=13.5, anchor=MSO_ANCHOR.MIDDLE, after=1)
callout(s, "esta tesis entrena un detector que señala la lesión con un recuadro y mide, contra anotaciones de radiólogos, si las explicaciones del clasificador miran el lugar correcto.")

# 4 REVISIÓN SISTEMÁTICA -----------------------------------------------------
s = slide("La revisión sistemática (PRISMA) dejó tres brechas abiertas", "2 · Estado del arte",
          "Busqué en Scopus y PubMed con tres cadenas, una por pregunta de revisión. De 553 registros quedaron 56 estudios incluidos con texto completo. De ahí salen tres brechas, y cada una se volvió un objetivo. Ningún trabajo de localización en TBX11K informó control de duplicados ni intervalos de confianza. (1 min)",
          "Búsqueda: Scopus y PubMed, 2019–2026, realizada el 29/11/2026. Cribado en Rayyan.")
funnel = [("553", "registros identificados (Scopus 417, PubMed 135, otros 1)", 5.4), ("400", "cribados por título y resumen", 5.05), ("103", "buscados a texto completo", 4.7), ("57", "evaluados a texto completo", 4.35), ("56", "estudios incluidos en la síntesis", 4.0)]
for i, (n_, lab, w_) in enumerate(funnel):
    y_ = 1.62 + i * 0.86; x_ = 0.6 + (5.4 - w_) / 2
    box(s, x_, y_, w_, 0.74, G if i % 2 == 0 else G2)
    text(s, x_ + 0.12, y_ + 0.02, 1.1, 0.7, n_, size=22, color=O, bold=True, font=TF, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x_ + 1.15, y_ + 0.02, w_ - 1.2, 0.7, lab, size=13, color=BL, anchor=MSO_ANCHOR.MIDDLE)
for i, (t_, b_) in enumerate([("Brecha 1 · No se ve la lesión", "La mayoría de los sistemas solo clasifica la imagen; los que localizan casi siempre usan TBX11K."),
                              ("Brecha 2 · Explicaciones sin medir", "En TB casi no hay estudios que comparen los mapas de calor con lesiones anotadas por radiólogos."),
                              ("Brecha 3 · Métricas infladas", "Los conjuntos públicos comparten imágenes. Ningún trabajo de localización en TBX11K informó control de duplicados ni intervalos de confianza.")]):
    card(s, 6.3, 1.58 + i * 1.47, 6.45, 1.4, t_, b_, acento=[G, O, G][i], size=13, tsize=15)
callout(s, "cada brecha se convirtió en un objetivo: controlar la fuga (OE1), localizar lesiones (OE2), validar fuera de casa (OE3) y medir las explicaciones (OE4).", y=6.08)

# 5 OBJETIVOS ------------------------------------------------------------------
s = slide("Cinco objetivos, cada uno con una meta medible fijada antes de entrenar", "3 · Objetivos",
          "Siguiendo CRISP-DM, en lugar de hipótesis estadísticas cada objetivo tiene un criterio de éxito fijado antes de entrenar. La meta de tamizaje es el perfil mínimo de la OMS. Al final informaré cuáles se cumplieron, con intervalos de confianza. (1 min)")
box(s, 0.6, 1.58, 12.15, 0.78, G)
text(s, 0.85, 1.6, 11.7, 0.74, [[("OBJETIVO GENERAL  ", {"bold": True, "color": O}), ("Desarrollar un sistema de apoyo al tamizaje de tuberculosis pulmonar basado en la detección de lesiones y en explicaciones visuales evaluadas cuantitativamente en radiografías de tórax.", {"color": BL})]], size=14.5, anchor=MSO_ANCHOR.MIDDLE)
rows = [["Objetivo específico", "Qué se hizo", "Criterio de éxito (meta)"],
        ["OE1 · Conjunto de datos sin fuga", "Auditoría y partición por grupos de casi duplicados", "CE1: 0 duplicados entre particiones"],
        ["OE2 · Detector de lesiones", "YOLO11 entrenado con recuadros de radiólogos", "CE2: AP50 ≥ 0.50"],
        ["OE3 · Clasificador de 3 clases", "DenseNet-121 y EfficientNet-B0 por transferencia", "CE3: sensibilidad ≥ 0.90 y especificidad ≥ 0.70 (OMS)"],
        ["OE4 · Fidelidad de las explicaciones", "Grad-CAM, Grad-CAM++ y EigenCAM vs recuadros", "CE4: pointing game ≥ 0.70"],
        ["OE5 · Prototipo web", "Aplicación Gradio en Hugging Face Spaces", "CE5: respuesta ≤ 10 s"]]
table(s, 0.6, 2.52, 12.15, rows, [3.6, 4.3, 4.25], rowh=0.56, size=14)
callout(s, "las metas se definieron antes de ver resultados, así que cumplir o no cumplir es una conclusión honesta y verificable, no un ajuste a posteriori.", y=6.08)

# 6 CRISP-DM -------------------------------------------------------------------
s = slide("Metodología CRISP-DM: seis fases, todas documentadas y reproducibles", "4 · Metodología",
          "Las seis fases de CRISP-DM organizan el trabajo. Lo importante es que la infraestructura es gratuita y reproducible: GitHub Actions lanza cada experimento en Kaggle, recoge resultados y avisa. Cualquier experimento se puede repetir desde el repositorio público. (1 min)")
fases = [("1", "Comprensión del negocio", "Problema, objetivos y criterios de éxito (CE1–CE5)"),
         ("2", "Comprensión de los datos", "Auditoría de 12 502 imágenes y búsqueda de duplicados"),
         ("3", "Preparación", "Partición 70/15/15 por grupos de casi duplicados"),
         ("4", "Modelado", "YOLO11s/m, DenseNet-121 y EfficientNet-B0"),
         ("5", "Evaluación", "IC 95 % por bootstrap, prueba externa, NIH, Wilcoxon"),
         ("6", "Despliegue", "Prototipo web en Hugging Face Spaces")]
for i, (n_, t_, d_) in enumerate(fases):
    x_ = 0.6 + i * 2.05
    box(s, x_, 1.62, 1.88, 2.75, BL, LN)
    box(s, x_, 1.62, 1.88, 0.72, G if i % 2 == 0 else O)
    text(s, x_, 1.62, 1.88, 0.72, n_, size=26, color=BL, bold=True, font=TF, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x_ + 0.1, 2.42, 1.68, 0.7, t_, size=14, color=G, bold=True, align=PP_ALIGN.CENTER)
    text(s, x_ + 0.1, 3.12, 1.68, 1.2, d_, size=13.5, align=PP_ALIGN.CENTER)
card(s, 0.6, 4.55, 6.0, 1.4, "Infraestructura gratuita", "GitHub Actions lanza cada experimento en Kaggle (GPU NVIDIA T4), revisa cada 10 min, guarda resultados y avisa en un issue.", size=13.5)
card(s, 6.75, 4.55, 6.0, 1.4, "Trazabilidad", "11 experimentos (EXP-001 a EXP-011), bitácora de decisiones y repositorio público: todo se puede repetir.", acento=O, size=13.5)
callout(s, "cada cifra de esta presentación sale de un experimento registrado, con su código y sus resultados disponibles para el jurado.", y=6.12)

# 7 ARQUITECTURA -------------------------------------------------------------------
s = slide("Arquitectura: dos ramas que se comparan sobre las mismas imágenes", "4 · Metodología",
          "La radiografía entra por dos ramas. Arriba, el detector YOLO11s, entrenado con recuadros de lesión. Abajo, el clasificador de tres clases con su mapa Grad-CAM. La decisión combina ambas. Como las dos ramas ven las mismas imágenes, puedo compararlas con una prueba estadística. (1 min)")
box(s, 0.6, 2.35, 2.2, 2.3, G); text(s, 0.7, 2.45, 2.0, 2.1, [[("ENTRADA", {"bold": True, "color": O, "size": 12})], [("Radiografía de tórax", {"bold": True, "size": 17, "font": TF})], "Frontal, adulto"], size=13.5, color=BL, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
arrow(s, 2.9, 2.55, 0.55, 0.45); arrow(s, 2.9, 4.0, 0.55, 0.45)
card(s, 3.55, 1.62, 4.55, 1.95, "Rama 1 · Detector YOLO11s", ["Imagen a 512 px.", "Devuelve recuadros de lesión de TB con su confianza.", "Entrenado con 854 recuadros de radiólogos."], size=13.5)
card(s, 3.55, 3.72, 4.55, 2.1, "Rama 2 · Clasificador + Grad-CAM", ["Imagen a 384 px en escala de grises.", "Probabilidad de sano, enfermo no TB y TB.", "Mapa de calor de la clase TB."], acento=O, size=13.5)
arrow(s, 8.2, 2.55, 0.55, 0.45); arrow(s, 8.2, 4.0, 0.55, 0.45)
box(s, 8.85, 1.62, 3.9, 4.2, G2)
text(s, 9.05, 1.72, 3.5, 4.0, [[("DECISIÓN EN 3 NIVELES", {"bold": True, "color": O, "size": 13})],
     [("Sospecha de TB: ", {"bold": True}), ("el clasificador supera su umbral o el detector encuentra un recuadro.", {})],
     [("Indeterminado: ", {"bold": True}), ("probabilidad > 0.5 sin llegar al umbral; requiere revisión.", {})],
     [("Sin hallazgos: ", {"bold": True}), ("ninguna de las anteriores.", {})],
     [("Se muestra con recuadros, mapa de calor, probabilidades y tiempo.", {"italic": True, "color": RGBColor(0xE9, 0xD8, 0xB0)})]], size=13.5, color=BL, after=8)
callout(s, "el sistema apoya el tamizaje y no diagnostica: siempre hace falta la confirmación bacteriológica.", y=6.0, h=0.9)

# 8 DATOS ------------------------------------------------------------------------
s = slide("Cuatro conjuntos públicos, cada uno con un papel distinto", "5 · Datos",
          "TBX11K es el único con recuadros de lesión y se usó para entrenar y para el test interno. Shenzhen y Montgomery quedaron solo para prueba externa. NIH sirvió para medir falsas alarmas ante otras enfermedades. El test oficial de TBX11K se descartó porque contiene copias de Shenzhen y Montgomery. (1 min)",
          "Fuentes: Liu et al. (2020); Jaeger et al. (2014); Wang et al. (2017). Conteos de la auditoría EXP-001.")
ds = [("TBX11K", "8399", "radiografías etiquetadas: 3800 sanas, 3800 enfermo no TB y 799 con TB; 1211 recuadros de lesión", "Entrenamiento, validación y test interno", G),
      ("Shenzhen (China)", "662", "radiografías: 326 normales y 336 con TB, etiquetadas por imagen", "Solo prueba externa", O),
      ("Montgomery (EE. UU.)", "138", "radiografías: 80 normales y 58 con TB, etiquetadas por imagen", "Solo prueba externa", O),
      ("NIH ChestX-ray14", "2000", "radiografías sin TB conocida: 1000 sin hallazgos y 1000 con hallazgos parecidos", "Solo para medir falsas alarmas", G2)]
for i, (t_, n_, d_, u_, c_) in enumerate(ds):
    x_ = 0.6 + i * 3.06
    box(s, x_, 1.62, 2.9, 3.6, BL, LN); box(s, x_, 1.62, 2.9, 0.62, c_)
    text(s, x_ + 0.15, 1.62, 2.6, 0.62, t_, size=15.5, color=BL, bold=True, font=TF, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x_ + 0.15, 2.32, 2.6, 0.8, n_, size=38, color=G, bold=True, font=TF)
    text(s, x_ + 0.15, 3.1, 2.6, 1.35, d_, size=14)
    box(s, x_ + 0.15, 4.5, 2.6, 0.55, RGBColor(0xF6, 0xEF, 0xE4)); text(s, x_ + 0.2, 4.5, 2.5, 0.55, u_, size=12, color=G, bold=True, anchor=MSO_ANCHOR.MIDDLE)
card(s, 0.6, 5.38, 12.15, 0.62, "", "", size=1)
text(s, 0.85, 5.42, 11.7, 0.56, [[C("Descartado: "), ("el test oficial de TBX11K (3302 imágenes) no tiene etiquetas públicas y contiene unas 335 imágenes casi idénticas a Shenzhen y 65 a Montgomery.", {})]], size=13.5, anchor=MSO_ANCHOR.MIDDLE)
callout(s, "la prueba externa es realmente externa: ninguna imagen de Shenzhen o Montgomery se parece a una imagen usada para entrenar.", y=6.15, h=0.78)

# 9 FUGA: MÉTODO --------------------------------------------------------------------
s = slide("Primero se eliminó la fuga de información entre particiones", "6 · Preparación de datos (OE1)",
          "Para encontrar casi duplicados calculé un hash perceptual de cada imagen. Si dos imágenes difieren en 8 bits o menos, son casi la misma. Las agrupé y cada grupo completo fue a una sola partición. Así ninguna imagen de prueba tiene una gemela en entrenamiento. CE1 cumplido. (1 min)")
pasos = [("1", "Huella digital", "Hash MD5 (copias exactas) y hash perceptual dHash de 256 bits (copias parecidas)."),
         ("2", "Comparar y agrupar", "Casi duplicadas si difieren en ≤ 8 bits. Se unen en grupos: 155 grupos dentro de TBX11K."),
         ("3", "Partir por grupos", "Cada grupo completo va a una sola partición: 70/15/15, estratificado por clase, semilla 42.")]
for i, (n_, t_, d_) in enumerate(pasos):
    x_ = 0.6 + i * 2.6
    box(s, x_, 1.62, 2.35, 2.75, BL, LN)
    box(s, x_ + 0.15, 1.77, 0.6, 0.6, G, shape=MSO_SHAPE.OVAL); text(s, x_ + 0.15, 1.77, 0.6, 0.6, n_, size=18, color=BL, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x_ + 0.15, 2.45, 2.1, 0.5, t_, size=15, color=G, bold=True, font=TF)
    text(s, x_ + 0.15, 2.95, 2.1, 1.4, d_, size=12.5)
    if i < 2: arrow(s, x_ + 2.38, 2.8, 0.2, 0.35)
rows = [["Partición", "Sano", "No TB", "TB", "Total", "Recuadros"],
        ["Entrenamiento", "2660", "2660", "559", "5879", "854"],
        ["Validación", "570", "570", "120", "1260", "182"],
        ["Prueba", "570", "570", "120", "1260", "175"]]
table(s, 0.6, 4.55, 7.55, rows, [1.85, 1.0, 1.0, 0.9, 1.2, 1.6], rowh=0.36, size=12.5)
stat(s, 8.4, 1.62, 4.35, 2.1, "0", "grupos de casi duplicados repartidos entre particiones: criterio CE1 cumplido")
card(s, 8.4, 3.9, 4.35, 2.1, "¿Por qué grupos?", "TBX11K no trae un identificador de paciente. Agrupar imágenes casi idénticas es la forma de evitar que el mismo caso aparezca en entrenamiento y en prueba.", acento=O, size=13)
callout(s, "cada métrica posterior mide desempeño sobre imágenes realmente nuevas para el modelo, no memoria de imágenes ya vistas.", y=6.15, h=0.78)

# 10 FUGA: RESULTADO ------------------------------------------------------------------
s = slide("Ignorar los duplicados infla las métricas sin mejorar el modelo", "7 · Resultados · OE1",
          "Para mostrar por qué importa, repetí el mismo entrenamiento con una partición ingenua por imagen. Apenas 31 imágenes de prueba, el 2.5 %, tenían una gemela en entrenamiento, y aun así el AP50 subió 3.4 puntos. Eso es del tamaño de la diferencia entre muchos métodos publicados. (1 min)",
          "Fuente: EXP-003 (partición por grupos) y EXP-003b (partición ingenua). Mismo modelo YOLO11s y misma configuración.")
img(s, F + "fuga.png", 0.6, 1.55, 7.4, 4.45, frame=True)
stat(s, 8.2, 1.55, 4.55, 1.45, "2.5 %", "de las imágenes de prueba (31) tenían una casi duplicada en entrenamiento con la partición ingenua", nsize=34, lsize=12.5)
stat(s, 8.2, 3.1, 4.55, 1.45, "+3.4 pts", "de AP50 (0.663 → 0.698) sin que el detector sea mejor; el AUC sube de 0.982 a 0.989", fill=G2, nsize=34, lsize=12.5)
card(s, 8.2, 4.65, 4.55, 1.35, "75 grupos partidos", "La partición ingenua dejó 75 grupos de casi duplicados repartidos entre entrenamiento y prueba.", acento=O, size=12.5, tsize=15)
callout(s, "una pequeña contaminación basta para mover las métricas tanto como lo que separa a muchos métodos en las tablas de referencia de TBX11K.", y=6.15, h=0.78)

# 11 DETECTOR ------------------------------------------------------------------------
s = slide("El detector YOLO11s localiza las lesiones por encima de la meta", "7 · Resultados · OE2",
          "El detector alcanzó un AP50 de 0.684, por encima de la meta de 0.50. El modelo más grande, YOLO11m, rindió peor: con solo 559 imágenes de TB, más parámetros no ayudan. Por eso el sistema usa YOLO11s. (1 min)",
          "Fuente: EXP-003, EXP-007 y EXP-009. Intervalo de confianza al 95 % por bootstrap (500 remuestreos).")
box(s, 0.6, 1.62, 4.6, 4.3, G)
text(s, 0.85, 1.75, 4.1, 0.4, "AP50 EN EL TEST INTERNO", size=13, color=O, bold=True)
text(s, 0.85, 2.15, 4.1, 1.3, "0.684", size=72, color=BL, bold=True, font=TF)
text(s, 0.85, 3.5, 4.1, 0.5, "IC 95 %: 0.610 – 0.765", size=17, color=RGBColor(0xE9, 0xD8, 0xB0), bold=True)
box(s, 0.85, 4.15, 4.1, 0.05, O)
text(s, 0.85, 4.3, 4.1, 1.5, ["Meta CE2: AP50 ≥ 0.50", [("CRITERIO CUMPLIDO", {"bold": True, "color": O})], "AP50: precisión media cuando el recuadro predicho se solapa al menos 50 % con el del radiólogo."], size=13, color=BL)
card(s, 5.4, 1.62, 3.6, 2.05, "Precisión y exhaustividad", ["Precisión: 0.707", "Exhaustividad: 0.617", "(test interno, 1260 imágenes)"], size=15.5)
card(s, 9.15, 1.62, 3.6, 2.05, "Costo de entrenamiento", ["73 minutos en una GPU T4", "Imágenes de 512 px", "Parada temprana (paciencia 20)"], acento=O, size=15.5)
card(s, 5.4, 3.82, 3.6, 2.1, "¿Y un modelo más grande?", ["YOLO11m: AP50 0.495", "Con solo 559 imágenes de TB, más parámetros no generalizaron mejor."], acento=O, size=15)
card(s, 9.15, 3.82, 3.6, 2.1, "Decisión por imagen", ["Puntaje = confianza del recuadro más seguro.", "Umbral elegido en validación para sensibilidad ≥ 0.90: 0.194."], size=15)
callout(s, "los recuadros obligan al modelo a aprender dónde está la lesión, y esa salida es evidencia que el médico puede verificar a simple vista.")

# 12 CLASIFICADORES INTERNO --------------------------------------------------------------
s = slide("En su propio conjunto, los clasificadores parecen casi perfectos", "7 · Resultados · OE3 (test interno)",
          "Con métricas internas así, cualquiera diría que el clasificador es mejor que el detector: AUC de 1.000 y especificidad perfecta. Pero hay una señal de alerta: el umbral de EfficientNet es 0.9985, el modelo está sobreconfiado. La pregunta importante es qué pasa en otro hospital. (1 min)",
          "Fuente: EXP-004 y EXP-009. Test interno de TBX11K (1260 imágenes, 120 con TB). IC 95 % por bootstrap (2000 remuestreos).")
rows = [["Modelo (test interno)", "AUC", "Sensibilidad", "Especificidad", "¿Perfil OMS?"],
        ["EfficientNet-B0 (pesos ImageNet)", "1.000", "0.917 [0.862–0.965]", "1.000", "Sí"],
        ["DenseNet-121 (pesos de radiografías)", "0.997", "0.908", "0.996", "Sí"],
        ["YOLO11s usado como clasificador", "0.982", "0.825", "—", "No (sensibilidad)"]]
table(s, 0.6, 1.62, 12.15, rows, [4.15, 1.3, 2.5, 1.9, 2.3], rowh=0.62, size=14.5, hl={(1, 4): VE, (2, 4): VE, (3, 4): RO})
card(s, 0.6, 4.25, 3.9, 1.7, "Exactitud en 3 clases", ["EfficientNet-B0: 0.981 (F1 TB 0.933)", "DenseNet-121: 0.971 (F1 TB 0.892)"], size=13.5)
card(s, 4.72, 4.25, 3.9, 1.7, "Entrenamiento rápido", ["Transferencia de aprendizaje:", "DenseNet 18 min · EfficientNet 11 min", "en una GPU T4"], acento=O, size=13.5)
card(s, 8.84, 4.25, 3.91, 1.7, "Señal de alerta", ["Umbral de EfficientNet-B0: 0.9985.", "El modelo da probabilidades extremas: está sobreconfiado."], acento=RO, size=13.5)
callout(s, "el test interno, aun con intervalos de confianza, no basta para saber qué modelo es confiable: hay que probarlo con datos de otros hospitales.", y=6.12)

# 13 PRUEBA EXTERNA ------------------------------------------------------------------------
s = slide("En otros hospitales, solo el detector conserva su capacidad", "7 · Resultados · OE3 (prueba externa)",
          "Este es el resultado central. En 800 radiografías de Shenzhen y Montgomery los clasificadores pierden gran parte de su capacidad, mientras que el detector conserva un AUC de 0.955. Verifiqué que no fuera un error de carga: el mismo código reproduce el AUC interno. La explicación es el aprendizaje por atajos. (1.5 min)",
          "Fuente: EXP-008 y EXP-009. Shenzhen + Montgomery (n = 800), umbrales fijados en validación interna, sin reajuste.")
img(s, F + "auc_interno_externo.png", 0.6, 1.55, 6.55, 3.75, frame=True)
img(s, F + "roc_externo.png", 7.3, 1.55, 3.0, 3.0, frame=True)
text(s, 7.3, 4.58, 3.0, 0.7, "Curvas ROC externas; líneas punteadas: perfil mínimo OMS", size=11, color=GR, align=PP_ALIGN.CENTER)
card(s, 10.45, 1.55, 2.3, 3.75, "Umbral original", ["Ningún modelo cumple la OMS.", "", "YOLO11s:", "sens. 0.652", "espec. 0.988"], acento=RO, size=13, tsize=14.5)
card(s, 0.6, 5.42, 6.0, 0.58, "", "", size=1)
text(s, 0.85, 5.44, 5.7, 0.55, [[C("Control técnico: "), ("el mismo cargador reproduce el AUC interno (0.9997 y 0.9958).", {})]], size=13, anchor=MSO_ANCHOR.MIDDLE)
card(s, 6.75, 5.42, 6.0, 0.58, "", "", size=1)
text(s, 7.0, 5.44, 5.7, 0.55, [[C("DenseNet cae menos: "), ("preentrenar con radiografías da algo de robustez.", {})]], size=13, anchor=MSO_ANCHOR.MIDDLE)
callout(s, "los clasificadores aprendieron rasgos propios de TBX11K (aprendizaje por atajos); los recuadros obligaron al detector a mirar la lesión, y por eso generaliza.", y=6.12)

# 14 RECALIBRACIÓN ------------------------------------------------------------------------
s = slide("Con 100 radiografías locales, el detector alcanza el perfil de la OMS", "7 · Resultados · OE3 (recalibración)",
          "El problema del detector fuera de casa era el umbral, no su capacidad. Simulé que un hospital etiqueta 100 radiografías propias y ajusta el umbral: el detector cumple el perfil de la OMS. A los clasificadores no les sirve, porque su especificidad se desploma. (1 min)",
          "Fuente: EXP-010. Mediana e intervalo 2.5–97.5 % de 500 repeticiones (umbral elegido en 100 imágenes y evaluado en las 700 restantes).")
img(s, F + "recalibracion.png", 0.6, 1.55, 7.0, 4.45, frame=True)
box(s, 7.8, 1.55, 4.95, 1.55, RGBColor(0xF6, 0xEF, 0xE4), LN)
text(s, 8.0, 1.62, 4.6, 1.45, [[C("Cómo se simuló: ")], "Se toman 100 radiografías externas (50 con TB), se elige el umbral que da sensibilidad 0.93 en ellas y se evalúa en las 700 restantes. Se repite 500 veces."], size=12.5)
stat(s, 7.8, 3.22, 2.4, 1.5, "0.930", "sensibilidad (0.849–0.980)", nsize=32, lsize=12.5)
stat(s, 10.35, 3.22, 2.4, 1.5, "0.809", "especificidad (0.586–0.928)", fill=G2, nsize=32, lsize=12.5)
card(s, 7.8, 4.85, 4.95, 1.15, "Clasificadores recalibrados", "Su especificidad cae por debajo de 0.21. Combinarlos con el detector tampoco mejora.", acento=RO, size=12.5, tsize=14.5)
callout(s, "antes de usar el detector en un establecimiento nuevo basta con etiquetar unas 100 radiografías propias y ajustar el umbral, sin reentrenar el modelo.", y=6.15, h=0.78)

# 15 NIH ------------------------------------------------------------------------------------
s = slide("Pero el umbral recalibrado no se traslada a otra población", "7 · Resultados · OE3 (falsas alarmas en NIH)",
          "La prueba externa solo tiene sanos y TB. Para saber cuántas falsas alarmas daría ante otras enfermedades, usé 2000 radiografías de NIH. Con el umbral recalibrado, el detector marca como sospecha el 38 % de las que tienen hallazgos parecidos a la TB. Conclusión: recalibrar sí, pero en el mismo establecimiento e incluyendo otras enfermedades. (1 min)",
          "Fuente: EXP-011. NIH ChestX-ray14, vista PA, una imagen por paciente (semilla 42). Etiquetas extraídas automáticamente de informes.")
img(s, F + "nih.png", 0.6, 1.55, 7.0, 4.45, frame=True)
card(s, 7.8, 1.55, 4.95, 1.5, "Qué se midió", "1000 radiografías sin hallazgos y 1000 con fibrosis, nódulos, masas, consolidación, infiltrado o engrosamiento pleural. Toda alerta de TB cuenta como falsa alarma.", size=12.5, tsize=15)
stat(s, 7.8, 3.17, 4.95, 1.42, "38 %", "de radiografías con hallazgos parecidos a TB serían falsas alarmas (especificidad 0.620)", nsize=32, lsize=12.5)
card(s, 7.8, 4.71, 4.95, 1.29, "Con el umbral original", "Casi sin falsas alarmas (0.967 y 0.913), pero detectaba solo el 65 % de las TB externas.", acento=O, size=12.5, tsize=15)
callout(s, "el umbral depende de la población: recalibrar con radiografías del mismo establecimiento e incluir pacientes con otras enfermedades pulmonares, no solo sanos y TB.", y=6.15, h=0.78)

# 16 EXPLICACIONES ---------------------------------------------------------------------------
s = slide("Los mapas de calor del clasificador no señalan bien la lesión", "7 · Resultados · OE4",
          "En las 120 imágenes con TB del test, el mapa de calor del mejor clasificador acertó la lesión en el 59 % de los casos; el detector, en el 93 %. La diferencia en solapamiento es significativa. En los ejemplos se ve que Grad-CAM a veces resalta hombros o bordes de la placa. (1.5 min)",
          "Fuente: EXP-006 y EXP-009. 120 radiografías de TB con recuadros del test interno. Wilcoxon pareado sobre el IoU por imagen.")
img(s, F + "localizacion.png", 0.6, 1.55, 6.3, 3.3, frame=True)
img(s, F + "ejemplos_explicaciones.png", 7.05, 1.55, 5.7, 4.45, frame=True)
box(s, 0.6, 4.97, 6.3, 1.03, RGBColor(0xF6, 0xEF, 0xE4), LN)
text(s, 0.8, 5.0, 6.0, 1.0, [[C("Pointing game: "), ("¿el punto más caliente del mapa cae dentro del recuadro del radiólogo? ", {}), C("IoU: "), ("cuánto se solapan el mapa y el recuadro.", {})], [("Verde: radiólogo · rojo discontinuo: YOLO11s · color: Grad-CAM.", {"italic": True, "color": GR, "size": 11.5})]], size=12.5)
callout(s, "CE4 no se cumplió (0.592 < 0.70): un mapa de calor puede verse convincente y aun así no mirar la lesión; por eso hay que medirlo antes de mostrarlo como evidencia.", y=6.12)

# 17 PROTOTIPO ------------------------------------------------------------------------------
s = slide("Prototipo web: resultado en segundos y con evidencia visual", "7 · Resultados · OE5",
          "El prototipo está publicado en Hugging Face. Subo una radiografía y en menos de 4 segundos muestra la decisión, los recuadros, el mapa de calor y el tiempo. Corre en CPU, así que no depende de cuotas de GPU. Con esta radiografía de NIH, de un paciente con cardiomegalia, el clasificador dio 94 % sin llegar a su umbral, el detector no marcó lesiones y el sistema respondió indeterminado. (1.5 min, demostración en vivo si hay conexión)",
          "Prototipo: https://lecxa-cxr-diagnosis.hf.space · Gradio en Hugging Face Spaces, inferencia en CPU.")
pas = ["Subir radiografía", "Detector + clasificador", "Mapa Grad-CAM", "Decisión y evidencia"]
for i, p_ in enumerate(pas):
    x_ = 0.6 + i * 2.0
    box(s, x_, 1.62, 1.8, 1.0, G if i % 2 == 0 else G2, shape=MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON)
    text(s, x_ + 0.25, 1.62, 1.35, 1.0, p_, size=12.5, color=BL, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
card(s, 0.6, 2.8, 3.85, 3.15, "Qué muestra", ["Decisión en 3 niveles", "Probabilidad por clase", "Recuadros del detector", "Mapa de calor Grad-CAM", "Tiempo de respuesta", "Aviso: no reemplaza al médico"], size=15.5)
stat(s, 4.6, 2.8, 3.6, 1.5, "0.6–3.2 s", "por radiografía en CPU (meta CE5: ≤ 10 s, cumplido)", nsize=30, lsize=12.5)
card(s, 4.6, 4.45, 3.6, 1.5, "Siempre disponible", "Publicado en Hugging Face Spaces; se actualiza solo desde Kaggle.", acento=O, size=12.5, tsize=14.5)
img(s, F + "nih_caso.png", 8.4, 1.62, 2.15, 2.15, frame=True)
box(s, 10.65, 1.62, 2.1, 2.15, G2)
text(s, 10.75, 1.67, 1.95, 2.05, [[("CASO DE PRUEBA", {"bold": True, "color": O, "size": 11})], "NIH, cardiomegalia y suturas de esternotomía"], size=12, color=BL)
card(s, 8.4, 3.9, 4.35, 2.05, "Resultado: indeterminado", ["Clasificador: 94 % de TB, sin llegar a su umbral.", "Detector: ningún recuadro.", "Fuera de su dominio, el detector es más prudente."], acento=O, size=12.5, tsize=15)
callout(s, "el prototipo convierte el modelo en una herramienta que un profesional puede usar y auditar: cada decisión llega con su evidencia visual.", y=6.12)

# 18 CRITERIOS -----------------------------------------------------------------------------
s = slide("Se cumplieron cuatro de los seis criterios de éxito", "8 · Cumplimiento",
          "Cuatro de seis criterios se cumplieron. Los dos que no, tamizaje externo y fidelidad de las explicaciones, no son fallas aisladas: cuentan la misma historia. Los clasificadores deciden bien en TBX11K sin mirar consistentemente la lesión, y eso se nota tanto en sus mapas como fuera de casa. (1 min)",
          "Fuente: EXP-009 (intervalos de confianza al 95 % por bootstrap) y EXP-010.")
rows = [["Criterio", "Meta", "Resultado", "¿Cumple?"],
        ["CE1 · Datos sin fuga", "0 duplicados entre particiones", "0 grupos partidos y 0 pares con fuga", "Sí"],
        ["CE2 · Detección", "AP50 ≥ 0.50", "0.684 [0.610–0.765]", "Sí"],
        ["CE3 · Tamizaje interno", "Sens. ≥ 0.90 y espec. ≥ 0.70", "EfficientNet-B0: 0.917 y 1.000", "Sí"],
        ["CE3 · Tamizaje externo", "Sens. ≥ 0.90 y espec. ≥ 0.70", "Mejor sensibilidad: 0.652 (YOLO11s)", "No*"],
        ["CE4 · Explicaciones", "Pointing game ≥ 0.70", "0.592 [0.500–0.675] (Grad-CAM)", "No"],
        ["CE5 · Prototipo", "≤ 10 s", "0.6 a 3.2 s", "Sí"]]
table(s, 0.6, 1.58, 8.6, rows, [2.35, 2.35, 2.95, 0.95], rowh=0.6, size=13,
      hl={(1, 3): VE, (2, 3): VE, (3, 3): VE, (4, 3): RO, (5, 3): RO, (6, 3): VE})
stat(s, 9.4, 1.58, 3.35, 2.05, "4 / 6", "criterios cumplidos", nsize=46)
card(s, 9.4, 3.78, 3.35, 2.02, "* Con recalibración", "El detector sí alcanza el perfil OMS externo con 100 radiografías locales (0.930 y 0.809).", acento=O, size=12.5, tsize=15)
callout(s, "los dos incumplimientos tienen la misma causa: el clasificador no se apoya en la lesión; la supervisión con recuadros resuelve mejor ambos problemas.", y=6.0, h=0.9)

# 19 CONCLUSIONES ----------------------------------------------------------------------------
s = slide("Conclusiones: supervisar con lesiones generaliza y las explicaciones hay que medirlas", "9 · Conclusiones",
          "Una conclusión por objetivo. El mensaje central: para el tamizaje de TB conviene entrenar con recuadros de lesión, recalibrar el umbral con datos locales y no aceptar un mapa de calor como prueba sin medirlo. (1.5 min)")
concl = [("OE1", "Conjunto de 8399 radiografías sin fuga. Ignorar los duplicados infla el AP50 en 3.4 puntos."),
         ("OE2", "El detector YOLO11s alcanza un AP50 de 0.684, sobre la meta de 0.50."),
         ("OE3", "Los clasificadores caen fuera de casa (AUC 0.634 y 0.747); el detector conserva 0.955 y, recalibrado localmente, cumple la OMS."),
         ("OE4", "Grad-CAM localiza la lesión en el 59 % de los casos, frente al 93 % del detector (p < .001)."),
         ("OE5", "Prototipo web público que responde en menos de 4 segundos con evidencia visual.")]
for i, (o_, t_) in enumerate(concl):
    y_ = 1.58 + i * 0.86
    box(s, 0.6, y_, 1.25, 0.74, G if i % 2 == 0 else O); text(s, 0.6, y_, 1.25, 0.74, o_, size=19, color=BL, bold=True, font=TF, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    box(s, 1.85, y_, 6.55, 0.74, BL, LN); text(s, 2.0, y_, 6.3, 0.74, t_, size=14, anchor=MSO_ANCHOR.MIDDLE)
box(s, 8.6, 1.58, 4.15, 4.18, G2)
text(s, 8.85, 1.7, 3.7, 4.0, [[("RESPUESTA AL PROBLEMA", {"bold": True, "color": O, "size": 13})],
     "Un sistema de aprendizaje profundo puede detectar lesiones de TB con desempeño adecuado y generalizar a otros hospitales cuando se entrena con recuadros de lesión.", "",
     "Las explicaciones de un clasificador entrenado solo con etiquetas por imagen coinciden menos con las lesiones y no deben tomarse como prueba de que mira la lesión."], size=13.5, color=BL, after=6)
callout(s, "para el tamizaje de TB: entrenar con recuadros de lesión, recalibrar con radiografías locales y medir las explicaciones antes de confiar en ellas.", y=6.0, h=0.9)

# 20 LIMITACIONES Y FUTURO ------------------------------------------------------------------------
s = slide("Limitaciones honestas y siguientes pasos", "10 · Limitaciones y trabajo futuro",
          "Cierro con las limitaciones del estudio y los siguientes pasos. La más importante: ninguna radiografía es peruana, así que el siguiente paso es validar con establecimientos de Lima. (1 min)")
for k, (tt, items, col) in enumerate([("Limitaciones", ["Los recuadros de lesión solo existen en TBX11K: la localización no se validó en otros conjuntos.", "La prueba externa abarca 2 fuentes y 800 imágenes; el test interno tiene solo 120 imágenes con TB.", "Ninguna radiografía proviene de establecimientos peruanos.", "Las etiquetas de NIH se extrajeron automáticamente de los informes."], RO),
        ("Trabajo futuro", ["Validar con radiografías de establecimientos de Lima, con la autorización correspondiente.", "Calibrar las probabilidades del clasificador y probar combinaciones más elaboradas con el detector.", "Restringir los mapas de calor a los campos pulmonares y probar métodos de mayor resolución.", "Entrenar clasificadores con supervisión de lesiones o preentrenamiento en radiografías."], VE)]):
    x0 = 0.6 + k * 6.15
    box(s, x0, 1.58, 6.0, 0.55, col); text(s, x0 + 0.2, 1.58, 5.6, 0.55, tt, size=18, color=BL, bold=True, font=TF, anchor=MSO_ANCHOR.MIDDLE)
    for m, it in enumerate(items):
        y_ = 2.22 + m * 0.93
        box(s, x0, y_, 6.0, 0.85, BL, LN)
        box(s, x0 + 0.12, y_ + 0.18, 0.5, 0.5, col, shape=MSO_SHAPE.OVAL); text(s, x0 + 0.12, y_ + 0.18, 0.5, 0.5, str(m + 1), size=14, color=BL, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x0 + 0.75, y_ + 0.03, 5.1, 0.8, it, size=14, anchor=MSO_ANCHOR.MIDDLE)
callout(s, "antes de cualquier piloto: recalibrar con unas 100 radiografías locales que incluyan otras enfermedades y mantener siempre la confirmación bacteriológica.", y=6.02, h=0.88)

# 21 CIERRE ------------------------------------------------------------------------------------
N[0] += 1; s = prs.slides.add_slide(BLANK)
s.background.fill.solid(); s.background.fill.fore_color.rgb = G
box(s, 0, 0, 0.35, 7.5, O); box(s, 8.4, 0, 4.933, 7.5, G2)
text(s, 0.9, 0.9, 7.2, 1.3, "Gracias", size=60, color=BL, bold=True, font=TF)
box(s, 0.9, 2.25, 1.6, 0.06, O)
text(s, 0.9, 2.55, 7.1, 2.6, ["Detectar no es suficiente.", "Hay que localizar, generalizar y demostrar por qué el modelo decide lo que decide."], size=24, color=BL, font=TF, spacing=1.1, after=10)
text(s, 0.9, 5.5, 7.2, 1.2, [[("Jeremi Axcel Cortez Hijar", {"bold": True})], "Facultad de Ingeniería de Sistemas e Informática · UNMSM · 2026"], size=15, color=RGBColor(0xE9, 0xD8, 0xB0))
text(s, 8.85, 1.0, 4.1, 5.8, [[("PREGUNTAS DEL JURADO", {"bold": True, "color": O, "size": 14})], "",
     [("Repositorio", {"bold": True})], "github.com/AxcelCH/tesis-tb", "",
     [("Prototipo", {"bold": True})], "lecxa-cxr-diagnosis.hf.space", "",
     [("Mensaje central", {"bold": True})], "Entrenar con recuadros de lesión, recalibrar con datos locales y medir las explicaciones."], size=15, color=BL, after=3)
s.notes_slide.notes_text_frame.text = "Muchas gracias. Quedo atento a sus preguntas."

prs.save("/home/claude/canva/Sustentacion_TB_UNMSM.pptx"); print("ok", len(prs.slides))
