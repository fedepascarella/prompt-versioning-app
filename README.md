# 🔄 Prompt Versioning System

Sistema profesional de versionado de prompts desarrollado con Streamlit. Permite gestionar, versionar, comparar y analizar prompts de manera eficiente.

## ✨ Características Principales

### 📝 Gestión de Prompts
- **Creación y edición** de prompts con interfaz intuitiva
- **Versionado automático** con numeración secuencial
- **Sistema de tags** para categorización
- **Descripción de cambios** para cada versión
- **Validación de contenido** y nombres

### 📊 Historial y Análisis
- **Historial completo** de todas las versiones
- **Búsqueda avanzada** por contenido, fechas y tags
- **Estadísticas detalladas** de uso y actividad
- **Análisis de contenido** (palabras, caracteres, complejidad)
- **Gráficos interactivos** de actividad

### 🔍 Comparación de Versiones
- **Comparación lado a lado** de cualquier par de versiones
- **Diff visual** con resaltado de cambios
- **Métricas de similitud** y estadísticas de cambios
- **Análisis estructural** de modificaciones
- **Detección de patrones** en el contenido

### 📁 Exportación e Importación
- **Múltiples formatos**: JSON, CSV, TXT
- **Exportación selectiva** de prompts específicos
- **Importación con validación** de datos
- **Backup automático** antes de importar
- **Vista previa** de datos a importar

### ⚙️ Configuración y Mantenimiento
- **Base de datos SQLite** embebida
- **Configuración personalizable** de la aplicación
- **Herramientas de mantenimiento** de BD
- **Sistema de backup** automático y manual
- **Limpieza automática** de datos antiguos

## 🚀 Instalación y Uso

### Requisitos Previos
- Python 3.8 o superior
- pip (gestor de paquetes de Python)

### Instalación

1. **Clonar o descargar** el proyecto
2. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Ejecutar la aplicación**:
   ```bash
   streamlit run app.py
   ```

4. **Abrir en navegador**: 
   La aplicación se abrirá automáticamente en `http://localhost:8501`

### Primer Uso

1. **Crear tu primer prompt**:
   - Ve a "📝 Crear/Editar Prompts"
   - Escribe un nombre para tu prompt
   - Añade el contenido
   - Agrega una descripción de los cambios
   - Opcionalmente añade tags
   - Haz clic en "💾 Guardar Versión"

2. **Explorar el historial**:
   - Ve a "📊 Ver Historial"
   - Explora todas las versiones guardadas
   - Usa los filtros para encontrar prompts específicos

3. **Comparar versiones**:
   - Ve a "🔍 Comparar Versiones"
   - Selecciona dos versiones para comparar
   - Analiza las diferencias y similitudes

## 📁 Estructura del Proyecto

```
prompt-versioning-app/
├── app.py                    # Aplicación principal de Streamlit
├── requirements.txt          # Dependencias del proyecto
├── README.md                # Documentación
├── data/                    # Carpeta de datos (se crea automáticamente)
│   └── prompt_versions.db   # Base de datos SQLite
└── src/                     # Código fuente modular
    ├── __init__.py          # Inicialización del paquete
    ├── database.py          # Manejo de base de datos
    ├── prompt_manager.py    # Gestión de prompts
    ├── version_comparator.py # Comparación de versiones
    └── export_import.py     # Exportación e importación
```

## 🔧 Funcionalidades Detalladas

### Gestión de Prompts
- **Autocompletado**: Suggestions basadas en prompts existentes
- **Validación**: Verificación de nombres y contenido
- **Duplicación**: Copia prompts existentes con nuevo nombre
- **Archivado**: Desactivación temporal de prompts

### Sistema de Versionado
- **Numeración automática**: Versiones secuenciales (v1, v2, v3...)
- **Hash de contenido**: Prevención de versiones duplicadas
- **Metadatos**: Información detallada de cada versión
- **Timestamps**: Registro preciso de fechas de creación

### Análisis de Contenido
- **Estadísticas básicas**: Palabras, caracteres, líneas
- **Análisis de complejidad**: Riqueza vocabulario, patrones
- **Detección de placeholders**: Variables y marcadores
- **Tiempo de lectura estimado**: Cálculo automático

### Comparación Avanzada
- **Algoritmo de similitud**: SequenceMatcher de difflib
- **Diff visual**: HTML con resaltado de cambios
- **Métricas detalladas**: Líneas añadidas/eliminadas/modificadas
- **Análisis estructural**: Patrones y organización

### Exportación Flexible
- **JSON estructurado**: Formato completo con metadatos
- **CSV tabular**: Para análisis en hojas de cálculo
- **TXT legible**: Formato humano para documentación
- **ZIP multicombinado**: Todos los formatos en un archivo

