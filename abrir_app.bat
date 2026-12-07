@echo off
REM Abre la app Transparencia UPV. Doble clic para lanzarla.
REM La primera vez instala lo necesario (tarda un par de minutos).
cd /d "%~dp0"
python -m pip install -q -r requirements.txt
python -m streamlit run app_.py
pause
