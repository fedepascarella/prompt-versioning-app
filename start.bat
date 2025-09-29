@echo off
echo ====================================
echo   Prompt Versioning System
echo   Iniciando aplicacion...
echo ====================================
echo.

REM Verificar si Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no está instalado o no está en el PATH
    echo Por favor instala Python 3.8 o superior desde https://python.org
    pause
    exit /b 1
)

echo ✓ Python detectado

REM Verificar si pip está disponible
pip --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: pip no está disponible
    echo Por favor verifica tu instalación de Python
    pause
    exit /b 1
)

echo ✓ pip detectado

REM Instalar dependencias si es necesario
echo.
echo Verificando dependencias...
pip install -r requirements.txt --quiet

if errorlevel 1 (
    echo.
    echo ADVERTENCIA: Algunas dependencias podrían no haberse instalado correctamente
    echo Continuando con la ejecución...
    echo.
) else (
    echo ✓ Dependencias verificadas
)

REM Crear carpeta de datos si no existe
if not exist "data" (
    mkdir data
    echo ✓ Carpeta de datos creada
)

echo.
echo ====================================
echo   Iniciando Streamlit...
echo ====================================
echo.
echo La aplicación se abrirá en tu navegador web
echo URL: http://localhost:8501
echo.
echo Para detener la aplicación, presiona Ctrl+C
echo.

REM Ejecutar la aplicación Streamlit
streamlit run app.py

pause
