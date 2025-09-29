# 🚀 Advanced Prompt Engineering Suite - Guía de Configuración

## Descripción

Sistema completo de versionado, testing y optimización de prompts con soporte para Azure OpenAI y Azure Foundry.

## Características Principales

### ✨ Prompt Engineering Avanzado
- **Técnicas de Prompt Engineering**: Chain of Thought, Few-Shot, Role Prompting, Step-by-Step, Tree of Thoughts, Self-Consistency, Persona-Based
- **Templates Predefinidos**: Biblioteca de templates optimizados para diferentes casos de uso
- **Optimización Automática**: Análisis y mejora automática de prompts
- **Editor Inteligente**: Editor con análisis en tiempo real y sugerencias

### 🧪 Testing Paralelo
- **Testing Multi-Modelo**: Ejecuta prompts en múltiples modelos simultáneamente
- **Configuración Flexible**: Varía temperatura, max_tokens y otros parámetros
- **Análisis de Resultados**: Comparación detallada de respuestas y performance
- **Métricas Avanzadas**: Análisis de calidad, consistencia y performance

### 📊 Análisis y Métricas
- **Métricas de Legibilidad**: Flesch Reading Ease, Flesch-Kincaid Grade, ARI
- **Análisis Semántico**: Similitud coseno, Jaccard, diversidad léxica
- **Comparación de Modelos**: Análisis comparativo entre diferentes modelos
- **Visualizaciones Interactivas**: Gráficos y dashboards con Plotly

### 🔄 Gestión de Sesiones
- **Historial Persistente**: Almacenamiento de todas las sesiones de testing y comparación
- **Búsqueda Avanzada**: Filtros por fecha, modelo, tags y contenido
- **Exportación Completa**: Exportación en JSON, CSV y Excel
- **Management Tools**: Archivado, limpieza automática y backup

### 🌐 Integración Azure OpenAI
- **Azure Foundry Support**: Compatibilidad completa con Azure AI Foundry
- **Múltiples Endpoints**: Gestión de múltiples recursos Azure
- **Managed Identity**: Soporte para autenticación con Managed Identity
- **Configuración Flexible**: Configuración por UI, archivo o variables de entorno

## Instalación

### 1. Requisitos Previos
```bash
python >= 3.8
pip >= 21.0
```

### 2. Clonar e Instalar Dependencias
```bash
git clone <repository-url>
cd prompt-versioning-app
pip install -r requirements.txt
```

### 3. Configurar Variables de Entorno
```bash
cp .env.example .env
# Editar .env con tus credenciales de Azure
```

### 4. Configurar Azure OpenAI

#### Opción A: Variables de Entorno
```bash
export AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
export AZURE_OPENAI_API_KEY="your-api-key"
export AZURE_OPENAI_DEPLOYMENT_NAME="your-deployment"
```

#### Opción B: Archivo de Configuración
```bash
cp config/azure_config_example.json config/azure_config.json
# Editar el archivo con tus configuraciones
```

#### Opción C: Interfaz Web
La aplicación incluye un wizard de configuración accesible desde la interfaz.

## Ejecución

### Aplicación Principal (Recomendado)
```bash
streamlit run app_advanced.py
```

### Aplicación Original (Compatibilidad)
```bash
streamlit run app.py
```

## Configuración de Azure OpenAI

### Azure AI Foundry
Para usar Azure AI Foundry:

1. **Crear Recurso en Azure**:
   - Ve a Azure Portal
   - Crea un recurso "Azure OpenAI"
   - Obtén el endpoint y las claves

2. **Configurar Deployments**:
   - En Azure AI Studio, crea deployments para los modelos deseados
   - Anota los nombres de deployment

3. **Configurar la Aplicación**:
   ```json
   {
     "endpoints": {
       "foundry": {
         "endpoint_url": "https://your-foundry-resource.openai.azure.com/",
         "api_key": "your-key",
         "use_managed_identity": false
       }
     },
     "models": {
       "gpt-4": {
         "model_name": "gpt-4",
         "deployment_name": "your-gpt4-deployment",
         "temperature": 0.7,
         "max_tokens": 1000
       }
     }
   }
   ```

### Managed Identity
Para usar Managed Identity en Azure:

1. **Configurar en Azure**:
   - Asigna rol "Cognitive Services OpenAI User" a tu identidad
   - Habilita System Assigned Managed Identity en tu recurso

2. **Configurar la Aplicación**:
   ```json
   {
     "use_managed_identity": true,
     "api_key": null
   }
   ```

## Estructura del Proyecto