## 📊 Base de Datos

El sistema utiliza SQLite para almacenamiento local con las siguientes tablas:

- **prompts**: Versiones de prompts con contenido y metadatos
- **prompt_metadata**: Información adicional extensible
- **comparisons**: Historial de comparaciones realizadas
- **app_config**: Configuración de la aplicación

## 🔍 API y Extensibilidad

### Estructura Modular
Cada componente está diseñado para ser independiente y reutilizable:

```python
from src import Database, PromptManager, VersionComparator, ExportImport

# Inicializar componentes
db = Database()
manager = PromptManager(db)
comparator = VersionComparator()
exporter = ExportImport(db)
```

### Métodos Principales

#### PromptManager
```python
# Guardar nueva versión
manager.save_prompt_version(name, content, description, tags)

# Obtener versiones
versions = manager.get_versions_for_prompt(name)

# Estadísticas
stats = manager.get_stats()
```

#### VersionComparator
```python
# Comparar versiones
comparison = comparator.compare_versions(id_a, id_b, db)

# Resumen de comparación
summary = comparator.get_comparison_summary(comparison)
```

#### ExportImport
```python
# Exportar prompts
data = exporter.export_prompts(prompt_names, format='json')

# Importar con validación
success = exporter.import_prompts(data, 'json', overwrite=False)
```

## 🛠️ Configuración Avanzada

### Variables de Entorno
```bash
# Ubicación de la base de datos (opcional)
PROMPT_DB_PATH=/custom/path/to/database.db

# Modo de desarrollo (opcional)
STREAMLIT_DEV_MODE=true
```

### Personalización de la Interfaz
La aplicación permite personalizar:
- **Tema visual**: Claro, oscuro o automático
- **Números de línea**: Mostrar/ocultar en el código
- **Frecuencia de backup**: Diario, semanal o mensual
- **Límite de versiones**: Máximo por prompt

## 🔒 Seguridad y Backup

### Backup Automático
- **Backup programado**: Configurable según frecuencia
- **Backup manual**: Desde la interfaz de configuración
- **Nomenclatura timestamp**: Archivos con fecha y hora
- **Compresión**: Backup comprimido para ahorrar espacio

### Integridad de Datos
- **Hashes de contenido**: Verificación de integridad
- **Transacciones atómicas**: Operaciones seguras en BD
- **Validación de entrada**: Verificación de datos antes de guardar
- **Recuperación de errores**: Manejo robusto de excepciones

## 📈 Roadmap y Mejoras Futuras

### Próximas Características
- [ ] **API REST**: Endpoints para integración externa
- [ ] **Autenticación**: Sistema de usuarios y permisos
- [ ] **Colaboración**: Compartir prompts entre usuarios
- [ ] **Templates**: Plantillas predefinidas de prompts
- [ ] **AI Integration**: Sugerencias automáticas de mejoras
- [ ] **Git Integration**: Sincronización con repositorios Git

### Mejoras de Performance
- [ ] **Indexación avanzada**: Búsqueda más rápida
- [ ] **Paginación**: Manejo eficiente de grandes volúmenes
- [ ] **Cache**: Sistema de caché para consultas frecuentes
- [ ] **Compresión**: Almacenamiento optimizado

## 🤝 Contribución

### Cómo Contribuir
1. **Fork** del repositorio
2. **Crear rama** para nueva característica
3. **Desarrollar** con tests incluidos
4. **Enviar pull request** con descripción detallada

### Estándares de Código
- **PEP 8**: Seguir convenciones de Python
- **Type hints**: Usar anotaciones de tipos
- **Docstrings**: Documentar funciones y clases
- **Tests**: Incluir pruebas unitarias

## 📝 Licencia

Este proyecto está bajo la Licencia MIT. Ver archivo `LICENSE` para más detalles.

## 🆘 Soporte

### FAQ
**P: ¿Puedo migrar mi base de datos existente?**
R: Sí, puedes copiar el archivo `.db` a la carpeta `data/` del proyecto.

**P: ¿Cómo hago backup de mis prompts?**
R: Usa la función de exportación en formato JSON, o copia el archivo de base de datos.

**P: ¿Qué pasa si pierdo una versión?**
R: Todas las versiones se almacenan permanentemente. Usa la búsqueda en el historial.

### Contacto
Para reportar bugs o solicitar características:
- **Issues**: Usar el sistema de issues del repositorio
- **Email**: [Incluir email de contacto]
- **Documentación**: Revisar este README y comentarios en el código

---

**¡Gracias por usar el Prompt Versioning System!** 🚀

Desarrollado con ❤️ para la comunidad de AI Engineers.
