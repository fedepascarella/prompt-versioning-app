#!/bin/bash

echo "===================================="
echo "   Prompt Versioning System"
echo "   Iniciando aplicación..."
echo "===================================="
echo

# Verificar si Python está instalado
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 no está instalado"
    echo "Por favor instala Python 3.8 o superior"
    exit 1
fi

echo "✓ Python detectado"

# Verificar si pip está disponible
if ! command -v pip3 &> /dev/null; then
    echo "ERROR: pip3 no está disponible"
    echo "Por favor verifica tu instalación de Python"
    exit 1
fi

echo "✓ pip detectado"

# Instalar dependencias si es necesario
echo
echo "Verificando dependencias..."
pip3 install -r requirements.txt --quiet

if [ $? -ne 0 ]; then
    echo
    echo "ADVERTENCIA: Algunas dependencias podrían no haberse instalado correctamente"
    echo "Continuando con la ejecución..."
    echo
else
    echo "✓ Dependencias verificadas"
fi

# Crear carpeta de datos si no existe
if [ ! -d "data" ]; then
    mkdir data
    echo "✓ Carpeta de datos creada"
fi

echo
echo "===================================="
echo "   Iniciando Streamlit..."
echo "===================================="
echo
echo "La aplicación se abrirá en tu navegador web"
echo "URL: http://localhost:8501"
echo
echo "Para detener la aplicación, presiona Ctrl+C"
echo

# Ejecutar la aplicación Streamlit
streamlit run app.py
