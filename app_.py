# ============================================================
# HERRAMIENTA DE VISUALIZACIÓN Y TRANSPARENCIA UPV
# Aplicación Streamlit
# ============================================================
# Guarda este archivo como app.py en la misma carpeta que:
# UPV_TITULACIONES_LIMPIO.csv
#
# Ejecuta desde Anaconda Prompt, situado en esa carpeta:
# streamlit run app.py
# ============================================================

import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st
import streamlit.components.v1 as components

from scipy.stats import pearsonr, spearmanr


# ------------------------- CONFIGURACIÓN -------------------------

st.set_page_config(
    page_title="Transparencia UPV",
    page_icon="🎓",
    layout="wide",
)

# ------------------------- ESTILO GLOBAL -------------------------
# Aspecto de aplicación: fondo gris claro, tarjetas blancas, jerarquía de
# tamaños de letra clara (ningún texto por debajo de ~14 px).
# Colores de la web oficial de la UPV (www.upv.es)
ROJO_UPV = "#D73333"
ROJO_OSCURO = "#A40E0E"
NEGRO_UPV = "#111111"
GRIS_UPV = "#5B6770"
PALETA = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4",
          "#008300", "#6250d6", "#e34948"]          # validada para daltonismo

# ------------------------- CÓDIGO DE COLORES -------------------------
# Cada tipo de información tiene siempre el mismo color en toda la app.
# Validado para daltonismo (deuteranopía y protanopía) en todas las
# combinaciones que aparecen juntas en un mismo gráfico.
#
#   TITULACIONES: titulación A / seleccionada = azul
#                 titulación B                = ámbar
#                 media UPV / referencia      = gris (otras titulaciones, gris claro)
#   INDICADORES: Profesorado                 = familia morada
#                 Resultados académicos       = familia verde azulado
#                 Empleabilidad               = familia teja
#   ESTADO: mejora = verde, empeora = rojo (solo en flechas de variación)
COLOR_TIT_A = "#2a78d6"
COLOR_TIT_B = "#e08a00"
COLOR_MEDIA = "#a3abb6"
COLOR_OTRAS = "#cfd6df"
COLOR_FAMILIA = {
    "Profesorado": "#7b2fa8",
    "Resultados académicos": "#13867f",
    "Empleabilidad": "#a8401c",
}
COLOR_INDICADOR = {
    # Profesorado (morados)
    "TASA_PDI_DOCTOR": "#5b1f80", "TASA_PDI_TIEMPO_COMPLETO": "#c79be6",
    "IAD_PONDERADO": "#a04fc9", "IAI_PONDERADO": "#250a36",
    "SATIS_PROF_GESTION_TIT": "#9a5cc4",
    # Resultados académicos (verdes azulados)
    "TASA_RENDIMIENTO": "#083d40", "TASA_GRADUACION": "#0f736d",
    "TASA_ABANDONO": "#1ea89c", "TASA_EFICIENCIA": "#93e0d5",
    "TASA_MATRICULACION": "#b5a72f", "TASA_OFERTA_DEMANDA": "#7d6f12",
    # Empleabilidad (tejas)
    "P_NO_DESEMPLEADOS": "#a8401c", "P_TITU_PRACTICAS_EMP": "#e8946b",
    "AUTOEFICACIA_3_ANYOS": "#4a1606",
}
FAMILIA_INDICADOR = {
    **{v: "Profesorado" for v in ("TASA_PDI_DOCTOR", "TASA_PDI_TIEMPO_COMPLETO",
                                  "IAD_PONDERADO", "IAI_PONDERADO", "SATIS_PROF_GESTION_TIT")},
    **{v: "Resultados académicos" for v in ("TASA_RENDIMIENTO", "TASA_GRADUACION",
                                            "TASA_EFICIENCIA", "TASA_ABANDONO",
                                            "TASA_MATRICULACION", "TASA_OFERTA_DEMANDA")},
    **{v: "Empleabilidad" for v in ("P_NO_DESEMPLEADOS", "P_TITU_PRACTICAS_EMP",
                                    "AUTOEFICACIA_3_ANYOS")},
}


def color_indicador(variable):
    return COLOR_INDICADOR.get(variable, COLOR_MEDIA)


def punto_color(color, tam=10):
    """Cuadradito de color para usar junto a un texto (leyenda del código)."""
    return (f'<span style="display:inline-block;width:{tam}px;height:{tam}px;'
            f'border-radius:3px;background:{color};margin-right:7px;'
            f'vertical-align:middle"></span>')