```
prompt-versioning-app/
├── src/                           # Módulos principales
│   ├── azure_config.py           # Configuración Azure OpenAI
│   ├── parallel_testing.py       # Testing paralelo
│   ├── advanced_metrics.py       # Métricas avanzadas
│   ├── session_manager.py        # Gestión de sesiones
│   ├── prompt_engineering.py     # Técnicas de prompt engineering
│   ├── error_handling.py         # Manejo de errores
│   ├── database.py              # Base de datos original
│   ├── prompt_manager.py         # Gestión de prompts original
│   └── version_comparator.py     # Comparador original
├── config/                       # Configuraciones
│   └── azure_config_example.json # Ejemplo de configuración
├── data/                         # Datos y base de datos
├── logs/                         # Archivos de log
├── tests/                        # Tests unitarios
├── app_advanced.py              # Aplicación principal mejorada
├── app.py                       # Aplicación original
├── requirements.txt             # Dependencias
├── .env.example                 # Variables de entorno ejemplo
└── SETUP.md                     # Esta guía
```

## Funcionalidades Principales

### 1. Prompt Engineering
- **Editor Avanzado**: Con análisis en tiempo real
- **Técnicas Aplicables**: 7 técnicas diferentes de prompt engineering
- **Templates**: Biblioteca de templates optimizados
- **Optimización**: Mejora automática de prompts

### 2. Testing Paralelo
- **Multi-Modelo**: Testa múltiples modelos simultáneamente
- **Configuración Flexible**: Varía parámetros como temperatura y max_tokens
- **Iteraciones**: Ejecuta múltiples iteraciones para probar consistencia
- **Variables**: Soporte para variables dinámicas en prompts

### 3. Análisis de Métricas
- **Legibilidad**: Métricas estándar de legibilidad de texto
- **Calidad**: Análisis de coherencia y estructura
- **Performance**: Tiempo de respuesta y uso de tokens
- **Comparación**: Comparación detallada entre respuestas

### 4. Gestión de Sesiones
- **Persistencia**: Almacenamiento automático de todas las sesiones
- **Búsqueda**: Filtros avanzados y búsqueda de texto
- **Exportación**: Múltiples formatos de exportación
- **Cleanup**: Herramientas de limpieza y mantenimiento

## Uso Básico

### 1. Configurar Azure OpenAI
1. Ve a "Azure OpenAI" en la barra lateral
2. Añade tu endpoint y API key
3. Configura tus modelos y deployments
4. Prueba la conexión

### 2. Crear un Prompt
1. Ve a "Prompt Engineering"
2. Escribe tu prompt en el editor
3. Aplica técnicas de mejora si es necesario
4. Guarda el prompt

### 3. Ejecutar Testing Paralelo
1. Ve a "Testing Paralelo"
2. Selecciona el prompt a testear
3. Elige los modelos y configuraciones
4. Ejecuta el test y revisa resultados

### 4. Analizar Resultados
1. Ve a "Análisis y Métricas"
2. Compara respuestas entre modelos
3. Revisa métricas de calidad
4. Exporta resultados si es necesario

## Mejores Prácticas

### Prompt Engineering
- **Sé Específico**: Usa instrucciones claras y específicas
- **Usa Ejemplos**: Aplica Few-Shot learning cuando sea apropiado
- **Estructura**: Usa técnicas como Chain of Thought para tareas complejas
- **Itera**: Prueba diferentes variaciones y mide resultados

### Testing
- **Múltiples Modelos**: Siempre compara entre diferentes modelos
- **Parámetros**: Experimenta con diferentes temperaturas
- **Iteraciones**: Ejecuta múltiples iteraciones para medir consistencia
- **Documenta**: Usa descripciones claras en tus sesiones

### Performance
- **Monitorea Tokens**: Optimiza el uso de tokens para reducir costos
- **Tiempo de Respuesta**: Balancea calidad vs velocidad
- **Límites de Rate**: Respeta los límites de la API
- **Cache**: Reutiliza resultados cuando sea apropiado

## Solución de Problemas

### Error de Conexión Azure
- Verifica endpoint URL
- Confirma API key
- Revisa configuración de red/firewall
- Prueba desde Azure Portal

### Performance Lenta
- Reduce max_tokens
- Usa modelos más pequeños para tests
- Reduce iteraciones
- Verifica conexión de red

### Errores de Base de Datos
- Verifica permisos de escritura
- Revisa espacio en disco
- Ejecuta limpieza de BD
- Considera backup/restore

### Problemas de Memoria
- Reduce número de tests paralelos
- Limita tamaño de batch
- Usa paginación para resultados grandes
- Monitorea uso de memoria

## Soporte y Contribución

Para reportar bugs o solicitar features, por favor crea un issue en el repositorio.

## Licencia

Este proyecto está licenciado bajo MIT License.