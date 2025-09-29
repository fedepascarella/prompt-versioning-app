# 📦 Guía de Instalación - Advanced Prompt Engineering Suite

## ⚠️ Solución a Errores Comunes

### Error: "No matching distribution found for sqlite3"

**Causa**: `sqlite3` está incluido en Python estándar, no se instala como paquete externo.

**Solución**: Los módulos estándar de Python (sqlite3, asyncio, json, etc.) están automáticamente disponibles.

### Error: "Requires-Python <3.5"

**Causa**: Versiones incompatibles especificadas en requirements.txt.

**Solución**: Usar el archivo `requirements_minimal.txt` o el instalador automático.

## 🚀 Métodos de Instalación

### Método 1: Instalador Automático (Recomendado)

```bash
# Ejecutar el instalador inteligente
python install_dependencies.py
```

Este script:
- ✅ Verifica cada dependencia individualmente
- ✅ Instala solo lo que falta
- ✅ Maneja errores gracefully
- ✅ Verifica módulos estándar de Python

### Método 2: Requirements Minimal

```bash
# Instalar dependencias básicas sin versiones específicas
pip install -r requirements_minimal.txt
```

### Método 3: Instalación Manual

Si los métodos anteriores fallan, instala manualmente:

```bash
# Dependencias esenciales
pip install streamlit
pip install openai
pip install pandas
pip install numpy
pip install plotly
pip install python-dotenv
pip install loguru
pip install scikit-learn
pip install textstat
pip install nltk
pip install aiohttp
pip install httpx

# Dependencias opcionales (para Azure)
pip install azure-identity
```

### Método 4: Instalación por Categorías

```bash
# Framework principal
pip install streamlit

# APIs y Azure
pip install openai azure-identity aiohttp httpx

# Análisis de datos
pip install pandas numpy scikit-learn

# Visualización
pip install plotly

# Utilidades
pip install python-dotenv loguru textstat nltk
```

## 🔧 Verificación de Instalación

### Opción 1: Script Automático
```bash
python start_advanced.py
```

### Opción 2: Verificación Manual
```python
# Ejecutar en Python para verificar
import streamlit
import openai
import pandas
import plotly
print("✅ Todas las dependencias principales están instaladas")
```

## 🐍 Entornos Virtuales (Recomendado)

### Crear entorno virtual:
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python -m venv venv
source venv/bin/activate

# Luego instalar dependencias
python install_dependencies.py
```

## 🔍 Diagnóstico de Problemas

### Verificar versión de Python:
```bash
python --version
# Debe ser Python 3.8 o superior
```

### Verificar pip:
```bash
pip --version
pip list  # Ver paquetes instalados
```

### Limpiar cache de pip:
```bash
pip cache purge
pip install --upgrade pip
```

### Reinstalar paquete problemático:
```bash
pip uninstall [paquete-problemático]
pip install [paquete-problemático] --no-cache-dir
```

## 🚫 Dependencias que NO Necesitas Instalar

Estos módulos vienen con Python estándar:
- ✅ `sqlite3` - Base de datos
- ✅ `asyncio` - Programación asíncrona
- ✅ `json` - Manejo de JSON
- ✅ `datetime` - Fechas y tiempo
- ✅ `pathlib` - Manejo de rutas
- ✅ `hashlib` - Funciones hash
- ✅ `re` - Expresiones regulares
- ✅ `csv` - Archivos CSV
- ✅ `difflib` - Comparación de texto

## 🌐 Iniciar la Aplicación

Una vez instaladas las dependencias:

```bash
# Método recomendado (con verificaciones)
python start_advanced.py

# Método directo
streamlit run app_advanced.py

# Aplicación original
streamlit run app.py
```

## 📋 Lista de Verificación

- [ ] Python 3.8+ instalado
- [ ] pip actualizado
- [ ] Dependencias instaladas sin errores
- [ ] Streamlit funciona (`streamlit hello`)
- [ ] OpenAI instalado (`python -c "import openai"`)
- [ ] Aplicación inicia sin errores

## 💡 Consejos Adicionales

1. **Usar entorno virtual** para evitar conflictos
2. **Actualizar pip** antes de instalar: `pip install --upgrade pip`
3. **Verificar conectividad** si hay errores de descarga
4. **Revisar firewall/proxy** si estás en red corporativa
5. **Usar Python 3.8-3.11** para máxima compatibilidad

## 🆘 Si Todo Falla

1. **Crear nuevo entorno virtual**:
   ```bash
   python -m venv fresh_env
   fresh_env\Scripts\activate  # Windows
   python install_dependencies.py
   ```

2. **Instalación mínima para probar**:
   ```bash
   pip install streamlit openai pandas
   streamlit run app.py  # Usar aplicación básica
   ```

3. **Contactar soporte** con la salida completa del error.

## 🎯 Una Vez Funcionando

Visita: http://localhost:8501

La aplicación incluye:
- ✨ Wizard de configuración automática
- 🔧 Gestión de Azure OpenAI desde la interfaz
- 📊 Dashboard con métricas en tiempo real
- 🧪 Testing paralelo de prompts
- 📚 Biblioteca de técnicas de prompt engineering