# Fondo con textura de papel cuadriculado (cuaderno de ingeniería) y halos
# suaves de color; la cabecera, con la misma trama y una franja de color.
_CUADRICULA = (
    "url(\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='120' "
    "height='120'><path d='M24 0V120M48 0V120M72 0V120M96 0V120M0 24H120M0 48H120M0 72H120"
    "M0 96H120' stroke='%231f4e79' stroke-opacity='.045' fill='none'/><path d='M0 .5H120M.5 "
    "0V120' stroke='%231f4e79' stroke-opacity='.09' fill='none'/></svg>\")"
)
_DIAGONALES = (
    "url(\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='14' "
    "height='14'><path d='M-2 16L16 -2' stroke='%231f4e79' stroke-opacity='.06'/></svg>\")"
)
ANCHO_MAX, MARGEN_LADO = "1440px", "2.5rem"
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Poppins:wght@600;700&display=swap');
.stApp {{ background: #f4f4f4; }}
[data-testid="stAppViewContainer"] {{
    background-color: #f4f4f4; }}
.block-container {{ padding-top: 5rem; padding-bottom: 2rem; max-width: {ANCHO_MAX};
    padding-left: {MARGEN_LADO} !important; padding-right: {MARGEN_LADO} !important; }}
/* Cabecera de navegación: trama, franja inferior de color y contenido
   alineado con el cuerpo de la página */
header[data-testid="stHeader"] {{
    background: #ffffff !important;
    border-bottom: 4px solid {ROJO_UPV};
    box-shadow: 0 4px 14px rgba(17,17,17,.08);
    padding-left: max({MARGEN_LADO}, calc((100% - {ANCHO_MAX}) / 2 + {MARGEN_LADO}));
    padding-right: max({MARGEN_LADO}, calc((100% - {ANCHO_MAX}) / 2 + {MARGEN_LADO})); }}
[data-testid="stHeaderLogo"] {{ height: 2.6rem; max-width: none; }}
[data-testid="stTopNavLink"] {{ border-radius: 8px; transition: background .2s ease; }}
[data-testid="stTopNavLink"]:hover {{ background: rgba(215,51,51,.08); }}
[data-testid="stTopNavLink"] p {{ font-family: "Poppins", sans-serif; font-weight: 600; }}
[data-testid="stTopNavLink"][aria-current="page"] {{ background: #fdeceb !important;
    box-shadow: inset 0 -3px 0 {ROJO_UPV}; border-radius: 6px 6px 0 0; }}
[data-testid="stTopNavLink"][aria-current="page"] p {{ color: {ROJO_OSCURO}; }}
/* Tipografía */
.stApp, .stApp p, .stApp li, .stApp label, .stApp input {{ font-family: "Inter", sans-serif; }}
.stApp, .stApp p, .stApp li {{ font-size: 1rem; color: {NEGRO_UPV}; }}
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .upv-seccion {{
    font-family: "Poppins", sans-serif !important; color: {NEGRO_UPV}; }}
.stApp h1 {{ font-size: 2rem; font-weight: 700; }}
.stApp h2 {{ font-size: 1.45rem; font-weight: 650; padding-top: .4rem; }}
.stApp h3 {{ font-size: 1.2rem; font-weight: 650; }}
.stApp h4 {{ font-size: 1.05rem; font-weight: 650; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{
    font-size: .93rem !important; color: #55606e !important; }}
[data-testid="stWidgetLabel"] p {{ font-size: .93rem; font-weight: 600; color: #3a4655; }}
/* Tarjetas: contenedores con borde y métricas */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]),
[data-testid="stVerticalBlock"][data-test-scroll-behavior] {{
    background: #ffffff; border-radius: 8px; border-color: #e3e8ef !important;
    box-shadow: 0 1px 3px rgba(16,24,40,.06); }}
[data-testid="stMetric"] {{ background: #ffffff; border: 1px solid #e3e8ef;
    border-top: 4px solid {ROJO_UPV};
    border-radius: 8px; padding: 14px 18px; box-shadow: 0 1px 3px rgba(16,24,40,.06); }}
[data-testid="stMetricLabel"] p {{ font-size: .95rem; font-weight: 600; color: #55606e; }}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] p {{
    font-size: 1.9rem !important; font-weight: 700; color: {NEGRO_UPV} !important;
    font-family: "Poppins", sans-serif; }}
[data-testid="stPlotlyChart"] {{ background: #ffffff; border: 1px solid #e3e8ef;
    border-radius: 8px; padding: 6px 8px; box-shadow: 0 1px 3px rgba(16,24,40,.06); }}
[data-testid="stExpander"] details {{ background: #ffffff; border-radius: 8px; }}
/* Cabecera de cada sección */
.upv-hero {{ color: #fff; border-radius: 8px; padding: 30px 32px; margin-bottom: 18px;
    min-height: 170px; display: flex; flex-direction: column; justify-content: flex-end;
    background: linear-gradient(100deg, rgba(164,14,14,.95) 0%, rgba(215,51,51,.85) 45%,
        rgba(17,17,17,.20) 100%), var(--foto, none), {ROJO_UPV}; }}
.upv-hero.grande {{ min-height: 300px; padding: 40px 40px; }}
.upv-hero.grande h1 {{ font-size: 2.5rem; max-width: 900px; }}
.upv-hero h1 {{ color: #fff !important; font-size: 2rem; margin: 12px 0 6px 0; padding: 0;
    text-shadow: 0 2px 10px rgba(0,0,0,.25); }}
.upv-hero p {{ color: #ffffff !important; font-size: 1.05rem; margin: 0; max-width: 880px;
    opacity: .95; }}
.upv-seccion {{ font-size: 1.25rem; font-weight: 650; color: {NEGRO_UPV};
    border-left: 4px solid {ROJO_UPV}; padding-left: 10px;
    margin: 18px 0 8px 0; }}
.upv-seccion small {{ display: block; font-size: .93rem; font-weight: 400;
    color: #55606e; margin-top: 2px; }}
.upv-chip {{ display: inline-block; background: #fdeceb; color: {ROJO_OSCURO};
    border-radius: 999px; padding: 4px 12px; margin: 3px 4px 3px 0;
    font-size: .9rem; font-weight: 500; }}
footer {{ visibility: hidden; }}

/* ---------- Animaciones y efectos al pasar el cursor ---------- */
@keyframes upvEntradaPagina {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
@keyframes upvDegradado {{ 0% {{ background-position: 0% 50%; }}
                           50% {{ background-position: 100% 50%; }}
                           100% {{ background-position: 0% 50%; }} }}
.upv-hero {{ animation: upvEntradaPagina .55s ease-out both; }}
.upv-seccion {{ animation: upvEntradaPagina .5s ease-out both; }}
/* Tarjetas de métricas y gráficos: se elevan al pasar el cursor */
[data-testid="stMetric"], [data-testid="stPlotlyChart"] {{
    transition: transform .2s ease, box-shadow .2s ease, border-color .2s ease;
    animation: upvEntradaPagina .5s ease-out both; }}
[data-testid="stMetric"]:hover {{ border-color: #f0b3b3; }}
/* Botones: se elevan, brillan y se hunden al pulsar */
.stButton button {{ border-radius: 4px; transition: background .2s ease, color .2s ease; }}
/* Enlaces de las tarjetas de Inicio: la flecha avanza */
[data-testid="stPageLink"] a {{ transition: transform .2s ease, background .2s ease;
    border-radius: 8px; }}
[data-testid="stPageLink"] a:hover {{ background: #fdeceb; }}
[data-testid="stPageLink"] p {{ color: {ROJO_OSCURO} !important; font-weight: 600; }}
/* Etiquetas y chips */
.upv-chip {{ transition: transform .15s ease, box-shadow .15s ease; cursor: default; }}
/* Desplegables: el borde se ilumina al pasar el cursor */
[data-baseweb="select"] > div {{ transition: box-shadow .2s ease, border-color .2s ease; }}
[data-baseweb="select"]:hover > div {{ border-color: {ROJO_UPV} !important;
    box-shadow: 0 0 0 3px rgba(215,51,51,.12); cursor: pointer; }}
/* Quien prefiera menos movimiento (ajuste del sistema), no ve animaciones */
@media (prefers-reduced-motion: reduce) {{
    *, *::before, *::after {{ animation: none !important; transition: none !important; }} }}
</style>
""", unsafe_allow_html=True)

# Plantilla común para todos los gráficos: misma fuente, tamaños legibles,
# paleta validada y barras más finas.
pio.templates["upv"] = go.layout.Template(data=dict(
    bar=[go.Bar(textfont=dict(size=13), outsidetextfont=dict(size=13))],
    heatmap=[go.Heatmap(textfont=dict(size=14))],
), layout=dict(
    font=dict(family="Inter, Segoe UI, sans-serif", size=14, color="#111111"),
    title=dict(font=dict(size=16, color="#1a2433"), x=0, xanchor="left"),
    colorway=PALETA, paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
    xaxis=dict(gridcolor="#eef1f5", zerolinecolor="#d5dbe3", tickfont=dict(size=13)),
    yaxis=dict(gridcolor="#eef1f5", zerolinecolor="#d5dbe3", tickfont=dict(size=13)),
    legend=dict(font=dict(size=13), title=dict(font=dict(size=13))),
    hoverlabel=dict(font=dict(size=13)), bargap=0.45, bargroupgap=0.12,
    margin=dict(l=10, r=20, t=50, b=10),
))
pio.templates.default = "plotly_white+upv"


def grafico(fig, contenedor=None, **kwargs):
    """Dibuja un gráfico con el estilo de la app (no el tema por defecto de Streamlit)."""
    destino = contenedor if contenedor is not None else st
    return destino.plotly_chart(fig, theme=None, width="stretch", **kwargs)


ORIGENES_FOTOS = [
    "app/static/",
    "https://raw.githubusercontent.com/SirGuanaco/transparencia-upv/main/static/",
]


def cabecera(titulo, descripcion, etiqueta="Transparencia UPV", foto=None, grande=False):
    """Banda de cabecera de cada sección, con una foto del campus de fondo.

    foto: nombre de una imagen de la carpeta static (p. ej. "inicio.jpg").
    """
    aplicar_demo(foto)      # valores de la demo, la primera vez que se entra
    clase = "upv-hero grande" if grande else "upv-hero"
    estilo, fondo = "", ""
    if foto:
        # Cada foto se pide a dos sitios: a la carpeta static de la app y, por si
        # el servidor no la sirve (Streamlit Cloud), al repositorio de GitHub.
        # Se dibujan una encima de otra: basta con que cargue una de las dos.
        def capas(nombre, ajuste):
            return ", ".join(f"url('{origen}{nombre}') {ajuste}" for origen in ORIGENES_FOTOS)
        estilo = f' style="--foto: {capas(foto, "center / cover no-repeat")}"'
        fondo = ('<style>[data-testid="stAppViewContainer"] { background: '
                 'linear-gradient(180deg, rgba(244,244,244,.62) 0%, rgba(244,244,244,.72) 45%, '
                 'rgba(244,244,244,.82) 100%), '
                 f'{capas("fondo_" + foto, "center top / cover no-repeat fixed")}, '
                 '#f4f4f4 !important; }</style>')
    st.markdown(
        f'{fondo}<div class="{clase}"{estilo}>'
        f'<h1>{titulo}</h1><p>{descripcion}</p></div>',
        unsafe_allow_html=True,
    )


def seccion(titulo, subtitulo=""):
    """Título de bloque dentro de una sección, con subtítulo opcional."""
    sub = f"<small>{subtitulo}</small>" if subtitulo else ""
    st.markdown(f'<div class="upv-seccion">{titulo}{sub}</div>', unsafe_allow_html=True)


# ------------------------- FILTROS POR SECCIÓN -------------------------
# Cada sección tiene sus propios filtros (claves con prefijo distinto). Streamlit
# borra el estado de un widget al cambiar de página, así que su valor se guarda
# también en st.session_state["_mem_<clave>"] y se restaura al volver.

def _es_valido(valor, validos):
    if validos is None:
        return True
    if isinstance(valor, (list, tuple)):
        return all(v in validos for v in valor)
    return valor in validos


def fijar(key, valor):
    """Cambia el valor de un widget recordado (también su copia guardada)."""
    st.session_state[key] = valor
    st.session_state[f"_mem_{key}"] = valor


def widget(funcion, *args, key, validos=None, **kwargs):
    """Dibuja un widget de Streamlit que recuerda su valor al cambiar de página.

    validos: opciones permitidas; si el valor guardado ya no es válido (p. ej.
    otro filtro cambió las opciones), el widget vuelve a su valor por defecto.
    """
    memoria = f"_mem_{key}"
    if key not in st.session_state and memoria in st.session_state:
        # Se vuelve a la sección: Streamlit borró el estado del widget.
        st.session_state[key] = st.session_state[memoria]
    if key in st.session_state:
        if _es_valido(st.session_state[key], validos):
            # Evita el aviso de valor duplicado. Un `value` en forma de rango
            # se mantiene: indica a select_slider que tiene dos extremos.
            for k in ("index", "default", "value"):
                if not (k == "value" and isinstance(kwargs.get(k), (list, tuple))):
                    kwargs.pop(k, None)
        else:
            del st.session_state[key]
    valor = funcion(*args, key=key, **kwargs)
    st.session_state[memoria] = valor
    return valor


def selector(contenedor, etiqueta, opciones, key, tipo="selectbox", **kwargs):
    """Selectbox o radio de filtro, propio de la sección (según su clave)."""
    dibujar = contenedor.selectbox if tipo == "selectbox" else contenedor.radio
    return widget(dibujar, etiqueta, opciones, key=key, validos=opciones, **kwargs)


def filtros_estandar(datos, clave, incluir=("nivel", "campus", "centro", "titulacion"),
                     curso="ninguno", filtrar_curso=True):
    """Barra de filtros común a toda la app, siempre en el mismo orden:
    Nivel, Campus, Centro, Titulación (y Curso).

    Los filtros están encadenados (cada uno solo ofrece opciones compatibles
    con los anteriores) y son propios de cada sección (prefijo `clave`).
    curso = "ninguno" | "todos" (con opción «Todos») | "uno".
    filtrar_curso=False devuelve los datos de todos los cursos aunque se
    elija uno (para secciones que también muestran la evolución).
    """
    campos = [("nivel", "NIVEL", "Nivel", "Todos"), ("campus", "CAMPUS", "Campus", "Todos"),
              ("centro", "CENTRO", "Centro", "Todos"),
              ("titulacion", "TITULACION", "Titulación", "Todas")]
    campos = [c for c in campos if c[0] in incluir]
    anchos = {"nivel": 1.3, "campus": 1.4, "centro": 2.2, "titulacion": 3}
    pesos = [anchos[c[0]] for c in campos] + ([1.3] if curso != "ninguno" else [])
    seleccion = {}
    with st.container(border=True):
        columnas = st.columns(pesos)
        for columna, (nombre, col, etiqueta, todos) in zip(columnas, campos):
            valores = [todos] + sorted(datos[col].dropna().astype(str).unique())
            valor = selector(columna, etiqueta, valores, f"{clave}_{nombre}")
            seleccion[nombre] = valor
            if valor != todos:
                datos = datos[datos[col].astype(str) == valor]
        if curso != "ninguno":
            lista = sorted(datos["CURSO"].dropna().astype(str).unique())
            if curso == "todos":
                valor = selector(columnas[-1], "Curso", ["Todos"] + lista, f"{clave}_curso")
            else:
                valor = selector(columnas[-1], "Curso", lista, f"{clave}_curso",
                                 index=max(len(lista) - 1, 0))
            seleccion["curso"] = valor
            if filtrar_curso and valor not in (None, "Todos"):
                datos = datos[datos["CURSO"].astype(str) == valor]
    return datos, seleccion


# ------------------------- CARGA DE DATOS -------------------------

CARPETA = Path(__file__).resolve().parent
ARCHIVO_CSV = CARPETA / "UPV_TITULACIONES_LIMPIO.csv"


def normalizar_nombre_columna(nombre):
    """Limpia espacios, BOM y caracteres invisibles de los encabezados."""
    nombre = str(nombre).replace("\ufeff", "").replace("\u200b", "").strip()
    nombre = re.sub(r"\s+", "_", nombre)
    return nombre.upper()


def cargar_csv(ruta):
    """Prueba varias codificaciones y detecta el separador del CSV."""
    errores = []
    for encoding in ("utf-8-sig", "utf-8", "latin1", "cp1252"):
        try:
            df = pd.read_csv(
                ruta,
                sep=None,
                engine="python",
                encoding=encoding,
                skipinitialspace=True
            )
            # Si el detector no separó las columnas, probar separadores habituales.
            if len(df.columns) == 1:
                for sep in (";", ",", "\t", "|"):
                    prueba = pd.read_csv(
                        ruta, sep=sep, encoding=encoding,
                        skipinitialspace=True
                    )
                    if len(prueba.columns) > 1:
                        df = prueba
                        break
            return df
        except Exception as e:
            errores.append(f"{encoding}: {e}")
    raise ValueError("No se pudo leer el CSV. " + " | ".join(errores))


if not ARCHIVO_CSV.exists():
    st.error(
        f"No encuentro el archivo **{ARCHIVO_CSV.name}**. "
        "Pon app.py y UPV_TITULACIONES_LIMPIO.csv en la misma carpeta."
    )
    st.stop()

try:
    df = cargar_csv(ARCHIVO_CSV)
except Exception as e:
    st.error(f"Error al leer el CSV: {e}")
    st.stop()

# Normalizar encabezados para evitar problemas como ' CURSO', 'Curso' o BOM.
df.columns = [normalizar_nombre_columna(c) for c in df.columns]

# Si el CSV se exportó con el índice de pandas, quitar esa columna.
columnas_indice = [
    c for c in df.columns
    if c.startswith("UNNAMED") or c in ("INDEX", "LEVEL_0")
]
if columnas_indice:
    df = df.drop(columns=columnas_indice, errors="ignore")

# Unificar algunos nombres alternativos frecuentes.
alias_columnas = {
    "AÑO_ACADEMICO": "CURSO",
    "ANYO_ACADEMICO": "CURSO",
    "CURSO_ACADEMICO": "CURSO",
    "CURS": "CURSO",
    "TITULO": "TITULACION",
    "TÍTULO": "TITULACION",
    "NOMBRE_TITULACION": "TITULACION",
    "NOMBRE_DE_LA_TITULACION": "TITULACION",
    "CAMPUS_UPV": "CAMPUS",
    "CENTRO_UPV": "CENTRO",
    "FACULTAD": "CENTRO",
    "ESCUELA": "CENTRO",
}
df = df.rename(columns={c: alias_columnas[c] for c in df.columns if c in alias_columnas})

# Eliminar espacios sobrantes en campos de texto.
for col in df.select_dtypes(include=["object"]).columns:
    df[col] = df[col].astype(str).str.strip()
    df[col] = df[col].replace({"nan": np.nan, "None": np.nan, "": np.nan})

# Convertir columnas que parecen numéricas, conservando las de texto.
for col in df.columns:
    if col not in ("CURSO", "NIVEL", "TITULACION", "CAMPUS", "CENTRO"):
        convertido = pd.to_numeric(
            df[col].astype(str).str.replace(",", ".", regex=False),
            errors="coerce"
        )
        if convertido.notna().sum() > 0:
            df[col] = convertido

# Validar columnas mínimas.
minimas = ["CURSO", "TITULACION"]
faltan = [c for c in minimas if c not in df.columns]
if faltan:
    st.error(
        f"No se encuentran las columnas necesarias: {faltan}. "
        "Encabezados detectados en el CSV:"
    )
    st.code(", ".join(map(str, df.columns)))
    st.info(
        "Comprueba que el archivo se llama UPV_TITULACIONES_LIMPIO.csv "
        "y que es el CSV limpio correcto. Este código ya elimina espacios "
        "y caracteres BOM del encabezado."
    )
    st.stop()

# Crear campos opcionales para que la aplicación siga funcionando si no existen.
for col in ("NIVEL", "CAMPUS", "CENTRO"):
    if col not in df.columns:
        df[col] = "No disponible"

# Orden cronológico de cursos (para gráficos).
cursos = sorted(
    df["CURSO"].dropna().astype(str).unique(),
    key=lambda x: (int(x[:4]) if re.match(r"^\d{4}", x) else 9999, x)
)

# Indicadores: excluir columnas identificativas y detectar las numéricas.
columnas_id = {
    "CURSO", "NIVEL", "TITULACION", "CAMPUS", "CENTRO",
    "CODIGO", "CODIGO_TITULACION", "ID"
}
indicadores = [
    c for c in df.columns
    if c not in columnas_id and pd.api.types.is_numeric_dtype(df[c])
]

if not indicadores:
    st.warning("No se han detectado columnas numéricas de indicadores.")

# Nombres legibles.
nombres_indicadores = {
    "TASA_PDI_DOCTOR": "PDI doctor (%)",
    "TASA_PDI_TIEMPO_COMPLETO": "PDI a tiempo completo (%)",
    "IAD_PONDERADO": "IAD ponderado",
    "IAI_PONDERADO": "IAI ponderado",
    "TASA_RENDIMIENTO": "Tasa de rendimiento (%)",
    "TASA_GRADUACION": "Tasa de graduación (%)",
    "TASA_EFICIENCIA": "Tasa de eficiencia (%)",
    "TASA_ABANDONO": "Tasa de abandono (%)",
    "P_NO_DESEMPLEADOS": "Personas no desempleadas (%)",
    "AUTOEFICACIA_3_ANYOS": "Autoeficacia a 3 años",
    "P_TITU_PRACTICAS_EMP": "Titulados con prácticas (%)",
    "TASA_MATRICULACION": "Tasa de matriculación (%)",
    "TASA_OFERTA_DEMANDA": "Tasa de oferta y demanda",
}

def nombre_indicador(col):
    return nombres_indicadores.get(col, col.replace("_", " ").title())


# Solo se consideran porcentajes las variables cuya definición corresponde
# explícitamente a una tasa o proporción porcentual. Se comprueba además
# que sus valores estén en la escala 0-100 antes de añadir el símbolo %.
INDICADORES_PORCENTUALES = {
    "TASA_PDI_DOCTOR", "TASA_PDI_TIEMPO_COMPLETO",
    "TASA_RENDIMIENTO", "TASA_GRADUACION", "TASA_EFICIENCIA",
    "TASA_ABANDONO", "P_NO_DESEMPLEADOS", "P_TITU_PRACTICAS_EMP",
    "TASA_MATRICULACION"
}

def es_porcentaje(col):
    return col.upper() in INDICADORES_PORCENTUALES

def escala_porcentaje_valida(datos, col):
    valores = pd.to_numeric(datos[col], errors="coerce").dropna()
    return valores.empty or valores.between(0, 100).all()


def formato_valor(valor, col):
    if pd.isna(valor):
        return "sin dato"
    texto = f"{float(valor):.2f}"
    # Si toda la columna está entre 0 y 1, no asumimos que deba
    # multiplicarse por 100: se muestra el valor original sin %.
    valores = pd.to_numeric(df[col], errors="coerce").dropna() if col in df.columns else pd.Series(dtype=float)
    escala_0_100 = (not valores.empty and valores.between(0, 100).all()
                    and valores.abs().max() > 1)
    return texto + " %" if es_porcentaje(col) and escala_0_100 else texto


def filtrar_datos(datos, curso="Todos", campus="Todos",
                  nivel="Todos", centro="Todos", titulacion="Todas"):
    resultado = datos.copy()
    if curso != "Todos":
        resultado = resultado[resultado["CURSO"].astype(str) == curso]
    if campus != "Todos":
        resultado = resultado[resultado["CAMPUS"].astype(str) == campus]
    if nivel != "Todos":
        resultado = resultado[resultado["NIVEL"].astype(str) == nivel]
    if centro != "Todos":
        resultado = resultado[resultado["CENTRO"].astype(str) == centro]
    if titulacion != "Todas":
        resultado = resultado[resultado["TITULACION"].astype(str) == titulacion]
    return resultado


def opciones(columna, todos):
    valores = sorted(df[columna].dropna().astype(str).unique())
    return [todos] + valores


# ============================================================
# KAN-15 (Comparar) y KAN-17 (Relación), de Sergio
# Funcionalidades F01, F04, F05A y F05B del MoSCoW.
# Usa de app.py: df, cursos y nombre_indicador().
# ============================================================

VARS_PROFESORADO = [
    "TASA_PDI_DOCTOR", "TASA_PDI_TIEMPO_COMPLETO",
    "IAD_PONDERADO", "IAI_PONDERADO",
]
VARS_RESULTADOS = [
    "TASA_RENDIMIENTO", "TASA_ABANDONO", "TASA_GRADUACION", "TASA_EFICIENCIA",
    "P_TITU_PRACTICAS_EMP", "P_NO_DESEMPLEADOS", "AUTOEFICACIA_3_ANYOS",
]
# Por debajo de este número de titulaciones no se calcula la correlación
MIN_TITULACIONES_CORRELACION = 5


def etiqueta_unidad(titulacion, campus):
    """Una titulación se identifica por su nombre y su campus (F01)."""
    return f"{titulacion}, {campus}"


def texto_valor(valor):
    return "sin dato" if pd.isna(valor) else f"{valor:.2f}"


def valores_por_titulacion(datos, variables, curso=None):
    """Una fila por titulación y campus.

    curso=None -> HISTÓRICO: promedio de los cursos con dato.
    curso="2023-24" -> el valor de ese curso.
    """
    if curso is not None:
        datos = datos[datos["CURSO"].astype(str) == curso]
    return datos.groupby(["TITULACION", "CAMPUS", "CENTRO"], as_index=False)[variables].mean()


def matriz_correlaciones(unidades, filas, columnas, metodo="Pearson"):
    """Correlación y nº de titulaciones de cada pareja profesorado x resultado (F05A)."""
    prueba = pearsonr if metodo == "Pearson" else spearmanr
    registros = []
    for fila in filas:
        for columna in columnas:
            pares = unidades[[fila, columna]].dropna()
            r = p = np.nan
            if (len(pares) >= MIN_TITULACIONES_CORRELACION
                    and pares[fila].nunique() > 1 and pares[columna].nunique() > 1):
                r, p = prueba(pares[fila], pares[columna])
            registros.append({"FILA": fila, "COLUMNA": columna, "R": r, "P": p, "N": len(pares)})
    return pd.DataFrame(registros)


def describir_correlacion(r):
    """Traduce r a palabras para quien no sabe estadística."""
    fuerza = abs(r)
    if fuerza < 0.1:
        return "prácticamente nula"
    intensidad = "débil" if fuerza < 0.3 else "moderada" if fuerza < 0.5 else "fuerte"
    sentido = "positiva" if r > 0 else "negativa"
    return f"{intensidad} y {sentido}"


# ------------------------- KAN-15: COMPARAR -------------------------

def pantalla_comparar(df):
    cabecera(
        "Comparar titulaciones",
        "Elige dos titulaciones, los indicadores que quieras ver a la vez y el rango "
        "de cursos: verás su evolución año a año y la media de cada una en ese rango.",
        foto="comparar.jpg",
    )

    # ---- Filtros: Nivel y, por cada titulación, Campus, Centro y Titulación ----
    with st.container(border=True):
        niveles = sorted(df["NIVEL"].dropna().unique())
        nivel = selector(st, "Nivel", niveles, "cmp_nivel", tipo="radio", horizontal=True)
        datos = df[df["NIVEL"] == nivel]

        elegidas = []
        for i, columna in enumerate(st.columns(2, gap="large")):
            with columna:
                color = (COLOR_TIT_A, COLOR_TIT_B)[i]
                st.markdown(
                    f'<div style="font-weight:650;font-size:1.02rem;margin:6px 0 2px 0">'
                    f'{punto_color(color, 12)}Titulación {"AB"[i]}</div>',
                    unsafe_allow_html=True)
                c_campus, c_centro = st.columns(2)
                campus_ops = sorted(datos["CAMPUS"].dropna().unique())
                campus = selector(c_campus, "Campus", campus_ops, f"cmp_campus_{i}")
                d_campus = datos[datos["CAMPUS"] == campus]
                centro_ops = sorted(d_campus["CENTRO"].dropna().unique())
                centro = selector(c_centro, "Centro", centro_ops, f"cmp_centro_{i}")
                titulaciones = sorted(d_campus.loc[d_campus["CENTRO"] == centro, "TITULACION"].unique())
                titulacion = selector(st, "Titulación", titulaciones, f"cmp_tit_{i}",
                                      index=min(i, len(titulaciones) - 1))
                elegidas.append((titulacion, campus, centro))

    if elegidas[0] == elegidas[1]:
        st.warning("Has elegido dos veces la misma titulación. Cambia una de las dos.")
        return

    # ---- Qué comparar: indicadores y rango de cursos (por defecto, todos) ----
    todas = VARS_PROFESORADO + VARS_RESULTADOS
    with st.container(border=True):
        c1, c2 = st.columns([3, 2], gap="large")
        with c1:
            seleccion = widget(
                st.multiselect, "Indicadores (puedes elegir varios)", todas,
                default=["TASA_PDI_DOCTOR", "TASA_RENDIMIENTO", "TASA_GRADUACION"],
                format_func=nombre_indicador, key="cmp_indicadores", validos=todas,
            )
        with c2:
            desde, hasta = widget(
                st.select_slider, "Rango de cursos", options=cursos,
                value=(cursos[0], cursos[-1]), key="cmp_cursos", validos=cursos)
    if not seleccion:
        st.info("Elige al menos un indicador para comparar.")
        return
    tramo = cursos[cursos.index(desde): cursos.index(hasta) + 1]

    etiquetas = [f"{'AB'[i]}: {t} ({c})" for i, (t, c, _) in enumerate(elegidas)]
    colores = {etiquetas[0]: COLOR_TIT_A, etiquetas[1]: COLOR_TIT_B}
    partes = []
    for (titulacion, campus, centro), etiqueta in zip(elegidas, etiquetas):
        parte = datos[(datos["TITULACION"] == titulacion) & (datos["CAMPUS"] == campus)
                      & (datos["CENTRO"] == centro) & datos["CURSO"].isin(tramo)]
        parte = parte[["CURSO"] + seleccion].copy()
        parte["Titulación"] = etiqueta
        partes.append(parte)
    serie = pd.concat(partes, ignore_index=True)

    if serie[seleccion].notna().sum().sum() == 0:
        st.info("Ninguna de las dos titulaciones tiene dato de estos indicadores en esos cursos.")
        return

    st.markdown(
        " ".join(f'<span class="upv-chip" style="background:{colores[e]}1f;color:#1a2433">'
                 f'<b style="color:{colores[e]}">■</b> {e}</span>' for e in etiquetas),
        unsafe_allow_html=True,
    )

    # ---- Evolución año a año: una tarjeta por indicador ----
    seccion(f"Evolución por curso, de {desde} a {hasta}",
            "Cada línea es una titulación y cada punto, un curso con dato: no todas las "
            "titulaciones tienen datos de todos los cursos, y un punto que falta no es un "
            "cero. Encima, la media de cada una en el rango elegido.")

    # Firma de la selección: si cambia, las tarjetas se vuelven a montar y la
    # animación de entrada se repite.
    firma = abs(hash((tuple(elegidas), desde, hasta, tuple(seleccion)))) % 10 ** 8
    st.markdown(CSS_COMPARAR, unsafe_allow_html=True)
    por_fila = 3
    for inicio in range(0, len(seleccion), por_fila):
        columnas = st.columns(por_fila, gap="medium")
        for posicion, (columna, variable) in enumerate(
                zip(columnas, seleccion[inicio:inicio + por_fila]), start=inicio):
            clave = f"cmpc_{posicion}_{firma}"
            st.markdown(f"<style>.st-key-{clave} {{ animation-delay: "
                        f"{0.09 * posicion:.2f}s; }}</style>", unsafe_allow_html=True)
            with columna.container(border=True, key=clave):
                st.markdown(
                    f'<div style="border-left:5px solid {color_indicador(variable)};'
                    f'padding-left:10px;font-size:1.05rem;font-weight:650">'
                    f'{nombre_indicador(variable)}</div>', unsafe_allow_html=True)
                st.markdown(_kpis_comparar(serie, variable, etiquetas, len(tramo), posicion),
                            unsafe_allow_html=True)
                fig = px.line(
                    serie, x="CURSO", y=variable, color="Titulación", markers=True,
                    color_discrete_map=colores,
                    category_orders={"CURSO": tramo, "Titulación": etiquetas},
                )
                fig.update_traces(line=dict(width=2.8), marker=dict(size=9),
                                  hovertemplate="%{x}: %{y:.1f}<extra></extra>")
                fig.update_layout(showlegend=False, height=250, xaxis_title="",
                                  yaxis_title="", margin=dict(t=10, l=10, r=10, b=10))
                grafico(fig)


CSS_COMPARAR = """
<style>
@keyframes upvSubir {
  from { opacity: 0; }
  to   { opacity: 1; }
}
@keyframes upvCrecer { from { width: 0; } }
@keyframes upvAparecerKpi {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: none; }
}
[class*="st-key-cmpc_"] { animation: upvSubir .7s cubic-bezier(.2,.8,.2,1) both;
                          transition: box-shadow .2s ease, transform .2s ease; }
[class*="st-key-cmpc_"]:hover { box-shadow: 0 4px 12px rgba(17,17,17,.08) !important; }
[class*="st-key-cmpc_"] [data-testid="stPlotlyChart"] { border: none; box-shadow: none;
                                                        padding: 0; }
.upv-kpi-cmp { flex: 1; border-radius: 10px; padding: 9px 11px; background: #f7f9fc;
               animation: upvAparecerKpi .5s ease-out both; }
.upv-kpi-cmp .barra { height: 6px; border-radius: 3px; background: #e6eaf0;
                      margin-top: 7px; overflow: hidden; }
.upv-kpi-cmp .barra span { display: block; height: 100%; border-radius: 3px;
                           animation: upvCrecer 1.1s cubic-bezier(.2,.8,.2,1) both; }
</style>
"""


def _kpis_comparar(serie, variable, etiquetas, total_cursos, posicion):
    """Dos contenedores con la media de cada titulación en el rango elegido.
    (Los cursos con dato ya se ven en los puntos de la gráfica.)"""
    cajas = []
    for i, etiqueta in enumerate(etiquetas):
        media = serie.loc[serie["Titulación"] == etiqueta, variable].mean()
        color = (COLOR_TIT_A, COLOR_TIT_B)[i]
        valor = "sin dato" if pd.isna(media) else formato_valor(media, variable).replace(".", ",")
        retraso = 0.09 * posicion + 0.25 + 0.12 * i
        cajas.append(
            f'<div class="upv-kpi-cmp" style="border-left:4px solid {color};'
            f'animation-delay:{retraso:.2f}s">'
            f'<div style="font-size:.85rem;color:#55606e;font-weight:600">'
            f'Media del rango, titulación {"AB"[i]}</div>'
            f'<div style="font-size:1.4rem;font-weight:700;color:#1a2433">{valor}</div></div>')
    return f'<div style="display:flex;gap:10px;margin:8px 0 4px 0">{"".join(cajas)}</div>'


# ------------------------- KAN-17: RELACIÓN -------------------------
# Aspecto de la matriz basado en la propuesta de kan17_relacion.py (paleta,
# casillas grises si la relación no es fiable, bloques académicos y de
# empleabilidad). Se mantiene el clic en la casilla para elegir la pareja.

NOMBRE_CORTO = {
    "TASA_PDI_DOCTOR": "PDI doctor",
    "TASA_PDI_TIEMPO_COMPLETO": "PDI a tiempo completo",
    "IAD_PONDERADO": "IAD (actividad docente)",
    "IAI_PONDERADO": "IAI (actividad investigadora)",
    "TASA_RENDIMIENTO": "Rendimiento",
    "TASA_ABANDONO": "Abandono",
    "TASA_GRADUACION": "Graduación",
    "TASA_EFICIENCIA": "Eficiencia",
    "P_TITU_PRACTICAS_EMP": "Titulados con prácticas",
    "P_NO_DESEMPLEADOS": "No desempleados",
    "AUTOEFICACIA_3_ANYOS": "Autoeficacia a 3 años",
}
# Para escribir los titulares de «Lo más destacado»
TITULAR = {
    "TASA_PDI_DOCTOR": "PDI doctor",
    "TASA_PDI_TIEMPO_COMPLETO": "PDI a tiempo completo",
    "IAD_PONDERADO": "actividad docente (IAD)",
    "IAI_PONDERADO": "actividad investigadora (IAI)",
    "TASA_RENDIMIENTO": "rendimiento",
    "TASA_ABANDONO": "abandono",
    "TASA_GRADUACION": "graduación",
    "TASA_EFICIENCIA": "eficiencia",
    "P_TITU_PRACTICAS_EMP": "titulados con prácticas",
    "P_NO_DESEMPLEADOS": "titulados con empleo",
    "AUTOEFICACIA_3_ANYOS": "autoeficacia",
}
N_ACADEMICOS = 4                 # las 4 primeras columnas son resultados académicos
ALFA = 0.05                      # nivel de significación
ESCALA_DIVERGENTE = [[0.0, "#e34948"], [0.25, "#f2a3a2"], [0.5, "#e6e5e1"],
                     [0.75, "#9ec5f4"], [1.0, "#2a78d6"]]



def num(valor, decimales=2):
    """Número con coma decimal, sin «-0,00»."""
    valor = round(float(valor), decimales) + 0.0
    return f"{valor:.{decimales}f}".replace(".", ",")


def fuerza(r):
    a = abs(r)
    return ("sin relación" if a < 0.1 else "débil" if a < 0.3
            else "moderada" if a < 0.5 else "fuerte")


def es_favorable(columna, r):
    """En abandono, bajar es bueno; en el resto de resultados, subir es bueno."""
    return (r < 0) if columna == "TASA_ABANDONO" else (r > 0)


def elegir_pareja(fila, columna):
    """Botón «Verla en el gráfico» de las tarjetas: lleva la pareja al detalle."""
    fijar("k17_x", fila)
    fijar("k17_y", columna)
    # Bajar hasta el gráfico. Se guarda un número distinto en cada clic: así
    # el script que desplaza la página cambia y Streamlit lo vuelve a ejecutar
    # (si fuera idéntico, solo funcionaría la primera vez).
    st.session_state["k17_desplazar"] = st.session_state.get("k17_clics", 0) + 1
    st.session_state["k17_clics"] = st.session_state["k17_desplazar"]


def figura_matriz(matriz, elegida=None):
    """Mapa de calor con una capa de puntos invisibles encima para poder pinchar."""
    filas, columnas = VARS_PROFESORADO, VARS_RESULTADOS
    z, texto, ayuda = [], [], []
    for fila in filas:
        fz, ft, fa = [], [], []
        for columna in columnas:
            f = matriz[(matriz["FILA"] == fila) & (matriz["COLUMNA"] == columna)].iloc[0]
            nombre = f"<b>{NOMBRE_CORTO[fila]} y {NOMBRE_CORTO[columna]}</b>"
            if pd.isna(f.R):
                fz.append(np.nan)
                ft.append(f"sin datos<br><span style='font-size:10px'>{int(f.N)} tit.</span>")
                fa.append(f"{nombre}<br>Datos insuficientes ({int(f.N)} titulaciones)")
                continue
            fiable = f.P < ALFA
            fz.append(f.R if fiable else 0.0)          # gris si no es fiable
            valor = f"<b>{num(f.R)}</b>" if fiable else num(f.R)
            ft.append(f"{valor}<br><span style='font-size:10px'>{int(f.N)} tit.</span>")
            fa.append(f"{nombre}<br>Correlación {num(f.R)}: relación {fuerza(f.R)}<br>"
                      f"{'Fiable' if fiable else 'No fiable'} (p = {num(f.P, 3)})<br>"
                      f"{int(f.N)} titulaciones<br><i>Pincha para verla en detalle</i>")
        z.append(fz); texto.append(ft); ayuda.append(fa)

    etiquetas_x = [NOMBRE_CORTO[c] + (" (menos es mejor)" if c == "TASA_ABANDONO" else "")
                   for c in columnas]
    fig = go.Figure(go.Heatmap(
        z=z, x=list(range(len(columnas))), y=list(range(len(filas))),
        text=texto, texttemplate="%{text}", textfont=dict(size=14, color="#1a1a19"),
        colorscale=ESCALA_DIVERGENTE, zmin=-0.6, zmax=0.6, zmid=0,
        xgap=3, ygap=3, hoverinfo="skip",
        colorbar=dict(title="r", tickvals=[-0.6, -0.3, 0, 0.3, 0.6],
                      ticktext=["-0,6", "-0,3", "0", "0,3", "0,6"], thickness=12),
    ))
    # Capa invisible: un punto en el centro de cada casilla recoge el clic
    px_, py_, info = [], [], []
    for i, fila in enumerate(filas):
        for j, columna in enumerate(columnas):
            px_.append(j); py_.append(i); info.append(ayuda[i][j])
    fig.add_trace(go.Scatter(
        x=px_, y=py_, mode="markers", customdata=info,
        marker=dict(symbol="square", size=64, color="rgba(0,0,0,0)"),
        selected=dict(marker=dict(opacity=0)), unselected=dict(marker=dict(opacity=0)),
        hovertemplate="%{customdata}<extra></extra>", showlegend=False,
    ))
    # Marco alrededor de la pareja que se ve abajo
    if elegida in [(f, c) for f in filas for c in columnas]:
        i, j = filas.index(elegida[0]), columnas.index(elegida[1])
        fig.add_shape(type="rect", x0=j - 0.5, x1=j + 0.5, y0=i - 0.5, y1=i + 0.5,
                      line=dict(color="#1a1a19", width=3))
    # Separación entre resultados académicos y empleabilidad
    fig.add_vline(x=N_ACADEMICOS - 0.5, line_width=2, line_color="#8a8a85")
    for titulo, pos in (("Resultados académicos", (N_ACADEMICOS - 1) / 2),
                        ("Empleabilidad", (N_ACADEMICOS + len(columnas) - 1) / 2)):
        fig.add_annotation(x=pos, y=1.1, yref="paper", text=titulo,
                           showarrow=False, font=dict(size=13))
    fig.update_layout(
        height=420, margin=dict(t=50, l=10, r=10, b=10), plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(tickvals=list(range(len(columnas))), ticktext=etiquetas_x,
                   range=[-0.5, len(columnas) - 0.5], showgrid=False, zeroline=False),
        yaxis=dict(tickvals=list(range(len(filas))),
                   ticktext=[NOMBRE_CORTO[f] for f in filas],
                   range=[len(filas) - 0.5, -0.5], showgrid=False, zeroline=False),
        clickmode="event+select", hovermode="closest",
    )
    return fig


CSS_RELACION = """
<style>
@keyframes upvTarjeta {
  from { opacity: 0; }
  to   { opacity: 1; }
}
@keyframes upvMedidor { from { width: 0; } }
@keyframes upvBrillo  { from { left: -60%; } to { left: 130%; } }
@keyframes upvLatido  { 0%,100% { box-shadow: 0 0 0 0 var(--glow); }
                        50%     { box-shadow: 0 0 0 6px transparent; } }
[class*="st-key-k17_card_"] { animation: upvTarjeta .7s cubic-bezier(.2,.8,.2,1) both;
    position: relative; overflow: hidden; border-radius: 8px !important;
    transition: transform .22s ease, box-shadow .22s ease; }
[class*="st-key-k17_card_"]:hover { box-shadow: 0 4px 12px rgba(17,17,17,.08) !important; }
.upv-rel-sello { font-size: .92rem; font-weight: 600; }
.upv-rel-titulo { font-family: "Poppins", sans-serif; font-size: 1.1rem; font-weight: 600;
    color: #111111; margin: 6px 0 10px 0;
    line-height: 1.3; }
.upv-rel-r { display: flex; align-items: baseline; gap: 8px; }
.upv-rel-r b { font-size: 2rem; font-weight: 800; }
.upv-rel-medidor { height: 8px; background: rgba(26,36,51,.08); border-radius: 4px;
    margin: 8px 0 6px 0; overflow: hidden; }
.upv-rel-medidor span { display: block; height: 100%; border-radius: 4px;
    animation: upvMedidor 1.2s cubic-bezier(.2,.8,.2,1) both; }
@keyframes upvDesdeDerecha { from { opacity: 0; transform: translateX(22px); }
                             to   { opacity: 1; transform: none; } }
.upv-insights { height: 540px; display: flex; flex-direction: column; gap: 12px; }
.upv-insight { flex: 1; display: flex; flex-direction: column; justify-content: center;
    background: #ffffff; border: 1px solid #e3e8ef; border-radius: 8px; padding: 12px 16px;
    box-shadow: 0 1px 3px rgba(16,24,40,.06); --glow: rgba(215,51,51,.16);
    animation: upvDesdeDerecha .55s cubic-bezier(.2,.8,.2,1) both;
    transition: transform .2s ease, box-shadow .2s ease; }
.upv-insight:hover { box-shadow: 0 4px 12px rgba(17,17,17,.08); }
.upv-insight-etq { font-size: .9rem; font-weight: 600; color: #5B6770; margin-bottom: 4px; }
.upv-insight-num { font-size: 1.7rem; font-weight: 800; color: #1a2433; line-height: 1.15; }
</style>
"""

ESTILO_FAVORABLE = {
    True:  dict(fondo="#ffffff",
                borde="#a9dfbe", acento="#1e9e4a", glow="rgba(30,158,74,.22)",
                sello="Va con mejores resultados", flecha="▲"),
    False: dict(fondo="#ffffff",
                borde="#f0b9b9", acento="#d33a38", glow="rgba(211,58,56,.20)",
                sello="Va con peores resultados", flecha="▼"),
}


def tarjetas_destacadas(matriz):
    """«Lo más destacado»: las relaciones fiables más fuertes, en tarjetas.

    El propio aspecto de la tarjeta dice si la relación es buena o mala:
    fondo y acento verdes si va con mejores resultados, rojos si va con peores.
    """
    fiables = matriz[(matriz["P"] < ALFA) & (matriz["R"].abs() >= 0.1)]
    fiables = fiables.reindex(fiables["R"].abs().sort_values(ascending=False).index)
    if fiables.empty:
        st.info("Con estos filtros no aparece ninguna relación fiable entre el "
                "profesorado y los resultados.")
        return
    tarjetas = st.columns(3, gap="medium")
    for i, (tarjeta, f) in enumerate(zip(tarjetas, fiables.head(3).itertuples())):
        estilo = ESTILO_FAVORABLE[bool(es_favorable(f.COLUMNA, f.R))]
        clave = f"k17_card_{i}"
        st.markdown(
            f"<style>.st-key-{clave} {{ background: {estilo['fondo']} !important; "
            f"border: 1px solid #e3e8ef !important; "
            f"border-left: 5px solid {estilo['acento']} !important; "
            f"animation-delay: {0.12 * i:.2f}s; }}"
            f".st-key-{clave} button {{ border-color: {estilo['acento']} !important; "
            f"background: rgba(255,255,255,.7) !important; }}"
            f".st-key-{clave} button p {{ color: {estilo['acento']} !important; "
            f"font-weight: 650; }}"
            f".st-key-{clave} button:hover {{ background: {estilo['acento']} !important; }}"
            f".st-key-{clave} button:hover p {{ color: #fff !important; }}</style>",
            unsafe_allow_html=True)
        with tarjeta.container(border=True, key=clave):
            ancho = min(abs(f.R) / 0.6, 1) * 100
            st.markdown(
                f'<span class="upv-rel-sello" style="color:{estilo["acento"]}">'
                f'{estilo["sello"]}</span>'
                f'<div class="upv-rel-titulo">Más {TITULAR[f.FILA]}, '
                f'{"más" if f.R > 0 else "menos"} {TITULAR[f.COLUMNA]}</div>'
                f'<div class="upv-rel-r"><b style="color:{estilo["acento"]}">'
                f'{num(f.R)}</b>'
                f'<span style="color:#55606e;font-size:.95rem">relación {fuerza(f.R)}</span>'
                f'</div><div class="upv-rel-medidor"><span style="width:{ancho:.0f}%;'
                f'background:{estilo["acento"]};animation-delay:{0.12 * i + 0.3:.2f}s">'
                f'</span></div><div style="color:#55606e;font-size:.9rem;margin-bottom:8px">'
                f'Calculada con {int(f.N)} titulaciones</div>',
                unsafe_allow_html=True)
            st.button("Verla en el gráfico", key=f"k17_ver_{f.FILA}_{f.COLUMNA}",
                      on_click=elegir_pareja, args=(f.FILA, f.COLUMNA), width="stretch")
    resto = len(fiables) - min(len(fiables), 3)
    if resto:
        st.caption(f"Hay {resto} relaciones fiables más en la matriz.")


def _interpretar_p(p):
    if p < 0.001:
        return "Muy poco probable que sea casualidad"
    if p < ALFA:
        return "Poco probable que sea casualidad"
    if p < 0.10:
        return "Puede ser casualidad"
    return "Bastante posible que sea casualidad"


def _insights_pareja(var_x, var_y, r, p, metodo, n, r_pearson, r_spearman):
    """Datos clave de la pareja, apilados y con el alto de la gráfica (540 px)."""
    fiable = p < ALFA and abs(r) >= 0.1
    if fiable:
        estilo = ESTILO_FAVORABLE[bool(es_favorable(var_y, r))]
        conclusion = (f"Donde hay más {TITULAR[var_x]}, "
                      f"{'hay más' if r > 0 else 'hay menos'} {TITULAR[var_y]}.")
        detalle = f"Relación {fuerza(r)}. {estilo['sello']}."
    else:
        estilo = dict(fondo="#ffffff",
                      borde="#d9dee6", acento="#55606e", glow="rgba(85,96,110,.15)")
        conclusion = "No se aprecia una relación fiable."
        detalle = f"Entre «{nombre_indicador(var_x)}» y «{nombre_indicador(var_y)}»."

    def tarjeta(contenido, orden, extra=""):
        return (f'<div class="upv-insight" style="animation-delay:{0.1 * orden + 0.1:.2f}s;'
                f'{extra}">{contenido}</div>')

    etiqueta = '<div class="upv-insight-etq">{}</div>'.format
    bloques = [
        tarjeta(etiqueta("Conclusión")
                + f'<div style="font-size:1.08rem;font-weight:700;color:#1a2433;'
                  f'line-height:1.3">{conclusion}</div>'
                + f'<div style="color:{estilo["acento"]};font-weight:600;font-size:.92rem;'
                  f'margin-top:4px">{detalle}</div>', 0,
                f'background:{estilo["fondo"]};border-left:5px solid {estilo["acento"]}'),
        tarjeta(etiqueta("Titulaciones analizadas")
                + f'<div class="upv-insight-num">{n}</div>', 1),
        tarjeta(etiqueta(f"¿Puede ser casualidad? ({metodo})")
                + f'<div class="upv-insight-num">p = {num(p, 3)}</div>'
                + f'<div style="font-weight:600;color:{"#1e9e4a" if p < ALFA else "#a15c00"};'
                  f'font-size:.95rem">{_interpretar_p(p)}</div>', 2),
        tarjeta('<div style="display:flex;gap:12px">'
                + "".join(
                    f'<div style="flex:1">{etiqueta(nombre)}'
                    f'<div class="upv-insight-num">{num(valor)}</div>'
                    f'<div style="color:#55606e;font-size:.92rem">{fuerza(valor)}</div></div>'
                    for nombre, valor in (("Pearson", r_pearson), ("Spearman", r_spearman)))
                + "</div>", 3),
    ]
    return f'<div class="upv-insights">{"".join(bloques)}</div>'


def pantalla_relacion(df):
    cabecera(
        "¿Existe relación entre el profesorado y los resultados?",
        "Explora si las titulaciones con más profesorado doctor, más dedicación o más "
        "actividad docente e investigadora obtienen mejores resultados académicos y de "
        "empleabilidad. Cada titulación de un campus cuenta como un dato.",
        foto="relacion.jpg",
    )

    st.markdown(CSS_RELACION, unsafe_allow_html=True)

    # Filtros en el orden estándar de la app: Nivel, Campus, Centro,
    # y en la misma fila las opciones de tiempo y de método.
    with st.container(border=True):
        f1, f2, f3 = st.columns([1.3, 1.4, 2.2])
        with f1:
            nivel = selector(st, "Nivel", sorted(df["NIVEL"].dropna().unique()),
                             "k17_nivel", tipo="radio", horizontal=True)
        datos = df[df["NIVEL"] == nivel]
        with f2:
            campus = selector(st, "Campus",
                              ["Todos"] + sorted(datos["CAMPUS"].dropna().unique()), "k17_campus")
        if campus != "Todos":
            datos = datos[datos["CAMPUS"] == campus]
        with f3:
            centro = selector(st, "Centro",
                              ["Todos"] + sorted(datos["CENTRO"].dropna().unique()), "k17_centro")
        if centro != "Todos":
            datos = datos[datos["CENTRO"] == centro]
        f4, f5, f6 = st.columns([1.3, 1.4, 2.2])
        with f4:
            tiempo = selector(st, "Datos de cada titulación",
                              ["Histórico (promedio de los cursos)", "Un curso concreto"],
                              "k17_tiempo")
        curso = None
        with f5:
            curso_txt = selector(st, "Curso", cursos[::-1], "k17_curso",
                                 disabled=tiempo != "Un curso concreto")
            if tiempo == "Un curso concreto":
                curso = curso_txt
        with f6:
            metodo = selector(st, "Cómo medir la relación", ["Pearson", "Spearman"], "k17_metodo",
                              tipo="radio", horizontal=True,
                              help="Pearson mira si los puntos forman una línea recta. Spearman "
                                   "solo mira si el orden coincide (la que tiene más de una cosa "
                                   "tiene también más de la otra), así que le afectan menos las "
                                   "titulaciones raras. Abajo, en el detalle, verás las dos.")

    unidades = valores_por_titulacion(
        datos, VARS_PROFESORADO + VARS_RESULTADOS + ["NUMERO_ALUMNOS_MATRICULADOS"], curso
    )
    unidades["Titulación"] = [etiqueta_unidad(t, c) for t, c in zip(unidades["TITULACION"], unidades["CAMPUS"])]

    if len(unidades) < MIN_TITULACIONES_CORRELACION:
        st.warning(
            f"Con estos filtros solo quedan {len(unidades)} titulaciones. Hacen falta al menos "
            f"{MIN_TITULACIONES_CORRELACION} para calcular una correlación: amplía los filtros."
        )
        return

    matriz = matriz_correlaciones(unidades, VARS_PROFESORADO, VARS_RESULTADOS, metodo)

    # Pareja por defecto: la correlación más fuerte
    if "_mem_k17_x" not in st.session_state and matriz["R"].notna().any():
        mas_fuerte = matriz.loc[matriz["R"].abs().idxmax()]
        fijar("k17_x", mas_fuerte["FILA"])
        fijar("k17_y", mas_fuerte["COLUMNA"])

    # Si se ha pinchado una casilla nueva, esa pareja pasa a los selectores
    clic = st.session_state.get("k17_matriz")
    puntos = clic["selection"]["points"] if clic else []
    if puntos:
        punto = puntos[0]
        pareja = (VARS_PROFESORADO[int(round(punto["y"]))], VARS_RESULTADOS[int(round(punto["x"]))])
        if pareja != st.session_state.get("k17_ultimo_clic"):
            st.session_state["k17_ultimo_clic"] = pareja
            fijar("k17_x", pareja[0])
            fijar("k17_y", pareja[1])

    # ---- Lo más destacado ----
    seccion("Lo más destacado",
            f"Las relaciones más claras entre {len(unidades)} titulaciones, medidas con {metodo}.")
    tarjetas_destacadas(matriz)

    # ---- F05A: matriz ----
    seccion("Matriz de relaciones",
            "Cuánto se mueven juntos cada indicador del profesorado y cada resultado. "
            "Azul: suben a la vez. Rojo: cuando uno sube, el otro baja. Gris: sin relación "
            "fiable. Pincha una casilla para verla en detalle abajo.")
    elegida = (st.session_state.get("k17_x"), st.session_state.get("k17_y"))
    grafico(figura_matriz(matriz, elegida), key="k17_matriz",
            on_select="rerun", selection_mode="points")
    st.caption("En negrita, las relaciones fiables (p menor que 0,05). En abandono, un "
               "número negativo es buena señal: más del indicador de profesorado va con "
               "menos abandono. La casilla con marco es la que se ve abajo.")

    # ---- F05B: dispersión de la pareja ----
    # Ancla para el botón «Verla en el gráfico»: si se acaba de pulsar, la
    # página se desplaza suavemente hasta aquí.
    st.markdown('<div id="detalle-pareja" style="scroll-margin-top:90px"></div>',
                unsafe_allow_html=True)
    clic = st.session_state.pop("k17_desplazar", None)
    if clic:
        guion = f"<!-- clic {clic} -->" + """<script>
            setTimeout(function () {
              const destino = window.parent.document.getElementById("detalle-pareja");
              if (destino) destino.scrollIntoView({behavior: "smooth", block: "start"});
            }, 350);
            </script>"""
        if hasattr(st, "iframe"):            # Streamlit reciente
            st.iframe(guion, height=1)
        else:                                # versiones anteriores
            components.html(guion, height=0)
    seccion("Detalle de una pareja")
    with st.container(border=True):
        s1, s2, s3 = st.columns([2, 2, 1])
        with s1:
            var_x = selector(st, "Profesorado (eje X)", VARS_PROFESORADO, "k17_x",
                             format_func=nombre_indicador)
        with s2:
            var_y = selector(st, "Resultado (eje Y)", VARS_RESULTADOS, "k17_y",
                             format_func=nombre_indicador)
        with s3:
            st.write("")
            por_tamano = widget(st.checkbox, "Tamaño según matriculados", key="k17_tamano")

    puntos = unidades.dropna(subset=[var_x, var_y]).copy()
    if (len(puntos) < MIN_TITULACIONES_CORRELACION
            or puntos[var_x].nunique() < 2 or puntos[var_y].nunique() < 2):
        st.info(f"Solo {len(puntos)} titulaciones tienen dato de las dos variables. No es suficiente.")
        return

    r_pearson, p_pearson = pearsonr(puntos[var_x], puntos[var_y])
    r_spearman, p_spearman = spearmanr(puntos[var_x], puntos[var_y])
    r, p = (r_pearson, p_pearson) if metodo == "Pearson" else (r_spearman, p_spearman)
    nombre_x, nombre_y = nombre_indicador(var_x), nombre_indicador(var_y)

    opciones_tamano = {}
    if por_tamano:
        puntos["Matriculados"] = puntos["NUMERO_ALUMNOS_MATRICULADOS"].fillna(
            puntos["NUMERO_ALUMNOS_MATRICULADOS"].min()
        )
        opciones_tamano = {"size": "Matriculados", "size_max": 30}

    # Gráfico a la izquierda; conclusión y cifras a la derecha.
    izquierda, derecha = st.columns([2.2, 1], gap="medium")
    fig = px.scatter(
        puntos, x=var_x, y=var_y, color="CENTRO", hover_name="Titulación",
        trendline="ols", trendline_scope="overall", trendline_color_override="#1a2433",
        labels={var_x: nombre_x, var_y: nombre_y, "CENTRO": "Centro"},
        color_discrete_sequence=px.colors.qualitative.Dark24,
        **opciones_tamano,
    )
    fig.update_traces(marker=dict(line=dict(width=1, color="white")), selector=dict(mode="markers"))
    fig.update_layout(height=540, legend=dict(font=dict(size=12), orientation="h", y=-0.22))
    grafico(fig, izquierda)

    # Columna derecha: los datos clave apilados, con el mismo alto que la gráfica.
    derecha.markdown(_insights_pareja(var_x, var_y, r, p, metodo, len(puntos),
                                      r_pearson, r_spearman), unsafe_allow_html=True)

    with st.expander("📖 ¿Cómo leer estos resultados?"):
        a, b, c = st.columns(3)
        with a.container(border=True):
            st.markdown("#### Correlación")
            st.write("Mide si dos indicadores suben y bajan a la vez. Va de -1 a 1.")
            st.caption("**Cerca de 0:** no hay relación.  \n"
                       "**Positiva:** cuando uno sube, el otro también.  \n"
                       "**Negativa:** cuando uno sube, el otro baja.")
        with b.container(border=True):
            st.markdown("#### Fuerza")
            st.write("Indica lo marcada que es la relación.")
            st.caption("**Menos de 0,1:** sin relación  \n"
                       "**De 0,1 a 0,3:** débil  \n"
                       "**De 0,3 a 0,5:** moderada  \n"
                       "**Más de 0,5:** fuerte")
        with c.container(border=True):
            st.markdown("#### Pearson o Spearman")
            st.write("Son dos formas de medir lo mismo.")
            st.caption("**Pearson:** si los puntos forman una línea recta.  \n"
                       "**Spearman:** si el orden coincide. Si las dos dan lo mismo, "
                       "la lectura es sólida.")
        st.caption("Con «Histórico» cada titulación cuenta una sola vez, con la media de sus "
                   "cursos. Con «Un curso concreto» se usa solo ese curso, para comprobar si la "
                   "relación se repite cada año.")


# ============================================================
# KAN-14 (María): ventana Profesorado, copiada de kan14_profesorado.py
# ============================================================

# Indicadores de profesorado (MoSCoW: "Perfil del profesorado", Must have).
# Se separan por escala para no mezclar 0-100 con índices de ~2-15.
PORCENTAJES = {
    "TASA_PDI_DOCTOR": "PDI doctor (%)",
    "TASA_PDI_TIEMPO_COMPLETO": "PDI a tiempo completo (%)",
}
INDICES = {
    "IAD_PONDERADO": "IAD ponderado",
    "IAI_PONDERADO": "IAI ponderado",
}
# Complementario: valoración del propio profesorado (escala 0-10).
SATISFACCION = {
    "SATIS_PROF_GESTION_TIT": "Satisfacción del PDI con la gestión",
}
TODOS = {**PORCENTAJES, **INDICES, **SATISFACCION}

# Glosario en lenguaje sencillo, basado en las fichas 15-19 del documento
# "Definición de indicadores AVAP / UPV". PDI = Personal Docente e Investigador.
GLOSARIO = [
    {"nombre": "PDI doctor",
     "que_es": "De cada 100 profesores que dan clase en la titulación, "
               "cuántos tienen el título de doctor.",
     "escala": "de 0 a 100 %", "lectura": "cuanto más alto, más profesorado doctor."},
    {"nombre": "PDI a tiempo completo",
     "que_es": "De cada 100 profesores de la titulación, cuántos trabajan "
               "a jornada completa en la universidad.",
     "escala": "de 0 a 100 %", "lectura": "cuanto más alto, más dedicación exclusiva."},
    {"nombre": "IAD ponderado",
     "que_es": "Índice de Actividad Docente: puntúa la actividad docente del "
               "profesorado, según cuánto da clase en esta titulación.",
     "escala": "índice propio de la UPV", "lectura": "cuanto más alto, más actividad docente."},
    {"nombre": "IAI ponderado",
     "que_es": "Índice de Actividad Investigadora: igual que el IAD, pero "
               "midiendo la investigación del profesorado.",
     "escala": "índice propio de la UPV", "lectura": "cuanto más alto, más investigación."},
    {"nombre": "Satisfacción del PDI",
     "que_es": "Nota media que pone el profesorado, en una encuesta, a cómo "
               "se gestiona la titulación.",
     "escala": "de 0 a 10", "lectura": "cuanto más alto, más satisfecho está el profesorado."},
]

COLOR_SEL = COLOR_TIT_A   # titulación seleccionada (código de colores común)
COLOR_REF = COLOR_MEDIA   # media UPV de referencia


# ------------------------- UTILIDADES -------------------------

def _fmt(valor, col, signo=False):
    """Formato español: coma decimal, % en tasas."""
    if pd.isna(valor):
        return "sin dato"
    texto = f"{valor:+.1f}" if signo else f"{valor:.1f}"
    texto = texto.replace(".", ",")
    if col in PORCENTAJES:
        texto += " pp" if signo else " %"
    return texto


# Estilo de las tarjetas KPI. Colores semitransparentes para que se vean
# bien tanto con el tema claro como con el oscuro de Streamlit.
CSS_TARJETAS = """
<style>
.k14-card {border: 1px solid rgba(128,128,128,.25); border-radius: .6rem;
           padding: .8rem .9rem; height: 100%; margin-bottom: 1rem;}
.k14-card {background: #ffffff; box-shadow: 0 1px 3px rgba(16,24,40,.06);}
.k14-titulo {font-size: .95rem; font-weight: 600; opacity: .8; min-height: 2.4em; line-height: 1.2em;}
.k14-valor {font-size: 2rem; font-weight: 700; color: #111111; margin: .15rem 0 .55rem 0;}
.k14-fila {display: flex; justify-content: space-between; align-items: center;
           gap: .4rem; margin-top: .35rem; font-size: .93rem;}
.k14-etq {opacity: .65; line-height: 1.15em;}
.k14-pill {border-radius: 1rem; padding: .1rem .55rem; font-weight: 600;
           white-space: nowrap;}
.k14-sube {color: #1e9e4a; background: rgba(33,195,84,.16);}
.k14-baja {color: #e0413f; background: rgba(255,75,75,.16);}
.k14-igual {color: inherit; opacity: .7; background: rgba(128,128,128,.16);}
</style>
"""


def _pill(dif, col):
    """Píldora de color con flecha y signo: ↑ +0,9 pp / ↓ -0,2 / = 0,0."""
    if pd.isna(dif):
        return '<span class="k14-pill k14-igual">sin dato</span>'
    if abs(dif) < 0.05:
        return '<span class="k14-pill k14-igual">= 0,0</span>'
    clase, flecha = ("k14-sube", "↑") if dif > 0 else ("k14-baja", "↓")
    return f'<span class="k14-pill {clase}">{flecha} {_fmt(dif, col, signo=True)}</span>'


def _tarjeta(titulo, valor_txt, filas, color=None):
    """Tarjeta KPI: título, valor grande y filas 'etiqueta → píldora'.
    El borde superior lleva el color del indicador (código de colores)."""
    html_filas = "".join(
        f'<div class="k14-fila"><span class="k14-etq">{etq}</span>{pill}</div>'
        for etq, pill in filas
    )
    borde = f' style="border-top:4px solid {color}"' if color else ""
    return (f'<div class="k14-card"{borde}><div class="k14-titulo">{titulo}</div>'
            f'<div class="k14-valor">{valor_txt}</div>{html_filas}</div>')


def _opciones(serie, todos):
    return [todos] + sorted(serie.dropna().astype(str).unique())


def _preparar(df):
    """Copia defensiva: columnas en mayúscula y tasas numéricas."""
    d = df.copy()
    d.columns = [str(c).strip().upper() for c in d.columns]
    for col in TODOS:
        if col in d.columns:
            d[col] = pd.to_numeric(d[col], errors="coerce")
    for col in ("CURSO", "NIVEL", "CAMPUS", "CENTRO", "TITULACION"):
        if col in d.columns:
            d[col] = d[col].astype(str).str.strip()
    return d


# ------------------------- VENTANA -------------------------

def mostrar_profesorado(df):
    d = _preparar(df)
    indicadores = [c for c in TODOS if c in d.columns]
    if not indicadores:
        st.info("El dataset no contiene indicadores de profesorado.")
        return

    cursos = sorted(d["CURSO"].dropna().unique())

    cabecera(
        "Perfil del profesorado",
        "Consulta quién imparte cada titulación: qué parte del profesorado es "
        "doctor, cuánta tiene dedicación completa y cuál es su actividad "
        "docente e investigadora. Compara la titulación con la media de la UPV "
        "y observa su evolución entre cursos.",
        foto="profesorado.jpg",
    )

    # ---------- Filtros encadenados y compartidos con el resto de la app ----------
    seleccion, sel = filtros_estandar(d, "k14", curso="uno", filtrar_curso=False)
    nivel, campus, centro, titulacion = (sel["nivel"], sel["campus"], sel["centro"],
                                         sel["titulacion"])
    curso = sel["curso"]
    cursos_sel = [c for c in cursos if c in set(seleccion["CURSO"])]

    if seleccion.empty:
        st.warning("No hay registros para los filtros seleccionados.")
        return

    # Referencia: media UPV de los mismos niveles que la selección (grado y
    # máster tienen perfiles muy distintos, no conviene mezclarlos).
    niveles_sel = seleccion["NIVEL"].unique()
    referencia = d[d["NIVEL"].isin(niveles_sel)]
    hay_filtro = any(x not in ("Todos", "Todas") for x in (campus, centro, titulacion))
    etiqueta_ref = "Media UPV " + " y ".join(n.lower() for n in sorted(niveles_sel))

    etiqueta_sel = titulacion if titulacion != "Todas" else (
        centro if centro != "Todos" else campus if campus != "Todos"
        else etiqueta_ref
    )

    # Varias filas por curso = titulación impartida en varios campus/centros.
    filas_curso = seleccion[seleccion["CURSO"] == curso]
    if titulacion != "Todas" and len(filas_curso) > 1:
        st.info(
            f"Esta titulación se imparte en {len(filas_curso)} centros/campus en "
            f"{curso}. Se muestra la media simple; elige campus o centro para "
            "ver cada sede por separado."
        )

    # ---------- 1. Tarjetas KPI ----------
    seccion(f"Indicadores en {curso}", etiqueta_sel)

    medias_sel = seleccion.groupby("CURSO")[indicadores].mean()
    medias_ref = referencia.groupby("CURSO")[indicadores].mean()
    idx = cursos_sel.index(curso)
    curso_ant = cursos_sel[idx - 1] if idx > 0 else None

    # Cada tarjeta muestra el valor y, debajo, dos comparaciones con su
    # etiqueta: frente al curso anterior y frente a la media UPV del nivel.
    # En estos cinco indicadores un valor más alto se considera mejor
    # (indicadores de calidad AVAP/UPV), así que verde = sube, rojo = baja.
    st.markdown(CSS_TARJETAS, unsafe_allow_html=True)
    etq_media = "vs " + etiqueta_ref[0].lower() + etiqueta_ref[1:]
    tarjetas = st.columns(len(indicadores))
    for tarjeta, col in zip(tarjetas, indicadores):
        # Las diferencias se calculan con los valores ya redondeados a un
        # decimal, para que cuadren con lo que el usuario ve en pantalla.
        valor = round(medias_sel.loc[curso, col], 1)
        filas = []
        if curso_ant is not None:
            dif = valor - round(medias_sel.loc[curso_ant, col], 1)
            filas.append((f"vs {curso_ant}", _pill(dif, col)))
        else:
            filas.append(("vs curso anterior",
                          '<span class="k14-pill k14-igual">primer curso</span>'))
        if hay_filtro:
            dif = valor - round(medias_ref.loc[curso, col], 1)
            filas.append((etq_media, _pill(dif, col)))
        tarjeta.markdown(_tarjeta(TODOS[col], _fmt(valor, col), filas, color_indicador(col)),
                         unsafe_allow_html=True)

    # ---------- 2. Comparación con la media UPV ----------
    if hay_filtro:
        seccion("Comparación con la media de la UPV")
        filas = []
        for col in indicadores:
            filas.append({"Indicador": TODOS[col], "Grupo": etiqueta_sel,
                          "Valor": medias_sel.loc[curso, col], "col": col})
            filas.append({"Indicador": TODOS[col], "Grupo": etiqueta_ref,
                          "Valor": medias_ref.loc[curso, col], "col": col})
        comp = pd.DataFrame(filas).dropna(subset=["Valor"])
        comp["Texto"] = [_fmt(v, c) for v, c in zip(comp["Valor"], comp["col"])]

        c1, c2 = st.columns([1, 1])
        for contenedor, grupo, titulo in (
            (c1, PORCENTAJES, "Composición del profesorado (%)"),
            (c2, {**INDICES, **SATISFACCION}, "Actividad y satisfacción"),
        ):
            parte = comp[comp["col"].isin(grupo)]
            if parte.empty:
                continue
            fig = px.bar(
                parte, x="Valor", y="Indicador", color="Grupo", orientation="h",
                barmode="group", text="Texto", title=titulo,
                color_discrete_sequence=[COLOR_SEL, COLOR_REF],
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            fig.update_layout(legend_title_text="", legend_orientation="h",
                              legend_y=-0.25, yaxis_title="", xaxis_title="",
                              height=320, margin=dict(r=40))
            if grupo is PORCENTAJES:
                fig.update_xaxes(range=[0, 110])
            grafico(fig, contenedor)

    # ---------- 3. Evolución temporal ----------
    seccion("Evolución por curso",
            ("Línea continua: selección. Línea punteada: " + etiqueta_ref + ".")
            if hay_filtro else "")
    c1, c2 = st.columns(2)
    for contenedor, grupo, titulo in (
        (c1, PORCENTAJES, "Composición del profesorado (%)"),
        (c2, INDICES, "Actividad docente e investigadora"),
    ):
        cols = [c for c in grupo if c in indicadores]
        if not cols:
            continue
        fig = go.Figure()
        # Cada indicador con su color; la media UPV, en el mismo color y punteada.
        for col in cols:
            color = color_indicador(col)
            serie = medias_sel[col].reindex(cursos_sel)
            fig.add_trace(go.Scatter(
                x=cursos_sel, y=serie, mode="lines+markers", name=grupo[col],
                line=dict(color=color, width=3),
            ))
            if hay_filtro:
                fig.add_trace(go.Scatter(
                    x=cursos_sel, y=medias_ref[col].reindex(cursos_sel),
                    mode="lines", name=f"{grupo[col]} ({etiqueta_ref})",
                    line=dict(color=color, width=1.5, dash="dot"),
                ))
        fig.update_layout(title=titulo, height=380, legend_orientation="h",
                          legend_y=-0.25, xaxis_title="", yaxis_title="")
        grafico(fig, contenedor)

    # ---------- 4. Posición respecto al resto de titulaciones ----------
    # Una fila por indicador: cada punto gris es una titulación (por sede) del
    # mismo nivel y curso; el punto azul es la seleccionada y la línea
    # punteada, la mediana. El título dice el puesto (1 = valor más alto).
    if titulacion != "Todas":
        nivel_txt = " y ".join(n.lower() for n in sorted(niveles_sel))
        seccion("¿Dónde se sitúa esta titulación?",
                f"Cada punto gris es una titulación de {nivel_txt} en {curso}; el punto azul "
                "es la seleccionada y la línea punteada, la mediana (la titulación del medio). "
                "Puesto 1 = valor más alto.")
        dist = referencia[referencia["CURSO"] == curso]
        filas_pos = [c for c in indicadores
                     if dist[c].notna().sum() >= 3 and pd.notna(medias_sel.loc[curso, c])]
        if not filas_pos:
            st.info("No hay datos suficientes para situar esta titulación en el curso elegido.")
        else:
            from plotly.subplots import make_subplots
            titulos = []
            for col in filas_pos:
                vals, v = dist[col].dropna(), medias_sel.loc[curso, col]
                puesto, total = int((vals > v).sum()) + 1, len(vals)
                lado = "por encima" if v > vals.median() else (
                    "por debajo" if v < vals.median() else "en")
                titulos.append(f"<b>{TODOS[col]}</b>: puesto {puesto} de {total}, "
                               f"{lado} de la mediana")
            fig = make_subplots(rows=len(filas_pos), cols=1, subplot_titles=titulos,
                                vertical_spacing=0.55 / len(filas_pos))
            azar = np.random.default_rng(0)
            for i, col in enumerate(filas_pos, start=1):
                vals = dist[[col, "TITULACION", "CAMPUS"]].dropna(subset=[col])
                fig.add_trace(go.Scatter(
                    x=vals[col], y=azar.uniform(-0.3, 0.3, len(vals)), mode="markers",
                    marker=dict(size=9, color=COLOR_OTRAS, line=dict(width=1, color="white")),
                    customdata=np.stack([vals["TITULACION"], vals["CAMPUS"]], axis=-1),
                    hovertemplate="%{customdata[0]}<br>%{customdata[1]}<br>%{x:.1f}<extra></extra>",
                    showlegend=False), row=i, col=1)
                mediana = vals[col].median()
                fig.add_trace(go.Scatter(
                    x=[mediana, mediana], y=[-0.5, 0.5], mode="lines",
                    line=dict(color=COLOR_MEDIA, width=2.5, dash="dot"),
                    hovertemplate=f"Mediana: {mediana:.1f}<extra></extra>",
                    showlegend=False), row=i, col=1)
                v = medias_sel.loc[curso, col]
                fig.add_trace(go.Scatter(
                    x=[v], y=[0], mode="markers",
                    marker=dict(size=18, color=COLOR_TIT_A, line=dict(width=2, color="white")),
                    hovertemplate=f"<b>{titulacion}</b><br>{v:.1f}<extra></extra>",
                    showlegend=False), row=i, col=1)
                fig.update_yaxes(visible=False, range=[-0.6, 0.6], row=i, col=1)
            fig.update_annotations(font_size=14, x=0, xanchor="left")
            fig.update_layout(height=125 * len(filas_pos) + 40,
                              margin=dict(t=40, l=10, r=20, b=10))
            grafico(fig)

    # ---------- 5. Glosario ----------
    with st.expander("📖 ¿Qué significa cada indicador?"):
        filas_glosario = [GLOSARIO[:3], GLOSARIO[3:]]
        for fila in filas_glosario:
            columnas = st.columns(3)
            for columna, item in zip(columnas, fila):
                with columna.container(border=True):
                    st.markdown(f"#### {item['nombre']}")
                    st.write(item["que_es"])
                    st.caption(f"**Escala:** {item['escala']}  \n"
                               f"**Cómo leerlo:** {item['lectura']}")
        st.caption("Fuente: definiciones oficiales de indicadores de títulos "
                   "AVAP / UPV.")


# ------------------------- PÁGINAS -------------------------

GRUPOS_INDICADORES = {
    "Profesorado": ["TASA_PDI_DOCTOR", "TASA_PDI_TIEMPO_COMPLETO",
                    "IAD_PONDERADO", "IAI_PONDERADO"],
    "Resultados académicos": ["TASA_RENDIMIENTO", "TASA_GRADUACION", "TASA_EFICIENCIA",
                              "TASA_ABANDONO", "TASA_MATRICULACION", "TASA_OFERTA_DEMANDA"],
    "Empleabilidad": ["P_NO_DESEMPLEADOS", "P_TITU_PRACTICAS_EMP", "AUTOEFICACIA_3_ANYOS"],
}
DESCRIPCION_PAGINAS = {
    "Titulaciones": "Consulta los indicadores de la selección y su evolución por curso.",
    "Profesorado": "Perfil del profesorado de cada titulación frente a la media de la UPV.",
    "Comparar": "Dos titulaciones frente a frente, con varios indicadores a la vez.",
    "Relación": "¿Va un mejor profesorado con mejores resultados? Matriz y detalle.",
}
COLOR_NEUTRO = "#6b7685"     # recuentos que no son ni titulaciones ni indicadores
SIMBOLOS = ["circle", "square", "diamond", "triangle-up", "x", "star"]   # 2ª codificación en líneas


def _fila_indicador(variable, valor, n):
    nombre = nombre_indicador(variable)
    return (f'<div style="display:flex;justify-content:space-between;align-items:baseline;'
            f'padding:9px 0;border-bottom:1px solid #eef1f5">'
            f'<span style="font-size:.98rem;flex:1;padding-right:10px">'
            f'{punto_color(color_indicador(variable))}{nombre}</span>'
            f'<span style="white-space:nowrap;text-align:right">'
            f'<b style="font-size:1.12rem;color:#1a2433">{valor}</b><br>'
            f'<span style="font-size:.85rem;color:#55606e">n = {n}</span>'
            f'</span></div>')


def _titulo_familia(grupo):
    """Cabecera de tarjeta con la franja de color de su familia de indicadores."""
    st.markdown(
        f'<div style="border-left:5px solid {COLOR_FAMILIA[grupo]};padding-left:10px;'
        f'font-size:1.08rem;font-weight:650;margin-bottom:4px">{grupo}</div>',
        unsafe_allow_html=True)


def pagina_inicio():
    cabecera(
        "Relación entre el profesorado y las titulaciones",
        "Reúne en un solo sitio los indicadores públicos de las titulaciones de grado y "
        "máster de la UPV para consultarlos, compararlos y estudiar si las características "
        f"del profesorado se relacionan con los resultados de sus estudiantes. "
        f"Datos de los cursos {cursos[0]} a {cursos[-1]}.",
        foto="inicio.jpg", grande=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Titulaciones", df["TITULACION"].nunique())
    c2.metric("Centros", df["CENTRO"].nunique())
    c3.metric("Campus", df["CAMPUS"].nunique())
    c4.metric("Cursos analizados", len(cursos))

    seccion("Qué puedes consultar")
    columnas = st.columns(len(DESCRIPCION_PAGINAS), gap="medium")
    for columna, (nombre, texto) in zip(columnas, DESCRIPCION_PAGINAS.items()):
        with columna.container(border=True):
            st.markdown(f"#### {nombre}")
            st.write(texto)
            st.page_link(PAGINAS[nombre], label=f"Ir a {nombre}")

    izquierda, derecha = st.columns([1, 1.3], gap="medium")
    with izquierda:
        seccion("Cobertura temporal", "Registros (titulación y sede) disponibles en cada curso.")
        conteo = df.groupby("CURSO").size().reindex(cursos).reset_index(name="Registros")
        fig = px.bar(conteo, x="CURSO", y="Registros", text="Registros",
                     color_discrete_sequence=[COLOR_NEUTRO])
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(height=380, xaxis_title="", yaxis_title="", bargap=0.55,
                          margin=dict(t=20))
        grafico(fig)
    with derecha:
        # Antes «Datos ausentes» en Análisis: resumen de transparencia sobre la
        # calidad de los datos, coloreado por familia de indicador.
        seccion("Disponibilidad de los datos",
                "Qué parte de los registros tiene dato en cada indicador. Cuando falta un "
                "dato, se deja fuera de las medias: no se cuenta como si valiera 0.")
        variables = [v for vs in GRUPOS_INDICADORES.values() for v in vs if v in df.columns]
        cobertura = pd.DataFrame({
            "Indicador": [nombre_indicador(v) for v in variables],
            "Familia": [FAMILIA_INDICADOR[v] for v in variables],
            "Disponible": [df[v].notna().mean() * 100 for v in variables],
        }).sort_values("Disponible")
        cobertura["Texto"] = cobertura["Disponible"].map(lambda v: f"{v:.0f} %")
        # Una sola serie con cada barra en el color de su familia (si se usa
        # color=Familia, Plotly reparte el hueco entre familias y adelgaza las barras).
        fig = px.bar(cobertura, x="Disponible", y="Indicador", orientation="h",
                     text="Texto", hover_data={"Familia": True, "Texto": False})
        fig.update_traces(textposition="outside", cliponaxis=False,
                          marker_color=[COLOR_FAMILIA[f] for f in cobertura["Familia"]])
        fig.update_layout(height=380, xaxis=dict(range=[0, 112], title=""),
                          yaxis_title="", bargap=0.3, margin=dict(t=20))
        grafico(fig)


TEMAS = {"Profesorado": "profesorado", "Resultados académicos": "academicos",
         "Empleabilidad": "empleabilidad"}

# Animaciones de la sección Titulaciones: el panel de evolución se despliega
# hacia abajo y las cifras de la derecha entran una tras otra.
CSS_TITULACIONES = """
<style>
@keyframes upvDesplegar {
  from { opacity: 0; }
  to   { opacity: 1; }
}
@keyframes upvEntrar {
  from { opacity: 0; transform: translateX(18px); }
  to   { opacity: 1; transform: none; }
}
[class*="st-key-evo_"] { animation: upvDesplegar .6s cubic-bezier(.2,.8,.2,1) both;
                         transform-origin: top center; }
.upv-kpi-fila { animation: upvEntrar .45s cubic-bezier(.2,.8,.2,1) both; }
[class*="st-key-tema_"] { transition: transform .18s ease, box-shadow .18s ease; }
[class*="st-key-tema_"]:hover { box-shadow: 0 4px 12px rgba(17,17,17,.08) !important; }
</style>
"""


def _elegir_tema(tema):
    st.session_state["tit_tema"] = tema


def _fila_kpi(variable, valor, dif, orden):
    """Fila de la columna de cambios: indicador, valor actual y variación."""
    nombre = nombre_indicador(variable)
    unidad = " pp" if es_porcentaje(variable) else ""
    if pd.isna(dif) or pd.isna(valor):
        pastilla = '<span class="k14-pill k14-igual">sin dato</span>'
    elif abs(dif) < 0.05:
        pastilla = '<span class="k14-pill k14-igual">= 0,0</span>'
    else:
        mejora = (dif < 0) if variable == "TASA_ABANDONO" else (dif > 0)
        clase = "k14-sube" if mejora else "k14-baja"
        flecha = "↑" if dif > 0 else "↓"
        pastilla = (f'<span class="k14-pill {clase}">{flecha} '
                    f'{dif:+.1f}{unidad}'.replace(".", ",") + "</span>")
    valor_txt = "sin dato" if pd.isna(valor) else formato_valor(valor, variable).replace(".", ",")
    return (f'<div class="upv-kpi-fila" style="animation-delay:{0.08 * orden + 0.15:.2f}s;'
            f'display:flex;justify-content:space-between;align-items:center;gap:8px;'
            f'padding:10px 0;border-bottom:1px solid #eef1f5">'
            f'<span style="font-size:.95rem;flex:1">{punto_color(color_indicador(variable))}'
            f'{nombre}</span>'
            f'<span style="text-align:right;white-space:nowrap">'
            f'<b style="font-size:1.05rem">{valor_txt}</b><br>{pastilla}</span></div>')


def _figura_evolucion(por_curso, variables, desde):
    """Una sola gráfica con todas las métricas de la temática.

    Las tasas (%) van arriba y los índices o escalas distintas debajo, en un
    panel propio con el mismo eje de cursos: así ninguna línea queda aplastada
    y no hace falta un segundo eje vertical engañoso.
    """
    from plotly.subplots import make_subplots
    porcentajes = [v for v in variables if es_porcentaje(v)]
    otras = [v for v in variables if not es_porcentaje(v)]
    if porcentajes and otras:
        titulo_abajo = (nombre_indicador(otras[0]) if len(otras) == 1
                        else "Índices de actividad")
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.66, 0.34],
                            vertical_spacing=0.12,
                            subplot_titles=("Tasas (%)", titulo_abajo))
    else:
        fig = make_subplots(rows=1, cols=1)
    for i, v in enumerate(variables):
        fila = 1 if (v in porcentajes or not porcentajes) else 2
        fig.add_trace(go.Scatter(
            x=cursos, y=por_curso[v].reindex(cursos), name=nombre_indicador(v),
            mode="lines+markers",
            line=dict(color=color_indicador(v), width=2.8),
            marker=dict(size=9, symbol=SIMBOLOS[i % len(SIMBOLOS)], color=color_indicador(v),
                        line=dict(width=1, color="white")),
            hovertemplate=f"<b>{nombre_indicador(v)}</b><br>%{{x}}: %{{y:.1f}}<extra></extra>",
        ), row=fila, col=1)
    # Franja que marca el tramo sobre el que se calculan los cambios
    fig.add_vrect(x0=desde, x1=cursos[-1], row="all", col=1,
                  fillcolor=COLOR_TIT_A, opacity=0.07, line_width=0)
    fig.update_annotations(font_size=14, x=0, xanchor="left")
    fig.update_layout(height=470, hovermode="x unified",
                      legend=dict(orientation="h", y=-0.12, title=None),
                      margin=dict(t=40, l=10, r=20, b=10))
    return fig


def pagina_titulaciones():
    cabecera("Titulaciones",
             "Filtra por nivel, campus, centro y titulación. Consulta el valor histórico de "
             "cada indicador y pulsa una temática para ver su evolución por curso.",
             foto="titulaciones.jpg")
    st.markdown(CSS_TITULACIONES, unsafe_allow_html=True)
    st.markdown(CSS_TARJETAS, unsafe_allow_html=True)      # pastillas ↑ / ↓

    # Sin filtro de curso: la sección trabaja siempre con todos los cursos.
    base, sel = filtros_estandar(df, "tit")
    if base.empty:
        st.warning("No hay titulaciones con estos filtros.")
        return

    a, b, c, d = st.columns(4)
    a.metric("Titulaciones", base["TITULACION"].nunique())
    b.metric("Centros", base["CENTRO"].nunique())
    c.metric("Campus", base["CAMPUS"].nunique())
    d.metric("Cursos", base["CURSO"].nunique())

    # ---- Resumen histórico: un bloque por temática, se puede pulsar ----
    tema_activo = st.session_state.setdefault("tit_tema", "Profesorado")
    seccion("Resumen histórico de indicadores",
            f"Media de todos los cursos ({cursos[0]} a {cursos[-1]}) en la selección. "
            "n = número de registros con dato. Pulsa una temática para ver su evolución.")
    color_activo = COLOR_FAMILIA[tema_activo]
    st.markdown(
        f"<style>.st-key-tema_{TEMAS[tema_activo]} {{ border: 2px solid {color_activo} "
        f"!important; box-shadow: 0 0 0 4px {color_activo}22 !important; }}"
        f".st-key-tit_btn_{TEMAS[tema_activo]} button {{ background: {color_activo} !important;"
        f" border-color: {color_activo} !important; }}"
        f".st-key-tit_btn_{TEMAS[tema_activo]} button p {{ color: #ffffff !important; "
        f"font-weight: 600; }}</style>",
        unsafe_allow_html=True)
    columnas = st.columns(len(GRUPOS_INDICADORES), gap="medium")
    for columna, (grupo, variables) in zip(columnas, GRUPOS_INDICADORES.items()):
        with columna.container(border=True, key=f"tema_{TEMAS[grupo]}"):
            _titulo_familia(grupo)
            filas = "".join(
                _fila_indicador(v, formato_valor(base[v].mean(), v).replace(".", ","),
                                int(base[v].notna().sum()))
                for v in variables if v in base.columns
            )
            st.markdown(filas, unsafe_allow_html=True)
            activo = grupo == tema_activo
            st.button("Mostrando su evolución" if activo else "Ver evolución",
                      key=f"tit_btn_{TEMAS[grupo]}", width="stretch",
                      type="primary" if activo else "secondary",
                      on_click=_elegir_tema, args=(grupo,))

    # ---- Evolución por curso de la temática elegida ----
    variables = [v for v in GRUPOS_INDICADORES[tema_activo] if v in base.columns]
    por_curso = base.groupby("CURSO")[variables].mean().reindex(cursos)

    # La clave cambia con la temática: así el panel se vuelve a desplegar.
    with st.container(key=f"evo_{TEMAS[tema_activo]}"):
        seccion(f"Evolución por curso: {tema_activo}",
                "Todos los cursos, con la media de la selección en cada uno. La franja "
                "sombreada marca el tramo sobre el que se calculan los cambios de la derecha.")
        izquierda, derecha = st.columns([2.3, 1], gap="medium")
        with derecha.container(border=True):
            desde = widget(st.select_slider, "Calcular el cambio desde", options=cursos[:-1],
                           value=cursos[0], key="tit_desde", validos=cursos[:-1])
            st.caption(f"Valor en {cursos[-1]} y cambio respecto a {desde}.")
            filas = "".join(
                _fila_kpi(v, por_curso.loc[cursos[-1], v],
                          por_curso.loc[cursos[-1], v] - por_curso.loc[desde, v], i)
                for i, v in enumerate(variables)
            )
            st.markdown(filas, unsafe_allow_html=True)
            if "TASA_ABANDONO" in variables:
                st.caption("En abandono, bajar es una mejora (verde).")
        grafico(_figura_evolucion(por_curso, variables, desde), izquierda)


def pagina_profesorado():
    mostrar_profesorado(df)


def pagina_comparar():
    pantalla_comparar(df)


def pagina_relacion():
    pantalla_relacion(df)


# ------------------------- VALORES DE LA DEMO -------------------------
# Con MODO_DEMO = True, al abrir la app los filtros ya vienen puestos con
# estos valores. Se pueden cambiar durante la demo con normalidad.
# Con MODO_DEMO = False, la app arranca con los filtros por defecto.
# Si un valor no existe en los datos, ese filtro vuelve a su valor normal.
MODO_DEMO = True

VALORES_DEMO = {
    # Titulaciones: nuestro grado
    "tit_nivel": "GRADO",
    "tit_campus": "VERA (VALÈNCIA)",
    "tit_centro": "E.T.S. DE INGENIERÍA INFORMÁTICA",
    "tit_titulacion": "GRADO EN CIENCIA DE DATOS",
    # Profesorado: nuestro grado
    "k14_nivel": "GRADO",
    "k14_campus": "VERA (VALÈNCIA)",
    "k14_centro": "E.T.S. DE INGENIERÍA INFORMÁTICA",
    "k14_titulacion": "GRADO EN CIENCIA DE DATOS",
    # Comparar: Ingeniería Informática en Vera frente a la de Alcoy
    "cmp_nivel": "GRADO",
    "cmp_campus_0": "VERA (VALÈNCIA)",
    "cmp_centro_0": "E.T.S. DE INGENIERÍA INFORMÁTICA",
    "cmp_tit_0": "GRADO EN INGENIERÍA INFORMÁTICA",
    "cmp_campus_1": "ALCOY",
    "cmp_centro_1": "E. POLITÉCNICA SUPERIOR DE ALCOY",
    "cmp_tit_1": "GRADO EN INGENIERÍA INFORMÁTICA",
    "cmp_indicadores": ["TASA_ABANDONO", "TASA_RENDIMIENTO", "TASA_PDI_DOCTOR"],
    # Relación: grado, histórico y Pearson, con IAI y abandono en el detalle.
    # Es una relación fiable (45 titulaciones), se repite curso a curso y
    # sirve para explicar que en abandono un número negativo es buena señal.
    "k17_nivel": "GRADO",
    "k17_tiempo": "Histórico (promedio de los cursos)",
    "k17_metodo": "Pearson",
    "k17_x": "IAI_PONDERADO",
    "k17_y": "TASA_ABANDONO",
}

# Cada página recibe sus valores la primera vez que se entra en ella
# (Streamlit borra los filtros de una página mientras se está en otra).
PREFIJO_DEMO = {"titulaciones.jpg": "tit_", "profesorado.jpg": "k14_",
                "comparar.jpg": "cmp_", "relacion.jpg": "k17_"}


def aplicar_demo(foto):
    prefijo = PREFIJO_DEMO.get(foto)
    if not MODO_DEMO or prefijo is None or f"_demo_{prefijo}" in st.session_state:
        return
    for clave, valor in VALORES_DEMO.items():
        if clave.startswith(prefijo):
            fijar(clave, valor)
    st.session_state[f"_demo_{prefijo}"] = True


# ------------------------- NAVEGACIÓN -------------------------
# Barra de navegación superior, en la cabecera de la aplicación.

PAGINAS = {
    "Inicio": st.Page(pagina_inicio, title="Inicio", url_path="inicio", default=True),
    "Titulaciones": st.Page(pagina_titulaciones, title="Titulaciones", url_path="titulaciones"),
    "Profesorado": st.Page(pagina_profesorado, title="Profesorado", url_path="profesorado"),
    "Comparar": st.Page(pagina_comparar, title="Comparar", url_path="comparar"),
    "Relación": st.Page(pagina_relacion, title="Relación", url_path="relacion"),
}
MARCA = CARPETA / "marca_upv.svg"
if MARCA.exists():
    st.logo(str(MARCA), size="large")

st.navigation(list(PAGINAS.values()), position="top").run()


# ------------------------- PIE -------------------------

st.caption(
    "Herramienta de consulta y análisis descriptivo. Datos públicos de la UPV "
    f"({cursos[0]} a {cursos[-1]}). Las medias mostradas son simples."
)
st.caption("Prototipo académico del Grado en Ciencia de Datos (asignatura GPR). "
           "No es una web oficial de la Universitat Politècnica de València.")
