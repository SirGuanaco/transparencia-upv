# 🎓 Transparencia UPV

Herramienta web para consultar, comparar y analizar los indicadores públicos de las titulaciones de grado y máster de la **Universitat Politècnica de València**, y estudiar si las características del profesorado se relacionan con los resultados académicos y de empleabilidad de sus estudiantes.

> Prototipo académico desarrollado en la asignatura **Gestión de Proyectos (GPR, 14018)** del **Grado en Ciencia de Datos** de la UPV, curso 2026-27. No es una web oficial de la Universitat Politècnica de València.

**Pregunta que responde:** ¿existe relación entre las características del profesorado y los resultados académicos y de empleabilidad de las titulaciones de la UPV?

## Qué se puede hacer

| Página | Qué muestra |
|---|---|
| **Inicio** | Resumen de los datos: titulaciones, centros, campus y cursos, cobertura temporal y qué parte de los registros tiene dato en cada indicador. |
| **Titulaciones** | Valor histórico de cada indicador para la selección (nivel, campus, centro y titulación) y su evolución por curso, agrupados en profesorado, resultados académicos y empleabilidad. |
| **Profesorado** | Perfil del profesorado de una titulación (PDI doctor, PDI a tiempo completo, IAD, IAI y satisfacción) frente a la media de la UPV, su evolución y su posición respecto al resto de titulaciones. |
| **Comparar** | Dos titulaciones frente a frente, cada una con su campus, con varios indicadores a la vez y el rango de cursos que se elija. |
| **Relación** | Matriz de correlaciones entre profesorado y resultados, con las relaciones más claras destacadas. Al pinchar una casilla se ve el gráfico de dispersión de esa pareja, con Pearson y Spearman explicados. |

## Datos

`UPV_TITULACIONES_LIMPIO.csv` reúne los indicadores públicos de **UPVtransparent** (datos académicos y económicos) de los cursos **2020-21 a 2024-25**: una fila por curso, titulación, campus y centro.

- **Profesorado:** porcentaje de PDI doctor y a tiempo completo, índices de actividad docente (IAD) e investigadora (IAI) y satisfacción del PDI.
- **Resultados académicos:** tasas de rendimiento, graduación, eficiencia y abandono, entre otras.
- **Empleabilidad:** titulados no desempleados, titulados con prácticas en empresa y autoeficacia a 3 años.

Cuando falta un dato, se deja fuera de las medias: nunca se cuenta como un 0.

## Probarla en tu ordenador

Hace falta **Python 3.11 o posterior** (recomendado 3.12, desde python.org, marcando «Add Python to PATH»).

**En Windows, sin terminal:** descarga el repositorio (botón verde «Code» y «Download ZIP»), extráelo y haz doble clic en `abrir_app.bat`. La primera vez instala las librerías y tarda un par de minutos; después se abre sola en el navegador.

**Desde una terminal**, en cualquier sistema:

```bash
git clone <url-del-repositorio>
cd <carpeta-del-repositorio>
python -m pip install -r requirements.txt
python -m streamlit run app_.py
```

La app se abre en `http://localhost:8501`. Para cerrarla, pulsa `Ctrl + C` en la terminal.

## Publicarla en internet

La app está preparada para **Streamlit Community Cloud** (gratis):

1. Entra en [share.streamlit.io](https://share.streamlit.io) con tu cuenta de GitHub.
2. Pulsa «Create app» y elige este repositorio, la rama `main` y `app_.py` como archivo principal.
3. En «Advanced settings», elige Python 3.12.
4. Pulsa «Deploy». En unos minutos da un enlace del tipo `https://nombre.streamlit.app`.

Cada vez que se sube un cambio al repositorio, la app publicada se actualiza sola.

## Estructura del proyecto

```
├── app_.py                       La aplicación (Streamlit)
├── UPV_TITULACIONES_LIMPIO.csv   Los datos
├── requirements.txt              Librerías de Python
├── abrir_app.bat                 Lanzador para Windows
├── marca_upv.svg                 Logo de la barra de navegación
├── .streamlit/config.toml        Colores de la app y servicio de imágenes
└── static/                       Fotos de cabeceras y fondos, y la mascota
```

`.streamlit/config.toml` activa `enableStaticServing`, que permite a la app servir las fotos de la carpeta `static`. Sin ese archivo la app funciona igual, pero las cabeceras salen en rojo liso y sin fondo.

## Filtros de la demo

Al abrir la app, los filtros ya vienen puestos con unos ejemplos pensados para presentarla:

| Página | Valores de partida |
|---|---|
| Titulaciones y Profesorado | Grado en Ciencia de Datos (campus de Vera) |
| Comparar | Grado en Ingeniería Informática de Vera frente al de Alcoy |
| Relación | Grado, histórico y Pearson, con IAI frente a abandono en el detalle |

Se pueden cambiar con normalidad durante el uso. Están en el bloque `VALORES_DEMO` de `app_.py`; para que la app arranque con los filtros vacíos, cambia `MODO_DEMO = True` por `MODO_DEMO = False`.

## Tecnología

Python, [Streamlit](https://streamlit.io), pandas, NumPy, Plotly, SciPy (correlaciones de Pearson y Spearman) y statsmodels (rectas de tendencia).

## Cómo leer los resultados

- **Correlación no es causalidad.** Que dos indicadores vayan juntos no demuestra que uno provoque el otro: puede haber otros factores, como el centro, la rama de conocimiento o el tamaño de la titulación.
- **Las medias son simples.** No se ponderan por número de estudiantes ni de profesores.
- **Unidad de análisis.** En la página Relación cada titulación de un campus cuenta como un dato. Con «Histórico» se usa la media de sus cursos, para que cada titulación cuente una sola vez.

## Créditos

Proyecto del equipo de GPR del Grado en Ciencia de Datos (UPV), organizado con metodología ágil (Jira) y priorizado con MoSCoW.

**Equipo**

- María Martínez Fernández
- Andrea Martínez Teruel
- Alexandra Medina Ceballos
- Sergio Samaniego

Las fotografías del campus y la mascota Poli pertenecen a la Universitat Politècnica de València y se usan solo con fines académicos. Los datos proceden del portal público UPVtransparent.
